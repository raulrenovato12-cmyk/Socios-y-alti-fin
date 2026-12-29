CREATE OR REPLACE FUNCTION private.approve_alianta_loan(p_loan_id uuid)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'public', 'auth', 'pg_temp'
AS $function$
DECLARE
  v_uid uuid := auth.uid();
  v_role text;
  v_loan public.loans%ROWTYPE;
  v_date date;
  v_base_payment numeric;
  i integer;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Authentication required'; END IF;
  v_role := public.current_app_role();
  IF v_role <> 'gerencia' THEN RAISE EXCEPTION 'Only Gerencia can approve loans'; END IF;

  SELECT * INTO v_loan FROM public.loans WHERE id = p_loan_id FOR UPDATE;
  IF NOT FOUND OR v_loan.status <> 'pending_approval' THEN
    RAISE EXCEPTION 'Pending loan not found';
  END IF;
  IF COALESCE(v_loan.term_business_days, 0) <= 0 THEN
    RAISE EXCEPTION 'Invalid loan term';
  END IF;
  IF EXISTS (SELECT 1 FROM public.installments WHERE loan_id = p_loan_id) THEN
    RAISE EXCEPTION 'Installments already exist for this loan';
  END IF;

  v_base_payment := round(
    v_loan.scheduled_payment - COALESCE(v_loan.protection_agreed, 0) / v_loan.term_business_days,
    2
  );
  IF v_base_payment <= 0 THEN RAISE EXCEPTION 'Invalid base installment amount'; END IF;

  v_date := COALESCE(v_loan.first_payment_on, v_loan.opened_on + 1);
  FOR i IN 1..v_loan.term_business_days LOOP
    WHILE extract(isodow FROM v_date) > 5 LOOP
      v_date := v_date + 1;
    END LOOP;
    INSERT INTO public.installments(loan_id, installment_no, due_on, amount_due)
    VALUES (v_loan.id, i, v_date, v_base_payment);
    v_date := v_date + 1;
  END LOOP;

  UPDATE public.loans
  SET status = 'active', approved_by = v_uid, approved_at = now()
  WHERE id = p_loan_id;

  RETURN jsonb_build_object(
    'loan_id', p_loan_id,
    'status', 'active',
    'installments_created', v_loan.term_business_days,
    'base_daily_payment', v_base_payment,
    'protection_daily', round(COALESCE(v_loan.protection_agreed, 0) / v_loan.term_business_days, 2),
    'total_daily_received', v_loan.scheduled_payment
  );
END;
$function$;

CREATE OR REPLACE FUNCTION private.record_alianta_payment(
  p_loan_id uuid,
  p_amount numeric,
  p_installment_id uuid DEFAULT NULL::uuid,
  p_method text DEFAULT 'cash'::text,
  p_notes text DEFAULT NULL::text
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'public', 'auth', 'pg_temp'
AS $function$
DECLARE
  v_uid uuid := auth.uid();
  v_role text;
  v_loan public.loans%ROWTYPE;
  v_inst public.installments%ROWTYPE;
  v_receipt bigint;
  v_code text;
  v_cap_per_installment numeric;
  v_cap_target numeric;
  v_protection_per_installment numeric;
  v_protection_target numeric;
  v_cap_paid_on_installment numeric;
  v_protection_paid_on_installment numeric;
  v_cap_remaining_on_installment numeric;
  v_protection_remaining_on_installment numeric;
  v_remaining_base numeric;
  v_cap numeric;
  v_protection numeric;
  v_profit numeric;
  v_total_received numeric;
  v_payment uuid;
  v_expected_base numeric;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Authentication required'; END IF;
  IF p_amount IS NULL OR p_amount <= 0 THEN RAISE EXCEPTION 'Payment amount must be positive'; END IF;

  v_role := public.current_app_role();
  IF v_role NOT IN ('gerencia', 'asesor') THEN
    RAISE EXCEPTION 'Role not allowed to record payments';
  END IF;

  SELECT * INTO v_loan FROM public.loans WHERE id = p_loan_id FOR UPDATE;
  IF NOT FOUND OR v_loan.status <> 'active' THEN
    RAISE EXCEPTION 'Active loan not found';
  END IF;
  IF COALESCE(v_loan.term_business_days, 0) <= 0 THEN
    RAISE EXCEPTION 'Invalid loan term';
  END IF;

  IF v_role = 'asesor' AND (
    v_loan.portfolio_id <> 'alianta_nueva'
    OR NOT EXISTS (
      SELECT 1
      FROM public.clients c
      WHERE c.id = v_loan.client_id
        AND c.portfolio_id = 'alianta_nueva'
        AND c.assigned_to = v_uid
    )
  ) THEN
    RAISE EXCEPTION 'Loan is not assigned to this advisor';
  END IF;

  IF p_installment_id IS NULL THEN
    SELECT * INTO v_inst
    FROM public.installments
    WHERE loan_id = p_loan_id AND amount_paid < amount_due
    ORDER BY due_on, installment_no
    LIMIT 1 FOR UPDATE;
  ELSE
    SELECT * INTO v_inst
    FROM public.installments
    WHERE id = p_installment_id AND loan_id = p_loan_id
    FOR UPDATE;
  END IF;
  IF v_inst.id IS NULL THEN RAISE EXCEPTION 'No pending installment found'; END IF;

  v_expected_base := round(
    v_loan.scheduled_payment - COALESCE(v_loan.protection_agreed, 0) / v_loan.term_business_days,
    2
  );
  IF abs(v_inst.amount_due - v_expected_base) > 0.01 THEN
    RAISE EXCEPTION 'Installment schedule is inconsistent; expected base quota % but found %', v_expected_base, v_inst.amount_due;
  END IF;

  v_remaining_base := v_inst.amount_due - v_inst.amount_paid;
  IF p_amount > v_remaining_base THEN
    RAISE EXCEPTION 'Payment exceeds the outstanding base quota amount';
  END IF;

  v_cap_per_installment := round(v_loan.principal / v_loan.term_business_days, 2);
  v_cap_target := CASE
    WHEN v_inst.installment_no >= v_loan.term_business_days
      THEN v_loan.principal - v_cap_per_installment * (v_loan.term_business_days - 1)
    ELSE v_cap_per_installment
  END;
  v_protection_per_installment := round(COALESCE(v_loan.protection_agreed, 0) / v_loan.term_business_days, 2);
  v_protection_target := CASE
    WHEN v_inst.installment_no >= v_loan.term_business_days
      THEN COALESCE(v_loan.protection_agreed, 0) - v_protection_per_installment * (v_loan.term_business_days - 1)
    ELSE v_protection_per_installment
  END;

  SELECT COALESCE(sum(capital_component), 0), COALESCE(sum(protection_component), 0)
    INTO v_cap_paid_on_installment, v_protection_paid_on_installment
  FROM public.payments
  WHERE installment_id = v_inst.id;

  v_cap_remaining_on_installment := greatest(v_cap_target - v_cap_paid_on_installment, 0);
  v_protection_remaining_on_installment := greatest(v_protection_target - v_protection_paid_on_installment, 0);

  IF p_amount >= v_remaining_base THEN
    v_cap := v_cap_remaining_on_installment;
    v_protection := v_protection_remaining_on_installment;
  ELSE
    v_cap := least(round(v_cap_remaining_on_installment * p_amount / v_remaining_base, 2), v_cap_remaining_on_installment);
    v_protection := least(round(v_protection_remaining_on_installment * p_amount / v_remaining_base, 2), v_protection_remaining_on_installment);
  END IF;

  v_profit := p_amount - v_cap;
  v_total_received := p_amount + v_protection;

  INSERT INTO public.receipt_sequences(portfolio_id, next_number)
  VALUES (v_loan.portfolio_id, 2)
  ON CONFLICT (portfolio_id) DO UPDATE
    SET next_number = public.receipt_sequences.next_number + 1
  RETURNING next_number - 1 INTO v_receipt;

  v_code := upper(substr(encode(gen_random_bytes(6), 'hex'), 1, 10));

  INSERT INTO public.payments(
    portfolio_id, loan_id, installment_id, paid_on, amount, capital_component,
    protection_component, profit_component, method, notes, recorded_by, receipt_number, receipt_code
  )
  VALUES (
    v_loan.portfolio_id, p_loan_id, v_inst.id, current_date, p_amount, v_cap,
    v_protection, v_profit, p_method, p_notes, v_uid, v_receipt, v_code
  )
  RETURNING id INTO v_payment;

  UPDATE public.installments
  SET amount_paid = amount_paid + p_amount,
      status = CASE WHEN amount_paid + p_amount >= amount_due THEN 'paid' ELSE 'partial' END
  WHERE id = v_inst.id;

  INSERT INTO public.cash_movements(
    portfolio_id, movement_date, movement_type, amount, category, description,
    reference_type, reference_id, created_by
  )
  VALUES (
    v_loan.portfolio_id, current_date, 'income', v_total_received, 'collection',
    'Payment receipt AF-' || lpad(v_receipt::text, 6, '0'),
    'payment', v_payment, v_uid
  );

  RETURN jsonb_build_object(
    'payment_id', v_payment,
    'receipt', 'AF-' || lpad(v_receipt::text, 6, '0'),
    'verification_code', v_code,
    'amount', p_amount,
    'base_amount', p_amount,
    'protection_component', v_protection,
    'total_received', v_total_received,
    'paid_on', current_date,
    'installment_id', v_inst.id,
    'capital_component', v_cap,
    'profit_component', v_profit
  );
END;
$function$;

UPDATE public.installments i
SET amount_due = round(
  l.scheduled_payment - COALESCE(l.protection_agreed, 0) / l.term_business_days,
  2
)
FROM public.loans l
WHERE i.loan_id = l.id
  AND l.status = 'active'
  AND l.term_business_days > 0
  AND i.amount_paid = 0
  AND abs(
    i.amount_due - round(
      l.scheduled_payment - COALESCE(l.protection_agreed, 0) / l.term_business_days,
      2
    )
  ) > 0.01;
