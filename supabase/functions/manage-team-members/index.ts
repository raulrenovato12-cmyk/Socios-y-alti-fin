import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createClient } from "npm:@supabase/supabase-js@2";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors, "Content-Type": "application/json" } });

function normalizePhone(value: string) {
  let digits = value.replace(/\D/g, "");
  if (digits.startsWith("52") && digits.length === 12) digits = digits.slice(2);
  if (digits.length !== 10) return null;
  return { digits, phone_e164: `+52${digits}` };
}
async function hashCode(value: string) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value.trim().toUpperCase()));
  return Array.from(new Uint8Array(digest)).map(b => b.toString(16).padStart(2, "0")).join("");
}
function makeCode() {
  const bytes = new Uint32Array(2);
  crypto.getRandomValues(bytes);
  const value = (BigInt(bytes[0]) << 32n) | BigInt(bytes[1]);
  return (value % 1_000_000_000_000n).toString().padStart(12, "0");
}
function expiry() {
  return new Date(Date.now() + 48 * 60 * 60 * 1000).toISOString();
}
async function setProfileRole(admin: any, userId: string, memberId: string, role: string) {
  const { data, error } = await admin.from("user_profiles").select("user_id").eq("user_id", userId).maybeSingle();
  if (error) return error;
  if (data) {
    const { error: updateError } = await admin.from("user_profiles").update({ role }).eq("user_id", userId);
    return updateError;
  }
  const { error: insertError } = await admin.from("user_profiles").insert({ user_id: userId, team_member_id: memberId, role });
  return insertError;
}

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);

  try {
    const authHeader = req.headers.get("Authorization") ?? "";
    if (!authHeader.startsWith("Bearer ")) return json({ error: "Sesión requerida." }, 401);

    const url = Deno.env.get("SUPABASE_URL")!;
    const anonKey = Deno.env.get("SUPABASE_ANON_KEY")!;
    const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
    const userClient = createClient(url, anonKey, {
      global: { headers: { Authorization: authHeader } },
      auth: { autoRefreshToken: false, persistSession: false },
    });
    const { data: authData, error: authError } = await userClient.auth.getUser();
    if (authError || !authData.user) return json({ error: "Sesión inválida." }, 401);

    const admin = createClient(url, serviceKey, { auth: { autoRefreshToken: false, persistSession: false } });
    const { data: profile, error: profileError } = await admin.from("user_profiles")
      .select("role,team_member_id").eq("user_id", authData.user.id).maybeSingle();
    if (profileError || !profile?.team_member_id || profile.role !== "gerencia") {
      return json({ error: "Solo Gerencia puede administrar usuarios." }, 403);
    }
    const { data: caller } = await admin.from("team_members")
      .select("role,active").eq("id", profile.team_member_id).maybeSingle();
    if (!caller?.active || caller.role !== "gerencia") {
      return json({ error: "La cuenta de Gerencia no está activa." }, 403);
    }

    const body = await req.json();
    const action = String(body.action ?? "");

    if (action === "list") {
      const { data: members, error } = await admin.from("team_members")
        .select("id,full_name,role,phone_e164,active,auth_user_id,created_at")
        .order("created_at", { ascending: true });
      if (error) return json({ error: error.message }, 500);
      const now = new Date().toISOString();
      const { data: invites } = await admin.from("team_member_invites")
        .select("team_member_id,expires_at").is("used_at", null).gt("expires_at", now);
      const pending = new Map((invites ?? []).map((x: any) => [x.team_member_id, x.expires_at]));
      return json({
        members: (members ?? []).map((m: any) => ({
          id: m.id,
          full_name: m.full_name,
          role: m.role,
          phone_e164: m.phone_e164,
          active: m.active,
          has_account: Boolean(m.auth_user_id),
          activation_pending: pending.has(m.id),
          activation_expires_at: pending.get(m.id) ?? null,
        })),
      });
    }

    if (action === "create") {
      const fullName = String(body.full_name ?? "").trim();
      const phone = normalizePhone(String(body.phone ?? ""));
      const role = String(body.role ?? "asesor");
      if (fullName.length < 3 || fullName.length > 100) return json({ error: "Captura un nombre de al menos 3 caracteres." }, 400);
      if (!phone) return json({ error: "Captura un teléfono mexicano de 10 dígitos." }, 400);
      if (!["gerencia", "contraloria", "asesor"].includes(role)) return json({ error: "Rol no válido." }, 400);

      const { data: duplicate } = await admin.from("team_members").select("id")
        .eq("phone_e164", phone.phone_e164).maybeSingle();
      if (duplicate) return json({ error: "Ese teléfono ya está registrado." }, 409);

      const email = `usuario+${phone.digits}@alianta.mx`;
      const { data: member, error: memberError } = await admin.from("team_members").insert({
        full_name: fullName,
        role,
        phone_e164: phone.phone_e164,
        email,
        active: true,
      }).select("id,full_name,role,phone_e164,active").single();
      if (memberError || !member) return json({ error: memberError?.message ?? "No se pudo crear el usuario." }, 400);

      const activationCode = makeCode();
      const { error: inviteError } = await admin.from("team_member_invites").insert({
        team_member_id: member.id,
        activation_hash: await hashCode(activationCode),
        expires_at: expiry(),
        created_by: authData.user.id,
      });
      if (inviteError) {
        await admin.from("team_members").update({ active: false }).eq("id", member.id);
        return json({ error: "El usuario quedó bloqueado porque no se pudo generar su invitación. Reintenta desde la lista." }, 500);
      }
      return json({ member, activation_code: activationCode, expires_in_hours: 48 }, 201);
    }

    if (action === "resend_activation") {
      const id = String(body.id ?? "");
      const { data: member, error } = await admin.from("team_members")
        .select("id,active,auth_user_id,phone_e164").eq("id", id).maybeSingle();
      if (error || !member) return json({ error: "Usuario no encontrado." }, 404);
      if (!member.active || member.auth_user_id) return json({ error: "Solo se puede invitar a una cuenta activa que aún no se haya activado." }, 409);
      await admin.from("team_member_invites").update({ used_at: new Date().toISOString() })
        .eq("team_member_id", id).is("used_at", null);
      const activationCode = makeCode();
      const { error: inviteError } = await admin.from("team_member_invites").insert({
        team_member_id: id,
        activation_hash: await hashCode(activationCode),
        expires_at: expiry(),
        created_by: authData.user.id,
      });
      if (inviteError) return json({ error: inviteError.message }, 500);
      return json({ activation_code: activationCode, expires_in_hours: 48 });
    }

    if (action === "update") {
      const id = String(body.id ?? "");
      const { data: member, error } = await admin.from("team_members")
        .select("id,role,active,auth_user_id").eq("id", id).maybeSingle();
      if (error || !member) return json({ error: "Usuario no encontrado." }, 404);

      const nextRole = body.role === undefined ? member.role : String(body.role);
      const nextActive = body.active === undefined ? member.active : Boolean(body.active);
      if (!["gerencia", "contraloria", "asesor"].includes(nextRole)) return json({ error: "Rol no válido." }, 400);

      if (member.role === "gerencia" && member.active && (!nextActive || nextRole !== "gerencia")) {
        const { count } = await admin.from("team_members").select("id", { count: "exact", head: true })
          .eq("role", "gerencia").eq("active", true);
        if ((count ?? 0) <= 1) return json({ error: "No puedes desactivar o cambiar el último usuario activo de Gerencia." }, 409);
      }

      if (member.auth_user_id && (!nextActive || nextRole !== member.role)) {
        const { error: lockError } = await setProfileRole(admin, member.auth_user_id, member.id, "inactivo");
        if (lockError) return json({ error: "No se pudo bloquear temporalmente el perfil para aplicar el cambio." }, 500);
      }

      const { error: updateError } = await admin.from("team_members")
        .update({ role: nextRole, active: nextActive }).eq("id", id);
      if (updateError) return json({ error: updateError.message }, 500);

      if (member.auth_user_id && nextActive) {
        const { error: profileUpdateError } = await setProfileRole(admin, member.auth_user_id, member.id, nextRole);
        if (profileUpdateError) return json({ error: "El cambio quedó protegido: el perfil permanece bloqueado hasta completar la sincronización." }, 500);
      }
      return json({ success: true });
    }

    return json({ error: "Acción no reconocida." }, 400);
  } catch (error) {
    return json({ error: error instanceof Error ? error.message : "Solicitud inválida." }, 400);
  }
});
