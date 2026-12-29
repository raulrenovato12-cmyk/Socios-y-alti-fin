create or replace function public.current_user_permissions()
returns jsonb
language sql
stable
security definer
set search_path = ''
as $function$
  select coalesce(
    jsonb_object_agg(c.permission_key,
      case
        when tm.role = 'gerencia' then true
        when not (tm.role = any(c.allowed_roles)) then false
        else coalesce(mp.enabled, tm.role = any(c.default_roles))
      end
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

create or replace function public.get_member_permissions(p_member_id uuid)
returns jsonb
language plpgsql
stable
security definer
set search_path = ''
as $function$
declare v_role text; v_permissions jsonb;
begin
  if (select auth.uid()) is null or public.current_app_role() <> 'gerencia' then
    raise exception 'Only active Gerencia can inspect member permissions';
  end if;
  select role into v_role from public.team_members where id = p_member_id;
  if not found then raise exception 'Team member not found'; end if;
  select coalesce(jsonb_object_agg(c.permission_key,
    case
      when v_role = 'gerencia' then true
      when not (v_role = any(c.allowed_roles)) then false
      else coalesce(mp.enabled, v_role = any(c.default_roles))
    end
  ), '{}'::jsonb) into v_permissions
  from public.app_permission_catalog c
  left join public.team_member_permissions mp
    on mp.team_member_id = p_member_id and mp.permission_key = c.permission_key;
  return jsonb_build_object(
    'role',v_role,'permissions',coalesce(v_permissions,'{}'::jsonb),
    'catalog',(select coalesce(jsonb_agg(jsonb_build_object(
      'key',permission_key,'module',module_key,'label',label,'description',description,
      'allowed_roles',to_jsonb(allowed_roles),'sensitive',is_sensitive,
      'default_enabled',v_role=any(default_roles)
    ) order by sort_order),'[]'::jsonb) from public.app_permission_catalog)
  );
end;
$function$;
