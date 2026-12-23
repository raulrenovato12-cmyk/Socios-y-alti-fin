import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createClient } from "npm:@supabase/supabase-js@2";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  const json = (body: unknown, status = 200) =>
    new Response(JSON.stringify(body), { status, headers: { ...cors, "Content-Type": "application/json" } });
  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);

  try {
    const url = Deno.env.get("SUPABASE_URL");
    const anon = Deno.env.get("SUPABASE_ANON_KEY");
    const service = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    if (!url || !anon || !service) return json({ error: "Server configuration is incomplete" }, 500);

    const authHeader = req.headers.get("Authorization");
    if (!authHeader) return json({ error: "Authentication required" }, 401);
    const token = authHeader.replace(/^Bearer\s+/i, "");
    const userClient = createClient(url, anon, { global: { headers: { Authorization: authHeader } } });
    const { data: authData, error: authError } = await userClient.auth.getUser(token);
    if (authError || !authData.user) return json({ error: "Invalid session" }, 401);

    const admin = createClient(url, service);
    const { data: profile, error: profileError } = await admin.from("user_profiles")
      .select("role").eq("user_id", authData.user.id).maybeSingle();
    if (profileError || profile?.role !== "gerencia") {
      return json({ error: "Only Gerencia can import or export financial backups" }, 403);
    }

    const body = await req.json();
    const action = body?.action;
    const portfolio = body?.portfolio_id;
    if (!["alianta_nueva", "socios_mas"].includes(portfolio)) return json({ error: "Invalid portfolio_id" }, 400);
    if (!["import", "export"].includes(action)) return json({ error: "Invalid action" }, 400);

    if (action === "import") {
      const backup = body.backup;
      const fileName = String(body.file_name || "backup.json").replace(/[^a-zA-Z0-9._-]/g, "_");
      if (!backup || typeof backup !== "object" || Array.isArray(backup)) {
        return json({ error: "A JSON backup object is required" }, 400);
      }
      const data = (backup as Record<string, unknown>).data;
      if (!data || typeof data !== "object" || Array.isArray(data)) {
        return json({ error: "Unsupported backup structure: data object missing" }, 422);
      }
      const manifest: Record<string, number> = {};
      for (const [key, value] of Object.entries(data as Record<string, unknown>)) {
        if (Array.isArray(value)) manifest[key] = value.length;
      }
      const bytes = new TextEncoder().encode(JSON.stringify(backup));
      if (bytes.byteLength > 50 * 1024 * 1024) return json({ error: "Backup exceeds the 50 MB limit" }, 413);
      const path = `${portfolio}/imports/${new Date().toISOString().replace(/[:.]/g, "-")}-${crypto.randomUUID()}-${fileName}`;
      const { error: uploadError } = await admin.storage.from("alianta-private").upload(path, bytes, {
        contentType: "application/json", upsert: false,
      });
      if (uploadError) return json({ error: "Backup upload failed", detail: uploadError.message }, 500);
      const { data: job, error: jobError } = await admin.from("backup_jobs").insert({
        portfolio_id: portfolio, operation: "import", file_name: fileName,
        storage_path: path, status: "ready", manifest, created_by: authData.user.id,
      }).select("id,portfolio_id,operation,file_name,status,manifest,created_at").single();
      if (jobError) return json({ error: "Backup stored but job registration failed", detail: jobError.message }, 500);
      return json({
        message: "Backup uploaded to the review queue. No live portfolio data was overwritten.",
        job, counts: manifest,
        next_step: "Review and map the backup before a separately authorized transactional restore.",
      }, 201);
    }

    const readAll = async (table: string, column: string, value: string) => {
      const rows: Record<string, unknown>[] = [];
      const pageSize = 1000;
      for (let from = 0; ; from += pageSize) {
        const { data, error } = await admin.from(table).select("*").eq(column, value)
          .order("id", { ascending: true }).range(from, from + pageSize - 1);
        if (error) throw new Error(`Export failed for ${table}: ${error.message}`);
        rows.push(...(data ?? []));
        if (!data || data.length < pageSize) break;
      }
      return rows;
    };

    const clients = await readAll("clients", "portfolio_id", portfolio);
    const loans = await readAll("loans", "portfolio_id", portfolio);
    const loanIds = loans.map((loan) => String(loan.id));
    const installments: Record<string, unknown>[] = [];
    const pageSize = 1000;
    for (let i = 0; i < loanIds.length; i += 200) {
      const batch = loanIds.slice(i, i + 200);
      for (let from = 0; ; from += pageSize) {
        const { data, error } = await admin.from("installments").select("*")
          .in("loan_id", batch).order("due_on", { ascending: true })
          .order("id", { ascending: true }).range(from, from + pageSize - 1);
        if (error) throw new Error(`Export failed for installments: ${error.message}`);
        installments.push(...(data ?? []));
        if (!data || data.length < pageSize) break;
      }
    }

    const result: Record<string, unknown> = {
      clients,
      loans,
      installments,
      payments: await readAll("payments", "portfolio_id", portfolio),
      renewals: await readAll("renewals", "portfolio_id", portfolio),
      expenses: await readAll("expenses", "portfolio_id", portfolio),
      cash_movements: await readAll("cash_movements", "portfolio_id", portfolio),
      cash_closings: await readAll("cash_closings", "portfolio_id", portfolio),
      loan_products: await readAll("loan_products", "portfolio_id", portfolio),
    };
    const { data: sequences, error: sequenceError } = await admin.from("receipt_sequences")
      .select("*").eq("portfolio_id", portfolio);
    if (sequenceError) throw new Error(`Export failed for receipt_sequences: ${sequenceError.message}`);
    result.receipt_sequences = sequences ?? [];

    const manifest = Object.fromEntries(Object.entries(result).map(([key, value]) => [
      key, Array.isArray(value) ? value.length : 0,
    ]));
    const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(JSON.stringify(result)));
    const sha256 = Array.from(new Uint8Array(digest))
      .map((byte) => byte.toString(16).padStart(2, "0")).join("");

    return json({
      format: "ALIANTA_PORTFOLIO_BACKUP",
      version: 2,
      exportedAt: new Date().toISOString(),
      portfolio_id: portfolio,
      data: result,
      manifest,
      integrity: { algorithm: "SHA-256", sha256 },
    });
  } catch (error) {
    return json({ error: error instanceof Error ? error.message : "Unexpected error" }, 500);
  }
});
