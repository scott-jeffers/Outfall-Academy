// Outfall Academy API (api.outfallacademy.org). Routes:
//
//   POST /auth/request            {email, next}          email a one-time sign-in link
//   GET  /auth/verify?t=          confirm page; POST /auth/verify uses the link and sets the session cookie
//   POST /auth/signout
//   GET  /me                      account, programs; PATCH /me {name}; DELETE /me removes the account
//   GET  /progress                POST /progress {lessons}: merge lessons read in the browser
//   POST /quiz-attempts           {quiz_key, answers}: graded here; a pass issues a certificate when a name is set
//   GET  /certificates            mine; POST /certificates claims any not yet issued
//   GET  /certificates/:code      public verify data (no email)
//   GET  /invites/:code           public; POST /invites/:code/accept
//   GET  /orgs/:slug/dashboard    managers; GET /orgs/:slug/training-log.csv
//   POST /orgs/:slug/invites      {role}; POST /orgs/:slug/assignments {quiz_key, due_on|remove}
//   DELETE /orgs/:slug/members/:id
//   POST /admin/orgs              team only, Bearer ADMIN_TOKEN

import { confirmPage, currentUser, requestLink, requireUser, signOut, verify } from "./auth";
import { claimCertificates, getProgress, listCertificates, mergeProgress, publicCertificate, submitAttempt } from "./learning";
import { acceptInvite, adminCreateOrg, createInvite, dashboard, describeInvite, myOrgs, removeMember, setAssignment, trainingLogCsv } from "./orgs";
import { Env, HttpError, corsHeaders, json, readJson, siteOrigins } from "./util";

export type { Env };

const OPEN_PATHS = [/^\/certificates\/[A-Za-z0-9-]+$/, /^\/health$/];

export default {
  async fetch(req: Request, env: Env): Promise<Response> {
    const url = new URL(req.url);
    const path = url.pathname.replace(/\/+$/, "") || "/";
    const open = req.method === "GET" && OPEN_PATHS.some((r) => r.test(path));
    const cors = corsHeaders(req, env, open);

    if (req.method === "OPTIONS") {
      cors.set("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE");
      cors.set("Access-Control-Allow-Headers", "Content-Type");
      cors.set("Access-Control-Max-Age", "86400");
      return new Response(null, { status: 204, headers: cors });
    }

    try {
      checkOrigin(req, env, path);
      const res = await route(req, env, path);
      cors.forEach((v, k) => res.headers.set(k, v));
      return res;
    } catch (err) {
      if (err instanceof HttpError) return json({ error: err.message }, { status: err.status }, cors);
      console.error(err);
      return json({ error: "Something went wrong on our side. Try again in a minute." }, { status: 500 }, cors);
    }
  },
} satisfies ExportedHandler<Env>;

/** Anything that changes data must come from the academy site (or the API's own sign-in page). */
function checkOrigin(req: Request, env: Env, path: string) {
  if (req.method === "GET" || req.method === "HEAD") return;
  if (path === "/admin/orgs") return; // bearer token, called from a terminal
  // The sign-in confirm form: the one-time token is the protection, and with no-referrer some browsers send "Origin: null".
  if (path === "/auth/verify") return;
  const origin = req.headers.get("Origin");
  const allowed = [...siteOrigins(env), new URL(env.API_URL).origin];
  if (!origin || !allowed.includes(origin)) throw new HttpError(403, "Requests must come from the academy site.");
}

async function route(req: Request, env: Env, path: string): Promise<Response> {
  const m = req.method;
  const seg = path.split("/").filter(Boolean).map(decodeURIComponent);

  if (path === "/health") return json({ ok: true });
  if (path === "/auth/request" && m === "POST") return json(await requestLink(req, env));
  if (path === "/auth/verify" && m === "GET") return confirmPage(req, env);
  if (path === "/auth/verify" && m === "POST") return verify(req, env);
  if (path === "/auth/signout" && m === "POST") {
    return json({ ok: true }, { headers: { "Set-Cookie": await signOut(req, env) } });
  }

  if (path === "/me") {
    if (m === "GET") {
      const u = await currentUser(req, env);
      if (!u) return json({ user: null });
      return json({ user: { email: u.email, name: u.name }, orgs: await myOrgs(env, u) });
    }
    const u = await requireUser(req, env);
    if (m === "PATCH") {
      const body = await readJson<{ name?: unknown }>(req);
      const name = typeof body.name === "string" ? body.name.replace(/\s+/g, " ").trim() : "";
      if (name.length > 120) throw new HttpError(400, "Keep the name under 120 characters.");
      await env.DB.prepare("UPDATE users SET name = ? WHERE id = ?").bind(name || null, u.id).run();
      return json({ user: { email: u.email, name: name || null } });
    }
    if (m === "DELETE") {
      // Certificates go too, so their verify links stop working. The page warns about this first.
      await env.DB.prepare("DELETE FROM users WHERE id = ?").bind(u.id).run();
      return json({ ok: true }, { headers: { "Set-Cookie": await signOut(req, env) } });
    }
  }

  if (path === "/progress") {
    const u = await requireUser(req, env);
    if (m === "GET") return json(await getProgress(env, u));
    if (m === "POST") return json(await mergeProgress(req, env, u));
  }
  if (path === "/quiz-attempts" && m === "POST") return json(await submitAttempt(req, env, await requireUser(req, env)));

  if (seg[0] === "certificates") {
    if (seg.length === 1 && m === "GET") return json(await listCertificates(env, await requireUser(req, env)));
    if (seg.length === 1 && m === "POST") return json(await claimCertificates(env, await requireUser(req, env)));
    if (seg.length === 2 && m === "GET") return json(await publicCertificate(env, seg[1]));
  }

  if (seg[0] === "invites" && seg[1]) {
    if (seg.length === 2 && m === "GET") return json(await describeInvite(env, seg[1]));
    if (seg.length === 3 && seg[2] === "accept" && m === "POST") return json(await acceptInvite(env, await requireUser(req, env), seg[1]));
  }

  if (seg[0] === "orgs" && seg[1]) {
    const u = await requireUser(req, env);
    const slug = seg[1];
    if (seg[2] === "dashboard" && m === "GET") return json(await dashboard(env, u, slug));
    if (seg[2] === "training-log.csv" && m === "GET") return trainingLogCsv(env, u, slug);
    if (seg[2] === "invites" && m === "POST") return json(await createInvite(req, env, u, slug));
    if (seg[2] === "assignments" && m === "POST") return json(await setAssignment(req, env, u, slug));
    if (seg[2] === "members" && seg[3] && m === "DELETE") return json(await removeMember(env, u, slug, seg[3]));
  }

  if (path === "/admin/orgs" && m === "POST") return json(await adminCreateOrg(req, env));

  throw new HttpError(404, "Not found.");
}
