-- Allow Cobranza to see and visit overdue accounts in the isolated Pendientes Semanales portfolio.
create or replace function public.cobranza_weekly_client_has_overdue(p_client_id uuid)
returns boolean language sql stable security definer set search_path=''
as $function$
 select (select auth.uid()) is not null and public.current_app_role()='cobranza'
 and exists(select 1 from public.weekly_recovery_accounts a where a.client_id=p_client_id
   and coalesce(a.overdue_amount,0)>0 and a.mora_since is not null)
$function$;
revoke all on function public.cobranza_weekly_client_has_overdue(uuid) from public,anon;
grant execute on function public.cobranza_weekly_client_has_overdue(uuid) to authenticated;
create policy weekly_clients_select_cobranza on public.weekly_recovery_clients for select to authenticated using(
 public.current_app_role()='cobranza' and public.cobranza_weekly_client_has_overdue(id)
);
create policy weekly_recovery_accounts_select_cobranza on public.weekly_recovery_accounts for select to authenticated using(
 public.current_app_role()='cobranza' and coalesce(overdue_amount,0)>0 and mora_since is not null
);
create policy weekly_recovery_installments_select_cobranza on public.weekly_recovery_installments for select to authenticated using(
 public.current_app_role()='cobranza' and public.cobranza_weekly_client_has_overdue(client_id)
);
create policy weekly_recovery_payments_select_cobranza on public.weekly_recovery_payments for select to authenticated using(
 public.current_app_role()='cobranza' and public.cobranza_weekly_client_has_overdue(client_id)
);
create policy weekly_recovery_promises_select_cobranza on public.weekly_recovery_promises for select to authenticated using(
 public.current_app_role()='cobranza' and public.cobranza_weekly_client_has_overdue(client_id)
);
create policy weekly_recovery_visits_select_cobranza on public.weekly_recovery_visits for select to authenticated using(
 public.current_app_role()='cobranza' and public.cobranza_weekly_client_has_overdue(client_id)
);
create policy weekly_recovery_visits_insert_cobranza on public.weekly_recovery_visits for insert to authenticated with check(
 public.current_app_role()='cobranza' and assigned_to=(select auth.uid()) and created_by=(select auth.uid())
 and completed_at is not null and public.cobranza_weekly_client_has_overdue(client_id)
 and exists(select 1 from public.weekly_recovery_accounts a where a.id=account_id
   and a.client_id=weekly_recovery_visits.client_id and coalesce(a.overdue_amount,0)>0)
);
