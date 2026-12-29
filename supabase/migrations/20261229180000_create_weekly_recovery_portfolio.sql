-- Pendientes Semanales: isolated recovery portfolio.
-- Uses dedicated tables so existing ALIANTA and Socios Más records are untouched.
insert into public.portfolios (id,nombre,descripcion,es_historico)
values ('pendientes_semanales','Pendientes Semanales','Cartera independiente para recuperación de adeudos y convenios semanales.',false)
on conflict (id) do nothing;

create table if not exists public.weekly_recovery_clients (
  id uuid primary key default gen_random_uuid(),
  full_name text not null,
  phone text,
  alternate_phone text,
  address text,
  original_creditor text,
  assigned_to uuid references auth.users(id),
  source text not null default 'manual' check (source in ('manual','import')),
  notes text,
  created_by uuid references auth.users(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create table if not exists public.weekly_recovery_accounts (
  id uuid primary key default gen_random_uuid(),
  client_id uuid not null references public.weekly_recovery_clients(id) on delete restrict,
  reference text,
  original_amount numeric(14,2) not null check (original_amount >= 0),
  current_balance numeric(14,2) not null check (current_balance >= 0),
  overdue_amount numeric(14,2) not null default 0 check (overdue_amount >= 0),
  mora_since date,
  original_opened_on date,
  original_terms jsonb not null default '{}'::jsonb,
  status text not null default 'active' check (status in ('active','overdue','in_agreement','settled','legal_review','written_off')),
  notes text,
  created_by uuid references auth.users(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint weekly_recovery_accounts_id_client_unique unique (id,client_id)
);
create table if not exists public.weekly_recovery_agreements (
  id uuid primary key default gen_random_uuid(),
  account_id uuid not null,
  client_id uuid not null references public.weekly_recovery_clients(id) on delete restrict,
  agreement_type text not null default 'weekly_restructure' check (agreement_type in ('weekly_restructure','discount_settlement','payment_plan')),
  base_balance numeric(14,2) not null check (base_balance >= 0),
  discount_amount numeric(14,2) not null default 0 check (discount_amount >= 0),
  agreed_total numeric(14,2) not null check (agreed_total >= 0),
  weekly_amount numeric(14,2) not null check (weekly_amount > 0),
  installments_count integer not null check (installments_count > 0),
  starts_on date not null,
  status text not null default 'draft' check (status in ('draft','pending_approval','active','completed','defaulted','cancelled')),
  terms jsonb not null default '{}'::jsonb,
  created_by uuid references auth.users(id),
  approved_by uuid references auth.users(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint weekly_recovery_agreements_id_client_unique unique (id,client_id),
  constraint weekly_recovery_agreements_discount_check check (discount_amount <= base_balance),
  constraint weekly_recovery_agreements_total_check check (agreed_total = base_balance - discount_amount),
  constraint weekly_recovery_agreement_account_client_fk foreign key (account_id,client_id) references public.weekly_recovery_accounts(id,client_id)
);
create table if not exists public.weekly_recovery_installments (
  id uuid primary key default gen_random_uuid(),
  agreement_id uuid not null,
  client_id uuid not null references public.weekly_recovery_clients(id) on delete restrict,
  due_on date not null,
  amount numeric(14,2) not null check (amount > 0),
  status text not null default 'pending' check (status in ('pending','partial','paid','late','waived')),
  created_at timestamptz not null default now(),
  constraint weekly_recovery_installments_id_client_unique unique (id,client_id),
  constraint weekly_recovery_installment_agreement_client_fk foreign key (agreement_id,client_id) references public.weekly_recovery_agreements(id,client_id),
  unique (agreement_id,due_on)
);
create table if not exists public.weekly_recovery_payments (
  id uuid primary key default gen_random_uuid(),
  client_id uuid not null references public.weekly_recovery_clients(id) on delete restrict,
  account_id uuid not null,
  agreement_id uuid,
  installment_id uuid,
  paid_on date not null default (now() at time zone 'America/Mexico_City')::date,
  amount numeric(14,2) not null check (amount > 0),
  method text,
  reference text,
  receipt_path text,
  notes text,
  recorded_by uuid references auth.users(id),
  created_at timestamptz not null default now(),
  constraint weekly_recovery_payment_account_client_fk foreign key (account_id,client_id) references public.weekly_recovery_accounts(id,client_id),
  constraint weekly_recovery_payment_agreement_client_fk foreign key (agreement_id,client_id) references public.weekly_recovery_agreements(id,client_id),
  constraint weekly_recovery_payment_installment_client_fk foreign key (installment_id,client_id) references public.weekly_recovery_installments(id,client_id)
);
create table if not exists public.weekly_recovery_promises (
  id uuid primary key default gen_random_uuid(),
  client_id uuid not null references public.weekly_recovery_clients(id) on delete restrict,
  account_id uuid,
  promised_on date not null,
  promised_amount numeric(14,2) not null check (promised_amount > 0),
  status text not null default 'pending' check (status in ('pending','kept','broken','rescheduled','cancelled')),
  notes text,
  created_by uuid references auth.users(id),
  created_at timestamptz not null default now(),
  constraint weekly_recovery_promise_account_client_fk foreign key (account_id,client_id) references public.weekly_recovery_accounts(id,client_id)
);
create table if not exists public.weekly_recovery_visits (
  id uuid primary key default gen_random_uuid(),
  client_id uuid not null references public.weekly_recovery_clients(id) on delete restrict,
  account_id uuid,
  scheduled_for timestamptz not null,
  completed_at timestamptz,
  outcome text,
  notes text,
  assigned_to uuid references auth.users(id),
  created_by uuid references auth.users(id),
  created_at timestamptz not null default now(),
  constraint weekly_recovery_visit_account_client_fk foreign key (account_id,client_id) references public.weekly_recovery_accounts(id,client_id)
);

create index if not exists idx_weekly_recovery_clients_assigned on public.weekly_recovery_clients(assigned_to);
create index if not exists idx_weekly_recovery_accounts_client on public.weekly_recovery_accounts(client_id);
create index if not exists idx_weekly_recovery_accounts_status on public.weekly_recovery_accounts(status);
create index if not exists idx_weekly_recovery_agreements_client on public.weekly_recovery_agreements(client_id);
create index if not exists idx_weekly_recovery_installments_due on public.weekly_recovery_installments(due_on,status);
create index if not exists idx_weekly_recovery_payments_client_date on public.weekly_recovery_payments(client_id,paid_on);
create index if not exists idx_weekly_recovery_promises_due on public.weekly_recovery_promises(promised_on,status);
create index if not exists idx_weekly_recovery_visits_assignee_date on public.weekly_recovery_visits(assigned_to,scheduled_for);

alter table public.weekly_recovery_clients enable row level security;
alter table public.weekly_recovery_accounts enable row level security;
alter table public.weekly_recovery_agreements enable row level security;
alter table public.weekly_recovery_installments enable row level security;
alter table public.weekly_recovery_payments enable row level security;
alter table public.weekly_recovery_promises enable row level security;
alter table public.weekly_recovery_visits enable row level security;
grant select,insert,update,delete on public.weekly_recovery_clients,public.weekly_recovery_accounts,public.weekly_recovery_agreements,public.weekly_recovery_installments,public.weekly_recovery_payments,public.weekly_recovery_promises,public.weekly_recovery_visits to authenticated;

drop policy if exists weekly_clients_select on public.weekly_recovery_clients;
create policy weekly_clients_select on public.weekly_recovery_clients for select to authenticated using (public.current_app_role() in ('gerencia','contraloria') or (public.current_app_role()='asesor' and assigned_to=(select auth.uid())));
drop policy if exists weekly_clients_insert on public.weekly_recovery_clients;
create policy weekly_clients_insert on public.weekly_recovery_clients for insert to authenticated with check (public.current_app_role() in ('gerencia','contraloria') or (public.current_app_role()='asesor' and assigned_to=(select auth.uid()) and created_by=(select auth.uid())));
drop policy if exists weekly_clients_update on public.weekly_recovery_clients;
create policy weekly_clients_update on public.weekly_recovery_clients for update to authenticated using (public.current_app_role() in ('gerencia','contraloria') or (public.current_app_role()='asesor' and assigned_to=(select auth.uid()))) with check (public.current_app_role() in ('gerencia','contraloria') or (public.current_app_role()='asesor' and assigned_to=(select auth.uid())));
drop policy if exists weekly_clients_delete on public.weekly_recovery_clients;
create policy weekly_clients_delete on public.weekly_recovery_clients for delete to authenticated using (public.current_app_role()='gerencia');

do $$
declare t text;
begin
  foreach t in array array['weekly_recovery_accounts','weekly_recovery_agreements','weekly_recovery_installments','weekly_recovery_payments','weekly_recovery_promises','weekly_recovery_visits'] loop
    execute format('drop policy if exists %I on public.%I',t||'_select',t);
    execute format('create policy %I on public.%I for select to authenticated using (public.current_app_role() in (''gerencia'',''contraloria'') or (public.current_app_role()=''asesor'' and exists (select 1 from public.weekly_recovery_clients c where c.id=client_id and c.assigned_to=(select auth.uid()))))',t||'_select',t);
    execute format('drop policy if exists %I on public.%I',t||'_insert',t);
    execute format('create policy %I on public.%I for insert to authenticated with check (public.current_app_role() in (''gerencia'',''contraloria'') or (public.current_app_role()=''asesor'' and exists (select 1 from public.weekly_recovery_clients c where c.id=client_id and c.assigned_to=(select auth.uid()))))',t||'_insert',t);
    execute format('drop policy if exists %I on public.%I',t||'_update',t);
    execute format('create policy %I on public.%I for update to authenticated using (public.current_app_role() in (''gerencia'',''contraloria'') or (public.current_app_role()=''asesor'' and exists (select 1 from public.weekly_recovery_clients c where c.id=client_id and c.assigned_to=(select auth.uid())))) with check (public.current_app_role() in (''gerencia'',''contraloria'') or (public.current_app_role()=''asesor'' and exists (select 1 from public.weekly_recovery_clients c where c.id=client_id and c.assigned_to=(select auth.uid()))))',t||'_update',t);
    execute format('drop policy if exists %I on public.%I',t||'_delete',t);
    execute format('create policy %I on public.%I for delete to authenticated using (public.current_app_role()=''gerencia'')',t||'_delete',t);
  end loop;
end $$;
