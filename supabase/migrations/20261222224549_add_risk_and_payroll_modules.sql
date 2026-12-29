-- ALIANTA: operational risk assessments and payroll.
-- Applied to Supabase project fonudfvgjradllptlseg on 2026-12-22.
-- Mirrors the live schema and audited access controls.

CREATE TABLE IF NOT EXISTS public.risk_assessments (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  portfolio_id text NOT NULL REFERENCES public.portfolios(id),
  client_id uuid NOT NULL REFERENCES public.clients(id),
  loan_id uuid REFERENCES public.loans(id),
  assessed_by uuid NOT NULL REFERENCES auth.users(id),
  monthly_income numeric NOT NULL CHECK (monthly_income >= 0),
  monthly_expenses numeric NOT NULL CHECK (monthly_expenses >= 0),
  existing_debt numeric NOT NULL DEFAULT 0 CHECK (existing_debt >= 0),
  proposed_daily_payment numeric NOT NULL DEFAULT 0 CHECK (proposed_daily_payment >= 0),
  available_income numeric NOT NULL,
  debt_to_income numeric NOT NULL,
  risk_score integer NOT NULL CHECK (risk_score BETWEEN 0 AND 100),
  risk_level text NOT NULL CHECK (risk_level IN ('bajo','medio','alto','critico')),
  recommendation text NOT NULL CHECK (recommendation IN ('continuar_revision','requiere_garantia','no_recomendado')),
  notes text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS risk_assessments_portfolio_created_idx
  ON public.risk_assessments(portfolio_id, created_at DESC);
ALTER TABLE public.risk_assessments ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS risk_assessments_read_management ON public.risk_assessments;
CREATE POLICY risk_assessments_read_management ON public.risk_assessments
  FOR SELECT TO authenticated
  USING (public.current_app_role() IN ('gerencia','contraloria'));
DROP POLICY IF EXISTS risk_assessments_insert_management ON public.risk_assessments;
CREATE POLICY risk_assessments_insert_management ON public.risk_assessments
  FOR INSERT TO authenticated
  WITH CHECK (public.current_app_role() = 'gerencia' AND assessed_by = (SELECT auth.uid()));
DROP POLICY IF EXISTS risk_assessments_update_management ON public.risk_assessments;
CREATE POLICY risk_assessments_update_management ON public.risk_assessments
  FOR UPDATE TO authenticated
  USING (public.current_app_role() = 'gerencia')
  WITH CHECK (public.current_app_role() = 'gerencia');

CREATE TABLE IF NOT EXISTS public.payroll_periods (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  period_start date NOT NULL,
  period_end date NOT NULL,
  status text NOT NULL DEFAULT 'draft'
    CHECK (status IN ('draft','submitted','approved','paid','cancelled')),
  notes text,
  created_by uuid NOT NULL REFERENCES auth.users(id),
  approved_by uuid REFERENCES auth.users(id),
  approved_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (period_end >= period_start),
  UNIQUE (period_start, period_end)
);
CREATE TABLE IF NOT EXISTS public.payroll_items (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  period_id uuid NOT NULL REFERENCES public.payroll_periods(id),
  team_member_id uuid NOT NULL REFERENCES public.team_members(id),
  base_amount numeric NOT NULL DEFAULT 0 CHECK (base_amount >= 0),
  commission_amount numeric NOT NULL DEFAULT 0 CHECK (commission_amount >= 0),
  bonus_amount numeric NOT NULL DEFAULT 0 CHECK (bonus_amount >= 0),
  deductions numeric NOT NULL DEFAULT 0 CHECK (deductions >= 0),
  net_amount numeric GENERATED ALWAYS AS
    (base_amount + commission_amount + bonus_amount - deductions) STORED,
  notes text,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (period_id, team_member_id)
);
CREATE INDEX IF NOT EXISTS payroll_items_period_idx ON public.payroll_items(period_id);
ALTER TABLE public.payroll_periods ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.payroll_items ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS payroll_periods_read_management ON public.payroll_periods;
CREATE POLICY payroll_periods_read_management ON public.payroll_periods
  FOR SELECT TO authenticated
  USING (public.current_app_role() IN ('gerencia','contraloria'));
DROP POLICY IF EXISTS payroll_periods_manage ON public.payroll_periods;
CREATE POLICY payroll_periods_manage ON public.payroll_periods
  FOR ALL TO authenticated
  USING (public.current_app_role() = 'gerencia')
  WITH CHECK (public.current_app_role() = 'gerencia');

DROP POLICY IF EXISTS payroll_items_read_management ON public.payroll_items;
CREATE POLICY payroll_items_read_management ON public.payroll_items
  FOR SELECT TO authenticated
  USING (public.current_app_role() IN ('gerencia','contraloria'));
DROP POLICY IF EXISTS payroll_items_manage ON public.payroll_items;
CREATE POLICY payroll_items_manage ON public.payroll_items
  FOR ALL TO authenticated
  USING (public.current_app_role() = 'gerencia')
  WITH CHECK (public.current_app_role() = 'gerencia');

REVOKE ALL ON TABLE public.risk_assessments, public.payroll_periods, public.payroll_items FROM anon;
GRANT SELECT, INSERT, UPDATE ON TABLE public.risk_assessments TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.payroll_periods, public.payroll_items TO authenticated;

DROP TRIGGER IF EXISTS alianta_audit_risk_assessments ON public.risk_assessments;
CREATE TRIGGER alianta_audit_risk_assessments
  AFTER INSERT OR UPDATE ON public.risk_assessments
  FOR EACH ROW EXECUTE FUNCTION public.capture_audit_event();
DROP TRIGGER IF EXISTS alianta_audit_payroll_periods ON public.payroll_periods;
CREATE TRIGGER alianta_audit_payroll_periods
  AFTER INSERT OR UPDATE ON public.payroll_periods
  FOR EACH ROW EXECUTE FUNCTION public.capture_audit_event();
DROP TRIGGER IF EXISTS alianta_audit_payroll_items ON public.payroll_items;
CREATE TRIGGER alianta_audit_payroll_items
  AFTER INSERT OR UPDATE ON public.payroll_items
  FOR EACH ROW EXECUTE FUNCTION public.capture_audit_event();

DROP TRIGGER IF EXISTS alianta_prevent_delete_risk_assessments ON public.risk_assessments;
CREATE TRIGGER alianta_prevent_delete_risk_assessments
  BEFORE DELETE ON public.risk_assessments
  FOR EACH ROW EXECUTE FUNCTION public.prevent_audited_delete();
DROP TRIGGER IF EXISTS alianta_prevent_delete_payroll_periods ON public.payroll_periods;
CREATE TRIGGER alianta_prevent_delete_payroll_periods
  BEFORE DELETE ON public.payroll_periods
  FOR EACH ROW EXECUTE FUNCTION public.prevent_audited_delete();
DROP TRIGGER IF EXISTS alianta_prevent_delete_payroll_items ON public.payroll_items;
CREATE TRIGGER alianta_prevent_delete_payroll_items
  BEFORE DELETE ON public.payroll_items
  FOR EACH ROW EXECUTE FUNCTION public.prevent_audited_delete();
