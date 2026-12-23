-- ALIANTA: prevent physical deletion of audited business records.
-- Applied to Supabase project fonudfvgjradllptlseg on 2026-12-21.
-- Corrections must use audited reversals/adjustments; clients and team members
-- should be logically deactivated instead of physically deleted.

CREATE OR REPLACE FUNCTION public.prevent_audited_delete()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'Physical deletion is disabled for audited ALIANTA records. Use an authorized reversal, adjustment, or logical deactivation.'
    USING ERRCODE = '55000';
END;
$function$;

REVOKE ALL ON FUNCTION public.prevent_audited_delete() FROM PUBLIC, anon, authenticated;

DO $block$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'app_settings','backup_jobs','cash_closings','cash_movements',
    'client_documents','clients','expenses','installments','loan_products',
    'loans','payments','portfolios','receipt_sequences','renewals',
    'team_members','user_profiles'
  ] LOOP
    EXECUTE format('DROP TRIGGER IF EXISTS alianta_prevent_delete_%I ON public.%I', t, t);
    EXECUTE format(
      'CREATE TRIGGER alianta_prevent_delete_%I BEFORE DELETE ON public.%I FOR EACH ROW EXECUTE FUNCTION public.prevent_audited_delete()',
      t, t
    );
  END LOOP;
END;
$block$;
