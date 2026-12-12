import { createClient } from "npm:@supabase/supabase-js@2";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Content-Type": "application/json",
};

function json(status: number, body: Record<string, unknown>) {
  return new Response(JSON.stringify(body), { status, headers: cors });
}
async function hash(value: string) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
  return [...new Uint8Array(digest)].map(x => x.toString(16).padStart(2, "0")).join("");
}
function makeCode() {
  const bytes = crypto.getRandomValues(new Uint32Array(1));
  return String(bytes[0] % 100_000_000).padStart(8, "0");
}

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return json(405, { error: "Method not allowed" });

  const url = Deno.env.get("SUPABASE_URL");
  const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  const authHeader = req.headers.get("Authorization") ?? "";
  const token = authHeader.startsWith("Bearer ") ? authHeader.slice(7) : "";
  if (!url || !serviceKey || !token) return json(401, { error: "Unauthorized" });

  const admin = createClient(url, serviceKey, {
    auth: { autoRefreshToken: false, persistSession: false },
  });
  const { data: authData, error: authError } = await admin.auth.getUser(token);
  const user = authData?.user;
  if (authError || !user || user.is_anonymous !== true) {
    return json(401, { error: "A valid anonymous FORMA session is required." });
  }

  let body: { action?: string; code?: string };
  try { body = await req.json(); } catch { return json(400, { error: "Invalid JSON" }); }

  if (body.action === "initialize") {
    const { data: existing, error: existingError } = await admin
      .from("forma_cloud_members").select("group_id,role").eq("user_id", user.id).maybeSingle();
    if (existingError) return json(500, { error: "Could not read FORMA membership." });
    if (existing) return json(200, { paired: true, role: existing.role });
    const { data: group, error: groupError } = await admin
      .from("forma_cloud_groups").insert({ created_by: user.id }).select("id").single();
    if (groupError || !group) return json(500, { error: "Could not create FORMA account." });
    const { error: insertError } = await admin.from("forma_cloud_members")
      .insert({ group_id: group.id, user_id: user.id, role: "owner" });
    if (insertError) return json(500, { error: "Could not create FORMA membership." });
    return json(200, { paired: true, role: "owner" });
  }

  if (body.action === "create") {
    let { data: member, error: memberError } = await admin
      .from("forma_cloud_members").select("group_id,role").eq("user_id", user.id).maybeSingle();
    if (memberError) return json(500, { error: "Could not read FORMA membership." });
    if (!member) {
      const { data: group, error: groupError } = await admin
        .from("forma_cloud_groups").insert({ created_by: user.id }).select("id").single();
      if (groupError || !group) return json(500, { error: "Could not create FORMA account." });
      const { error: insertError } = await admin.from("forma_cloud_members")
        .insert({ group_id: group.id, user_id: user.id, role: "owner" });
      if (insertError) return json(500, { error: "Could not create FORMA membership." });
      member = { group_id: group.id, role: "owner" };
    }
    const code = makeCode();
    const { error: codeError } = await admin.from("forma_pair_codes").insert({
      group_id: member.group_id,
      code_hash: await hash(code),
      created_by: user.id,
      expires_at: new Date(Date.now() + 10 * 60 * 1000).toISOString(),
    });
    if (codeError) return json(500, { error: "Could not create pairing code." });
    return json(200, { code, expires_in: 600, role: member.role });
  }

  if (body.action === "join") {
    const code = (body.code ?? "").trim();
    if (!/^\d{8}$/.test(code)) return json(400, { error: "Enter the 8-digit pairing code." });
    const { data: existing } = await admin.from("forma_cloud_members")
      .select("group_id,role").eq("user_id", user.id).maybeSingle();
    const { data: pairing, error: lookupError } = await admin.from("forma_pair_codes")
      .select("id,group_id,expires_at,used_at,attempts")
      .eq("code_hash", await hash(code)).maybeSingle();
    if (lookupError || !pairing || pairing.used_at || pairing.attempts >= 5 ||
        new Date(pairing.expires_at).getTime() <= Date.now()) {
      return json(400, { error: "Code is invalid, expired or already used." });
    }
    if (existing && existing.group_id !== pairing.group_id) {
      return json(409, { error: "This device is already paired to another FORMA account. Disconnect it first." });
    }
    const { data: claimed, error: claimError } = await admin.from("forma_pair_codes")
      .update({ used_at: new Date().toISOString(), attempts: pairing.attempts + 1 })
      .eq("id", pairing.id).is("used_at", null).gt("expires_at", new Date().toISOString())
      .select("id").maybeSingle();
    if (claimError || !claimed) return json(409, { error: "This code has just been used or expired." });
    if (!existing) {
      const { error: joinError } = await admin.from("forma_cloud_members")
        .insert({ group_id: pairing.group_id, user_id: user.id, role: "member" });
      if (joinError) return json(409, { error: "Could not join this FORMA account." });
    }
    return json(200, { paired: true, role: existing?.role ?? "member" });
  }

  return json(400, { error: "Unknown action." });
});
