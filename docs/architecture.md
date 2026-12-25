# Architecture

## Principles

1. **We own the content.** Training lives in this repository as Markdown and YAML, reviewed through
   pull requests. No LMS is the system of record for content.
2. **Every lesson cites its source.** A lesson names the exact section and page of the permit,
   manual or rule it teaches. When a source is revised, `outfall impact` lists every lesson and
   quiz question that cites the changed sections.
3. **Customize by layering, not copying.** Core content is written once. State, regional and
   municipal layers add modules and overlays. A client's program is a manifest, not a fork.
4. **The LMS is swappable.** We build standard packages (SCORM 1.2, cmi5) and a static site. Moodle
   is our default host; a client's own LMS works too.

## Layers

| Kind | Example | Holds |
|---|---|---|
| core | `core` | Clean Water Act and NPDES, MS4 basics, IDDE, construction and post-construction inspection, municipal pollution prevention, EPA SWMM5 / OpenSWMM |
| national | `national` | Exam prep for national credentials (CESSWI, CPESC, CPSWQ, CISEC, NGICP, EPA CGP inspector) |
| state | `state/tn` | State permits (TNS000000, TN CGP), permanent standards, credential prep |
| region | `region/memphis-shelby` | A shared design manual (the Shelby manual) used by several jurisdictions |
| municipality | `municipality/shelby-county-tn` | One client's program, contacts, procedures, ordinances |

Each layer folder has `layer.yaml` (id, kind, required layers, default variables),
`sources.yaml`, `modules/<id>/` and `overlays/<target-module-id>/`.

The region layer exists because jurisdictions often share a design manual: every Shelby County
jurisdiction that adopts the Shelby manual reuses `region/memphis-shelby` and adds only its own
municipal layer.

## Resolution

`outfall build` resolves a manifest like this:

1. Check the manifest's layers exist and are ordered general to specific, with each layer's
   `requires` present earlier in the list.
2. Collect modules layer by layer. A module id may be defined only once across the included layers.
3. Apply each layer's overlays, in layer order, to modules from lower layers: `set`,
   `add_objectives`, `remove_lessons`, `replace_lessons`, `insert_lessons` (before/after an anchor),
   and extra quiz questions.
4. Check each track lists its modules' prerequisites, earlier in the track.
5. Fill `{{ vars.name }}` placeholders: layer defaults, then manifest values. A missing value fails
   the build, so no lesson ships with an empty placeholder.

## Tracks and packages

A **track** is a role's course (one Moodle course per track). Each **module** in it becomes one
SCORM or cmi5 package, which in Moodle is one SCORM activity. Modules shared between tracks are the
same package. When tracks set different passing scores for the same module, the higher one is used.

## Versioning

- Modules carry a semantic `version` and a `review.status` (`stub`, `draft`, `in_review`, `approved`,
  `retired`). A `stub` is a generated placeholder and cannot be used in a client program. The player shows a banner on anything not approved.
- `program.json` and every page record the content commit they were built from.
- Pin a client with `content_ref` (a git tag) once they sign off, and rebuild from that tag.
- Sources record `effective` and `expires` dates. `outfall validate` warns six months before a
  permit expires so the refresh can be planned (TNS000000 expires 2027-08-31; EPA's CGP
  2027-02-16).

## Quizzes

Quizzes in the packages are scored in the browser and report score and pass/fail to the LMS. That
is right for practice and completion tracking, but a determined learner could read the answers in
the page. For assessments that must hold up, import the generated GIFT files into Moodle's question
bank and use a server-graded Moodle Quiz.

## Laptop scale

On a laptop, every page of our own sites shows as Chrome does at 80% zoom. `outfall/assets/scale.js` runs inline in the
head and sets `--k` on `<html>`: 0.8 up to 1600 px wide, rising to 1 at 2000. Phones, touch-only devices, printing and
certificates stay at full size, and so do the SCORM and cmi5 packages. When you write styles:

- Use `calc(100 * var(--vh))` and `var(--vw)`, not `vh` and `vw`.
- Wrap text sizes under 15px as `max(14px, var(--text-min))`, so nothing shows smaller than 12px.
- In scripts, `offsetHeight` ignores the scale and `getBoundingClientRect` includes it. Don't mix them in one sum.
- `player.css` and `client-player.css` also go into packages. Laptop rules for the player go in `player-scale.css`.

## Tooling

`outfall/` is a small Python package (PyYAML, jsonschema, Markdown). JSON Schemas for every file
type are in `schemas/`. The module player (`outfall/assets/player.js`) has no dependencies and runs
standalone, under SCORM 1.2, or as a cmi5 assignable unit.
