create table if not exists public.app_permission_catalog (
  permission_key text primary key,
  module_key text not null,
  label text not null,
  description text not null default '',
  allowed_roles text[] not null,
  default_roles text[] not null default '{}',
  is_sensitive boolean not null default false,
  sort_order integer not null default 100,
  constraint app_permission_catalog_roles_check
    check (allowed_roles <@ array['gerencia','contraloria','asesor']::text[]
       and default_roles <@ array['gerencia','contraloria','asesor']::text[])
);

insert into public.app_permission_catalog
(permission_key,module_key,label,description,allowed_roles,default_roles,is_sensitive,sort_order)
values
('dashboard.view','dashboard','Consultar tablero','Ver indicadores generales.',array['asesor','contraloria'],array['asesor','contraloria'],false,10),
('clients.view','clients','Consultar clientes','Ver expedientes dentro del alcance autorizado por la cartera.',array['asesor','contraloria'],array['asesor','contraloria'],false,20),
('clients.create','clients','Registrar clientes','Dar de alta clientes.',array['asesor'],array['asesor'],false,21),
('clients.update','clients','Modificar clientes','Editar datos de clientes.',array['asesor'],array[]::text[],false,22),
('credit.view','credit','Consultar créditos','Ver créditos e historial dentro del alcance autorizado.',array['asesor','contraloria'],array['asesor','contraloria'],false,30),
('credit.create','credit','Crear solicitudes','Capturar solicitudes de crédito.',array['asesor'],array['asesor'],false,31),
('credit.approve','credit','Autorizar créditos','Aprobar o rechazar operaciones de crédito.',array[]::text[],array[]::text[],true,32),
('collection.view','collection','Consultar cobranza','Ver pagos y vencimientos dentro del alcance autorizado.',array['asesor','contraloria'],array['asesor','contraloria'],false,40),
('collection.register','collection','Registrar pagos','Registrar pagos de clientes asignados.',array['asesor'],array['asesor'],false,41),
('collection.correct','collection','Corregir pagos','Modificar o revertir pagos registrados.',array[]::text[],array[]::text[],true,42),
('treasury.view','treasury','Consultar Tesorería','Consultar movimientos y cierres de caja.',array['asesor','contraloria'],array['contraloria'],false,50),
('treasury.manage','treasury','Administrar Tesorería','Crear o modificar movimientos y cierres.',array[]::text[],array[]::text[],true,51),
('accounting.view','accounting','Consultar Contabilidad','Consultar ingresos, egresos y desglose contable.',array['asesor','contraloria'],array['contraloria'],false,60),
('risk.view','risk','Consultar Riesgo','Consultar evaluaciones e historial de riesgo.',array['asesor','contraloria'],array['contraloria'],false,70),
('risk.evaluate','risk','Evaluar Riesgo','Crear o modificar evaluaciones de riesgo.',array[]::text[],array[]::text[],true,71),
('audit.view','audit','Consultar Auditoría','Consultar eventos y evidencia de auditoría.',array['asesor','contraloria'],array['contraloria'],false,80),
('payroll.view','payroll','Consultar Nómina','Consultar periodos y conceptos de nómina.',array['asesor','contraloria'],array['contraloria'],false,90),
('payroll.release','payroll','Liberar Nómina','Liberar periodos de nómina enviados a revisión.',array['contraloria'],array['contraloria'],true,91),
('analytics.view','analytics','Consultar Análisis','Consultar indicadores y análisis financiero.',array['asesor','contraloria'],array['contraloria'],false,100),
('expenses.view','expenses','Consultar Gastos','Consultar gastos registrados.',array['asesor','contraloria'],array['contraloria'],false,110),
('expenses.create','expenses','Registrar Gastos','Registrar gastos operativos.',array['asesor'],array[]::text[],false,111),
('backups.manage','backups','Administrar Respaldos','Importar, exportar y administrar respaldos.',array[]::text[],array[]::text[],true,120),
('users.manage','users','Administrar Usuarios','Crear usuarios y cambiar permisos o estado.',array[]::text[],array[]::text[],true,130)
on conflict (permission_key) do update set
  module_key=excluded.module_key,
  label=excluded.label,
  description=excluded.description,
  allowed_roles=excluded.allowed_roles,
  default_roles=excluded.default_roles,
  is_sensitive=excluded.is_sensitive,
  sort_order=excluded.sort_order;

create table if not exists public.team_member_permissions (
  team_member_id uuid not null references public.team_members(id) on delete cascade,
  permission_key text not null references public.app_permission_catalog(permission_key) on delete cascade,
  enabled boolean not null,
  updated_by uuid not null,
  updated_at timestamptz not null default now(),
  primary key (team_member_id, permission_key)
);

alter table public.app_permission_catalog enable row level security;
alter table public.team_member_permissions enable row level security;
revoke all on public.app_permission_catalog from anon, authenticated;
revoke all on public.team_member_permissions from anon, authenticated;

create or replace function public.current_user_permissions()
returns jsonb
language sql
stable
security definer
set search_path = ''
as $function$
  select coalesce(
    jsonb_object_agg(
      c.permission_key,
      case when tm.role = 'gerencia' then true
           else coalesce(mp.enabled, tm.role = any(c.default_roles)) end
    ), '{}'::jsonb
  )
  from public.user_profiles up
  join public.team_members tm on tm.id = up.team_member_id
  cross join public.app_permission_catalog c
  left join public.team_member_permissions mp
    on mp.team_member_id = tm.id and mp.permission_key = c.permission_key
  where up.user_id = (select auth.uid())
    and tm.active is true and up.role = tm.role
    and up.role in ('gerencia','contraloria','asesor')
  group by tm.id, tm.role
$function$;

create or replace function public.has_app_permission(p_permission_key text)
returns boolean language sql stable security definer set search_path = ''
as $function$
  select coalesce((public.current_user_permissions() ->> p_permission_key)::boolean,false)
$function$;

create or replace function public.get_member_permissions(p_member_id uuid)
returns jsonb language plpgsql stable security definer set search_path = ''
as $function$
declare v_role text; v_permissions jsonb;
begin
  if (select auth.uid()) is null or public.current_app_role() <> 'gerencia' then
    raise exception 'Only active Gerencia can inspect member permissions';
  end if;
  select role into v_role from public.team_members where id = p_member_id;
  if not found then raise exception 'Team member not found'; end if;
  select coalesce(jsonb_object_agg(c.permission_key,
    case when v_role = 'gerencia' then true
         else coalesce(mp.enabled, v_role = any(c.default_roles)) end
  ), '{}'::jsonb) into v_permissions
  from public.app_permission_catalog c
  left join public.team_member_permissions mp
    on mp.team_member_id = p_member_id and mp.permission_key = c.permission_key;
  return jsonb_build_object(
    'role',v_role,'permissions',coalesce(v_permissions,'{}'::jsonb),
    'catalog',(select coalesce(jsonb_agg(jsonb_build_object(
      'key',permission_key,'module',module_key,'label',label,'description',description,
      'allowed_roles',to_jsonb(allowed_roles),'sensitive',is_sensitive,
      'default_enabled',v_role = any(default_roles)
    ) order by sort_order),'[]'::jsonb) from public.app_permission_catalog)
  );
end;
$function$;

create or replace function public.set_member_permissions(p_member_id uuid,p_permissions jsonb)
returns jsonb language plpgsql security definer set search_path = ''
as $function$
declare v_role text; v_updated integer := 0;
begin
  if (select auth.uid()) is null or public.current_app_role() <> 'gerencia' then
    raise exception 'Only active Gerencia can change member permissions';
  end if;
  if jsonb_typeof(p_permissions) <> 'object' then raise exception 'Permissions must be a JSON object'; end if;
  select role into v_role from public.team_members where id = p_member_id for update;
  if not found then raise exception 'Team member not found'; end if;
  if v_role = 'gerencia' then raise exception 'Gerencia always has full access; individual restrictions are not allowed'; end if;
  if exists (
    select 1 from jsonb_each(p_permissions) e
    left join public.app_permission_catalog c on c.permission_key=e.key
    where c.permission_key is null or jsonb_typeof(e.value)<>'boolean'
       or (e.value='true'::jsonb and not (v_role=any(c.allowed_roles)))
  ) then raise exception 'Unknown permission, invalid value, or permission exceeds the role security ceiling'; end if;
  delete from public.team_member_permissions where team_member_id=p_member_id;
  insert into public.team_member_permissions(team_member_id,permission_key,enabled,updated_by)
  select p_member_id,e.key,(e.value='true'::jsonb),(select auth.uid()) from jsonb_each(p_permissions) e;
  get diagnostics v_updated = row_count;
  insert into public.audit_events(actor_id,actor_role,action,table_name,record_id,after_data,reason)
  values ((select auth.uid()),'gerencia','UPDATE','team_members',p_member_id::text,
    jsonb_build_object('event','member_permissions_updated','role',v_role,'permissions',p_permissions),
    'Gerencia actualizó permisos individuales del colaborador');
  return jsonb_build_object('success',true,'updated_permissions',v_updated);
end;
$function$;

revoke execute on function public.current_user_permissions() from public, anon;
revoke execute on function public.has_app_permission(text) from public, anon;
revoke execute on function public.get_member_permissions(uuid) from public, anon;
revoke execute on function public.set_member_permissions(uuid,jsonb) from public, anon;
grant execute on function public.current_user_permissions() to authenticated;
grant execute on function public.has_app_permission(text) to authenticated;
grant execute on function public.get_member_permissions(uuid) to authenticated;
grant execute on function public.set_member_permissions(uuid,jsonb) to authenticated;
