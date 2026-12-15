-- Outfall Academy accounts. Keep personal data to the minimum: an email address, and a name only
-- if the learner adds one for their certificates. No passwords, no IP addresses.

CREATE TABLE users (
  id TEXT PRIMARY KEY,
  email TEXT NOT NULL UNIQUE,
  name TEXT,
  created_at TEXT NOT NULL
);

-- One-time sign-in links. Only a SHA-256 hash of the token is stored.
CREATE TABLE login_tokens (
  token_hash TEXT PRIMARY KEY,
  email TEXT NOT NULL,
  next_path TEXT NOT NULL DEFAULT '/account/',
  created_at TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  used_at TEXT
);
CREATE INDEX login_tokens_email ON login_tokens(email, created_at);

-- Sessions. The cookie holds a random id; only its hash is stored.
CREATE TABLE sessions (
  id_hash TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at TEXT NOT NULL,
  expires_at TEXT NOT NULL
);
CREATE INDEX sessions_user ON sessions(user_id);

-- Lessons read: key is "<course>/<version>/<lesson>", the same key the site uses in the browser.
CREATE TABLE lesson_progress (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  lesson_key TEXT NOT NULL,
  read_at TEXT NOT NULL,
  PRIMARY KEY (user_id, lesson_key)
);

-- Quiz attempts, graded on the server. key is "<course>/<version>".
CREATE TABLE quiz_attempts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  quiz_key TEXT NOT NULL,
  score INTEGER NOT NULL,
  passed INTEGER NOT NULL,
  at TEXT NOT NULL
);
CREATE INDEX quiz_attempts_user ON quiz_attempts(user_id, quiz_key);

-- Certificates of completion. The code is what the QR code and the verify page use.
-- name and course details are copied at issue time so the certificate never changes later.
CREATE TABLE certificates (
  code TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  quiz_key TEXT NOT NULL,
  name TEXT NOT NULL,
  course_title TEXT NOT NULL,
  minutes INTEGER NOT NULL,
  score INTEGER NOT NULL,
  content_status TEXT NOT NULL,
  issued_at TEXT NOT NULL,
  revoked_at TEXT,
  UNIQUE (user_id, quiz_key)
);

-- City programs.
CREATE TABLE orgs (
  id TEXT PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE memberships (
  org_id TEXT NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  role TEXT NOT NULL CHECK (role IN ('learner', 'manager')),
  joined_at TEXT NOT NULL,
  PRIMARY KEY (org_id, user_id)
);

CREATE TABLE invites (
  code TEXT PRIMARY KEY,
  org_id TEXT NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  role TEXT NOT NULL CHECK (role IN ('learner', 'manager')),
  created_at TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  revoked_at TEXT
);

-- Courses a city asks its staff to finish, with an optional due date.
CREATE TABLE assignments (
  org_id TEXT NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  quiz_key TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'learner',
  due_on TEXT,
  created_at TEXT NOT NULL,
  PRIMARY KEY (org_id, quiz_key)
);
