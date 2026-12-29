-- Ensure each imported row is attached only to a batch created by the importing Gerencia user.
create or replace function public.import_weekly_recovery_row(
  p_batch_id uuid, p_full_name text, p_phone text, p_address text, p_creditor text, p_reference text,
  p_original_amount numeric, p_current_balance numeric, p_overdue_amount numeric,
  p_original_opened_on date default null, p_mora_since date default null, p_notes text default null, p_assigned_to uuid default null
) returns uuid
language plpgsql security invoker set search_path = public
as $$
declare v_client_id uuid;
begin
  if public.current_app_role() <> 'gerencia' then raise exception 'Solo Gerencia puede importar cartera.'; end if;
  if not exists (select 1 from public.weekly_recovery_import_batches b where b.id=p_batch_id and b.created_by=(select auth.uid())) then
    raise exception 'El lote de importación no existe o no pertenece a este usuario.';
  end if;
  if nullif(trim(p_full_name),'') is null then raise exception 'Nombre del cliente obligatorio.'; end if;
  if p_original_amount < 0 or p_current_balance < 0 or p_current_balance > p_original_amount
     or p_overdue_amount < 0 or p_overdue_amount > p_current_balance then
    raise exception 'Importes inválidos para %.', p_full_name;
  end if;
  if p_assigned_to is not null and not exists (
    select 1 from public.team_members tm where tm.auth_user_id=p_assigned_to and tm.role='asesor' and tm.active=true
  ) then raise exception 'El asesor asignado no está activo.'; end if;
  insert into public.weekly_recovery_clients
    (full_name,phone,address,original_creditor,assigned_to,source,notes,created_by,import_batch_id)
  values (trim(p_full_name),nullif(trim(p_phone),''),nullif(trim(p_address),''),nullif(trim(p_creditor),''),
     p_assigned_to,'import',p_notes,(select auth.uid()),p_batch_id)
  returning id into v_client_id;
  insert into public.weekly_recovery_accounts
    (client_id,reference,original_amount,current_balance,overdue_amount,original_opened_on,mora_since,status,notes,created_by,import_batch_id)
  values (v_client_id,nullif(trim(p_reference),''),p_original_amount,p_current_balance,p_overdue_amount,p_original_opened_on,p_mora_since,
     case when p_current_balance=0 then 'settled' when p_overdue_amount>0 then 'overdue' else 'active' end,
     p_notes,(select auth.uid()),p_batch_id);
  return v_client_id;
end;
$$;
revoke all on function public.import_weekly_recovery_row(uuid,text,text,text,text,text,numeric,numeric,numeric,date,date,text,uuid) from public;
grant execute on function public.import_weekly_recovery_row(uuid,text,text,text,text,text,numeric,numeric,numeric,date,date,text,uuid) to authenticated;