CREATE INDEX IF NOT EXISTS payment_history_reconstruction_loan_id_idx
  ON public.payment_history_reconstruction(loan_id);
CREATE INDEX IF NOT EXISTS payment_history_reconstruction_portfolio_id_idx
  ON public.payment_history_reconstruction(portfolio_id);
CREATE INDEX IF NOT EXISTS payroll_items_team_member_id_idx
  ON public.payroll_items(team_member_id);
CREATE INDEX IF NOT EXISTS payroll_periods_approved_by_idx
  ON public.payroll_periods(approved_by);
CREATE INDEX IF NOT EXISTS payroll_periods_created_by_idx
  ON public.payroll_periods(created_by);
CREATE INDEX IF NOT EXISTS protection_balance_movements_client_id_idx
  ON public.protection_balance_movements(client_id);
CREATE INDEX IF NOT EXISTS protection_balance_movements_loan_id_idx
  ON public.protection_balance_movements(loan_id);
CREATE INDEX IF NOT EXISTS risk_assessments_assessed_by_idx
  ON public.risk_assessments(assessed_by);
CREATE INDEX IF NOT EXISTS risk_assessments_client_id_idx
  ON public.risk_assessments(client_id);
CREATE INDEX IF NOT EXISTS risk_assessments_loan_id_idx
  ON public.risk_assessments(loan_id);
CREATE INDEX IF NOT EXISTS team_member_invites_created_by_idx
  ON public.team_member_invites(created_by);
