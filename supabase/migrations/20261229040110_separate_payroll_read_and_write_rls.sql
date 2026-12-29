-- Keep payroll writes manager-only while separating SELECT from the write policy.
-- This preserves Contraloría's read/release workflow and removes duplicate SELECT policies.

drop policy if exists payroll_items_manage on public.payroll_items;
create policy payroll_items_manager_insert
on public.payroll_items for insert to authenticated
with check (public.current_app_role() = 'gerencia');
create policy payroll_items_manager_update
on public.payroll_items for update to authenticated
using (public.current_app_role() = 'gerencia')
with check (public.current_app_role() = 'gerencia');
create policy payroll_items_manager_delete
on public.payroll_items for delete to authenticated
using (public.current_app_role() = 'gerencia');

drop policy if exists payroll_periods_manage on public.payroll_periods;
create policy payroll_periods_manager_insert
on public.payroll_periods for insert to authenticated
with check (public.current_app_role() = 'gerencia');
create policy payroll_periods_manager_update
on public.payroll_periods for update to authenticated
using (public.current_app_role() = 'gerencia')
with check (public.current_app_role() = 'gerencia');
create policy payroll_periods_manager_delete
on public.payroll_periods for delete to authenticated
using (public.current_app_role() = 'gerencia');
