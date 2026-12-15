// Progress sync, server-side quiz grading, and certificates of completion.

import { User } from "./auth";
import { Env, HttpError, now, readJson, readableCode } from "./util";

/** One quiz as the site build publishes it in /data/quizzes.json. */
export interface QuizKey {
  title: string;
  minutes: number;
  pass: number;
  status: string; // review status of the content: draft, in_review, approved
  answers: number[][];
}
type Quizzes = Record<string, QuizKey>;

let cache: { at: number; data: Quizzes } | null = null;

export async function loadQuizzes(env: Env): Promise<Quizzes> {
  if (env.QUIZZES_JSON) return JSON.parse(env.QUIZZES_JSON);
  if (cache && Date.now() - cache.at < 5 * 60_000) return cache.data;
  const url = env.QUIZZES_URL || `${env.SITE_URL}/data/quizzes.json`;
  const r = await fetch(url, { cf: { cacheTtl: 300 } } as RequestInit);
  if (!r.ok) throw new HttpError(503, "Quiz answers are not available right now. Try again shortly.");
  cache = { at: Date.now(), data: await r.json() };
  return cache.data;
}

const KEY_RE = /^[a-z0-9][a-z0-9_-]*(\/[a-z0-9_-]+){1,2}$/;

export async function getProgress(env: Env, user: User) {
  const lessons = await env.DB.prepare("SELECT lesson_key, read_at FROM lesson_progress WHERE user_id = ?").bind(user.id).all<{ lesson_key: string; read_at: string }>();
  const best = await env.DB.prepare(
    `SELECT quiz_key, MAX(score) AS score, MAX(passed) AS passed, MAX(at) AS at FROM quiz_attempts WHERE user_id = ? GROUP BY quiz_key`,
  ).bind(user.id).all<{ quiz_key: string; score: number; passed: number; at: string }>();
  const titles: Quizzes = await loadQuizzes(env).catch(() => ({}));
  return {
    lessons: Object.fromEntries(lessons.results.map((r) => [r.lesson_key, r.read_at])),
    quizzes: Object.fromEntries(best.results.map((r) => [r.quiz_key, { score: r.score, passed: !!r.passed, at: r.at, title: titles[r.quiz_key]?.title ?? null }])),
  };
}

/** Merge lessons read in the browser (as a guest or on another device) into the account. Earliest date wins. */
export async function mergeProgress(req: Request, env: Env, user: User) {
  const body = await readJson<{ lessons?: Record<string, unknown> }>(req);
  const entries = Object.entries(body.lessons || {}).slice(0, 2000);
  const stmts = [];
  for (const [key, at] of entries) {
    if (!KEY_RE.test(key) || key.length > 200) continue;
    const when = typeof at === "string" && !isNaN(Date.parse(at)) && Date.parse(at) <= Date.now() + 60_000
      ? new Date(at).toISOString() : now();
    stmts.push(env.DB.prepare(
      `INSERT INTO lesson_progress (user_id, lesson_key, read_at) VALUES (?, ?, ?)
       ON CONFLICT (user_id, lesson_key) DO UPDATE SET read_at = MIN(read_at, excluded.read_at)`,
    ).bind(user.id, key, when));
  }
  for (let i = 0; i < stmts.length; i += 100) await env.DB.batch(stmts.slice(i, i + 100));
  return getProgress(env, user);
}

export function grade(quiz: QuizKey, answers: unknown): { score: number; correct: boolean[] } {
  if (!Array.isArray(answers) || answers.length !== quiz.answers.length) {
    throw new HttpError(400, `Send one answer for each of the ${quiz.answers.length} questions.`);
  }
  const correct = quiz.answers.map((key, i) => {
    const given = answers[i];
    if (!Array.isArray(given) || !given.every((x) => Number.isInteger(x))) return false;
    const a = [...new Set(given as number[])].sort((x, y) => x - y);
    const k = [...key].sort((x, y) => x - y);
    return a.length === k.length && a.every((x, j) => x === k[j]);
  });
  return { score: Math.round((100 * correct.filter(Boolean).length) / correct.length), correct };
}

export async function submitAttempt(req: Request, env: Env, user: User) {
  const body = await readJson<{ quiz_key?: string; answers?: unknown }>(req);
  const key = String(body.quiz_key || "");
  const quiz = (await loadQuizzes(env))[key];
  if (!quiz) throw new HttpError(404, "That quiz does not exist.");
  const { score, correct } = grade(quiz, body.answers);
  const passed = score >= quiz.pass;
  await env.DB.prepare("INSERT INTO quiz_attempts (user_id, quiz_key, score, passed, at) VALUES (?, ?, ?, ?, ?)")
    .bind(user.id, key, score, passed ? 1 : 0, now()).run();
  let certificate = null;
  if (passed && user.name) certificate = await issueCertificate(env, user, key, quiz);
  return { score, passed, pass: quiz.pass, correct, certificate, needs_name: passed && !user.name };
}

export interface Certificate {
  code: string;
  name: string;
  course_title: string;
  quiz_key: string;
  minutes: number;
  score: number;
  content_status: string;
  issued_at: string;
  revoked_at?: string | null;
}

/** Issue the certificate for a passed quiz, or return the one already issued. */
async function issueCertificate(env: Env, user: User, key: string, quiz: QuizKey): Promise<Certificate> {
  const existing = await env.DB.prepare(
    "SELECT code, name, course_title, quiz_key, minutes, score, content_status, issued_at FROM certificates WHERE user_id = ? AND quiz_key = ?",
  ).bind(user.id, key).first<Certificate>();
  if (existing) return existing;
  const best = await env.DB.prepare("SELECT MAX(score) AS s FROM quiz_attempts WHERE user_id = ? AND quiz_key = ? AND passed = 1")
    .bind(user.id, key).first<{ s: number | null }>();
  const cert: Certificate = {
    code: "OA-" + readableCode(2),
    name: user.name!,
    course_title: quiz.title,
    quiz_key: key,
    minutes: quiz.minutes,
    score: best?.s ?? 0,
    content_status: quiz.status,
    issued_at: now(),
  };
  await env.DB.prepare(
    `INSERT INTO certificates (code, user_id, quiz_key, name, course_title, minutes, score, content_status, issued_at)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT (user_id, quiz_key) DO NOTHING`,
  ).bind(cert.code, user.id, key, cert.name, cert.course_title, cert.minutes, cert.score, cert.content_status, cert.issued_at).run();
  // If two requests raced, return whichever one was stored.
  return (await env.DB.prepare(
    "SELECT code, name, course_title, quiz_key, minutes, score, content_status, issued_at FROM certificates WHERE user_id = ? AND quiz_key = ?",
  ).bind(user.id, key).first<Certificate>())!;
}

/** POST /certificates: claim certificates for quizzes passed before a name was added. */
export async function claimCertificates(env: Env, user: User) {
  if (!user.name) throw new HttpError(400, "Add the name to print on your certificates first.");
  const quizzes = await loadQuizzes(env);
  const passed = await env.DB.prepare("SELECT DISTINCT quiz_key FROM quiz_attempts WHERE user_id = ? AND passed = 1")
    .bind(user.id).all<{ quiz_key: string }>();
  for (const { quiz_key } of passed.results) {
    if (quizzes[quiz_key]) await issueCertificate(env, user, quiz_key, quizzes[quiz_key]);
  }
  return listCertificates(env, user);
}

export async function listCertificates(env: Env, user: User) {
  const r = await env.DB.prepare(
    `SELECT code, name, course_title, quiz_key, minutes, score, content_status, issued_at, revoked_at
     FROM certificates WHERE user_id = ? ORDER BY issued_at DESC`,
  ).bind(user.id).all<Certificate>();
  return { certificates: r.results };
}

/** Public: what the verify page shows. No email address, no account id. */
export async function publicCertificate(env: Env, code: string) {
  const c = await env.DB.prepare(
    "SELECT code, name, course_title, quiz_key, minutes, score, content_status, issued_at, revoked_at FROM certificates WHERE code = ?",
  ).bind(code.toUpperCase()).first<Certificate>();
  if (!c) throw new HttpError(404, "No certificate has that code.");
  return { ...c, valid: !c.revoked_at };
}
