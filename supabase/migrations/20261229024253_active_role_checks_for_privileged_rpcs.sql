DO $migration$
DECLARE
  v_definition text;
BEGIN
  SELECT pg_get_functiondef('private.approve_alianta_loan(uuid)'::regprocedure)
    INTO v_definition;
  IF position('select role into v_role from public.user_profiles where user_id=v_uid;' IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Expected role check not found in private.approve_alianta_loan';
  END IF;
  v_definition := replace(
    v_definition,
    'select role into v_role from public.user_profiles where user_id=v_uid;',
    'v_role := public.current_app_role();'
  );
  EXECUTE v_definition;

  SELECT pg_get_functiondef('private.record_alianta_payment(uuid,numeric,uuid,text,text)'::regprocedure)
    INTO v_definition;
  IF position('select role into v_role from public.user_profiles where user_id = v_uid;' IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Expected role check not found in private.record_alianta_payment';
  END IF;
  v_definition := replace(
    v_definition,
    'select role into v_role from public.user_profiles where user_id = v_uid;',
    'v_role := public.current_app_role();'
  );
  EXECUTE v_definition;
END
$migration$;
