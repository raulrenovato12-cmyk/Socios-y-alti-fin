-- The public permission function delegates to this private security-definer implementation.
create or replace function private.current_user_permissions()
returns jsonb language sql stable security definer set search_path=''
as $function$
 select coalesce(jsonb_object_agg(c.permission_key,
   case when tm.role='gerencia' then true
        when not(tm.role=any(c.allowed_roles)) then false
        else coalesce(mp.enabled,tm.role=any(c.default_roles)) end
 ),'{}'::jsonb)
 from public.user_profiles up join public.team_members tm on tm.id=up.team_member_id
 cross join public.app_permission_catalog c
 left join public.team_member_permissions mp on mp.team_member_id=tm.id and mp.permission_key=c.permission_key
 where up.user_id=(select auth.uid()) and tm.active is true and up.role=tm.role
 and up.role in ('gerencia','contraloria','asesor','cobranza')
 group by tm.id,tm.role
$function$;
update public.app_permission_catalog set allowed_roles=array['asesor','contraloria','cobranza'],default_roles=array['asesor','contraloria','cobranza']
where permission_key='credit.view';

drop policy if exists collection_field_visits_insert on public.collection_field_visits;
create policy collection_field_visits_insert on public.collection_field_visits for insert to authenticated with check(
 public.current_app_role()='cobranza' and created_by=(select auth.uid())
 and exists(select 1 from public.loans l where l.id=collection_field_visits.loan_id
   and l.client_id=collection_field_visits.client_id and l.portfolio_id=collection_field_visits.portfolio_id
   and public.cobranza_client_has_overdue(collection_field_visits.client_id))
);
drop policy if exists collection_field_visits_select on public.collection_field_visits;
create policy collection_field_visits_select on public.collection_field_visits for select to authenticated using(
 public.current_app_role() in ('gerencia','contraloria')
 or (public.current_app_role()='cobranza' and (created_by=(select auth.uid()) or public.cobranza_client_has_overdue(client_id)))
);
