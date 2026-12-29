-- Restrict Asesor data access to the clients assigned to the authenticated user.
-- Gerencia retains full access; Contraloria retains portfolio-wide read/review access.
-- Existing client/payment/loan records are not changed.

DROP POLICY IF EXISTS portfolio_read_clients ON public.clients;
CREATE POLICY portfolio_read_clients
ON public.clients
FOR SELECT TO authenticated
USING (
  (SELECT public.current_app_role()) IN ('gerencia', 'contraloria')
  OR (
    (SELECT public.current_app_role()) = 'asesor'
    AND portfolio_id = 'alianta_nueva'
    AND assigned_to = (SELECT auth.uid())
  )
);

DROP POLICY IF EXISTS advisor_create_clients_alianta ON public.clients;
CREATE POLICY advisor_create_clients_alianta
ON public.clients
FOR INSERT TO authenticated
WITH CHECK (
  portfolio_id = 'alianta_nueva'
  AND created_by = (SELECT auth.uid())
  AND assigned_to = (SELECT auth.uid())
  AND (SELECT public.current_app_role()) = 'asesor'
);

DROP POLICY IF EXISTS portfolio_read_loans ON public.loans;
CREATE POLICY portfolio_read_loans
ON public.loans
FOR SELECT TO authenticated
USING (
  (SELECT public.current_app_role()) IN ('gerencia', 'contraloria')
  OR (
    (SELECT public.current_app_role()) = 'asesor'
    AND portfolio_id = 'alianta_nueva'
    AND EXISTS (
      SELECT 1
      FROM public.clients c
      WHERE c.id = loans.client_id
        AND c.portfolio_id = 'alianta_nueva'
        AND c.assigned_to = (SELECT auth.uid())
    )
  )
);

DROP POLICY IF EXISTS advisor_create_pending_loans ON public.loans;
CREATE POLICY advisor_create_pending_loans
ON public.loans
FOR INSERT TO authenticated
WITH CHECK (
  portfolio_id = 'alianta_nueva'
  AND status = 'pending_approval'
  AND created_by = (SELECT auth.uid())
  AND (SELECT public.current_app_role()) = 'asesor'
  AND EXISTS (
    SELECT 1
    FROM public.clients c
    WHERE c.id = loans.client_id
      AND c.portfolio_id = 'alianta_nueva'
      AND c.assigned_to = (SELECT auth.uid())
  )
);

DROP POLICY IF EXISTS portfolio_read_installments ON public.installments;
DROP POLICY IF EXISTS installments_read_by_portfolio_role ON public.installments;
CREATE POLICY installments_read_by_portfolio_role
ON public.installments
FOR SELECT TO authenticated
USING (
  (SELECT public.current_app_role()) IN ('gerencia', 'contraloria')
  OR (
    (SELECT public.current_app_role()) = 'asesor'
    AND EXISTS (
      SELECT 1
      FROM public.loans l
      JOIN public.clients c ON c.id = l.client_id
      WHERE l.id = installments.loan_id
        AND l.portfolio_id = 'alianta_nueva'
        AND c.portfolio_id = 'alianta_nueva'
        AND c.assigned_to = (SELECT auth.uid())
    )
  )
);

DROP POLICY IF EXISTS portfolio_read_payments ON public.payments;
CREATE POLICY portfolio_read_payments
ON public.payments
FOR SELECT TO authenticated
USING (
  (SELECT public.current_app_role()) IN ('gerencia', 'contraloria')
  OR (
    (SELECT public.current_app_role()) = 'asesor'
    AND portfolio_id = 'alianta_nueva'
    AND EXISTS (
      SELECT 1
      FROM public.loans l
      JOIN public.clients c ON c.id = l.client_id
      WHERE l.id = payments.loan_id
        AND l.portfolio_id = 'alianta_nueva'
        AND c.portfolio_id = 'alianta_nueva'
        AND c.assigned_to = (SELECT auth.uid())
    )
  )
);

DROP POLICY IF EXISTS advisor_record_payments_alianta ON public.payments;
CREATE POLICY advisor_record_payments_alianta
ON public.payments
FOR INSERT TO authenticated
WITH CHECK (
  portfolio_id = 'alianta_nueva'
  AND recorded_by = (SELECT auth.uid())
  AND (SELECT public.current_app_role()) = 'asesor'
  AND EXISTS (
    SELECT 1
    FROM public.loans l
    JOIN public.clients c ON c.id = l.client_id
    WHERE l.id = payments.loan_id
      AND l.portfolio_id = 'alianta_nueva'
      AND l.status = 'active'
      AND c.portfolio_id = 'alianta_nueva'
      AND c.assigned_to = (SELECT auth.uid())
  )
);

DROP POLICY IF EXISTS portfolio_read_expenses ON public.expenses;
CREATE POLICY portfolio_read_expenses
ON public.expenses
FOR SELECT TO authenticated
USING (
  (SELECT public.current_app_role()) IN ('gerencia', 'contraloria')
  OR (
    (SELECT public.current_app_role()) = 'asesor'
    AND portfolio_id = 'alianta_nueva'
    AND created_by = (SELECT auth.uid())
  )
);

DROP POLICY IF EXISTS portfolio_read_cash_movements ON public.cash_movements;
CREATE POLICY portfolio_read_cash_movements
ON public.cash_movements
FOR SELECT TO authenticated
USING (
  (SELECT public.current_app_role()) IN ('gerencia', 'contraloria')
  OR (
    (SELECT public.current_app_role()) = 'asesor'
    AND portfolio_id = 'alianta_nueva'
    AND created_by = (SELECT auth.uid())
  )
);

DROP POLICY IF EXISTS portfolio_read_renewals ON public.renewals;
CREATE POLICY portfolio_read_renewals
ON public.renewals
FOR SELECT TO authenticated
USING (
  (SELECT public.current_app_role()) IN ('gerencia', 'contraloria')
  OR (
    (SELECT public.current_app_role()) = 'asesor'
    AND portfolio_id = 'alianta_nueva'
    AND EXISTS (
      SELECT 1
      FROM public.loans l
      JOIN public.clients c ON c.id = l.client_id
      WHERE (l.id = renewals.old_loan_id OR l.id = renewals.new_loan_id)
        AND l.portfolio_id = 'alianta_nueva'
        AND c.portfolio_id = 'alianta_nueva'
        AND c.assigned_to = (SELECT auth.uid())
    )
  )
);

DROP POLICY IF EXISTS portfolio_read_backup_jobs ON public.backup_jobs;
CREATE POLICY portfolio_read_backup_jobs
ON public.backup_jobs
FOR SELECT TO authenticated
USING (
  (SELECT public.current_app_role()) IN ('gerencia', 'contraloria')
);

DROP POLICY IF EXISTS portfolio_read_client_documents ON public.client_documents;
CREATE POLICY portfolio_read_client_documents
ON public.client_documents
FOR SELECT TO authenticated
USING (
  (SELECT public.current_app_role()) IN ('gerencia', 'contraloria')
  OR (
    (SELECT public.current_app_role()) = 'asesor'
    AND portfolio_id = 'alianta_nueva'
    AND EXISTS (
      SELECT 1
      FROM public.clients c
      WHERE c.id = client_documents.client_id
        AND c.portfolio_id = 'alianta_nueva'
        AND c.assigned_to = (SELECT auth.uid())
    )
  )
);
