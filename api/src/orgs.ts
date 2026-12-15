// City programs: invite links, roles, assigned courses, and the manager dashboard.

import { User } from "./auth";
import { loadQuizzes } from "./learning";
import { Env, HttpError, csvCell, inDays, now, readJson, readableCode } from "./util";

type Role = "learner" | "manager";
const ROLES: Role[] = ["learner", "manager"];
const INVITE_DAYS = 30;

interface Org {
  id: string;
  slug: string;
  name: string;
}

export async function myOrgs(env: Env, user: User) {
  const r = await env.DB.prepare(
    `SELECT o.slug, o.name, m.role FROM memberships m JOIN orgs o ON o.id = m.org_id WHERE m.user_id = ? ORDER BY o.name`,
  ).bind(user.id).all<{ slug: string; name: string; role: Role }>();
  return r.results;
}

async function orgBySlug(env: Env, slug: string): Promise<Org> {
  const o = await env.DB.prepare("SELECT id, slug, name FROM orgs WHERE slug = ?").bind(slug).first<Org>();
  if (!o) throw new HttpError(404, "No program has that name.");
  return o;
}

async function requireManager(env: Env, user: User, slug: string): Promise<Org> {
  const org = await orgBySlug(env, slug);
  const m = await env.DB.prepare("SELECT role FROM memberships WHERE org_id = ? AND user_id = ?").bind(org.id, user.id).first<{ role: Role }>();
  if (m?.role !== "manager") throw new HttpError(403, "Only program managers can do that.");
  return org;
}

async function newInvite(env: Env, org: Org, role: Role) {
  const code = readableCode(3);
  const expires = inDays(INVITE_DAYS);
  await env.DB.prepare("INSERT INTO invites (code, org_id, role, created_at, expires_at) VALUES (?, ?, ?, ?, ?)")
    .bind(code, org.id, role, now(), expires).run();
  return { code, role, expires_at: expires, url: `${env.SITE_URL}/join/?code=${code}` };
}

/** Team only (ADMIN_TOKEN): set up a city program and get the first manager invite. */
export async function adminCreateOrg(req: Request, env: Env) {
  const auth = req.headers.get("Authorization") || "";
  if (!env.ADMIN_TOKEN || env.ADMIN_TOKEN.length < 24 || !(await sameSecret(auth, `Bearer ${env.ADMIN_TOKEN}`))) {
    throw new HttpError(401, "Admin token required.");
  }
  const body = await readJson<{ slug?: string; name?: string }>(req);
  const slug = String(body.slug || "").trim().toLowerCase();
  const name = String(body.name || "").trim();
  if (!/^[a-z0-9][a-z0-9-]{1,60}$/.test(slug) || !name || name.length > 120) {
    throw new HttpError(400, "Give a slug (lowercase letters, digits, dashes) and a name.");
  }
  const org: Org = { id: crypto.randomUUID(), slug, name };
  const ins = await env.DB.prepare("INSERT INTO orgs (id, slug, name, created_at) VALUES (?, ?, ?, ?) ON CONFLICT (slug) DO NOTHING")
    .bind(org.id, slug, name, now()).run();
  if (!ins.meta.changes) throw new HttpError(409, "A program with that slug already exists.");
  return { org: { slug, name }, manager_invite: await newInvite(env, org, "manager") };
}

async function sameSecret(a: string, b: string): Promise<boolean> {
  const enc = new TextEncoder();
  const [x, y] = await Promise.all([crypto.subtle.digest("SHA-256", enc.encode(a)), crypto.subtle.digest("SHA-256", enc.encode(b))]);
  return crypto.subtle.timingSafeEqual(x, y);
}

export async function createInvite(req: Request, env: Env, user: User, slug: string) {
  const org = await requireManager(env, user, slug);
  const body = await readJson<{ role?: string }>(req);
  const role = (body.role || "learner") as Role;
  if (!ROLES.includes(role)) throw new HttpError(400, "Role must be learner or manager.");
  return newInvite(env, org, role);
}

async function liveInvite(env: Env, code: string) {
  const inv = await env.DB.prepare(
    `SELECT i.code, i.role, i.expires_at, i.revoked_at, o.id AS org_id, o.slug, o.name
     FROM invites i JOIN orgs o ON o.id = i.org_id WHERE i.code = ?`,
  ).bind(code.toUpperCase()).first<{ code: string; role: Role; expires_at: string; revoked_at: string | null; org_id: string; slug: string; name: string }>();
  if (!inv || inv.revoked_at || inv.expires_at < now()) throw new HttpError(404, "That invite link has expired. Ask your program manager for a new one.");
  return inv;
}

/** Public: who is inviting, so the join page can say it before sign-in. */
export async function describeInvite(env: Env, code: string) {
  const inv = await liveInvite(env, code);
  return { org: { slug: inv.slug, name: inv.name }, role: inv.role, expires_at: inv.expires_at };
}

export async function acceptInvite(env: Env, user: User, code: string) {
  const inv = await liveInvite(env, code);
  // Joining never lowers a manager to learner.
  await env.DB.prepare(
    `INSERT INTO memberships (org_id, user_id, role, joined_at) VALUES (?, ?, ?, ?)
     ON CONFLICT (org_id, user_id) DO UPDATE SET role = CASE WHEN memberships.role = 'manager' THEN 'manager' ELSE excluded.role END`,
  ).bind(inv.org_id, user.id, inv.role, now()).run();
  return { org: { slug: inv.slug, name: inv.name }, orgs: await myOrgs(env, user) };
}

export async function setAssignment(req: Request, env: Env, user: User, slug: string) {
  const org = await requireManager(env, user, slug);
  const body = await readJson<{ quiz_key?: string; due_on?: string | null; remove?: boolean }>(req);
  const key = String(body.quiz_key || "");
  if (body.remove) {
    await env.DB.prepare("DELETE FROM assignments WHERE org_id = ? AND quiz_key = ?").bind(org.id, key).run();
    return { ok: true };
  }
  if (!(await loadQuizzes(env))[key]) throw new HttpError(404, "That course has no quiz to assign.");
  const due = body.due_on ? String(body.due_on) : null;
  if (due && !/^\d{4}-\d{2}-\d{2}$/.test(due)) throw new HttpError(400, "Use a date like 2027-03-31.");
  await env.DB.prepare(
    `INSERT INTO assignments (org_id, quiz_key, due_on, created_at) VALUES (?, ?, ?, ?)
     ON CONFLICT (org_id, quiz_key) DO UPDATE SET due_on = excluded.due_on`,
  ).bind(org.id, key, due, now()).run();
  return { ok: true };
}

export async function removeMember(env: Env, user: User, slug: string, memberId: string) {
  const org = await requireManager(env, user, slug);
  if (memberId === user.id) throw new HttpError(400, "Managers cannot remove themselves. Ask another manager.");
  await env.DB.prepare("DELETE FROM memberships WHERE org_id = ? AND user_id = ?").bind(org.id, memberId).run();
  return { ok: true };
}

interface LogRow {
  user_id: string;
  name: string | null;
  email: string;
  role: Role;
  joined_at: string;
  quiz_key: string | null;
  score: number | null;
  passed_at: string | null;
  code: string | null;
}

async function logRows(env: Env, org: Org): Promise<LogRow[]> {
  // Best passing attempt per member and quiz, with its certificate when there is one.
  const r = await env.DB.prepare(
    `SELECT u.id AS user_id, u.name, u.email, m.role, m.joined_at, a.quiz_key, a.score, a.passed_at, c.code
     FROM memberships m JOIN users u ON u.id = m.user_id
     LEFT JOIN (SELECT user_id, quiz_key, MAX(score) AS score, MIN(at) AS passed_at FROM quiz_attempts WHERE passed = 1 GROUP BY user_id, quiz_key) a
       ON a.user_id = u.id
     LEFT JOIN certificates c ON c.user_id = u.id AND c.quiz_key = a.quiz_key AND c.revoked_at IS NULL
     WHERE m.org_id = ? ORDER BY COALESCE(u.name, u.email), a.passed_at`,
  ).bind(org.id).all<LogRow>();
  return r.results;
}

export async function dashboard(env: Env, user: User, slug: string) {
  const org = await requireManager(env, user, slug);
  const quizzes = await loadQuizzes(env).catch(() => ({}) as Record<string, { title: string; minutes: number }>);
  const rows = await logRows(env, org);
  const assignments = (await env.DB.prepare("SELECT quiz_key, due_on FROM assignments WHERE org_id = ? ORDER BY due_on IS NULL, due_on")
    .bind(org.id).all<{ quiz_key: string; due_on: string | null }>()).results
    .map((a) => ({ ...a, title: quizzes[a.quiz_key]?.title ?? a.quiz_key }));
  const members = new Map<string, { id: string; name: string | null; email: string; role: Role; joined_at: string; completed: unknown[] }>();
  for (const r of rows) {
    if (!members.has(r.user_id)) members.set(r.user_id, { id: r.user_id, name: r.name, email: r.email, role: r.role, joined_at: r.joined_at, completed: [] });
    if (r.quiz_key) {
      members.get(r.user_id)!.completed.push({
        quiz_key: r.quiz_key, title: quizzes[r.quiz_key]?.title ?? r.quiz_key, minutes: quizzes[r.quiz_key]?.minutes ?? null,
        score: r.score, passed_at: r.passed_at, certificate: r.code,
      });
    }
  }
  return { org: { slug: org.slug, name: org.name }, assignments, members: [...members.values()] };
}

/** Training log as CSV, for the MS4 annual report. */
export async function trainingLogCsv(env: Env, user: User, slug: string): Promise<Response> {
  const org = await requireManager(env, user, slug);
  const quizzes = await loadQuizzes(env).catch(() => ({}) as Record<string, { title: string; minutes: number }>);
  const lines = [["Name", "Email", "Role", "Course", "Hours", "Score", "Completed on", "Certificate", "Verify at"].join(",")];
  for (const r of await logRows(env, org)) {
    if (!r.quiz_key) continue;
    const q = quizzes[r.quiz_key];
    lines.push([
      r.name ?? "", r.email, r.role, q?.title ?? r.quiz_key, q ? (q.minutes / 60).toFixed(2) : "",
      r.score, r.passed_at?.slice(0, 10), r.code ?? "", r.code ? `${env.SITE_URL}/verify/?code=${r.code}` : "",
    ].map(csvCell).join(","));
  }
  return new Response(lines.join("\r\n") + "\r\n", {
    headers: {
      "Content-Type": "text/csv; charset=utf-8",
      "Content-Disposition": `attachment; filename="${org.slug}-training-log-${now().slice(0, 10)}.csv"`,
      "Cache-Control": "no-store",
    },
  });
}
