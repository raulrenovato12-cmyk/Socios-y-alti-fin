-- Dedicated Cobranza field role. Gerencia creates and manages these users.
alter table public.team_members drop constraint if exists team_members_role_check;
alter table public.team_members add constraint team_members_role_check check (role = any(array['gerencia','contraloria','asesor','cobranza']::text[]));
alter table public.user_profiles drop constraint if exists user_profiles_role_check;
alter table public.user_profiles add constraint user_profiles_role_check check (role = any(array['gerencia','contraloria','asesor','cobranza','inactivo']::text[]));
alter table public.app_permission_catalog drop constraint if exists app_permission_catalog_roles_check;
alter table public.app_permission_catalog add constraint app_permission_catalog_roles_check check (
 allowed_roles <@ array['gerencia','contraloria','asesor','cobranza']::text[]
 and default_roles <@ array['gerencia','contraloria','asesor','cobranza']::text[]
);
update public.app_permission_catalog set allowed_roles=array['asesor','contraloria','cobranza'],default_roles=array['asesor','contraloria','cobranza']
where permission_key in ('dashboard.view','clients.view','collection.view');

do $migration$
declare v_def text;
begin
 select pg_get_functiondef('public.manage_team_members(text,text,text,text,uuid,boolean,text,timestamptz)'::regprocedure) into v_def;
 v_def:=replace(v_def,$$('gerencia', 'contraloria', 'asesor')$$,$$('gerencia', 'contraloria', 'asesor', 'cobranza')$$);
 execute v_def;
end
$migration$;

create or replace function public.cobranza_client_has_overdue(p_client_id uuid)
returns boolean language sql stable security definer set search_path=''
as $function$
 select (select auth.uid()) is not null and public.current_app_role()='cobranza'
 and exists(select 1 from public.loans l join public.installments i on i.loan_id=l.id
   where l.client_id=p_client_id and l.status='active'
     and i.due_on<(now() at time zone 'America/Mexico_City')::date
     and greatest(coalesce(i.amount_due,0)-coalesce(i.amount_paid,0),0)>0)
$function$;
revoke all on function public.cobranza_client_has_overdue(uuid) from public,anon;
grant execute on function public.cobranza_client_has_overdue(uuid) to authenticated;

drop policy if exists portfolio_read_clients on public.clients;
create policy portfolio_read_clients on public.clients for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and portfolio_id='alianta_nueva' and assigned_to=(select auth.uid()))
 or (public.current_app_role()='cobranza' and public.cobranza_client_has_overdue(id))
);
drop policy if exists portfolio_read_loans on public.loans;
create policy portfolio_read_loans on public.loans for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and portfolio_id='alianta_nueva' and exists(
   select 1 from public.clients c where c.id=loans.client_id and c.portfolio_id='alianta_nueva' and c.assigned_to=(select auth.uid())))
 or (public.current_app_role()='cobranza' and public.cobranza_client_has_overdue(client_id))
);
drop policy if exists installments_read_by_portfolio_role on public.installments;
create policy installments_read_by_portfolio_role on public.installments for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and exists(select 1 from public.loans l join public.clients c on c.id=l.client_id
   where l.id=installments.loan_id and l.portfolio_id='alianta_nueva' and c.portfolio_id='alianta_nueva' and c.assigned_to=(select auth.uid())))
 or (public.current_app_role()='cobranza' and exists(select 1 from public.loans l
   where l.id=installments.loan_id and public.cobranza_client_has_overdue(l.client_id)))
);
drop policy if exists portfolio_read_payments on public.payments;
create policy portfolio_read_payments on public.payments for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='asesor' and portfolio_id='alianta_nueva' and exists(select 1 from public.loans l join public.clients c on c.id=l.client_id
   where l.id=payments.loan_id and l.portfolio_id='alianta_nueva' and c.portfolio_id='alianta_nueva' and c.assigned_to=(select auth.uid())))
 or (public.current_app_role()='cobranza' and exists(select 1 from public.loans l
   where l.id=payments.loan_id and public.cobranza_client_has_overdue(l.client_id)))
);

create table if not exists public.collection_field_visits(
 id uuid primary key default gen_random_uuid(),
 client_id uuid not null references public.clients(id),
 loan_id uuid not null references public.loans(id),
 portfolio_id text not null,
 visited_at timestamptz not null default now(),
 outcome text not null check(outcome in ('contactado','promesa_pago','no_localizado','negativa','reprogramada')),
 notes text not null default '',
 next_action_on date,
 created_by uuid not null default auth.uid(),
 created_at timestamptz not null default now(),
 constraint collection_field_visits_notes_length check(char_length(notes)<=2000)
);
create index if not exists collection_field_visits_client_date_idx on public.collection_field_visits(client_id,visited_at desc);
create index if not exists collection_field_visits_actor_date_idx on public.collection_field_visits(created_by,visited_at desc);
alter table public.collection_field_visits enable row level security;
revoke all on public.collection_field_visits from anon,authenticated;
grant select,insert on public.collection_field_visits to authenticated;
create policy collection_field_visits_select on public.collection_field_visits for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='cobranza' and public.cobranza_client_has_overdue(client_id))
);
create policy collection_field_visits_insert on public.collection_field_visits for insert to authenticated with check(
 public.current_app_role()='cobranza' and created_by=(select auth.uid())
 and exists(select 1 from public.loans l where l.id=collection_field_visits.loan_id
   and l.client_id=collection_field_visits.client_id and l.portfolio_id=collection_field_visits.portfolio_id
   and public.cobranza_client_has_overdue(collection_field_visits.client_id))
);
