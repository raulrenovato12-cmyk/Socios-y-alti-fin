CREATE TABLE IF NOT EXISTS public.team_member_invites (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  team_member_id uuid NOT NULL REFERENCES public.team_members(id),
  activation_hash text NOT NULL UNIQUE,
  expires_at timestamptz NOT NULL,
  used_at timestamptz,
  created_by uuid NOT NULL REFERENCES auth.users(id),
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS team_member_invites_member_expiry_idx
  ON public.team_member_invites(team_member_id, expires_at DESC);

ALTER TABLE public.team_member_invites ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.team_member_invites FROM anon, authenticated;
GRANT ALL ON TABLE public.team_member_invites TO service_role;

CREATE OR REPLACE FUNCTION public.current_app_role()
RETURNS text
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path TO ''
AS $function$
  SELECT p.role
  FROM public.user_profiles p
  JOIN public.team_members tm ON tm.id = p.team_member_id
  WHERE p.user_id = (SELECT auth.uid())
    AND tm.active IS TRUE
  LIMIT 1
$function$;

REVOKE ALL ON FUNCTION public.current_app_role() FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.current_app_role() TO authenticated, service_role;

DO $policy$
DECLARE
  item record;
BEGIN
  FOR item IN
    SELECT c.relname
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public'
      AND c.relkind IN ('r', 'p')
  LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', item.relname);
    EXECUTE format('DROP POLICY IF EXISTS active_team_member_required ON public.%I', item.relname);
    EXECUTE format(
      'CREATE POLICY active_team_member_required ON public.%I AS RESTRICTIVE FOR ALL TO authenticated USING ((SELECT public.current_app_role()) IS NOT NULL) WITH CHECK ((SELECT public.current_app_role()) IS NOT NULL)',
      item.relname
    );
  END LOOP;
END
$policy$;
