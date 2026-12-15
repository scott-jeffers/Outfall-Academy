// Small helpers shared by the routes: ids, hashing, time, JSON and CORS.

export interface Env {
  DB: D1Database;
  EMAIL: SendEmail;
  SITE_URL: string;
  API_URL: string;
  EMAIL_FROM: string;
  EMAIL_FROM_NAME: string;
  /** Extra site origins allowed to call the API with cookies, comma separated (local previews). */
  EXTRA_ORIGINS?: string;
  /** Where the site publishes quiz keys. Defaults to SITE_URL + "/data/quizzes.json". */
  QUIZZES_URL?: string;
  /** Tests only: the quizzes file inline, so no network is needed. */
  QUIZZES_JSON?: string;
  ADMIN_TOKEN?: string;
}

export class HttpError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

const enc = new TextEncoder();

/** URL-safe random token with `bytes` bytes of entropy. */
export function randomToken(bytes = 32): string {
  const b = crypto.getRandomValues(new Uint8Array(bytes));
  return btoa(String.fromCharCode(...b)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

/** Readable code from an alphabet without look-alike characters (no 0/O, 1/I/L). */
const CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ";
export function readableCode(groups: number, size = 4): string {
  const out: string[] = [];
  for (let g = 0; g < groups; g++) {
    const b = crypto.getRandomValues(new Uint8Array(size));
    out.push(Array.from(b, (x) => CODE_ALPHABET[x % CODE_ALPHABET.length]).join(""));
  }
  return out.join("-");
}

export async function sha256(text: string): Promise<string> {
  const d = await crypto.subtle.digest("SHA-256", enc.encode(text));
  return Array.from(new Uint8Array(d), (x) => x.toString(16).padStart(2, "0")).join("");
}

export const now = () => new Date().toISOString();
export const inMinutes = (m: number) => new Date(Date.now() + m * 60_000).toISOString();
export const inDays = (d: number) => inMinutes(d * 24 * 60);

export function normalizeEmail(raw: unknown): string | null {
  if (typeof raw !== "string") return null;
  const e = raw.trim().toLowerCase();
  if (e.length > 254 || !/^[^\s@<>()",;]+@[^\s@<>()",;]+\.[a-z]{2,}$/.test(e)) return null;
  return e;
}

/** Only same-site paths may be used as a place to land after sign-in. */
export function safePath(raw: unknown, fallback = "/account/"): string {
  if (typeof raw !== "string" || !raw.startsWith("/") || raw.startsWith("//") || raw.includes("\\")) return fallback;
  return raw.length > 300 ? fallback : raw;
}

export function siteOrigins(env: Env): string[] {
  const extra = (env.EXTRA_ORIGINS || "").split(",").map((s) => s.trim()).filter(Boolean);
  return [new URL(env.SITE_URL).origin, ...extra];
}

export function corsHeaders(req: Request, env: Env, open = false): Headers {
  const h = new Headers();
  const origin = req.headers.get("Origin");
  if (open) {
    h.set("Access-Control-Allow-Origin", "*");
  } else if (origin && siteOrigins(env).includes(origin)) {
    h.set("Access-Control-Allow-Origin", origin);
    h.set("Access-Control-Allow-Credentials", "true");
    h.set("Vary", "Origin");
  }
  return h;
}

export function json(data: unknown, init: ResponseInit = {}, extra?: Headers): Response {
  const h = new Headers(init.headers);
  h.set("Content-Type", "application/json; charset=utf-8");
  h.set("Cache-Control", "no-store");
  extra?.forEach((v, k) => h.set(k, v));
  return new Response(JSON.stringify(data), { ...init, headers: h });
}

export async function readJson<T = Record<string, unknown>>(req: Request): Promise<T> {
  const len = Number(req.headers.get("Content-Length") || 0);
  if (len > 200_000) throw new HttpError(413, "Request too large.");
  try {
    const body = await req.json();
    if (!body || typeof body !== "object") throw new Error();
    return body as T;
  } catch {
    throw new HttpError(400, "Send a JSON object.");
  }
}

export function escapeHtml(s: string): string {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);
}

export function csvCell(v: unknown): string {
  let s = v == null ? "" : String(v);
  // Stop spreadsheet apps from running a cell as a formula.
  if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
  return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}
