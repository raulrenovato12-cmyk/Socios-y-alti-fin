drop policy if exists weekly_recovery_visits_select on public.weekly_recovery_visits;
create policy weekly_recovery_visits_select on public.weekly_recovery_visits
for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and exists(
   select 1 from public.weekly_recovery_clients c where c.id=weekly_recovery_visits.client_id and c.assigned_to=(select auth.uid())))
 or (public.current_app_role()='cobranza' and (
   created_by=(select auth.uid()) or assigned_to=(select auth.uid())
   or private.cobranza_weekly_client_has_overdue(client_id)))
);
