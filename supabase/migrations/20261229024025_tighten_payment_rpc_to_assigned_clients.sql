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
declare
  v_uid uuid := auth.uid();
  v_role text;
  v_loan public.loans%rowtype;
  v_inst public.installments%rowtype;
  v_receipt bigint;
  v_code text;
  v_cap_remaining numeric;
  v_protection_remaining numeric;
  v_cap numeric;
  v_protection numeric;
  v_profit numeric;
  v_payment uuid;
begin
  if v_uid is null then raise exception 'Authentication required'; end if;
  if p_amount is null or p_amount <= 0 then raise exception 'Payment amount must be positive'; end if;

  select role into v_role from public.user_profiles where user_id = v_uid;
  if v_role not in ('gerencia', 'asesor') then
    raise exception 'Role not allowed to record payments';
  end if;

  select * into v_loan from public.loans where id = p_loan_id for update;
  if not found or v_loan.status <> 'active' then
    raise exception 'Active loan not found';
  end if;

  -- Advisors may collect only for clients currently assigned to them.
  if v_role = 'asesor' and (
    v_loan.portfolio_id <> 'alianta_nueva'
    or not exists (
      select 1
      from public.clients c
      where c.id = v_loan.client_id
        and c.portfolio_id = 'alianta_nueva'
        and c.assigned_to = v_uid
    )
  ) then
    raise exception 'Loan is not assigned to this advisor';
  end if;

  if p_installment_id is null then
    select * into v_inst
    from public.installments
    where loan_id = p_loan_id and amount_paid < amount_due
    order by due_on, installment_no
    limit 1 for update;
  else
    select * into v_inst
    from public.installments
    where id = p_installment_id and loan_id = p_loan_id
    for update;
  end if;
  if v_inst.id is null then raise exception 'No pending installment found'; end if;
  if p_amount > (v_inst.amount_due - v_inst.amount_paid) then
    raise exception 'Payment exceeds the outstanding installment amount';
  end if;

  select greatest(v_loan.principal - coalesce(sum(capital_component), 0), 0),
         greatest(v_loan.protection_agreed - coalesce(sum(protection_component), 0), 0)
    into v_cap_remaining, v_protection_remaining
    from public.payments where loan_id = p_loan_id;

  v_cap := least(p_amount, coalesce(v_cap_remaining, 0));
  v_protection := least(p_amount - v_cap, coalesce(v_protection_remaining, 0));
  v_profit := p_amount - v_cap - v_protection;

  insert into public.receipt_sequences(portfolio_id, next_number)
  values (v_loan.portfolio_id, 2)
  on conflict (portfolio_id) do update
    set next_number = public.receipt_sequences.next_number + 1
  returning next_number - 1 into v_receipt;

  v_code := upper(substr(encode(gen_random_bytes(6), 'hex'), 1, 10));

  insert into public.payments(
    portfolio_id, loan_id, installment_id, paid_on, amount, capital_component,
    protection_component, profit_component, method, notes, recorded_by, receipt_number, receipt_code
  )
  values (
    v_loan.portfolio_id, p_loan_id, v_inst.id, current_date, p_amount, v_cap,
    v_protection, v_profit, p_method, p_notes, v_uid, v_receipt, v_code
  )
  returning id into v_payment;

  update public.installments
  set amount_paid = amount_paid + p_amount,
      status = case when amount_paid + p_amount >= amount_due then 'paid' else 'partial' end
  where id = v_inst.id;

  insert into public.cash_movements(
    portfolio_id, movement_date, movement_type, amount, category, description,
    reference_type, reference_id, created_by
  )
  values (
    v_loan.portfolio_id, current_date, 'income', p_amount, 'collection',
    'Payment receipt AF-' || lpad(v_receipt::text, 6, '0'),
    'payment', v_payment, v_uid
  );

  return jsonb_build_object(
    'payment_id', v_payment,
    'receipt', 'AF-' || lpad(v_receipt::text, 6, '0'),
    'verification_code', v_code,
    'amount', p_amount,
    'paid_on', current_date,
    'installment_id', v_inst.id,
    'capital_component', v_cap,
    'protection_component', v_protection,
    'profit_component', v_profit
  );
end;
$function$;
