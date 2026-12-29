DO $migration$
DECLARE
  v_definition text;
  v_old text := 'v_code := upper(substr(encode(gen_random_bytes(6), ''hex''), 1, 10));';
  v_new text := 'v_code := upper(substr(replace(pg_catalog.gen_random_uuid()::text, ''-'', ''''), 1, 10));';
BEGIN
  SELECT pg_get_functiondef('private.record_alianta_payment(uuid,numeric,uuid,text,text)'::regprocedure)
    INTO v_definition;
  IF position(v_old IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Receipt-code generator anchor not found';
  END IF;
  v_definition := replace(v_definition, v_old, v_new);
  EXECUTE v_definition;
END
$migration$;
