// Email sign-in with one-time links, and cookie sessions.
//
// The link in the email opens a small confirm page; only pressing its button signs in. Mail scanners that
// open every link therefore cannot use up the token, and nobody is signed in just by a link being fetched.

import { Env, HttpError, escapeHtml, inDays, inMinutes, normalizeEmail, now, randomToken, readJson, safePath, sha256 } from "./util";

export const COOKIE = "oa_session";
const TOKEN_MINUTES = 15;
const SESSION_DAYS = 30;
const MAX_LINKS_PER_HOUR = 5;

export interface User {
  id: string;
  email: string;
  name: string | null;
}

export async function requestLink(req: Request, env: Env): Promise<{ ok: true }> {
  const body = await readJson(req);
  const email = normalizeEmail(body.email);
  if (!email) throw new HttpError(400, "Enter a valid email address.");
  const next = safePath(body.next);

  const hourAgo = new Date(Date.now() - 3600_000).toISOString();
  const recent = await env.DB.prepare("SELECT COUNT(*) AS n FROM login_tokens WHERE email = ? AND created_at > ?")
    .bind(email, hourAgo).first<{ n: number }>();
  if ((recent?.n ?? 0) >= MAX_LINKS_PER_HOUR) {
    throw new HttpError(429, "Too many sign-in links for this address. Wait an hour, then try again.");
  }

  const token = randomToken();
  await env.DB.prepare("INSERT INTO login_tokens (token_hash, email, next_path, created_at, expires_at) VALUES (?, ?, ?, ?, ?)")
    .bind(await sha256(token), email, next, now(), inMinutes(TOKEN_MINUTES)).run();
  // Tidy up old links now and then.
  await env.DB.prepare("DELETE FROM login_tokens WHERE expires_at < ?").bind(inDays(-1)).run();

  const link = `${env.API_URL}/auth/verify?t=${encodeURIComponent(token)}`;
  await env.EMAIL.send({
    from: { email: env.EMAIL_FROM, name: env.EMAIL_FROM_NAME },
    to: email,
    subject: "Your Outfall Academy sign-in link",
    text: `Use this link to sign in to Outfall Academy. It works once and expires in ${TOKEN_MINUTES} minutes.\n\n${link}\n\n` +
      "If you did not ask to sign in, you can ignore this email. Nobody can sign in without this link.",
    html: signInEmailHtml(link),
  });
  return { ok: true };
}

function signInEmailHtml(link: string): string {
  const l = escapeHtml(link);
  return `<div style="font-family:system-ui,sans-serif;max-width:520px;margin:auto;color:#13294B">
<h1 style="font-size:22px">Sign in to Outfall Academy</h1>
<p>Press the button to sign in. The link works once and expires in ${TOKEN_MINUTES} minutes.</p>
<p><a href="${l}" style="display:inline-block;background:#13294B;color:#fff;padding:12px 20px;border-radius:999px;text-decoration:none;font-weight:600">Sign in</a></p>
<p style="font-size:13px;color:#4a5a70">If the button does not work, paste this address into your browser:<br>${l}</p>
<p style="font-size:13px;color:#4a5a70">If you did not ask to sign in, ignore this email. Nobody can sign in without this link.</p></div>`;
}

/** GET /auth/verify?t=...: a confirm page. Nothing is used up here. */
export function confirmPage(req: Request, env: Env): Response {
  const t = new URL(req.url).searchParams.get("t") || "";
  return htmlPage(env, "Sign in to Outfall Academy", `<h1>Sign in to Outfall Academy</h1>
<p>Press the button to finish signing in on this device.</p>
<form method="post" action="/auth/verify"><input type="hidden" name="t" value="${escapeHtml(t)}">
<button type="submit">Sign in</button></form>`);
}

/** POST /auth/verify: use the token, start a session, go back to the site. */
export async function verify(req: Request, env: Env): Promise<Response> {
  const form = await req.formData().catch(() => null);
  const token = String(form?.get("t") || "");
  const row = token
    ? await env.DB.prepare("SELECT email, next_path, expires_at, used_at FROM login_tokens WHERE token_hash = ?")
        .bind(await sha256(token)).first<{ email: string; next_path: string; expires_at: string; used_at: string | null }>()
    : null;
  if (!row || row.used_at || row.expires_at < now()) {
    return htmlPage(env, "Link expired", `<h1>That sign-in link has expired</h1>
<p>Links work once and only for ${TOKEN_MINUTES} minutes. Ask for a new one.</p>
<p><a href="${escapeHtml(env.SITE_URL)}/account/">Get a new sign-in link</a></p>`, 400);
  }
  // Mark used first, and only if nobody else got there first.
  const used = await env.DB.prepare("UPDATE login_tokens SET used_at = ? WHERE token_hash = ? AND used_at IS NULL")
    .bind(now(), await sha256(token)).run();
  if (!used.meta.changes) return htmlPage(env, "Link used", "<h1>That link was already used</h1>", 400);

  let user = await env.DB.prepare("SELECT id FROM users WHERE email = ?").bind(row.email).first<{ id: string }>();
  if (!user) {
    user = { id: crypto.randomUUID() };
    await env.DB.prepare("INSERT INTO users (id, email, created_at) VALUES (?, ?, ?)").bind(user.id, row.email, now()).run();
  }
  const sid = randomToken();
  await env.DB.prepare("INSERT INTO sessions (id_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)")
    .bind(await sha256(sid), user.id, now(), inDays(SESSION_DAYS)).run();

  const dest = new URL(row.next_path, env.SITE_URL);
  dest.searchParams.set("signed_in", "1");
  return new Response(null, {
    status: 303,
    headers: { Location: dest.toString(), "Set-Cookie": sessionCookie(sid, SESSION_DAYS * 86400), "Cache-Control": "no-store" },
  });
}

export function sessionCookie(value: string, maxAge: number): string {
  return `${COOKIE}=${value}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${maxAge}`;
}

function readCookie(req: Request): string | null {
  const raw = req.headers.get("Cookie") || "";
  for (const part of raw.split(";")) {
    const [k, ...v] = part.trim().split("=");
    if (k === COOKIE) return v.join("=") || null;
  }
  return null;
}

export async function currentUser(req: Request, env: Env): Promise<User | null> {
  const sid = readCookie(req);
  if (!sid) return null;
  return await env.DB.prepare(
    `SELECT u.id, u.email, u.name FROM sessions s JOIN users u ON u.id = s.user_id
     WHERE s.id_hash = ? AND s.expires_at > ?`).bind(await sha256(sid), now()).first<User>();
}

export async function requireUser(req: Request, env: Env): Promise<User> {
  const u = await currentUser(req, env);
  if (!u) throw new HttpError(401, "Sign in first.");
  return u;
}

export async function signOut(req: Request, env: Env): Promise<string> {
  const sid = readCookie(req);
  if (sid) await env.DB.prepare("DELETE FROM sessions WHERE id_hash = ?").bind(await sha256(sid)).run();
  return sessionCookie("", 0);
}

export function htmlPage(env: Env, title: string, body: string, status = 200): Response {
  const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>${escapeHtml(title)}</title><style>
body{font-family:system-ui,sans-serif;background:#F2FAFD;color:#13294B;display:grid;place-items:center;min-height:100vh;margin:0}
main{background:#fff;border-radius:20px;padding:36px 40px;max-width:440px;box-shadow:0 6px 0 #8FD3FF}
h1{font-size:24px;margin:0 0 12px}button{font:inherit;font-weight:600;background:#13294B;color:#fff;border:0;border-radius:999px;padding:12px 26px;cursor:pointer;margin-top:12px}
button:focus-visible,a:focus-visible{outline:3px solid #FFC845;outline-offset:3px}a{color:#1B7F5A}</style></head>
<body><main>${body}</main></body></html>`;
  return new Response(html, {
    status,
    headers: {
      "Content-Type": "text/html; charset=utf-8",
      "Cache-Control": "no-store",
      "Content-Security-Policy": `default-src 'none'; style-src 'unsafe-inline'; form-action 'self' ${new URL(env.SITE_URL).origin}; frame-ancestors 'none'`,
      "Referrer-Policy": "no-referrer",
    },
  });
}
