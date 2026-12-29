DO $migration$
DECLARE
  v_table text;
BEGIN
  FOREACH v_table IN ARRAY ARRAY[
    'app_settings','audit_events','backup_jobs','cash_closings','cash_movements',
    'client_documents','clients','expenses','installments','loan_products','loans',
    'payment_history_reconstruction','payments','payroll_items','payroll_periods',
    'portfolios','protection_balance_movements','receipt_sequences','renewals',
    'risk_assessments','team_member_invites','team_members','user_profiles'
  ]
  LOOP
    EXECUTE format(
      'CREATE POLICY active_member_gate ON public.%I AS RESTRICTIVE FOR ALL TO authenticated USING (public.current_app_role() IS NOT NULL) WITH CHECK (public.current_app_role() IS NOT NULL)',
      v_table
    );
    EXECUTE format('DROP POLICY active_team_member_required ON public.%I', v_table);
  END LOOP;
END
$migration$;
