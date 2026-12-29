-- Allow the dedicated Cobranza role to be recognized by RLS predicates.
-- Keep the lookup bound to the authenticated user and active team membership.
create or replace function public.current_app_role()
returns text
language sql
stable
security definer
set search_path to ''
as $function$
  select p.role
  from public.user_profiles p
  join public.team_members tm on tm.id = p.team_member_id
  where p.user_id = (select auth.uid())
    and tm.active is true
    and p.role = tm.role
    and p.role in ('gerencia', 'contraloria', 'asesor', 'cobranza')
  limit 1
$function$;
