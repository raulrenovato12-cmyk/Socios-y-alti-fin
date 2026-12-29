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

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);
  try {
    const authHeader = req.headers.get("Authorization") ?? "";
    if (!authHeader.startsWith("Bearer ")) return json({ error: "Sesión requerida." }, 401);
    const userClient = createClient(
      Deno.env.get("SUPABASE_URL")!,
      Deno.env.get("SUPABASE_ANON_KEY")!,
      { global: { headers: { Authorization: authHeader } }, auth: { autoRefreshToken: false, persistSession: false } },
    );
    const { data: authData, error: authError } = await userClient.auth.getUser();
    if (authError || !authData.user) return json({ error: "Sesión inválida." }, 401);

    const body = await req.json();
    const action = String(body.action ?? "");
    if (action === "list") {
      const { data, error } = await userClient.rpc("manage_team_members", { p_action: "list" });
      if (error) return json({ error: error.message }, 403);
      return json(data ?? { members: [] });
    }

    if (action === "create") {
      const fullName = String(body.full_name ?? "").trim();
      const phone = normalizePhone(String(body.phone ?? ""));
      const role = String(body.role ?? "asesor");
      if (fullName.length < 3 || fullName.length > 100) return json({ error: "Captura un nombre de al menos 3 caracteres." }, 400);
      if (!phone) return json({ error: "Captura un teléfono mexicano de 10 dígitos." }, 400);
      if (!["gerencia", "contraloria", "asesor", "cobranza"].includes(role)) return json({ error: "Rol no válido." }, 400);
      const activationCode = makeCode();
      const { data, error } = await userClient.rpc("manage_team_members", {
        p_action: "create",
        p_full_name: fullName,
        p_phone_e164: phone.phone_e164,
        p_role: role,
        p_activation_hash: await hashCode(activationCode),
        p_expires_at: expiry(),
      });
      if (error) return json({ error: error.message }, 400);
      return json({ ...data, activation_code: activationCode, expires_in_hours: 48 }, 201);
    }

    if (action === "resend_activation") {
      const id = String(body.id ?? "");
      const activationCode = makeCode();
      const { data, error } = await userClient.rpc("manage_team_members", {
        p_action: "resend_activation",
        p_member_id: id,
        p_activation_hash: await hashCode(activationCode),
        p_expires_at: expiry(),
      });
      if (error) return json({ error: error.message }, 400);
      return json({ ...data, activation_code: activationCode, expires_in_hours: 48 });
    }

    if (action === "update") {
      const id = String(body.id ?? "");
      const { data, error } = await userClient.rpc("manage_team_members", {
        p_action: "update",
        p_member_id: id,
        p_role: body.role ?? null,
        p_active: typeof body.active === "boolean" ? body.active : null,
      });
      if (error) return json({ error: error.message }, 400);
      return json(data ?? { success: true });
    }

    return json({ error: "Acción no reconocida." }, 400);
  } catch (error) {
    return json({ error: error instanceof Error ? error.message : "Solicitud inválida." }, 400);
  }
});
