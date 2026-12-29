CREATE OR REPLACE FUNCTION public.release_payroll_period(p_period_id uuid)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO ''
AS $function$
DECLARE
  v_status text;
BEGIN
  IF auth.uid() IS NULL OR public.current_app_role() NOT IN ('gerencia','contraloria') THEN
    RAISE EXCEPTION 'Solo Gerencia o Contraloría pueden liberar una nómina enviada a revisión.';
  END IF;

  SELECT status INTO v_status
  FROM public.payroll_periods
  WHERE id = p_period_id
  FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'No se encontró el periodo de nómina.';
  END IF;

  IF v_status <> 'submitted' THEN
    RAISE EXCEPTION 'Solo se puede liberar una nómina en estado submitted.';
  END IF;

  UPDATE public.payroll_periods
  SET status = 'approved',
      approved_by = auth.uid(),
      approved_at = now()
  WHERE id = p_period_id;
END;
$function$;
