# Outfall Academy

Custom stormwater training for municipal stormwater programs: certification prep plus training on
each client's own permit, ordinances and design manual, built from content we own and can trace
line by line to its source.

**Status:** first build. All written content is marked `draft` until a subject-matter reviewer
approves it. The certification program (every state, every national credential) is scaffolded as
placeholders (`stub`) to be written; see [docs/certification-program.md](docs/certification-program.md). The Shelby County program is an example drafted from public documents, ahead of a client
interview.

## How it works

```
content/                     every lesson is Markdown with front matter; every lesson cites its source
  core/                      federal framework and field practice, plus EPA SWMM5 / OpenSWMM
  national/                  exam prep for national credentials (CESSWI, CPESC, ...): placeholders
  state/tn/                  Tennessee permits and credentials
  state/<xx>/                every other state and DC: credential rules and prep, placeholders
  region/memphis-shelby/     the Memphis/Shelby County Stormwater Management Manual ("the Shelby manual")
  municipality/shelby-county-tn/
catalog/credentials/         one record per credential: issuer, exam, renewal, prep modules
clients/<id>/
  intake.yaml                what the client told us in the interview
  manifest.yaml              which layers, which modules per role, branding, delivery
dist/<id>/                   build output (not committed)
```

Layers go from general to specific: **core → state → region → municipality**. A layer can add new
modules, and it can add an **overlay** that changes a module from a lower layer (insert, replace or
remove lessons, add quiz questions) without copying it. For example, the Tennessee layer inserts
Tennessee's twice-weekly inspection rule into the core construction inspection module, and the
Shelby layer inserts a "SWMM for Shelby manual submittals" lesson into the core SWMM module.

A client's **manifest** picks the layers and builds one **track** per role (inspectors, plan
reviewers, field crews...). `outfall build` resolves everything and writes:

| Output | Use |
|---|---|
| `site/` | A static review site: send it to the client's reviewer |
| `scorm12/<module>.zip` | SCORM 1.2 package per module, for Moodle or the client's own LMS |
| `cmi5/<module>.zip` | cmi5 package per module, for LMSs that support cmi5 |
| `moodle/courses.csv` | One Moodle course per track, via *Upload courses* |
| `moodle/question-bank/*.gift.txt` | Quiz questions for a server-graded Moodle Quiz |
| `matrix.md` | Roles x modules, with credentials and permit requirements each module supports |
| `citations.md` | Every source the program uses and where, for the client's reviewer |
| `program.json` | The fully resolved program, pinned to the content commit it was built from |

## Quick start

```bash
python3 -m pip install -e ".[dev]"
outfall validate                          # schemas, citations, quizzes, naming, every manifest
outfall list                              # layers and modules
outfall build clients/shelby-county-tn    # writes dist/shelby-county-tn/
outfall impact shelby-manual-3e --section 4.8   # what to update when a source changes
outfall credentials TN                    # a state's credential rules (Stormwater Atlas data)
outfall new-client city-of-example-tn     # start a new client from the intake template
outfall stubs                             # placeholder modules still to be written
outfall scaffold-credentials --dry-run    # what a Stormwater Atlas refresh would add
pytest
```

Open `dist/shelby-county-tn/site/index.html` in a browser to see the courses.

## Public preview site

On every push to `main`, `.github/workflows/pages.yml` validates the content, runs
`outfall pages`, and deploys the review site for every client program to GitHub Pages
(<https://scott-jeffers.github.io/Outfall-Academy/>). Every page carries a draft banner until its
modules are approved. Build it locally with `outfall pages --out _site`.

The site also has a catalog (`/catalog/`): the core curriculum and each state layer with written
modules are readable under `/library/`; placeholder modules (review.status `stub`), unverified
credential records and every state's requirements page are shown as outlines marked
"Coming soon". Placeholders never get a player page.

## Documentation

- [Architecture](docs/architecture.md): the layer model, tracks, outputs and why the LMS is swappable
- [Authoring guide](docs/authoring-guide.md): writing modules, lessons, quizzes, sources and overlays
- [Certification program](docs/certification-program.md): the credential catalog, national and
  state prep modules, and how to turn a placeholder into a course
- [Client intake](docs/intake-process.md): from interview to manifest to sign-off
- [Moodle deployment](docs/deployment/moodle.md): hosting, multi-tenancy, import, certificates, reporting
- [SCORM and cmi5](docs/deployment/scorm-cmi5.md): delivering into a client's own LMS

## Naming

"**SWMM**" in this repository always means EPA's **Storm Water Management Model** (SWMM5, and the
OpenSWMM engine). The Memphis/Shelby County Stormwater Management Manual is "**the Shelby
manual**". `outfall validate` fails if a lesson calls the manual "SWMM".

## Sources and attribution

Lessons cite primary sources: federal statutes and regulations, EPA guidance, Tennessee permits and
TDEC training material, and the Shelby manual. Credential requirement data comes from
[Stormwater Atlas](https://www.stormwateratlas.com/training/) under CC BY 4.0; see
[data/stormwater-atlas/README.md](data/stormwater-atlas/README.md).

Outfall Academy prepares people for credentials such as TNEPSC Level I, CESSWI and CPESC; those
credentials are issued by their own programs (TDEC, the TNEPSC program, EnviroCert), not by us.
