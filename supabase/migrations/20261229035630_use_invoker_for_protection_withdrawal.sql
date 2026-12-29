-- The RPC already checks that the caller is active Gerencia. Its table reads and
-- insert are covered by Gerencia RLS policies, so SECURITY INVOKER is sufficient.
-- Keep the Mexico City business date used for the movement record.
create or replace function public.withdraw_protection_balance(
  p_portfolio_id text,
  p_client_id uuid,
  p_amount numeric,
  p_notes text
)
returns uuid
language plpgsql
security invoker
set search_path to ''
as $function$
declare
  v_balance numeric(12,2);
  v_id uuid;
  v_movement_date date := (now() at time zone 'America/Mexico_City')::date;
begin
  if auth.uid() is null or public.current_app_role() <> 'gerencia' then
    raise exception 'Solo Gerencia puede disponer del fondo de protección.';
  end if;
  if p_portfolio_id <> 'alianta_nueva' then
    raise exception 'La operación solo está habilitada para ALIANTA Nueva.';
  end if;
  if p_amount is null or p_amount <= 0 or coalesce(trim(p_notes),'') = '' then
    raise exception 'Indica un importe positivo y el motivo del retiro.';
  end if;
  perform 1 from public.clients where id=p_client_id and portfolio_id=p_portfolio_id;
  if not found then raise exception 'Cliente no encontrado en esa cartera.'; end if;
  select coalesce(sum(case when movement_type='contribution' then amount else -amount end),0)
    into v_balance
  from public.protection_balance_movements
  where portfolio_id=p_portfolio_id and client_id=p_client_id;
  if p_amount > v_balance then raise exception 'El retiro supera el saldo de protección disponible (%).',v_balance; end if;
  insert into public.protection_balance_movements
    (portfolio_id,client_id,movement_type,amount,movement_date,notes,created_by)
  values (p_portfolio_id,p_client_id,'withdrawal',p_amount,v_movement_date,p_notes,auth.uid())
  returning id into v_id;
  return v_id;
end
$function$;
