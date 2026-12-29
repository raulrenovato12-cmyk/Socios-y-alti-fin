ALTER TABLE public.user_profiles
  DROP CONSTRAINT IF EXISTS user_profiles_role_check;
ALTER TABLE public.user_profiles
  ADD CONSTRAINT user_profiles_role_check
  CHECK (role = ANY (ARRAY['gerencia'::text, 'contraloria'::text, 'asesor'::text, 'inactivo'::text]));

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
    AND p.role = tm.role
    AND p.role IN ('gerencia', 'contraloria', 'asesor')
  LIMIT 1
$function$;

REVOKE ALL ON FUNCTION public.current_app_role() FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.current_app_role() TO authenticated, service_role;
