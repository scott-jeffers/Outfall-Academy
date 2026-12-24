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
  page.yaml                  optional home page and theme: palette, map, local facts and history, every fact cited
  art/                       drawings (SVG) the page inlines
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
outfall video --module epa-cgp-inspector-prep   # narrated lesson videos (see docs/videos.md)
outfall scaffold-credentials --dry-run    # what a Stormwater Atlas refresh would add
pytest
```

Open `dist/shelby-county-tn/site/index.html` in a browser to see the courses.

## Public academy

`outfall pages` builds the public academy, a static site that GitHub Pages serves from
`.github/workflows/pages.yml` on every push to `main`
(<https://outfallacademy.org/>; `outfallacademy.com` forwards there). Build it locally with
`outfall pages --out _site`. It has:

- **Courses** (`/courses/`): every module in the core, national, state and region layers. A course
  with a state or regional overlay gets a local version (for example `/courses/<id>/tn/`). Lesson
  pages show their sources beside the text; quizzes grade in the browser and show the source of each answer.
- **Credentials** (`/credentials/`) and **states** (`/states/`): what each state requires by role,
  from the Stormwater Atlas data, with a finder.
- **My progress** (`/progress/`): lessons read and quiz results, kept in the visitor's browser
  (localStorage). No account is needed.
- **Optional accounts** (`/account/`, `/certificate/`, `/verify/`, `/join/`, `/manage/`): email-link
  sign-in, progress on every device, certificates of completion with a QR verify page, and city
  programs with a manager dashboard and training-log export. They talk to the API in [`api/`](api/README.md)
  and stay switched off until `site.yaml` sets `api_url`.
- **Client review sites** (`/clients/<id>/`): each client program as its reviewer sees it.

Placeholder modules (review.status `stub`) are listed as "in development" with their planned
lessons and never get lesson pages. Site-wide settings (partner name, contact email, search
indexing, preview banner) are in `site.yaml`. Fonts (Unbounded, Bricolage Grotesque) are self-hosted under
`outfall/assets/fonts/` under the SIL Open Font License.

## Documentation

- [Architecture](docs/architecture.md): the layer model, tracks, outputs and why the LMS is swappable
- [Licensing FAQ](docs/licensing.md): what the MIT and CC BY-NC 4.0 licenses cover, partner licenses, third-party sources
- [Disclaimer](docs/disclaimer.md): the terms behind the first-visit notice (`outfall/assets/notice.js`)
- [Authoring guide](docs/authoring-guide.md): writing modules, lessons, quizzes, sources and overlays
- [Certification program](docs/certification-program.md): the credential catalog, national and
  state prep modules, and how to turn a placeholder into a course
- [Client intake](docs/intake-process.md): from interview to manifest to sign-off
- [Accounts API](api/README.md): sign-in, certificates and city programs on Cloudflare Workers and D1, and how to deploy it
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

## License

The code is under the [MIT License](LICENSE). The training content (`content/`, `catalog/`,
`clients/`, `templates/`, `docs/`) is under [CC BY-NC 4.0](LICENSE-CONTENT.md). Cities, agencies and
nonprofits training their own staff are always welcome. Commercial use needs a partner license. Permits
and manuals that lessons quote belong to their owners, and Stormwater Atlas data stays CC BY 4.0. See the
[licensing FAQ](docs/licensing.md) and [CONTRIBUTING.md](CONTRIBUTING.md).
