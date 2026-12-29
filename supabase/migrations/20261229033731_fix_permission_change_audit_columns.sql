create or replace function public.set_member_permissions(
  p_member_id uuid,
  p_permissions jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_role text;
  v_updated integer := 0;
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
