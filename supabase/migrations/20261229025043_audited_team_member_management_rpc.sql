CREATE OR REPLACE FUNCTION public.manage_team_members(
  p_action text,
  p_full_name text DEFAULT NULL,
  p_phone_e164 text DEFAULT NULL,
  p_role text DEFAULT NULL,
  p_member_id uuid DEFAULT NULL,
  p_active boolean DEFAULT NULL,
  p_activation_hash text DEFAULT NULL,
  p_expires_at timestamptz DEFAULT NULL
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO ''
AS $function$
DECLARE
  v_uid uuid := (SELECT auth.uid());
  v_caller_role text := public.current_app_role();
  v_member public.team_members%ROWTYPE;
  v_next_role text;
  v_next_active boolean;
  v_email text;
  v_members jsonb;
  v_active_managers integer;
BEGIN
  IF v_uid IS NULL OR v_caller_role <> 'gerencia' THEN
    RAISE EXCEPTION 'Only active Gerencia can administer team members';
  END IF;

  IF p_action = 'list' THEN
    SELECT COALESCE(
      jsonb_agg(
        jsonb_build_object(
          'id', tm.id,
          'full_name', tm.full_name,
          'role', tm.role,
          'phone_e164', tm.phone_e164,
          'active', tm.active,
          'has_account', tm.auth_user_id IS NOT NULL,
          'activation_pending', EXISTS (
            SELECT 1 FROM public.team_member_invites i
            WHERE i.team_member_id = tm.id
              AND i.used_at IS NULL
              AND i.locked_at IS NULL
              AND i.expires_at > now()
          ),
          'activation_expires_at', (
            SELECT max(i.expires_at) FROM public.team_member_invites i
            WHERE i.team_member_id = tm.id
              AND i.used_at IS NULL
              AND i.locked_at IS NULL
              AND i.expires_at > now()
          )
        ) ORDER BY tm.created_at
      ),
      '[]'::jsonb
    )
    INTO v_members
    FROM public.team_members tm;
    RETURN jsonb_build_object('members', v_members);
  END IF;

  IF p_action = 'create' THEN
    IF length(trim(COALESCE(p_full_name, ''))) < 3 OR length(trim(p_full_name)) > 100 THEN
      RAISE EXCEPTION 'Full name must contain between 3 and 100 characters';
    END IF;
    IF COALESCE(p_phone_e164, '') !~ '^\+52[0-9]{10}$' THEN
      RAISE EXCEPTION 'Phone must be a Mexican E.164 number (+52 and 10 digits)';
    END IF;
    IF p_role NOT IN ('gerencia', 'contraloria', 'asesor') THEN
      RAISE EXCEPTION 'Invalid team role';
    END IF;
    IF COALESCE(p_activation_hash, '') !~ '^[0-9a-f]{64}$' OR p_expires_at IS NULL OR p_expires_at <= now() OR p_expires_at > now() + interval '48 hours' THEN
      RAISE EXCEPTION 'Invalid activation invitation';
    END IF;
    IF EXISTS (SELECT 1 FROM public.team_members tm WHERE tm.phone_e164 = p_phone_e164) THEN
      RAISE EXCEPTION 'Phone number is already registered';
    END IF;

    v_email := 'usuario+' || substr(p_phone_e164, 4) || '@alianta.mx';
    INSERT INTO public.team_members(full_name, role, phone_e164, email, active)
    VALUES (trim(p_full_name), p_role, p_phone_e164, v_email, true)
    RETURNING * INTO v_member;

    INSERT INTO public.team_member_invites(team_member_id, activation_hash, expires_at, created_by)
    VALUES (v_member.id, p_activation_hash, p_expires_at, v_uid);

    RETURN jsonb_build_object(
      'member', jsonb_build_object(
        'id', v_member.id, 'full_name', v_member.full_name, 'role', v_member.role,
        'phone_e164', v_member.phone_e164, 'active', v_member.active,
        'has_account', false, 'activation_pending', true, 'activation_expires_at', p_expires_at
      )
    );
  END IF;

  IF p_action = 'resend_activation' THEN
    IF p_member_id IS NULL OR COALESCE(p_activation_hash, '') !~ '^[0-9a-f]{64}$'
       OR p_expires_at IS NULL OR p_expires_at <= now() OR p_expires_at > now() + interval '48 hours' THEN
      RAISE EXCEPTION 'Invalid activation invitation';
    END IF;
    SELECT * INTO v_member FROM public.team_members WHERE id = p_member_id FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'Team member not found'; END IF;
    IF NOT v_member.active OR v_member.auth_user_id IS NOT NULL THEN
      RAISE EXCEPTION 'Only active users without an account can receive an activation code';
    END IF;
    UPDATE public.team_member_invites
      SET used_at = now()
      WHERE team_member_id = v_member.id AND used_at IS NULL;
    INSERT INTO public.team_member_invites(team_member_id, activation_hash, expires_at, created_by)
      VALUES (v_member.id, p_activation_hash, p_expires_at, v_uid);
    RETURN jsonb_build_object('success', true, 'expires_at', p_expires_at);
  END IF;

  IF p_action = 'update' THEN
    IF p_member_id IS NULL THEN RAISE EXCEPTION 'Team member id is required'; END IF;
    SELECT * INTO v_member FROM public.team_members WHERE id = p_member_id FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'Team member not found'; END IF;

    v_next_role := COALESCE(p_role, v_member.role);
    v_next_active := COALESCE(p_active, v_member.active);
    IF v_next_role NOT IN ('gerencia', 'contraloria', 'asesor') THEN
      RAISE EXCEPTION 'Invalid team role';
    END IF;

    IF v_member.role = 'gerencia' AND v_member.active
       AND (v_next_role <> 'gerencia' OR NOT v_next_active) THEN
      SELECT count(*) INTO v_active_managers
      FROM public.team_members WHERE role = 'gerencia' AND active IS TRUE;
      IF v_active_managers <= 1 THEN
        RAISE EXCEPTION 'Cannot deactivate or demote the last active Gerencia user';
      END IF;
    END IF;

    IF v_next_role = v_member.role AND v_next_active = v_member.active THEN
      RETURN jsonb_build_object('success', true, 'unchanged', true);
    END IF;

    IF v_member.auth_user_id IS NOT NULL
       AND (NOT v_next_active OR v_next_role <> v_member.role) THEN
      UPDATE public.user_profiles SET role = 'inactivo'
      WHERE user_id = v_member.auth_user_id;
    END IF;

    UPDATE public.team_members
      SET role = v_next_role, active = v_next_active
      WHERE id = v_member.id
      RETURNING * INTO v_member;

    IF v_member.auth_user_id IS NOT NULL AND v_next_active THEN
      UPDATE public.user_profiles SET role = v_next_role
      WHERE user_id = v_member.auth_user_id;
      IF NOT FOUND THEN
        INSERT INTO public.user_profiles(user_id, team_member_id, role)
        VALUES (v_member.auth_user_id, v_member.id, v_next_role);
      END IF;
    END IF;

    RETURN jsonb_build_object(
      'success', true,
      'member', jsonb_build_object(
        'id', v_member.id, 'full_name', v_member.full_name, 'role', v_member.role,
        'phone_e164', v_member.phone_e164, 'active', v_member.active,
        'has_account', v_member.auth_user_id IS NOT NULL
      )
    );
  END IF;

  RAISE EXCEPTION 'Unsupported team administration action';
END;
$function$;

REVOKE ALL ON FUNCTION public.manage_team_members(text,text,text,text,uuid,boolean,text,timestamptz) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.manage_team_members(text,text,text,text,uuid,boolean,text,timestamptz) TO authenticated, service_role;
