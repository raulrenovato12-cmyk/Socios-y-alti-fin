-- ALIANTA: Gerencia full access and append-only audit trail.
-- Applied to project fonudfvgjradllptlseg on 2026-12-18.
-- Financial records are never silently rewritten: each row change is captured below.

CREATE OR REPLACE FUNCTION public.current_app_role()
RETURNS text
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = ''
AS $function$
  SELECT role
  FROM public.user_profiles
  WHERE user_id = (SELECT auth.uid())
  LIMIT 1
$function$;

REVOKE ALL ON FUNCTION public.current_app_role() FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.current_app_role() TO authenticated;

CREATE TABLE IF NOT EXISTS public.audit_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  actor_id uuid,
  actor_role text,
  action text NOT NULL CHECK (action IN ('INSERT','UPDATE','DELETE')),
  table_name text NOT NULL,
  record_id text,
  before_data jsonb,
  after_data jsonb,
  reason text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS audit_events_created_at_idx ON public.audit_events(created_at DESC);
CREATE INDEX IF NOT EXISTS audit_events_table_record_idx ON public.audit_events(table_name, record_id);

ALTER TABLE public.audit_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS audit_events_read_management ON public.audit_events;
CREATE POLICY audit_events_read_management ON public.audit_events
  FOR SELECT TO authenticated
  USING (public.current_app_role() IN ('gerencia','contraloria'));

REVOKE ALL ON TABLE public.audit_events FROM anon;
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON TABLE public.audit_events FROM authenticated;
GRANT SELECT ON TABLE public.audit_events TO authenticated;

CREATE OR REPLACE FUNCTION public.capture_audit_event()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $function$
DECLARE
  old_row jsonb;
  new_row jsonb;
  rid text;
BEGIN
  IF TG_OP = 'INSERT' THEN
    new_row := to_jsonb(NEW);
  ELSIF TG_OP = 'UPDATE' THEN
    old_row := to_jsonb(OLD);
    new_row := to_jsonb(NEW);
  ELSE
    old_row := to_jsonb(OLD);
  END IF;

  rid := COALESCE(
    new_row->>'id', old_row->>'id',
    new_row->>'user_id', old_row->>'user_id',
    new_row->>'portfolio_id', old_row->>'portfolio_id'
  );

  INSERT INTO public.audit_events (
    actor_id, actor_role, action, table_name, record_id,
    before_data, after_data, reason
  ) VALUES (
    (SELECT auth.uid()),
    public.current_app_role(),
    TG_OP,
    TG_TABLE_NAME,
    rid,
    old_row,
    new_row,
    NULLIF(current_setting('app.audit_reason', true), '')
  );

  IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
  RETURN NEW;
END;
$function$;

REVOKE ALL ON FUNCTION public.capture_audit_event() FROM PUBLIC, anon, authenticated;

DO $block$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'app_settings','backup_jobs','cash_closings','cash_movements',
    'client_documents','clients','expenses','installments','loan_products',
    'loans','payments','portfolios','receipt_sequences','renewals',
    'team_members','user_profiles'
  ] LOOP
    EXECUTE format('DROP TRIGGER IF EXISTS alianta_audit_%I ON public.%I', t, t);
    EXECUTE format(
      'CREATE TRIGGER alianta_audit_%I AFTER INSERT OR UPDATE OR DELETE ON public.%I FOR EACH ROW EXECUTE FUNCTION public.capture_audit_event()',
      t, t
    );
  END LOOP;
END;
$block$;

DROP POLICY IF EXISTS management_full_access_cash_closings ON public.cash_closings;
CREATE POLICY management_full_access_cash_closings ON public.cash_closings
  FOR ALL TO authenticated
  USING (public.current_app_role() = 'gerencia')
  WITH CHECK (public.current_app_role() = 'gerencia');

DROP POLICY IF EXISTS management_full_access_portfolios ON public.portfolios;
CREATE POLICY management_full_access_portfolios ON public.portfolios
  FOR ALL TO authenticated
  USING (public.current_app_role() = 'gerencia')
  WITH CHECK (public.current_app_role() = 'gerencia');

DROP POLICY IF EXISTS management_full_access_team_members ON public.team_members;
CREATE POLICY management_full_access_team_members ON public.team_members
  FOR ALL TO authenticated
  USING (public.current_app_role() = 'gerencia')
  WITH CHECK (public.current_app_role() = 'gerencia');

DROP POLICY IF EXISTS management_full_access_user_profiles ON public.user_profiles;
CREATE POLICY management_full_access_user_profiles ON public.user_profiles
  FOR ALL TO authenticated
  USING (public.current_app_role() = 'gerencia')
  WITH CHECK (public.current_app_role() = 'gerencia');
