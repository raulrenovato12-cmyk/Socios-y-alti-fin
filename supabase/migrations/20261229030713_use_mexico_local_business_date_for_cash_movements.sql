DO $migration$
DECLARE
  v_definition text;
BEGIN
  SELECT pg_get_functiondef('private.record_alianta_payment(uuid,numeric,uuid,text,text)'::regprocedure)
    INTO v_definition;
  IF position('v_paid_on date' IN v_definition) = 0 THEN
    v_definition := replace(
      v_definition,
      'v_expected_base numeric;',
      'v_expected_base numeric;' || E'\n  v_paid_on date := (pg_catalog.now() AT TIME ZONE ''America/Monterrey'')::date;'
    );
  END IF;
  v_definition := replace(v_definition, 'current_date', 'v_paid_on');
  EXECUTE v_definition;

  SELECT pg_get_functiondef('public.withdraw_protection_balance(text,uuid,numeric,text)'::regprocedure)
    INTO v_definition;
  IF position('v_movement_date date' IN v_definition) = 0 THEN
    v_definition := replace(
      v_definition,
      'v_amount numeric;',
      'v_amount numeric;' || E'\n  v_movement_date date := (pg_catalog.now() AT TIME ZONE ''America/Monterrey'')::date;'
    );
  END IF;
  v_definition := replace(v_definition, 'current_date', 'v_movement_date');
  EXECUTE v_definition;
END
$migration$;
