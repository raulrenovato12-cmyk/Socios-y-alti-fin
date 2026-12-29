-- Complete database-side enforcement for permissions exposed by ALIANTA v130.
-- Gerencia keeps its existing full-access policies. Delegated users get only the
-- operation enabled for their account and role.

drop policy if exists clients_update_by_individual_permission on public.clients;
create policy clients_update_by_individual_permission
on public.clients for update to authenticated
using (
  public.has_app_permission('clients.update')
  and (
    public.current_app_role() = 'contraloria'
    or (
      public.current_app_role() = 'asesor'
      and portfolio_id = 'alianta_nueva'
      and assigned_to = (select auth.uid())
    )
  )
)
with check (
  public.has_app_permission('clients.update')
  and (
    public.current_app_role() = 'contraloria'
    or (
      public.current_app_role() = 'asesor'
      and portfolio_id = 'alianta_nueva'
      and assigned_to = (select auth.uid())
    )
  )
);

drop policy if exists expenses_create_by_individual_permission on public.expenses;
create policy expenses_create_by_individual_permission
on public.expenses for insert to authenticated
with check (
  public.has_app_permission('expenses.create')
  and created_by = (select auth.uid())
  and (
    public.current_app_role() = 'contraloria'
    or (
      public.current_app_role() = 'asesor'
      and portfolio_id = 'alianta_nueva'
    )
  )
);

drop policy if exists payments_correct_by_individual_permission on public.payments;
create policy payments_correct_by_individual_permission
on public.payments for update to authenticated
using (
  public.has_app_permission('collection.correct')
  and public.current_app_role() = 'contraloria'
)
with check (
  public.has_app_permission('collection.correct')
  and public.current_app_role() = 'contraloria'
);

drop policy if exists cash_movements_manage_by_individual_permission on public.cash_movements;
create policy cash_movements_manage_by_individual_permission
on public.cash_movements for all to authenticated
using (
  public.has_app_permission('treasury.manage')
  and public.current_app_role() = 'contraloria'
)
with check (
  public.has_app_permission('treasury.manage')
  and public.current_app_role() = 'contraloria'
);
