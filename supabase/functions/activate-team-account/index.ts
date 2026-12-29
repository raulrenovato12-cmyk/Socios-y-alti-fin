import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createClient } from "npm:@supabase/supabase-js@2";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors, "Content-Type": "application/json" } });
const normalizePhone = (value: string) => value.replace(/\D/g, "").replace(/^52/, "");
const hash = async (value: string) => {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value.trim().toUpperCase()));
  return Array.from(new Uint8Array(digest)).map(b => b.toString(16).padStart(2, "0")).join("");
};

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);
  try {
    const body = await req.json();
    const phone = normalizePhone(String(body.phone ?? ""));
    const activationCode = String(body.activation_code ?? "");
    const password = String(body.password ?? "");
    if (phone.length !== 10 || !activationCode) return json({ error: "Número o código de activación incorrecto." }, 401);
    if (password.length < 12) return json({ error: "La contraseña debe tener al menos 12 caracteres." }, 400);

    const admin = createClient(
      Deno.env.get("SUPABASE_URL")!,
      Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!,
      { auth: { autoRefreshToken: false, persistSession: false } },
    );
    const { data: member, error: memberError } = await admin.from("team_members")
      .select("id,full_name,role,active,auth_user_id,phone_e164,email")
      .eq("phone_e164", `+52${phone}`).maybeSingle();
    if (memberError || !member) return json({ error: "Número o código de activación incorrecto." }, 401);
    if (!member.active) return json({ error: "El usuario no está habilitado en ALIANTA." }, 403);
    if (member.auth_user_id) return json({ error: "Esta cuenta ya fue activada. Inicia sesión." }, 409);

    const now = new Date().toISOString();
    const { data: invite } = await admin.from("team_member_invites")
      .select("id,activation_hash,attempt_count,expires_at")
      .eq("team_member_id", member.id)
      .is("used_at", null)
      .is("locked_at", null)
      .gt("expires_at", now)
      .order("created_at", { ascending: false })
      .limit(1)
      .maybeSingle();
    if (!invite) return json({ error: "No hay una invitación vigente. Solicita a Gerencia un nuevo código." }, 401);

    const submittedHash = await hash(activationCode);
    if (submittedHash !== invite.activation_hash) {
      const attempts = Number(invite.attempt_count ?? 0) + 1;
      const update: Record<string, unknown> = { attempt_count: attempts };
      if (attempts >= 5) {
        update.locked_at = now;
        update.used_at = now;
      }
      await admin.from("team_member_invites").update(update).eq("id", invite.id);
      return json({
        error: attempts >= 5
          ? "La invitación quedó bloqueada por demasiados intentos. Solicita un nuevo código a Gerencia."
          : "Número o código de activación incorrecto.",
      }, 401);
    }

    const email = member.email || `usuario+${phone}@alianta.mx`;
    const { data: created, error: createError } = await admin.auth.admin.createUser({
      email,
      password,
      email_confirm: true,
      user_metadata: { full_name: member.full_name, phone: member.phone_e164 },
    });
    if (createError || !created.user) return json({ error: createError?.message ?? "No se pudo crear la cuenta." }, 400);

    const { data: linked, error: linkError } = await admin.from("team_members")
      .update({ auth_user_id: created.user.id, email })
      .eq("id", member.id).is("auth_user_id", null)
      .select("id").maybeSingle();
    if (linkError || !linked) {
      await admin.from("team_members").update({ active: false }).eq("id", member.id);
      return json({ error: "La cuenta requiere revisión de Gerencia antes de poder iniciar sesión." }, 409);
    }

    const { error: profileError } = await admin.from("user_profiles").insert({
      user_id: created.user.id,
      team_member_id: member.id,
      role: member.role,
    });
    if (profileError) {
      await admin.from("team_members").update({ active: false }).eq("id", member.id);
      return json({ error: "La cuenta quedó bloqueada para revisión porque no se pudo crear el perfil de acceso." }, 500);
    }

    await admin.from("team_member_invites").update({ used_at: now }).eq("id", invite.id);
    return json({ success: true, message: "Cuenta activada. Ya puedes iniciar sesión con tu teléfono y contraseña." }, 201);
  } catch {
    return json({ error: "Solicitud inválida." }, 400);
  }
});
