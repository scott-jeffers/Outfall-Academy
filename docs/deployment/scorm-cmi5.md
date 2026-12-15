# Delivering into a client's own LMS (SCORM 1.2 and cmi5)

Some municipalities already have an LMS through HR. `outfall build` produces one package per
module in two standards:

| Format | Folder | Use when |
|---|---|---|
| SCORM 1.2 | `dist/<id>/scorm12/` | Almost every LMS supports it. The safe default. |
| cmi5 | `dist/<id>/cmi5/` | The LMS supports cmi5 (xAPI-based); better for mobile and modern LRS reporting. |

Set `delivery.formats` in the manifest, or pass `--formats html,scorm12,cmi5`.

## What is in a package

- `index.html`: the module player and all lesson content, quiz included.
- `player.js`, `player.css`: no external dependencies; works offline.
- `imsmanifest.xml` (SCORM 1.2) with the mastery score set to the quiz passing score, or
  `cmi5.xml` with one assignable unit (`moveOn` is `CompletedAndPassed` when there is a quiz,
  `Completed` otherwise, and `masteryScore` from the passing score).

## What the player reports

| | SCORM 1.2 | cmi5 |
|---|---|---|
| Started | `lesson_status = incomplete` | `initialized` |
| Viewed every lesson (no quiz) | `completed` | `completed` |
| Quiz submitted | `score.raw` (0-100), `passed` or `failed` | `completed` and `passed` or `failed` with scaled score |
| Resume | `lesson_location`, `suspend_data` | browser local storage |
| Time | `session_time` | `duration` on `terminated` |

## Testing a package

Before handing packages to a client, upload one to a test LMS (a staging Moodle, or a free SCORM
test service such as SCORM Cloud's trial) and check: it launches, progress resumes after closing,
the quiz score and pass/fail appear in the gradebook, and completion is recorded.

## Limitations

- Quizzes are scored in the browser. Use them for practice and completion; for assessments that
  must resist tampering, use the client LMS's own quiz tool (the GIFT export imports into Moodle).
- The cmi5 runtime implements the launch sequence and the statements above; test it with the
  client's LMS before relying on it, since cmi5 support varies.
- Content updates mean re-uploading packages to the client's LMS. Agree on who does that.
