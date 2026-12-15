import { env } from "cloudflare:workers";
import { beforeEach, describe, expect, it } from "vitest";
import worker from "../src/index";
import { grade } from "../src/learning";
import { csvCell, safePath } from "../src/util";

const SITE = "https://outfallacademy.org";
const QUIZZES = {
  "epa-cgp-inspector-prep/base": { title: "EPA CGP inspector prep", minutes: 90, pass: 80, status: "draft", answers: [[0], [1, 2], [3], [0], [2]] },
  "cesswi-prep/base": { title: "CESSWI prep", minutes: 120, pass: 70, status: "approved", answers: [[1], [0]] },
};

let outbox: { to: string; text: string }[] = [];
const testEnv = () => ({
  ...env,
  QUIZZES_JSON: JSON.stringify(QUIZZES),
  EMAIL: { send: async (m: { to: string; text: string }) => { outbox.push(m); return { messageId: "x" }; } },
}) as unknown as typeof env;

async function call(path: string, init: RequestInit & { cookie?: string; origin?: string | null } = {}) {
  const headers = new Headers(init.headers);
  if (init.cookie) headers.set("Cookie", init.cookie);
  if (init.origin !== null) headers.set("Origin", init.origin ?? SITE);
  if (init.body && typeof init.body === "string") headers.set("Content-Type", "application/json");
  return worker.fetch(new Request(`https://api.outfallacademy.org${path}`, { ...init, headers }), testEnv());
}
const post = (path: string, body: unknown, cookie?: string) => call(path, { method: "POST", body: JSON.stringify(body), cookie });

/** Sign in through the real flow: request a link, read the email, press the confirm button. */
async function signIn(email: string, next = "/account/"): Promise<string> {
  outbox = [];
  expect((await post("/auth/request", { email, next })).status).toBe(200);
  const token = new URL(outbox[0].text.match(/https:\/\/\S+/)![0]).searchParams.get("t")!;
  const form = new FormData();
  form.set("t", token);
  const res = await call("/auth/verify", { method: "POST", body: form, origin: "null" });
  expect(res.status).toBe(303);
  return res.headers.get("Set-Cookie")!.split(";")[0];
}

beforeEach(() => { outbox = []; });

describe("sign-in", () => {
  it("emails a link, and the GET page does not use it up", async () => {
    await post("/auth/request", { email: "  Pat@Example.GOV " });
    expect(outbox).toHaveLength(1);
    expect(outbox[0].to).toBe("pat@example.gov");
    const link = outbox[0].text.match(/https:\/\/\S+/)![0];
    const page = await worker.fetch(new Request(link), testEnv());
    expect(page.status).toBe(200);
    expect(await page.text()).toContain('method="post"');
    const row = await env.DB.prepare("SELECT used_at FROM login_tokens WHERE email = ?").bind("pat@example.gov").first();
    expect(row!.used_at).toBeNull();
  });

  it("signs in once, redirects to the site, and refuses a second use", async () => {
    outbox = [];
    await post("/auth/request", { email: "rosa@example.gov", next: "/courses/cesswi-prep/" });
    const token = new URL(outbox[0].text.match(/https:\/\/\S+/)![0]).searchParams.get("t")!;
    const form = () => { const f = new FormData(); f.set("t", token); return f; };
    const ok = await call("/auth/verify", { method: "POST", body: form() });
    expect(ok.status).toBe(303);
    expect(ok.headers.get("Location")).toBe(`${SITE}/courses/cesswi-prep/?signed_in=1`);
    const cookie = ok.headers.get("Set-Cookie")!;
    expect(cookie).toMatch(/HttpOnly/);
    expect(cookie).toMatch(/Secure/);
    expect(cookie).toMatch(/SameSite=Lax/);
    const again = await call("/auth/verify", { method: "POST", body: form() });
    expect(again.status).toBe(400);
  });

  it("never stores the token or session id in plain text", async () => {
    const cookie = await signIn("dev@example.gov");
    const sid = cookie.split("=")[1];
    const s = await env.DB.prepare("SELECT COUNT(*) AS n FROM sessions WHERE id_hash = ?").bind(sid).first<{ n: number }>();
    expect(s!.n).toBe(0);
  });

  it("refuses off-site redirects and bad email", async () => {
    expect(safePath("//evil.example/x")).toBe("/account/");
    expect(safePath("https://evil.example")).toBe("/account/");
    expect(safePath("/courses/")).toBe("/courses/");
    expect((await post("/auth/request", { email: "not-an-email" })).status).toBe(400);
  });

  it("rate-limits links per address", async () => {
    for (let i = 0; i < 5; i++) expect((await post("/auth/request", { email: "jo@example.com" })).status).toBe(200);
    expect((await post("/auth/request", { email: "jo@example.com" })).status).toBe(429);
  });

  it("rejects changes from other sites", async () => {
    const res = await call("/auth/request", { method: "POST", body: JSON.stringify({ email: "a@b.org" }), origin: "https://evil.example" });
    expect(res.status).toBe(403);
    expect(outbox).toHaveLength(0);
  });

  it("allows the site origin with credentials, nobody else", async () => {
    const pre = await call("/me", { method: "OPTIONS" });
    expect(pre.headers.get("Access-Control-Allow-Origin")).toBe(SITE);
    expect(pre.headers.get("Access-Control-Allow-Credentials")).toBe("true");
    const other = await call("/me", { method: "OPTIONS", origin: "https://evil.example" });
    expect(other.headers.get("Access-Control-Allow-Origin")).toBeNull();
  });

  it("signs out", async () => {
    const cookie = await signIn("marcus@example.gov");
    expect(((await (await call("/me", { cookie })).json()) as any).user.email).toBe("marcus@example.gov");
    await call("/auth/signout", { method: "POST", cookie });
    expect(((await (await call("/me", { cookie })).json()) as any).user).toBeNull();
  });
});

describe("progress and certificates", () => {
  it("merges guest lessons, keeping the earliest date and skipping junk keys", async () => {
    const cookie = await signIn("learner@example.gov");
    await post("/progress", { lessons: { "cesswi-prep/base/intro": "2026-12-01T10:00:00Z", "../etc": "x" } }, cookie);
    const r = (await (await post("/progress", { lessons: { "cesswi-prep/base/intro": "2026-12-05T10:00:00Z" } }, cookie)).json()) as any;
    expect(Object.keys(r.lessons)).toEqual(["cesswi-prep/base/intro"]);
    expect(r.lessons["cesswi-prep/base/intro"]).toBe("2026-12-01T10:00:00.000Z");
  });

  it("grades on the server, including choose-all questions", () => {
    const q = QUIZZES["epa-cgp-inspector-prep/base"];
    expect(grade(q, [[0], [2, 1], [3], [0], [2]]).score).toBe(100);
    expect(grade(q, [[0], [1], [3], [0], [2]]).score).toBe(80);
    expect(() => grade(q, [[0]])).toThrow();
  });

  it("asks for a name before issuing, then issues one certificate per course", async () => {
    const cookie = await signIn("cert@example.gov");
    const first = (await (await post("/quiz-attempts", { quiz_key: "cesswi-prep/base", answers: [[1], [0]] }, cookie)).json()) as any;
    expect(first).toMatchObject({ score: 100, passed: true, certificate: null, needs_name: true });

    await call("/me", { method: "PATCH", body: JSON.stringify({ name: "Rosa  Alvarez" }), cookie });
    const claimed = (await (await post("/certificates", {}, cookie)).json()) as any;
    expect(claimed.certificates).toHaveLength(1);
    const code = claimed.certificates[0].code;
    expect(code).toMatch(/^OA-[2-9A-Z]{4}-[2-9A-Z]{4}$/);

    const again = (await (await post("/quiz-attempts", { quiz_key: "cesswi-prep/base", answers: [[1], [0]] }, cookie)).json()) as any;
    expect(again.certificate.code).toBe(code);

    const pub = await call(`/certificates/${code.toLowerCase()}`, { origin: "https://anyone.example" });
    expect(pub.headers.get("Access-Control-Allow-Origin")).toBe("*");
    const data = (await pub.json()) as any;
    expect(data).toMatchObject({ code, name: "Rosa Alvarez", course_title: "CESSWI prep", valid: true, content_status: "approved" });
    expect(JSON.stringify(data)).not.toContain("cert@example.gov");
  });

  it("does not issue on a fail", async () => {
    const cookie = await signIn("fail@example.gov");
    await call("/me", { method: "PATCH", body: JSON.stringify({ name: "Jo" }), cookie });
    const r = (await (await post("/quiz-attempts", { quiz_key: "cesswi-prep/base", answers: [[0], [1]] }, cookie)).json()) as any;
    expect(r).toMatchObject({ score: 0, passed: false, certificate: null });
    expect((await call("/certificates/OA-AAAA-AAAA")).status).toBe(404);
  });

  it("needs sign-in for attempts", async () => {
    expect((await post("/quiz-attempts", { quiz_key: "cesswi-prep/base", answers: [[1], [0]] })).status).toBe(401);
  });

  it("deleting the account removes its data", async () => {
    const cookie = await signIn("gone@example.gov");
    await post("/progress", { lessons: { "cesswi-prep/base/intro": "2026-12-01T10:00:00Z" } }, cookie);
    await call("/me", { method: "DELETE", cookie });
    const n = await env.DB.prepare("SELECT COUNT(*) AS n FROM users WHERE email = ?").bind("gone@example.gov").first<{ n: number }>();
    expect(n!.n).toBe(0);
    const p = await env.DB.prepare("SELECT COUNT(*) AS n FROM lesson_progress WHERE user_id NOT IN (SELECT id FROM users)").first<{ n: number }>();
    expect(p!.n).toBe(0);
  });
});

describe("city programs", () => {
  const admin = (body: unknown, token = "test-admin-token-0123456789abcdef") =>
    call("/admin/orgs", { method: "POST", body: JSON.stringify(body), headers: { Authorization: `Bearer ${token}` }, origin: null });

  it("needs the admin token", async () => {
    expect((await admin({ slug: "x", name: "X" }, "wrong")).status).toBe(401);
  });

  it("runs the invite, assignment, dashboard and CSV flow", async () => {
    const created = (await (await admin({ slug: "shelby-county-tn", name: "Shelby County, TN" })).json()) as any;
    const mgrCode = created.manager_invite.code;
    expect(created.manager_invite.url).toBe(`${SITE}/join/?code=${mgrCode}`);
    expect((await admin({ slug: "shelby-county-tn", name: "Again" })).status).toBe(409);

    const info = (await (await call(`/invites/${mgrCode}`)).json()) as any;
    expect(info).toMatchObject({ org: { name: "Shelby County, TN" }, role: "manager" });

    const pat = await signIn("pat@shelby.example");
    await post(`/invites/${mgrCode}/accept`, {}, pat);
    const learnerInvite = (await (await post("/orgs/shelby-county-tn/invites", { role: "learner" }, pat)).json()) as any;

    const marcus = await signIn("marcus@shelby.example");
    await call("/me", { method: "PATCH", body: JSON.stringify({ name: "=Marcus Lee" }), cookie: marcus });
    await post(`/invites/${learnerInvite.code}/accept`, {}, marcus);
    // A learner cannot see the dashboard or make invites.
    expect((await call("/orgs/shelby-county-tn/dashboard", { cookie: marcus })).status).toBe(403);
    expect((await post("/orgs/shelby-county-tn/invites", { role: "manager" }, marcus)).status).toBe(403);

    expect((await post("/orgs/shelby-county-tn/assignments", { quiz_key: "cesswi-prep/base", due_on: "2027-03-31" }, pat)).status).toBe(200);
    expect((await post("/orgs/shelby-county-tn/assignments", { quiz_key: "nope/base" }, pat)).status).toBe(404);
    await post("/quiz-attempts", { quiz_key: "cesswi-prep/base", answers: [[1], [0]] }, marcus);

    const dash = (await (await call("/orgs/shelby-county-tn/dashboard", { cookie: pat })).json()) as any;
    expect(dash.assignments).toEqual([{ quiz_key: "cesswi-prep/base", due_on: "2027-03-31", title: "CESSWI prep" }]);
    const m = dash.members.find((x: any) => x.email === "marcus@shelby.example");
    expect(m.completed[0]).toMatchObject({ title: "CESSWI prep", score: 100 });
    expect(m.completed[0].certificate).toMatch(/^OA-/);

    const csv = await (await call("/orgs/shelby-county-tn/training-log.csv", { cookie: pat })).text();
    expect(csv.split("\r\n")[0]).toBe("Name,Email,Role,Course,Hours,Score,Completed on,Certificate,Verify at");
    expect(csv).toContain("'=Marcus Lee,marcus@shelby.example,learner,CESSWI prep,2.00,100,");
    expect(csvCell("+1")).toBe("'+1");

    // Rejoining with a learner link never demotes a manager.
    await post(`/invites/${learnerInvite.code}/accept`, {}, pat);
    const me = (await (await call("/me", { cookie: pat })).json()) as any;
    expect(me.orgs).toEqual([{ slug: "shelby-county-tn", name: "Shelby County, TN", role: "manager" }]);
  });
});
