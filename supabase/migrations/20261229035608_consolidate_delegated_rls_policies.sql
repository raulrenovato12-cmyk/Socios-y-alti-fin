-- Consolidate permissive RLS rules while retaining delegated permission checks.
-- Gerencia retains full access. Delegated roles require their explicit permission.

-- CLIENTS
drop policy if exists management_write_clients on public.clients;
drop policy if exists advisor_create_clients_alianta on public.clients;
drop policy if exists clients_update_by_individual_permission on public.clients;

create policy clients_insert_authorized
on public.clients for insert to authenticated
with check (
  public.current_app_role() = 'gerencia'
  or (
    public.current_app_role() = 'asesor'
    and public.has_app_permission('clients.create')
    and portfolio_id = 'alianta_nueva'
    and created_by = (select auth.uid())
    and assigned_to = (select auth.uid())
  )
);

create policy clients_update_authorized
on public.clients for update to authenticated
using (
  public.current_app_role() = 'gerencia'
  or (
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
)
with check (
  public.current_app_role() = 'gerencia'
  or (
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
);

create policy clients_delete_gerencia_only
on public.clients for delete to authenticated
using (public.current_app_role() = 'gerencia');

-- EXPENSES
drop policy if exists management_write_expenses on public.expenses;
drop policy if exists expenses_create_by_individual_permission on public.expenses;

create policy expenses_insert_authorized
on public.expenses for insert to authenticated
with check (
  public.current_app_role() = 'gerencia'
  or (
    public.has_app_permission('expenses.create')
    and created_by = (select auth.uid())
    and (
      public.current_app_role() = 'contraloria'
      or (
        public.current_app_role() = 'asesor'
        and portfolio_id = 'alianta_nueva'
      )
    )
  )
);

create policy expenses_update_gerencia_only
on public.expenses for update to authenticated
using (public.current_app_role() = 'gerencia')
with check (public.current_app_role() = 'gerencia');

create policy expenses_delete_gerencia_only
on public.expenses for delete to authenticated
using (public.current_app_role() = 'gerencia');

-- PAYMENTS
drop policy if exists management_write_payments on public.payments;
drop policy if exists advisor_record_payments_alianta on public.payments;
drop policy if exists payments_correct_by_individual_permission on public.payments;

create policy payments_insert_authorized
on public.payments for insert to authenticated
with check (
  public.current_app_role() = 'gerencia'
  or (
    public.current_app_role() = 'asesor'
    and public.has_app_permission('collection.register')
    and portfolio_id = 'alianta_nueva'
    and recorded_by = (select auth.uid())
    and exists (
      select 1
      from public.loans l
      join public.clients c on c.id = l.client_id
      where l.id = payments.loan_id
        and l.portfolio_id = 'alianta_nueva'
        and l.status = 'active'
        and c.portfolio_id = 'alianta_nueva'
        and c.assigned_to = (select auth.uid())
    )
  )
);

create policy payments_update_authorized
on public.payments for update to authenticated
using (
  public.current_app_role() = 'gerencia'
  or (
    public.current_app_role() = 'contraloria'
    and public.has_app_permission('collection.correct')
  )
)
with check (
  public.current_app_role() = 'gerencia'
  or (
    public.current_app_role() = 'contraloria'
    and public.has_app_permission('collection.correct')
  )
);

create policy payments_delete_gerencia_only
on public.payments for delete to authenticated
using (public.current_app_role() = 'gerencia');

-- CASH MOVEMENTS / TREASURY
drop policy if exists management_write_cash_movements on public.cash_movements;
drop policy if exists cash_movements_manage_by_individual_permission on public.cash_movements;

drop policy if exists permission_select_gate on public.cash_movements;
create policy permission_select_gate
on public.cash_movements as restrictive
for select to authenticated
using (
  public.has_app_permission('treasury.view')
  or public.has_app_permission('accounting.view')
  or public.has_app_permission('treasury.manage')
);

create policy cash_movements_insert_authorized
on public.cash_movements for insert to authenticated
with check (
  public.current_app_role() = 'gerencia'
  or (
    public.current_app_role() = 'contraloria'
    and public.has_app_permission('treasury.manage')
  )
);

create policy cash_movements_update_authorized
on public.cash_movements for update to authenticated
using (
  public.current_app_role() = 'gerencia'
  or (
    public.current_app_role() = 'contraloria'
    and public.has_app_permission('treasury.manage')
  )
)
with check (
  public.current_app_role() = 'gerencia'
  or (
    public.current_app_role() = 'contraloria'
    and public.has_app_permission('treasury.manage')
  )
);

create policy cash_movements_delete_gerencia_only
on public.cash_movements for delete to authenticated
using (public.current_app_role() = 'gerencia');
