CREATE OR REPLACE FUNCTION public.capture_audit_event()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO ''
AS $function$
DECLARE
  old_row jsonb;
  new_row jsonb;
  rid text;
  v_actor_id uuid;
  v_actor_role text;
BEGIN
  IF TG_OP = 'INSERT' THEN
    new_row := to_jsonb(NEW);
  ELSIF TG_OP = 'UPDATE' THEN
    old_row := to_jsonb(OLD);
    new_row := to_jsonb(NEW);
  ELSE
    old_row := to_jsonb(OLD);
  END IF;

  rid := COALESCE(
    new_row->>'id', old_row->>'id',
    new_row->>'user_id', old_row->>'user_id',
    new_row->>'portfolio_id', old_row->>'portfolio_id'
  );

  v_actor_id := COALESCE(
    (SELECT auth.uid()),
    NULLIF(current_setting('app.audit_actor_id', true), '')::uuid
  );
  v_actor_role := COALESCE(
    public.current_app_role(),
    NULLIF(current_setting('app.audit_actor_role', true), '')
  );

  INSERT INTO public.audit_events (
    actor_id, actor_role, action, table_name, record_id,
    before_data, after_data, reason
  ) VALUES (
    v_actor_id,
    v_actor_role,
    TG_OP,
    TG_TABLE_NAME,
    rid,
    old_row,
    new_row,
    NULLIF(current_setting('app.audit_reason', true), '')
  );

  IF TG_OP = 'DELETE' THEN
    RETURN OLD;
  END IF;
  RETURN NEW;
END;
$function$;

DO $migration$
DECLARE
  v_definition text;
  v_old text := E'END IF;\n\n  IF p_action = ''list'' THEN';
  v_new text := E'END IF;\n\n  PERFORM pg_catalog.set_config(''app.audit_actor_id'', v_uid::text, true);\n  PERFORM pg_catalog.set_config(''app.audit_actor_role'', v_caller_role, true);\n\n  IF p_action = ''list'' THEN';
BEGIN
  SELECT pg_get_functiondef('public.manage_team_members(text,text,text,text,uuid,boolean,text,timestamptz)'::regprocedure)
    INTO v_definition;
  IF position(v_old IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Could not find audit context insertion point in manage_team_members';
  END IF;
  v_definition := replace(v_definition, v_old, v_new);
  EXECUTE v_definition;
END
$migration$;
