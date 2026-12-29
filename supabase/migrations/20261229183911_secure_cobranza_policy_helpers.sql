-- Move delinquency predicates out of the exposed API schema and consolidate weekly policies.
create or replace function private.cobranza_client_has_overdue(p_client_id uuid)
returns boolean language sql stable security definer set search_path=''
as $function$
 select (select auth.uid()) is not null and public.current_app_role()='cobranza'
 and exists(select 1 from public.loans l join public.installments i on i.loan_id=l.id
 where l.client_id=p_client_id and l.status='active'
 and i.due_on<(now() at time zone 'America/Mexico_City')::date
 and greatest(coalesce(i.amount_due,0)-coalesce(i.amount_paid,0),0)>0)
$function$;
create or replace function private.cobranza_weekly_client_has_overdue(p_client_id uuid)
returns boolean language sql stable security definer set search_path=''
as $function$
 select (select auth.uid()) is not null and public.current_app_role()='cobranza'
 and exists(select 1 from public.weekly_recovery_accounts a where a.client_id=p_client_id
 and coalesce(a.overdue_amount,0)>0 and a.mora_since is not null)
$function$;
grant usage on schema private to authenticated;
revoke all on function private.cobranza_client_has_overdue(uuid) from public,anon;
revoke all on function private.cobranza_weekly_client_has_overdue(uuid) from public,anon;
grant execute on function private.cobranza_client_has_overdue(uuid) to authenticated;
grant execute on function private.cobranza_weekly_client_has_overdue(uuid) to authenticated;

drop policy if exists portfolio_read_clients on public.clients;
drop policy if exists portfolio_read_loans on public.loans;
drop policy if exists installments_read_by_portfolio_role on public.installments;
drop policy if exists portfolio_read_payments on public.payments;
drop policy if exists collection_field_visits_select on public.collection_field_visits;
drop policy if exists collection_field_visits_insert on public.collection_field_visits;
drop policy if exists weekly_clients_select_cobranza on public.weekly_recovery_clients;
drop policy if exists weekly_recovery_accounts_select_cobranza on public.weekly_recovery_accounts;
drop policy if exists weekly_recovery_installments_select_cobranza on public.weekly_recovery_installments;
drop policy if exists weekly_recovery_payments_select_cobranza on public.weekly_recovery_payments;
drop policy if exists weekly_recovery_promises_select_cobranza on public.weekly_recovery_promises;
drop policy if exists weekly_recovery_visits_select_cobranza on public.weekly_recovery_visits;
drop policy if exists weekly_recovery_visits_insert_cobranza on public.weekly_recovery_visits;
drop function if exists public.cobranza_client_has_overdue(uuid);
drop function if exists public.cobranza_weekly_client_has_overdue(uuid);

create policy portfolio_read_clients on public.clients for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and portfolio_id='alianta_nueva' and assigned_to=(select auth.uid()))
 or (public.current_app_role()='cobranza' and private.cobranza_client_has_overdue(id)));
create policy portfolio_read_loans on public.loans for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and portfolio_id='alianta_nueva' and exists(select 1 from public.clients c where c.id=loans.client_id and c.portfolio_id='alianta_nueva' and c.assigned_to=(select auth.uid())))
 or (public.current_app_role()='cobranza' and private.cobranza_client_has_overdue(client_id)));
create policy installments_read_by_portfolio_role on public.installments for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and exists(select 1 from public.loans l join public.clients c on c.id=l.client_id where l.id=installments.loan_id and l.portfolio_id='alianta_nueva' and c.portfolio_id='alianta_nueva' and c.assigned_to=(select auth.uid())))
 or (public.current_app_role()='cobranza' and exists(select 1 from public.loans l where l.id=installments.loan_id and private.cobranza_client_has_overdue(l.client_id))));
create policy portfolio_read_payments on public.payments for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and portfolio_id='alianta_nueva' and exists(select 1 from public.loans l join public.clients c on c.id=l.client_id where l.id=payments.loan_id and l.portfolio_id='alianta_nueva' and c.portfolio_id='alianta_nueva' and c.assigned_to=(select auth.uid())))
 or (public.current_app_role()='cobranza' and exists(select 1 from public.loans l where l.id=payments.loan_id and private.cobranza_client_has_overdue(l.client_id))));
create policy collection_field_visits_select on public.collection_field_visits for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='cobranza' and (created_by=(select auth.uid()) or private.cobranza_client_has_overdue(client_id))));
create policy collection_field_visits_insert on public.collection_field_visits for insert to authenticated with check(
 public.current_app_role()='cobranza' and created_by=(select auth.uid())
 and exists(select 1 from public.loans l where l.id=collection_field_visits.loan_id
 and l.client_id=collection_field_visits.client_id and l.portfolio_id=collection_field_visits.portfolio_id
 and private.cobranza_client_has_overdue(collection_field_visits.client_id)));

drop policy if exists weekly_clients_select on public.weekly_recovery_clients;
create policy weekly_clients_select on public.weekly_recovery_clients for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and assigned_to=(select auth.uid()))
 or (public.current_app_role()='cobranza' and private.cobranza_weekly_client_has_overdue(id)));
drop policy if exists weekly_recovery_accounts_select on public.weekly_recovery_accounts;
create policy weekly_recovery_accounts_select on public.weekly_recovery_accounts for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and exists(select 1 from public.weekly_recovery_clients c where c.id=weekly_recovery_accounts.client_id and c.assigned_to=(select auth.uid())))
 or (public.current_app_role()='cobranza' and coalesce(overdue_amount,0)>0 and mora_since is not null));
drop policy if exists weekly_recovery_installments_select on public.weekly_recovery_installments;
create policy weekly_recovery_installments_select on public.weekly_recovery_installments for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and exists(select 1 from public.weekly_recovery_clients c where c.id=weekly_recovery_installments.client_id and c.assigned_to=(select auth.uid())))
 or (public.current_app_role()='cobranza' and private.cobranza_weekly_client_has_overdue(client_id)));
drop policy if exists weekly_recovery_payments_select on public.weekly_recovery_payments;
create policy weekly_recovery_payments_select on public.weekly_recovery_payments for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and exists(select 1 from public.weekly_recovery_clients c where c.id=weekly_recovery_payments.client_id and c.assigned_to=(select auth.uid())))
 or (public.current_app_role()='cobranza' and private.cobranza_weekly_client_has_overdue(client_id)));
drop policy if exists weekly_recovery_promises_select on public.weekly_recovery_promises;
create policy weekly_recovery_promises_select on public.weekly_recovery_promises for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and exists(select 1 from public.weekly_recovery_clients c where c.id=weekly_recovery_promises.client_id and c.assigned_to=(select auth.uid())))
 or (public.current_app_role()='cobranza' and private.cobranza_weekly_client_has_overdue(client_id)));
drop policy if exists weekly_recovery_visits_select on public.weekly_recovery_visits;
create policy weekly_recovery_visits_select on public.weekly_recovery_visits for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and exists(select 1 from public.weekly_recovery_clients c where c.id=weekly_recovery_visits.client_id and c.assigned_to=(select auth.uid())))
 or (public.current_app_role()='cobranza' and private.cobranza_weekly_client_has_overdue(client_id)));
drop policy if exists weekly_recovery_visits_insert on public.weekly_recovery_visits;
create policy weekly_recovery_visits_insert on public.weekly_recovery_visits for insert to authenticated with check(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and exists(select 1 from public.weekly_recovery_clients c where c.id=weekly_recovery_visits.client_id and c.assigned_to=(select auth.uid())))
 or (public.current_app_role()='cobranza' and assigned_to=(select auth.uid()) and created_by=(select auth.uid())
 and completed_at is not null and private.cobranza_weekly_client_has_overdue(client_id)
 and exists(select 1 from public.weekly_recovery_accounts a where a.id=account_id and a.client_id=weekly_recovery_visits.client_id and coalesce(a.overdue_amount,0)>0)));
create index if not exists collection_field_visits_loan_idx on public.collection_field_visits(loan_id);
