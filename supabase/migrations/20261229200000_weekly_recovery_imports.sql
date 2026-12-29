-- Controlled CSV import and advisor assignment audit for Pendientes Semanales
create table if not exists public.weekly_recovery_import_batches (
  id uuid primary key default gen_random_uuid(),
  source_file text not null,
  total_rows integer not null default 0 check (total_rows >= 0),
  imported_rows integer not null default 0 check (imported_rows >= 0),
  skipped_rows integer not null default 0 check (skipped_rows >= 0),
  errors jsonb not null default '[]'::jsonb,
  created_by uuid not null default auth.uid() references auth.users(id),
  created_at timestamptz not null default now()
);
alter table public.weekly_recovery_clients add column if not exists import_batch_id uuid references public.weekly_recovery_import_batches(id);
alter table public.weekly_recovery_accounts add column if not exists import_batch_id uuid references public.weekly_recovery_import_batches(id);
alter table public.weekly_recovery_import_batches enable row level security;
grant select,insert,update on public.weekly_recovery_import_batches to authenticated;
drop policy if exists weekly_import_batches_select on public.weekly_recovery_import_batches;
create policy weekly_import_batches_select on public.weekly_recovery_import_batches for select to authenticated using (public.current_app_role() in ('gerencia','contraloria'));
drop policy if exists weekly_import_batches_insert on public.weekly_recovery_import_batches;
create policy weekly_import_batches_insert on public.weekly_recovery_import_batches for insert to authenticated with check (public.current_app_role()='gerencia' and created_by=(select auth.uid()));
drop policy if exists weekly_import_batches_update on public.weekly_recovery_import_batches;
create policy weekly_import_batches_update on public.weekly_recovery_import_batches for update to authenticated using (public.current_app_role()='gerencia') with check (public.current_app_role()='gerencia');

create or replace function public.import_weekly_recovery_row(
  p_batch_id uuid,
  p_full_name text,
  p_phone text,
  p_address text,
  p_creditor text,
  p_reference text,
  p_original_amount numeric,
  p_current_balance numeric,
  p_overdue_amount numeric,
  p_original_opened_on date default null,
  p_mora_since date default null,
  p_notes text default null,
  p_assigned_to uuid default null
) returns uuid
language plpgsql
security invoker
set search_path = public
as $$
declare v_client_id uuid;
begin
  if public.current_app_role() <> 'gerencia' then
    raise exception 'Solo Gerencia puede importar cartera.';
  end if;
  if nullif(trim(p_full_name),'') is null then raise exception 'Nombre del cliente obligatorio.'; end if;
  if p_original_amount < 0 or p_current_balance < 0 or p_current_balance > p_original_amount
     or p_overdue_amount < 0 or p_overdue_amount > p_current_balance then
    raise exception 'Importes inválidos para %.', p_full_name;
  end if;
  if p_assigned_to is not null and not exists (
    select 1 from public.team_members tm
    where tm.auth_user_id=p_assigned_to and tm.role='asesor' and tm.active=true
  ) then raise exception 'El asesor asignado no está activo.'; end if;

  insert into public.weekly_recovery_clients
    (full_name,phone,address,original_creditor,assigned_to,source,notes,created_by,import_batch_id)
  values
    (trim(p_full_name),nullif(trim(p_phone),''),nullif(trim(p_address),''),nullif(trim(p_creditor),''),
     p_assigned_to,'import',p_notes,(select auth.uid()),p_batch_id)
  returning id into v_client_id;

  insert into public.weekly_recovery_accounts
    (client_id,reference,original_amount,current_balance,overdue_amount,original_opened_on,mora_since,
     status,notes,created_by,import_batch_id)
  values
    (v_client_id,nullif(trim(p_reference),''),p_original_amount,p_current_balance,p_overdue_amount,
     p_original_opened_on,p_mora_since,
     case when p_current_balance=0 then 'settled' when p_overdue_amount>0 then 'overdue' else 'active' end,
     p_notes,(select auth.uid()),p_batch_id);
  return v_client_id;
end;
$$;
revoke all on function public.import_weekly_recovery_row(uuid,text,text,text,text,text,numeric,numeric,numeric,date,date,text,uuid) from public;
grant execute on function public.import_weekly_recovery_row(uuid,text,text,text,text,text,numeric,numeric,numeric,date,date,text,uuid) to authenticated;
