"""The public Outfall Academy site: home, course catalog, courses and lessons with their sources,
quizzes, the credential finder, state and credential pages, and the municipal programs page.

Everything is static HTML generated from the content in this repo, so it can be hosted anywhere
(GitHub Pages today). Visitors need no account: lesson and quiz progress is kept in their own browser.
Optional accounts, certificates and city programs come from the small API in api/ when site.yaml sets
`api_url`; their pages are in accounts.py and assets/account.js.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import shutil
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path

from . import accounts, art
from .figures import images_by_id, localize
from .images import thumb_src
from .model import REPO_ROOT, Library, Module, read_yaml, resolve_program
from .render import ASSETS, module_data
from .scale import scale_tag
from .scaffold import STATE_NAMES
from .video import card_html, copy_media, lesson_video, library_html, scripts_by_lesson

e = html.escape
SITE_CONFIG = REPO_ROOT / "site.yaml"
ATLAS_JSON = REPO_ROOT / "data" / "stormwater-atlas" / "requirements.json"
CURRENT = ' aria-current="page"'
PUBLIC_LAYER_KINDS = ("core", "national", "state", "region")

# Role filters shown to visitors, and the module audiences each one covers.
ROLES = [
    ("inspector", "Construction inspector", {"inspector"}),
    ("plan_reviewer", "Plan reviewer", {"plan_reviewer", "engineer"}),
    ("program_manager", "MS4 program manager", {"program_manager", "municipal_staff"}),
    ("field_crew", "Field crew", {"field_crew"}),
    ("contractor", "Contractor", {"contractor"}),
]
ROLE_BLURBS = {
    "inspector": "Erosion and sediment control, site inspection, documentation and state certification prep.",
    "plan_reviewer": "Hydrology, storage design, permanent standards and SWMM5 model submittals.",
    "program_manager": "Permits, the six minimum measures, annual reporting and running a program.",
    "field_crew": "Outfall screening, SCM maintenance, spills and good housekeeping.",
    "contractor": "What your permit and your inspector expect on site, in plain terms.",
}
STATUS_LABELS = {
    "state_credential": "State credential required",
    "credential_options": "One of several credentials required",
    "training_required": "Training required, no named credential",
    "voluntary": "Voluntary state credential",
    "no_credential": "No credential named in the permit",
    "not_checked": "Not checked yet",
}

LOGO = art.logo(36)
FAVICON = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-30 -40 60 80">{art.rainy_g()}</svg>'

# Topics: a color and an icon for each kind of course, so the catalog reads at a glance.
TOPICS = {
    "construction": "Construction sites",
    "permits": "Permits and programs",
    "design": "Design and review",
    "field": "Field work",
    "operations": "Operations",
    "credentials": "Credentials and exam prep",
}
_TOPIC_BY_ID = {
    "construction-site-stormwater-inspection": "construction", "tn-construction-inspector-prep": "construction",
    "stormwater-regulatory-foundations": "permits", "tn-small-ms4-permit": "permits",
    "shelby-county-program-orientation": "permits", "shelby-manual-orientation": "permits",
    "swmm5-modeling": "design", "tn-permanent-stormwater-standards": "design", "shelby-manual-design-review": "design",
    "illicit-discharge-detection": "field", "post-construction-scm-inspection": "field",
    "shelby-manual-scm-and-environmental": "field", "municipal-pollution-prevention": "operations",
}
ROLE_SLUG = {"inspector": "inspector", "plan_reviewer": "plan-reviewer", "program_manager": "ms4-manager",
             "field_crew": "field-crew", "contractor": "contractor"}
ROLE_ICONS = {"inspector": "construction", "plan_reviewer": "design", "program_manager": "permits",
              "field_crew": "field", "contractor": "contractor"}


def topic_of(mod: Module) -> str:
    if mod.id in _TOPIC_BY_ID:
        return _TOPIC_BY_ID[mod.id]
    if mod.id.endswith("-prep") or mod.id.endswith("-credentials"):
        return "credentials"
    return "permits"


# ---------------------------------------------------------------- data

def load_site_config(path: Path = SITE_CONFIG) -> dict:
    cfg = {"name": "Outfall Academy", "domain": None, "partner": None, "contact_email": None, "licensing_email": None, "repo_url": None,
           "indexing": False, "preview": True}
    if path.exists():
        cfg.update({k: v for k, v in (read_yaml(path) or {}).items() if v is not None})
    return cfg


def load_credentials(root: Path = REPO_ROOT) -> dict[str, dict]:
    creds = {}
    for f in sorted((root / "catalog" / "credentials").glob("*.yaml")):
        c = read_yaml(f) or {}
        if c.get("id"):
            creds[c["id"]] = c
    return creds


def load_atlas(path: Path = ATLAS_JSON) -> tuple[dict[str, dict], dict]:
    if not path.exists():
        return {}, {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {s["state"]: s for s in data.get("states", [])}, data.get("roles", {})


def _status(mod: Module) -> str:
    return (mod.meta.get("review") or {}).get("status", "draft")


def _layer_kind(lib: Library, layer: str) -> str:
    return lib.layers[layer].meta.get("kind", layer.split("/")[0])


def _place(layer: str) -> str:
    """'national' for core and national layers, else the layer's last part (tn, memphis-shelby)."""
    return "national" if layer in ("core", "national") else layer.split("/")[-1]


def _state_of(lib: Library, layer: str) -> str:
    """The lower-case state code a layer sits in ('tn' for state/tn and for regions inside Tennessee), or ''."""
    for lid in reversed(_layer_chain(lib, layer)):
        if lid.startswith("state/"):
            return lid.split("/")[-1]
    return ""


def _place_label(lib: Library, layer: str) -> str:
    if layer in ("core", "national"):
        return "National"
    return lib.layers[layer].meta.get("name", layer)


@dataclass
class Version:
    slug: str            # "" for the base version
    layer: str           # layer whose view this is
    label: str
    data: dict           # module_data() of the resolved module


@dataclass
class Course:
    id: str
    mod: Module
    versions: list[Version] = field(default_factory=list)

    @property
    def base(self) -> Version:
        return self.versions[0]


def _with_prereqs(mods: dict[str, Module], ids: list[str]) -> list[str]:
    out: list[str] = []

    def visit(mid: str):
        if mid in out:
            return
        for pre in mods[mid].meta.get("prerequisites", []):
            visit(pre)
        out.append(mid)

    for mid in ids:
        visit(mid)
    return out


def _resolve(lib: Library, mods: dict[str, Module], mid: str, top_layer: str) -> dict:
    layers = _layer_chain(lib, top_layer)
    manifest = {
        "client": {"id": "academy", "name": "Outfall Academy"},
        "layers": layers,
        "tracks": [{"id": "all", "title": "All", "audience": "public", "modules": _with_prereqs(mods, [mid])}],
        "delivery": {"lms": "none"},
    }
    program = resolve_program(lib, REPO_ROOT / "site.yaml", manifest)
    return module_data(program.modules[mid], program)


def _layer_chain(lib: Library, layer: str) -> list[str]:
    out: list[str] = []

    def visit(lid: str):
        for req in lib.layers[lid].meta.get("requires", []):
            visit(req)
        if lid not in out:
            out.append(lid)

    visit(layer)
    return out


def build_courses(lib: Library) -> list[Course]:
    """Every public module (core, national, state, region) with one version per overlay layer."""
    mods = lib.modules()
    courses = []
    for mid, mod in mods.items():
        if _layer_kind(lib, mod.layer) not in PUBLIC_LAYER_KINDS:
            continue
        course = Course(mid, mod)
        if _status(mod) == "stub":
            courses.append(course)
            continue
        course.versions.append(Version("", mod.layer, _place_label(lib, mod.layer), _resolve(lib, mods, mid, mod.layer)))
        for lid, layer in lib.layers.items():
            if _layer_kind(lib, lid) not in ("state", "region") or lid == mod.layer:
                continue
            if any(ov.target == mid for ov in layer.overlays):
                course.versions.append(Version(_place(lid), lid, _place_label(lib, lid), _resolve(lib, mods, mid, lid)))
        courses.append(course)
    order = {"core": 0, "region": 2, "state": 1, "national": 3}
    courses.sort(key=lambda c: (_status(c.mod) == "stub", order.get(_layer_kind(lib, c.mod.layer), 9), c.mod.title))
    return courses


# ---------------------------------------------------------------- page shell

NAV = [("paths/index.html", "Paths", "paths"), ("courses/index.html", "Courses", "courses"),
       ("credentials/index.html", "Get certified", "certify"),
       ("municipalities/index.html", "For programs", "programs"), ("about/index.html", "About", "about")]

# Sub-navigation shown on every page of the Get certified section.
CERTIFY_TABS = [("credentials/index.html", "Credential finder", "finder"), ("states/index.html", "Requirements by state", "states"),
                ("credentials/all/index.html", "All credentials", "all")]


def crumbs(up: str, trail: list[tuple[str, str]], current: str) -> str:
    """One breadcrumb style for every page: links from the section down, then the current page."""
    parts = "".join(f'<li><a href="{up}{href}">{e(label)}</a></li>' for href, label in trail)
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{parts}<li aria-current="page">{e(current)}</li></ol></nav>'


def certify_tabs(up: str, active: str) -> str:
    links = "".join(f'<a href="{up}{href}"{CURRENT if key == active else ""}>{label}</a>' for href, label, key in CERTIFY_TABS)
    return f'<nav class="subnav" aria-label="Get certified">{links}</nav>'


def _state_options(selected: str = "") -> str:
    return "".join(f'<option value="{c}"{" selected" if c == selected else ""}>{e(n)}</option>'
                   for c, n in sorted(STATE_NAMES.items(), key=lambda kv: kv[1]))


def page(cfg: dict, title: str, body: str, up: str, active: str = "", description: str = "",
         body_attrs: str = "", head_extra: str = "", chrome: bool = True, account_page: bool = False,
         notice: bool = True) -> str:
    robots = "" if cfg.get("indexing") else '<meta name="robots" content="noindex">\n'
    nav = "".join(
        f'<a href="{up}{href}"{CURRENT if key == active else ""}>{label}</a>' for href, label, key in NAV)
    my_current = CURRENT if active == "learning" else ""
    my_link = (f'<a class="btn dark small" href="{up}account/index.html"{my_current}>My learning</a>' if cfg.get("api_url")
               else f'<a class="btn dark small" href="{up}progress/index.html"{my_current}>My learning</a>')
    preview = ""
    if cfg.get("preview"):
        preview = ('<div class="preview-note"><span class="long">Preview. Courses are written from the cited sources and are being reviewed '
                   'by subject-matter experts before launch.</span><span class="short">Preview: lessons are in expert review.</span></div>')
    header = f"""<a class="skip" href="#main">Skip to content</a>
{preview}
<header class="site-head" data-head><div class="wrap head-row">
<a class="brand" href="{up}index.html">{LOGO}<span>{e(cfg['name'])}</span></a>
<button type="button" class="menu-btn" data-menu aria-expanded="false" aria-controls="site-nav"><span class="bars" aria-hidden="true"></span>Menu</button>
<nav id="site-nav" class="site-nav" aria-label="Main">
<div class="nav-links">{nav}</div>
<div class="nav-end">
<a class="btn search small" href="{up}search/index.html"{CURRENT if active == "search" else ""}>Search</a>
{my_link}</div>
</nav></div>{art.wave()}</header>""" if chrome else '<a class="skip" href="#main">Skip to content</a>'
    partner = f"A free program of {e(cfg['partner'])} for the stormwater community." if cfg.get("partner") else \
        "Free training for the stormwater community."
    images_link = f'<a href="{up}images/index.html">Image library</a>' if cfg.get("image_library") == "public" else ""
    if cfg.get("_videos"):
        images_link += f'<a href="{up}videos/index.html">Video library</a>'
    footer = f"""<footer class="site-foot">{art.landscape()}<div class="foot-band"><div class="wrap">
<div style="flex:1 1 360px;max-width:34em"><strong>{e(cfg['name'])}</strong>
<p style="margin-top:8px">{partner} Credential and state requirement data from
<a href="https://stormwateratlas.com/training/">Stormwater Atlas</a>, CC BY 4.0.</p>
<p class="small" style="margin-top:8px">Course content © Outfall Academy contributors,
<a href="https://creativecommons.org/licenses/by-nc/4.0/" rel="license">CC BY-NC 4.0</a>. Code under the MIT License.
<a href="{up}license/index.html">Licensing and reuse</a>. Provided as is, for training only:
<a href="{up}disclaimer/index.html">disclaimer</a>.</p></div>
<nav class="cols" aria-label="Site map">
<div><b>Learn</b><a href="{up}paths/index.html">Paths</a><a href="{up}courses/index.html">All courses</a><a href="{up}courses/index.html#exam-prep">Exam prep</a>
<a href="{up}{'account' if cfg.get('api_url') else 'progress'}/index.html">My learning</a>{images_link}</div>
<div><b>Get certified</b><a href="{up}credentials/index.html">Credential finder</a><a href="{up}states/index.html">Requirements by state</a>
<a href="{up}credentials/all/index.html">All credentials</a></div>
<div><b>About</b><a href="{up}municipalities/index.html">For programs</a><a href="{up}about/index.html">About and accessibility</a>
<a href="{up}license/index.html">Licensing</a><a href="{up}disclaimer/index.html">Disclaimer</a></div></nav>
</div></div></footer>"""
    desc = f'<meta name="description" content="{e(description)}">\n' if description else ""
    api_meta = f'<meta name="oa-api" content="{e(cfg["api_url"].rstrip("/"))}">\n' if cfg.get("api_url") else ""
    account_js = f'\n<script src="{up}assets/account.js" defer></script>' if cfg.get("api_url") or account_page else ""
    notice_js = f'\n<script src="{up}assets/notice.js" defer></script>' if notice else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} | {e(cfg['name'])}</title>
{desc}{robots}{api_meta}{scale_tag()}<link rel="stylesheet" href="{up}assets/academy.css">
<link rel="icon" href="data:image/svg+xml,{urllib.parse.quote(FAVICON)}">
<script>document.documentElement.classList.add("js")</script>
{head_extra}</head>
<body{body_attrs}>
{header}
<main id="main" tabindex="-1">
{body}
</main>
{footer}
<script src="{up}assets/academy.js" defer></script>{account_js}{notice_js}
</body></html>
"""


def _course_href(course: Course, version: Version | None, up: str, lesson: str | None = None) -> str:
    base = f"{up}courses/{course.id}/"
    if version is not None and version.slug:
        base += f"{version.slug}/"
    if lesson:
        return base + f"{lesson}/index.html"
    return base + "index.html"


def _review_badge(status: str) -> str:
    if status == "approved":
        return '<span class="badge approved">Reviewed</span>'
    if status == "stub":
        return '<span class="badge soon">In development</span>'
    return '<span class="badge">In expert review</span>'


def _minutes(course: Course) -> int:
    return course.base.data["minutes"] if course.versions else 0


def _roles_of(mod: Module) -> list[str]:
    aud = set(mod.meta.get("audiences", []))
    return [rid for rid, _l, auds in ROLES if aud & auds]


# ---------------------------------------------------------------- pages

def home_html(cfg, courses, creds, lib, atlas) -> str:
    up = ""
    roles = "".join(
        f'<li><a class="role-row" href="paths/{ROLE_SLUG[rid]}/index.html">{art.icon(ROLE_ICONS[rid], 44)}'
        f'<span><b>{e(label)}</b><span>{e(ROLE_BLURBS[rid])}</span></span></a></li>'
        for rid, label, _a in ROLES)
    body = f"""<div class="wrap home-top">
<section class="hero-card" aria-labelledby="hero-h">
<div class="hero-text"><h1 id="hero-h" class="display">Free training for the people who keep stormwater clean.</h1>
<p class="lede">Courses, exam prep and field references for inspectors, plan reviewers, field crews and MS4 managers.
Every lesson cites the permit, manual or rule it teaches, down to the section and page.</p>
<div class="actions"><a class="btn sun" href="courses/index.html">Browse courses</a>
<a class="btn ghost" href="credentials/index.html">Find what your state requires</a></div>
</div>
<div class="hero-art">{art.rainy_hero()}</div>
{art.ground_strip()}
</section>
<section class="start-panel-home" aria-labelledby="roles">
<h2 id="roles" class="h3">Start from the work you do</h2>
<ul class="role-list">{roles}</ul>
<p class="small muted start-foot">New to stormwater? Everyone begins with
<a href="courses/stormwater-regulatory-foundations/index.html">Regulatory foundations</a>.</p></section></div>

"""
    return page(cfg, "Free stormwater training", body, up,
                description="Free stormwater training, exam prep and credential requirements for every state.")


def _steps_html() -> str:
    steps = [("Interview", "A 60 to 90 minute call with you and your leads about your permit, roles and priorities."),
             ("Build", "We assemble a track per role from national, state and regional courses, then write lessons on your own documents."),
             ("Review", "Your reviewer checks every lesson against its source and signs off."),
             ("Launch and keep current", "Staff start learning. We update lessons when your permit or manual changes.")]
    return '<ol class="steps">' + "".join(
        f'<li><span class="n" aria-hidden="true">{i}</span><h3><span class="sr-only">Step {i}: </span>{e(t)}</h3><p>{e(d)}</p></li>' for i, (t, d) in enumerate(steps, 1)) + "</ol>"


# Catalog sections, in the order a newcomer needs them. Unwritten courses sit in a folded list at the end.
CATALOG_SECTIONS = [
    ("core-skills", "Core skills", "Start here. The federal rules and field skills every stormwater job builds on."),
    ("exam-prep", "Exam prep", "Study companions for national certification exams. Each one links to the issuer's own rules."),
    ("state-local", "State and local courses", "What changes where you work: state permits, and local manuals and programs."),
]


def _catalog_section(lib, c: Course) -> str:
    kind = _layer_kind(lib, c.mod.layer)
    if kind == "core":
        return "core-skills"
    if kind == "national":
        return "exam-prep"
    return "state-local"


def catalog_html(cfg, courses, lib, creds) -> str:
    up = "../"
    places = {}
    groups: dict[str, list[str]] = {k: [] for k, _t, _d in CATALOG_SECTIONS}
    soon = []
    # Regulatory foundations is where everyone begins, so it leads the core skills.
    ordered = sorted(courses, key=lambda c: c.id != "stormwater-regulatory-foundations")
    for c in ordered:
        mod = c.mod
        place = _place(mod.layer)
        if place != "national":
            places[place] = _place_label(lib, mod.layer)
        for v in c.versions[1:]:
            places[v.slug] = v.label
        status = _status(mod)
        href = _course_href(c, None, up)
        extra_places = " ".join(v.slug for v in c.versions[1:])
        scope = _place_label(lib, mod.layer)
        attrs = (f'data-roles="{" ".join(_roles_of(mod))}" data-place="{e(place)}" data-status="{e(status)}"'
                 f' data-state="{e(_state_of(lib, mod.layer))}" data-extra="{e(extra_places)}"')
        if not c.versions:
            where = scope if place != "national" else "National"
            soon.append(((where != "National", where, mod.title),
                         f'<li {attrs}><a href="{href}"><b>{e(mod.title)}</b>'
                         f'<span>{e(where)}, {len(mod.lessons)} lessons planned</span></a></li>'))
            continue
        local_versions = ", ".join(v.label for v in c.versions[1:])
        meta = (f"{scope}, " if place != "national" else "") + f'{_minutes(c)} min, {len(c.base.data["lessons"])} lessons'
        if local_versions:
            meta += f", also a {local_versions} version"
        topic = topic_of(mod)
        section = _catalog_section(lib, c)
        # The band says what is most useful in each section: the topic for core skills, the place for local courses.
        if place != "national":
            tags = f'<span class="tag local">{e(scope)}</span>'
        elif section == "core-skills":
            tags = f'<span class="tag">{e(TOPICS[topic])}</span>'
        else:
            tags = ""
        start = ('<span class="start-here">Start here</span>' if c.id == "stormwater-regulatory-foundations" else "")
        groups[section].append(
            f'<li {attrs} data-course="{e(c.id)}">'
            f'<a class="card t-{topic}" href="{href}">'
            f'<span class="card-band"><span class="tags">{start}{tags}</span>{art.icon(topic, 48)}</span>'
            f'<span class="card-body"><span class="c-title">{_split_title(mod.title)}</span>'
            f'<span class="c-sum">{e(mod.meta.get("summary", ""))}</span>'
            f'<span class="c-meta"><b>{e(meta)}</b><span class="c-done" data-card-progress></span></span>'
            f'<span class="s-bar" aria-hidden="true" hidden><span></span></span></span></a></li>')
    state_prompt = f"""<div class="state-prompt" data-state-prompt hidden>{art.rainy(40, "curious")}
<p><b>Which state do you work in?</b> Pick it to see its courses. The site remembers it.</p>
<select data-state-field aria-label="Your state"><option value="">Choose a state</option>{_state_options()}</select>
<button type="button" class="btn small" data-all-states>Show all states</button></div>
<p class="state-note" data-state-note hidden><span></span> <button type="button" class="linkish" data-change-state>Change state</button>
<button type="button" class="linkish" data-all-states>Show all states</button></p>"""
    sections = "".join(
        f'<section class="cat-section" id="{key}" aria-labelledby="{key}-h" data-cat-section>'
        f'<div class="cat-head"><h2 id="{key}-h" class="h3">{e(title)} <span class="count" data-section-count>{len(groups[key])}</span></h2>'
        f'<p class="muted">{e(desc)}</p></div>'
        f'{state_prompt if key == "state-local" else ""}'
        f'<ul class="card-grid" data-course-list>{"".join(groups[key])}</ul>'
        f'<p class="small muted empty" data-empty hidden>No {e(title.lower())} match these filters.</p></section>'
        for key, title, desc in CATALOG_SECTIONS if groups[key])
    jump = "".join(f'<a href="#{key}">{e(title)} <span>{len(groups[key])}</span></a>'
                   for key, title, _d in CATALOG_SECTIONS if groups[key])
    if soon:
        jump += f'<a href="#in-development">In development <span>{len(soon)}</span></a>'
        sections += f"""<section class="cat-section" id="in-development" aria-labelledby="dev-h" data-cat-section>
<details class="soon-box"><summary><span class="cat-head"><span id="dev-h" class="h3">In development <span class="count" data-section-count>{len(soon)}</span></span>
<span class="muted">Outlines for courses we are writing next, mostly state certification prep. Open one to see its planned lessons.</span></span></summary>
<ul class="soon-list" data-course-list>{''.join(h for _k, h in sorted(soon))}</ul>
<p class="small muted empty" data-empty hidden>None match these filters.</p></details></section>"""
    chips = '<button type="button" class="chip" data-role-filter="all" aria-pressed="true">All roles</button>' + "".join(
        f'<button type="button" class="chip" data-role-filter="{rid}" aria-pressed="false">{e(label)}</button>'
        for rid, label, _a in ROLES)
    ready = sum(1 for c in courses if c.versions)
    body = f"""<div class="wrap page">
<div class="cat-top">
<div><h1 class="title squiggle">Courses</h1>
<p class="lede" style="margin-top:14px">{ready} free, self-paced courses. Start with the core skills, add exam prep for the
credential you need, then the course for your state.</p></div>
<label class="search-box">Search courses
<input type="search" id="search" data-search placeholder="Try silt fence or outfall screening"></label></div>
<div class="toolbar">
<div class="filters" role="group" aria-label="Filter by role">{chips}</div></div>
<nav class="jump" aria-label="Course sections">{jump}</nav>
<p class="small muted" style="margin-top:14px" aria-live="polite"><span data-course-count>Showing {ready} of {ready} courses</span></p>
{sections}
<noscript><p class="small" style="margin-top:12px">Filters need JavaScript. Every course is listed above.</p></noscript>
</div>"""
    return page(cfg, "Courses", body, up, "courses", "Free stormwater courses and exam prep.")


def course_html(cfg, course: Course, version: Version, lib, creds) -> str:
    up = "../../" if not version.slug else "../../../"
    mod, d = course.mod, version.data
    base_layer = mod.layer
    vlinks = ""
    if len(course.versions) > 1:
        vlinks = '<div class="versions" role="navigation" aria-label="Version"><span class="v-label">Version</span>' + "".join(
            f'<a href="{_course_href(course, v, up)}"{CURRENT if v is version else ""}>{e(v.label)}</a>'
            for v in course.versions) + "</div>"
        note = ("The national version follows federal rules. Pick your state to see what changes where you work."
                if not version.slug else
                f"This version adds what is specific to {version.label}. Highlighted lessons and objectives are local.")
        vlinks += f'<p class="small v-note">{e(note)}</p>'
    base_objs = set(course.base.data["objectives"])
    objs = "".join(f'<li{"" if o in base_objs or not version.slug else " class=local"}>{e(o)}</li>' for o in d["objectives"])
    lessons = []
    for i, l in enumerate(d["lessons"], 1):
        local = l["layer"] != base_layer and bool(version.slug)
        key = f'{course.id}/{version.slug or "base"}/{l["id"]}'
        lessons.append(
            f'<li{" class=local" if local else ""}><a href="{_course_href(course, version, up, l["id"])}">'
            f'<span class="n">{i}</span><span class="t"><b>{e(l["title"])}</b>{"<span>Added for " + e(version.label) + "</span>" if local else ""}</span>'
            f'<span class="m"><span class="done" data-progress-key="{e(key)}" hidden>Read. </span>{l["minutes"]} min</span></a></li>')
    if d["quiz"]:
        qkey = f'{course.id}/{version.slug or "base"}'
        lessons.append(
            f'<li><a href="{_course_href(course, version, up, "quiz")}"><span class="n">{len(d["lessons"]) + 1}</span>'
            f'<span class="t"><b>Module quiz</b><span>{len(d["quiz"]["questions"])} questions. Pass at {d["quiz"]["passing_score"]} percent.</span></span>'
            f'<span class="m"><span class="done" data-quiz-key="{e(qkey)}" hidden></span></span></a></li>')
    srcs = {}
    for l in d["lessons"]:
        for c in l["citations"]:
            srcs.setdefault(c["id"], (c["title"], c["publisher"], c["url"], set()))[3].add(c.get("section") or "")
    src_html = "".join(
        f'<li><b><a href="{e(url)}">{e(title)}</a></b><span class="muted">{e(pub)}'
        f'{": " + e(", ".join(sorted(s for s in secs if s))) if any(secs) else ""}</span></li>'
        for title, pub, url, secs in srcs.values())
    prep = [p for p in mod.meta.get("prepares_for", []) if p in creds]
    prep_html = ""
    if prep:
        prep_html = '<div class="panel"><h2>Helps you prepare for</h2><ul class="src-list">' + "".join(
            f'<li><a href="{up}credentials/{e(p)}/index.html">{e(creds[p]["name"])}</a></li>' for p in prep) + "</ul></div>"
    first = d["lessons"][0]["id"] if d["lessons"] else "quiz"
    review = d["review"]
    status = review.get("status")
    # Lesson keys and links, so academy.js can turn Start into Continue and show how far along you are.
    plan = [{"k": f'{course.id}/{version.slug or "base"}/{l["id"]}', "h": _course_href(course, version, up, l["id"]),
             "t": l["title"]} for l in d["lessons"]]
    plan_json = e(json.dumps(plan, separators=(",", ":")))
    start_href = _course_href(course, version, up, first)
    start_meta = f"{d['minutes']} min, {len(d['lessons'])} lessons{' and a quiz' if d['quiz'] else ''}"
    reviewed = (f"Reviewed by {e(str(review.get('reviewed_by')))}, {e(str(review.get('last_reviewed')))}."
                if status == "approved" else "Review in progress.")
    place_kicker = "National course" if version.layer in ("core", "national") else f"{version.label} course"
    # On the national version, point people whose saved state has its own version straight to it (shown by academy.js).
    nudges = "" if version.slug else "".join(
        f'<p class="state-nudge" data-for-state="{e(_state_of(lib, v.layer))}" hidden>{art.rainy(36, "happy")}'
        f'<span>There is a {e(v.label)} version of this course with the rules where you work. '
        f'<a href="{_course_href(course, v, up)}">Switch to the {e(v.label)} version</a></span></p>'
        for v in course.versions[1:] if _state_of(lib, v.layer))
    body = f"""<div class="wrap page">
{crumbs(up, [("courses/index.html", "Courses")] + ([(_course_href(course, None, ""), mod.title)] if version.slug else []), version.label + " version" if version.slug else mod.title)}
<div class="course-hero t-{topic_of(mod)}"><div class="ch-text">
<p class="tags"><span class="tag">{e(TOPICS[topic_of(mod)])}</span><span class="tag{'' if not version.slug and base_layer in ('core', 'national') else ' local'}">{e(place_kicker)}{', with local versions' if len(course.versions) > 1 and not version.slug else ''}</span>{_review_tag(status, "course")}</p>
<h1 class="title course-title">{_split_title(mod.title)}</h1>
<p class="lede">{e(d['summary'])}</p>
{vlinks}</div>
<div class="panel start-panel" data-course-plan="{plan_json}">{art.rainy(48)}<p class="big-num">{d['minutes']} min</p>
<p class="muted small" data-course-progress>{len(d['lessons'])} lessons{' and a quiz' if d['quiz'] else ''}.</p>
<p style="margin-top:16px"><a class="btn primary" data-start style="display:block;text-align:center" href="{start_href}">Start course</a></p>
<p class="small muted" style="margin-top:12px">No account needed. Progress is saved in this browser.</p></div></div>
<div class="start-mobile" data-course-plan="{plan_json}"><div><b data-course-progress>{e(start_meta)}</b></div>
<a class="btn primary" data-start href="{start_href}">Start course</a></div>
{nudges}
<div class="row course-body">
<div class="main-col">
<h2 class="h3 squiggle">Lessons</h2>
<ol class="lesson-list">{''.join(lessons)}</ol>
{_pictures_strip(course, version, up, lib)}
</div>
<aside class="side-col">
<div class="panel objectives-panel"><h2>What you will be able to do</h2><ul class="objectives">{objs}</ul></div>
{prep_html}
<details class="panel src-fold"><summary><h2>Sources</h2><span class="count">{len(srcs)}</span></summary><ul class="src-list">{src_html}</ul>
<p class="small muted" style="margin-top:16px;padding-top:14px;border-top:1px solid var(--rule)">{reviewed} Version {e(str(d['version']))}.</p></details>
</aside></div></div>"""
    return page(cfg, f"{mod.title}{'' if not version.slug else ' (' + version.label + ')'}", body, up, "courses", d["summary"])


def _pictures_strip(course: Course, version: Version, up: str, lib, limit: int = 4) -> str:
    """'In pictures': a few of the course's figures, each linking to the lesson that shows it."""
    images = images_by_id(lib.root)
    seen, items = set(), []
    for l in version.data["lessons"]:
        for iid in l.get("figures", []):
            if iid in seen or iid not in images:
                continue
            seen.add(iid)
            rec = images[iid]
            items.append(f'<li><a href="{_course_href(course, version, up, l["id"])}">'
                         f'<span class="pic-thumb"><img src="{up}images/{thumb_src(rec)}" alt="" loading="lazy"></span>'
                         f'<span class="pic-title">{e(rec["title"])}</span><span class="pic-where">{e(l["title"])}</span></a></li>')
    if not items:
        return ""
    more = (f'<p class="small muted pics-more">{len(items) - limit} more in the lessons.</p>' if len(items) > limit else "")
    return (f'<section class="pics" aria-labelledby="pics-h"><h2 id="pics-h" class="h3">In pictures</h2>'
            f'<ul class="pics-row">{"".join(items[:limit])}</ul>{more}</section>')


def _figure_uses(courses: list[Course]) -> dict[str, list[dict]]:
    """Which lessons show each image, for the image pages."""
    uses: dict[str, list[dict]] = {}
    for c in courses:
        for v in c.versions:
            for l in v.data["lessons"]:
                if v.slug and l["layer"] == c.mod.layer:
                    continue  # national lessons are listed once, from the base version
                for iid in l.get("figures", []):
                    uses.setdefault(iid, []).append({
                        "h": _course_href(c, v, "", l["id"]), "t": l["title"],
                        "c": c.mod.title + (f" ({v.label})" if v.slug else "")})
    return uses


def _split_title(title: str) -> str:
    """Long course titles read better as a short name plus a subtitle: 'CESSWI: exam prep for ...'."""
    head, sep, tail = title.partition(": ")
    if not sep or len(head) > 60:
        return e(title)
    return f'{e(head)}<span class="t-sub">{e(tail[:1].upper() + tail[1:])}</span>'


def _review_tag(status: str, what: str) -> str:
    if status == "approved":
        return ""
    return (f'<span class="tag review" title="Written from the cited sources and waiting for approval by a '
            f'subject-matter reviewer. Check the sources before relying on this {what}.">In expert review</span>')


def _outline(html_text: str) -> tuple[str, list[tuple[str, str]]]:
    """Give each lesson sub-heading an id, and return the (id, text) list for the 'On this page' outline."""
    found: list[tuple[str, str]] = []
    used: set[str] = set()

    def fix(m):
        attrs, inner = m.group(1) or "", m.group(2)
        text = re.sub(r"<[^>]+>", "", inner).strip()
        if "id=" in attrs:
            hid = re.search(r'id="([^"]+)"', attrs).group(1)
        else:
            base = re.sub(r"[^a-z0-9]+", "-", html.unescape(text).lower()).strip("-")[:48] or "part"
            hid, n = base, 2
            while hid in used:
                hid, n = f"{base}-{n}", n + 1
            attrs = f' id="{hid}"' + attrs
        used.add(hid)
        found.append((hid, text))
        return f"<h3{attrs}>{inner}</h3>"

    return re.sub(r"<h3(\s[^>]*)?>(.*?)</h3>", fix, html_text, flags=re.S), found


def _issue_link(cfg: dict, title: str, where: str) -> str:
    repo = cfg.get("repo_url")
    if not repo or "github.com" not in repo:
        return ""
    q = urllib.parse.urlencode({"title": f"Problem in lesson: {title}",
                                "body": f"Page: {where}\n\nWhat is wrong or out of date?\n\n"})
    return f'<a class="linkish" href="{e(repo.rstrip("/"))}/issues/new?{e(q)}">Report a problem with this lesson</a>'


def _course_nav(course: Course, version: Version, up: str, current: str, on_page: str = "") -> str:
    """The "In this course" outline shared by every lesson and the quiz."""
    vkey = version.slug or "base"
    nav = []
    for i, x in enumerate(version.data["lessons"]):
        key = f"{course.id}/{vkey}/{x['id']}"
        here = x["id"] == current
        cur = ' aria-current="page"' if here else ""
        nav.append(f'<li><a href="{_course_href(course, version, up, x["id"])}"{cur}>'
                   f'<span class="tick" aria-hidden="true"><span data-progress-key="{e(key)}" hidden>&#10003;</span><span class="num">{i + 1}</span></span>'
                   f'{e(x["title"])}</a>{on_page if here else ""}</li>')
    if version.data["quiz"]:
        cur = ' aria-current="page"' if current == "quiz" else ""
        nav.append(f'<li><a href="{_course_href(course, version, up, "quiz")}"{cur}><span class="tick"></span>Module quiz</a></li>')
    return ('<nav class="lesson-nav" aria-labelledby="ln-h"><h2 id="ln-h">In this course</h2><ol>'
            + "".join(nav) + "</ol></nav>")


def lesson_html(cfg, course: Course, version: Version, idx: int, sources: dict, video: dict | None = None) -> str:
    up = "../../../" if not version.slug else "../../../../"
    d = version.data
    lessons = d["lessons"]
    l = lessons[idx]
    total = len(lessons) + (1 if d["quiz"] else 0)
    vkey = version.slug or "base"
    lesson_body, parts = _outline(localize(lessons[idx]["html"], up + "images/files/", up + "images/"))
    on_page = ""
    if len(parts) >= 2:
        on_page = ('<ol class="on-page" aria-label="On this page" data-on-page>' + "".join(
            f'<li><a href="#{e(hid)}">{text}</a></li>' for hid, text in parts) + "</ol>")
    nav = _course_nav(course, version, up, l["id"], on_page)
    cites = []
    for n, c in enumerate(l["citations"], 1):
        src = sources.get(c["id"], {})
        exp = ""
        if src.get("expires"):
            exp = f'<p class="exp">Expires {e(_date(src["expires"]))}. This lesson is re-checked when it is reissued.</p>'
        where = ", ".join(x for x in [("Section " + c["section"]) if c.get("section") and c["section"][:1].isdigit()
                                      else c.get("section"), ("pages " if "-" in str(c.get("pages") or "") else "page ") + str(c["pages"]) if c.get("pages") else None] if x)
        meta = ". ".join(x for x in [e(c["publisher"]), e(c["edition"]) if c.get("edition") else "", e(where) if where else ""] if x)
        cites.append(f'<li id="src-{n}"><span class="n" aria-hidden="true">{n}</span><div>'
                     f'<a href="{e(c["url"])}">{e(c["title"])}</a><span class="src-meta">{meta}</span>'
                     f'{"<span class=src-note>" + e(c["note"]) + "</span>" if c.get("note") else ""}{exp}</div></li>')
    local = l["layer"] != course.mod.layer
    kicker = (f'<p class="tags">{"<span class=" + chr(34) + "tag local" + chr(34) + ">" + e(_place_label_from(version, l["layer"])) + " lesson</span>" if local else ""}'
              f'{_review_tag(d["review"].get("status"), "lesson")}<span class="muted small">{l["minutes"]} minutes</span></p>')
    prev_href = _course_href(course, version, up, lessons[idx - 1]["id"]) if idx > 0 else _course_href(course, version, up)
    prev_label = "Previous lesson" if idx > 0 else "Course overview"
    if idx + 1 < len(lessons):
        next_href, next_label = _course_href(course, version, up, lessons[idx + 1]["id"]), f"Next: {lessons[idx + 1]['title']}"
    elif d["quiz"]:
        next_href, next_label = _course_href(course, version, up, "quiz"), "Next: module quiz"
    else:
        next_href, next_label = _course_href(course, version, up), "Back to the course"
    nxt = f'<a class="btn primary" href="{next_href}">{e(next_label)}</a>'
    bar_next = f'<a class="bar-next" href="{next_href}" aria-label="{e(next_label)}">{"Next" if idx + 1 < total else "Done"}</a>'
    pct = round(100 * (idx + 1) / total)
    course_label = course.mod.title.split(":")[0] + (f" ({version.label})" if version.slug else "")
    body = f"""<div class="lesson-bar"><div class="wrap">
{crumbs(up, [("courses/index.html", "Courses"), (_course_href(course, version, ""), course_label)], f"Lesson {idx + 1} of {len(lessons)}")}
<div class="meter" role="progressbar" aria-label="Place in course" aria-valuenow="{pct}" aria-valuemin="0" aria-valuemax="100"><div style="width:{pct}%"></div></div>
<div style="display:flex;gap:8px"><button type="button" class="tool" data-text-size>Larger text</button>
<button type="button" class="tool" onclick="window.print()">Print</button>{bar_next}</div>
</div></div>
<div class="wrap lesson-layout">
{nav}
<article class="lesson-main">
{kicker}
<h1 class="squiggle">{e(l['title'])}</h1>
{card_html(video, up, l["citations"], sources) if video else ""}
<div class="prose">{lesson_body}</div>
<section class="lesson-sources" aria-labelledby="src-h"><h2 id="src-h">Sources for this lesson</h2><ol>{''.join(cites)}</ol></section>
<div class="pager"><a href="{prev_href}" style="font-weight:700">{prev_label}</a>
{_issue_link(cfg, l['title'], f"courses/{course.id}/{version.slug + '/' if version.slug else ''}{l['id']}/")}
{nxt}</div>
</article>
</div>{'<script src="' + up + 'assets/figures.js" defer></script>' if l.get("figures") else ""}"""
    return page(cfg, l["title"], body, up, "courses", body_attrs=f' class="player" data-lesson="{e(course.id)}/{e(vkey)}/{e(l["id"])}"')


def _place_label_from(version: Version, layer: str) -> str:
    if layer in ("core", "national"):
        return "National"
    return version.label if layer == version.layer else layer.split("/")[-1].upper()


def _date(v) -> str:
    if isinstance(v, (dt.date, dt.datetime)):
        return v.strftime("%B %-d, %Y")
    try:
        return dt.date.fromisoformat(str(v)).strftime("%B %-d, %Y")
    except ValueError:
        return str(v)


def quiz_html(cfg, course: Course, version: Version) -> str:
    up = "../../../" if not version.slug else "../../../../"
    d = version.data
    q = d["quiz"]
    key = f"{course.id}/{version.slug or 'base'}"
    qs = []
    for i, x in enumerate(q["questions"], 1):
        multi = x["type"] == "multiple"
        kind = "checkbox" if multi else "radio"
        choices = "".join(
            f'<label class="choice"><input type="{kind}" name="q{i}" value="{j}"><span>{e(str(c))}</span></label>'
            for j, c in enumerate(x["choices"]))
        cite = x["citation"]
        qs.append(f"""<fieldset class="question" id="q-{i}" data-answer="{','.join(str(a) for a in x['answer'])}">
<legend>{i}. {e(x['prompt'])}</legend>{'<p class="hint">Choose all that apply.</p>' if multi else ''}
{choices}
<div class="feedback" hidden><p><b data-verdict></b> {e(x['explanation'])}</p>
<p class="small" style="margin-top:6px">Source: <a href="{e(cite['url'])}">{e(cite['text'])}</a></p></div>
</fieldset>""")
    course_label = course.mod.title + (f" ({version.label})" if version.slug else "")
    body = f"""<div class="lesson-bar"><div class="wrap">
{crumbs(up, [("courses/index.html", "Courses"), (_course_href(course, version, ""), course_label)], "Module quiz")}
<div class="meter" role="progressbar" aria-label="Questions answered" aria-valuenow="0" aria-valuemin="0" aria-valuemax="100" data-quiz-meter hidden><div style="width:0%"></div></div>
<div style="display:flex;gap:8px"><button type="button" class="tool" data-text-size>Larger text</button></div></div></div>
<div class="wrap lesson-layout">
{_course_nav(course, version, up, "quiz")}
<article class="lesson-main">
<div class="quiz-head">{art.rainy(64, "curious")}<h1>Module quiz</h1></div>
<p class="lede" style="margin-top:14px">{len(q['questions'])} questions. Pass at {q['passing_score']} percent. Each answer shows
the source it comes from.</p>
<p class="quiz-count" data-quiz-count hidden aria-live="polite"></p>
<form data-quiz="{e(key)}" data-pass="{q['passing_score']}" data-title="{e(course.mod.title)}{' (' + e(version.label) + ')' if version.slug else ''}">
{''.join(qs)}
<p style="margin-top:28px" data-quiz-submit><button class="btn primary" type="submit">Check my answers</button></p>
<noscript><p class="banner">Checking answers needs JavaScript.</p></noscript>
</form>
<div data-quiz-result hidden tabindex="-1" role="status"><p class="h3" data-score></p><p style="margin-top:8px" data-outcome></p>
<div data-missed hidden style="margin-top:14px"><p style="font-weight:700">Questions to review</p><ul class="missed-list"></ul></div>
<div data-record hidden style="margin-top:14px"><p class="small" data-record-note>Sign in on <a href="{up}account/index.html">My learning</a>
and pass the quiz there to earn a certificate you can verify. Or print this page as your record.</p>
<p style="margin-top:10px"><button class="btn small" type="button" onclick="window.print()">Print my result</button>
<a class="btn small" href="{up}progress/index.html">My learning</a></p></div></div>
</article>
</div>"""
    return page(cfg, f"Quiz: {course.mod.title}", body, up, "courses", body_attrs=' class="player"')


def quiz_keys(courses: list[Course]) -> dict:
    """Answer keys the API grades against: /data/quizzes.json. The same answers are already in each quiz page."""
    out = {}
    for c in courses:
        for v in c.versions:
            q = v.data["quiz"]
            if not q:
                continue
            out[f"{c.id}/{v.slug or 'base'}"] = {
                "title": c.mod.title + (f" ({v.label})" if v.slug else ""),
                "minutes": v.data["minutes"],
                "pass": q["passing_score"],
                "status": _status(c.mod),
                "answers": [list(x["answer"]) for x in q["questions"]],
            }
    return out


def stub_html(cfg, course: Course, lib, creds) -> str:
    up = "../../"
    m = course.mod.meta
    prep = [p for p in m.get("prepares_for", []) if p in creds]
    body = f"""<div class="wrap page reading">
{crumbs(up, [("courses/index.html", "Courses"), ("courses/index.html#in-development", "In development")], course.mod.title)}
<p class="kicker local">{e(_place_label(lib, course.mod.layer))} course, in development</p>
<h1 class="title" style="margin-top:8px">{e(course.mod.title)}</h1>
<p class="lede" style="margin-top:18px">{e(m.get('summary', ''))}</p>
<p class="banner"><b>Not written yet.</b> This is the outline. The lessons are written once the issuer's current rules are confirmed.</p>
<h2 class="h3" style="margin-top:36px">Planned objectives</h2><ul class="objectives">{''.join(f'<li>{e(o)}</li>' for o in m.get('objectives', []))}</ul>
<h2 class="h3" style="margin-top:36px">Planned lessons</h2><ol class="objectives">{''.join(f'<li>{e(l.title)}</li>' for l in course.mod.lessons)}</ol>
{'<h2 class="h3" style="margin-top:36px">For the credential</h2><ul class="objectives">' + ''.join(f'<li><a href="{up}credentials/{e(p)}/index.html">{e(creds[p]["name"])}</a></li>' for p in prep) + '</ul>' if prep else ''}
</div>"""
    return page(cfg, course.mod.title, body, up, "courses")


def _prep_for(cred: dict, by_id: dict[str, Course]) -> Course | None:
    for p in cred.get("prep_modules") or []:
        if p in by_id:
            return by_id[p]
    return None


def credentials_index_html(cfg, creds, atlas, roles, by_id) -> str:
    up = "../"
    data = {"states": {}, "credentials": {}, "roleLabels": roles, "statusLabels": STATUS_LABELS}
    for code, name in STATE_NAMES.items():
        st = atlas.get(code) or {}
        data["states"][code] = {"name": name, "status": st.get("status", "not_checked"), "headline": st.get("headline"),
                                "roles": st.get("roles", []), "href": f"../states/{code.lower()}/index.html"}
    for cid, c in creds.items():
        prep = _prep_for(c, by_id)
        data["credentials"][cid] = {
            "name": c["name"], "href": f"{cid}/index.html",
            "prep": {"title": prep.mod.title, "href": f"../courses/{prep.id}/index.html"} if prep and prep.versions else None}
    state_opts = '<option value="">Choose a state</option>' + _state_options()
    role_opts = "".join(f'<option value="{e(k)}">{e(v)}</option>' for k, v in roles.items())
    payload = json.dumps(data).replace("</", "<\\/")
    body = f"""<div class="wrap page">{certify_tabs(up, "finder")}
<h1 class="title squiggle">Credential finder</h1>
<p class="lede" style="margin-top:14px">Who must hold which credential to inspect sites, prepare SWPPPs or inspect permanent
practices, state by state, quoted from the permit or rule.</p>
<form class="finder-form panel" data-finder style="margin-top:28px">
<label>State<select name="state" data-state-field required>{state_opts}</select></label>
<label>Role<select name="role"><option value="all">Any role</option>{role_opts}</select></label>
<button class="btn dark" type="submit">Show requirements</button></form>
<div class="cred-results" data-finder-results aria-live="polite"><noscript><p>The finder needs JavaScript. Use
<a href="../states/index.html">the list of states</a> instead.</p></noscript></div>
<script type="application/json" id="finder-data">{payload}</script>
<p class="small muted" style="margin-top:32px">Looking for a specific credential? See <a href="all/index.html">all {len(creds)} credentials</a>.
Requirement data from <a href="https://stormwateratlas.com/training/">Stormwater Atlas</a>, CC BY 4.0.</p>
</div>"""
    return page(cfg, "Credential finder", body, up, "certify",
                "Stormwater credential requirements for every state, with the permit's own words.")


def _cred_where(c: dict) -> str:
    """Where a credential is required or accepted. Programs no state rule names are local or voluntary, not national."""
    a = c.get("atlas") or {}
    states = sorted({w["state"] for w in a.get("required_or_accepted_in") or []})
    if states:
        return ", ".join(states)
    scope = a.get("scope") or ""
    if scope == "national":
        return "National, voluntary"
    return f"{STATE_NAMES.get(scope, scope)}, voluntary or local" if scope else "Voluntary"


def credentials_all_html(cfg, creds, by_id) -> str:
    up = "../../"
    rows = []
    for c in sorted(creds.values(), key=lambda c: c["name"].lower()):
        a = c.get("atlas") or {}
        prep = _prep_for(c, by_id)
        prep_cell = (f'<a href="{up}courses/{e(prep.id)}/index.html">Free prep course</a>' if prep and prep.versions
                     else '<span class="muted">In development</span>' if prep else "")
        rows.append(f'<tr data-row><td><a href="../{e(c["id"])}/index.html">{e(c["name"])}</a></td><td data-l="Issued by">{e(a.get("provider") or "")}</td>'
                    f'<td data-l="Where">{e(_cred_where(c))}</td><td data-l="Prep">{prep_cell}</td></tr>')
    body = f"""<div class="wrap page">{certify_tabs(up, "all")}
<div class="cat-top"><div><h1 class="title squiggle">All credentials</h1>
<p class="lede" style="margin-top:14px">{len(creds)} stormwater credentials, who issues them and where a state rule requires
or accepts them.</p></div>
<label class="search-box">Filter credentials<input type="search" data-row-filter placeholder="Try CESSWI, Florida or EnviroCert"></label></div>
<div class="scroll-x" style="margin-top:24px"><table class="data cred-table"><thead><tr><th scope="col">Credential</th>
<th scope="col">Issued by</th><th scope="col">Required or accepted in</th><th scope="col">Prep</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<p class="small muted" style="margin-top:16px" data-row-count></p>
<p class="small muted" style="margin-top:16px">Requirement data from <a href="https://stormwateratlas.com/training/">Stormwater Atlas</a>,
CC BY 4.0. Exam, cost and renewal details are checked against each issuer's own pages before we show them.</p>
</div>"""
    return page(cfg, "All credentials", body, up, "certify", "Every stormwater credential, its issuer and where it is required.")


def _fact(label: str, value) -> str:
    shown = e(str(value)) if value not in (None, "", []) else '<span class="tbd">Being confirmed with the issuer</span>'
    return f"<dt>{e(label)}</dt><dd>{shown}</dd>"


def credential_html(cfg, c: dict, roles: dict, by_id: dict[str, Course]) -> str:
    up = "../../"
    a = c.get("atlas") or {}
    exam = c.get("exam") or {}
    renewal = c.get("renewal") or {}
    provider = e(a.get("provider") or "")
    if a.get("url"):
        provider = f'<a href="{e(a["url"])}">{provider or e(a["url"])}</a>'
    where = a.get("required_or_accepted_in") or []
    where_html = "".join(
        f'<li><a href="{up}states/{e(w["state"].lower())}/index.html">{e(STATE_NAMES.get(w["state"], w["state"]))}</a>'
        f'<span class="muted">: {e(roles.get(w.get("role"), w.get("role") or ""))}</span></li>' for w in where)
    prep = _prep_for(c, by_id)
    prep_html = ""
    if prep:
        status = "Free prep course" if prep.versions else "Prep course in development"
        prep_html = (f'<div class="panel"><h2>{status}</h2><p style="font-weight:700">{e(prep.mod.title)}</p>'
                     f'<p style="margin-top:12px"><a class="btn primary small" href="{up}courses/{e(prep.id)}/index.html">'
                     f'{"Start prep course" if prep.versions else "See the outline"}</a></p></div>')
    verified = c.get("status") == "verified"
    body = f"""<div class="wrap page">{certify_tabs(up, "all")}
{crumbs(up, [("credentials/index.html", "Get certified"), ("credentials/all/index.html", "All credentials")], c['name'])}
<div class="row"><div class="main-col">
<h1 class="title" style="max-width:24ch">{e(c['name'])}</h1>
{'' if verified else '<p class="banner">We have not yet checked this credential against the issuer&#39;s current pages. Facts still being confirmed are marked.</p>'}
<dl class="facts" style="margin-top:28px">
<dt>Issued by</dt><dd>{provider or '<span class="tbd">Being confirmed</span>'}</dd>
{_fact("Eligibility", c.get("eligibility"))}{_fact("Exam format", exam.get("format"))}
{_fact("Questions and time", f"{exam['questions']} questions, {exam['minutes']} minutes" if exam.get("questions") and exam.get("minutes") else None)}
{_fact("Passing score", exam.get("passing_score"))}{_fact("Cost", c.get("cost"))}
{_fact("Renewal", f"Every {renewal['period_years']} years" if renewal.get("period_years") else None)}
{_fact("Continuing education", renewal.get("continuing_education"))}{_fact("Last verified", c.get("last_verified"))}
</dl>
{'<h2 class="h3" style="margin-top:40px">Required or accepted in</h2><ul class="objectives">' + where_html + '</ul>' if where_html else ''}
</div><aside class="side-col">{prep_html}</aside></div></div>"""
    return page(cfg, c["name"], body, up, "certify")


# Tile-grid map of the states: (column, row). One square per state, DC included, roughly where each sits.
STATE_TILES = {
    "AK": (0, 0), "ME": (11, 0), "VT": (10, 1), "NH": (11, 1),
    "WA": (1, 2), "ID": (2, 2), "MT": (3, 2), "ND": (4, 2), "MN": (5, 2), "IL": (6, 2), "WI": (7, 2), "MI": (8, 2),
    "NY": (9, 2), "RI": (10, 2), "MA": (11, 2),
    "OR": (1, 3), "NV": (2, 3), "WY": (3, 3), "SD": (4, 3), "IA": (5, 3), "IN": (6, 3), "OH": (7, 3), "PA": (8, 3),
    "NJ": (9, 3), "CT": (10, 3),
    "CA": (1, 4), "UT": (2, 4), "CO": (3, 4), "NE": (4, 4), "MO": (5, 4), "KY": (6, 4), "WV": (7, 4), "VA": (8, 4),
    "MD": (9, 4), "DE": (10, 4),
    "AZ": (2, 5), "NM": (3, 5), "KS": (4, 5), "AR": (5, 5), "TN": (6, 5), "NC": (7, 5), "SC": (8, 5), "DC": (9, 5),
    "OK": (4, 6), "LA": (5, 6), "MS": (6, 6), "AL": (7, 6), "GA": (8, 6),
    "HI": (0, 7), "TX": (4, 7), "FL": (9, 7),
}
# Legend order, strongest requirement first. Each status has its own fill on the map and stripe in the list.
STATUS_ORDER = ["state_credential", "credential_options", "training_required", "voluntary", "no_credential", "not_checked"]


def _state_map(statuses: dict, have_courses: set) -> str:
    step, size = 60, 54
    tiles = []
    for code, (col, row) in STATE_TILES.items():
        status = statuses.get(code, "not_checked")
        x, y = col * step, row * step
        dot = (f'<circle cx="{x + size - 9}" cy="{y + 9}" r="4.5" class="m-dot"/>' if code in have_courses else "")
        tiles.append(f'<a href="{code.lower()}/index.html" tabindex="-1" class="m-tile s-{status}" data-status="{status}">'
                     f'<title>{e(STATE_NAMES[code])}: {e(STATUS_LABELS[status])}</title>'
                     f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="10"/>'
                     f'<text x="{x + size / 2}" y="{y + size / 2 + 6}">{code}</text>{dot}</a>')
    return (f'<svg class="state-map" viewBox="-3 -3 {12 * step + 0} {8 * step}" aria-hidden="true" focusable="false">'
            f'<defs><pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            f'<rect width="8" height="8" fill="#EEF3F6"/><rect width="3" height="8" fill="#D9E4EC"/></pattern></defs>'
            + "".join(tiles) + "</svg>")


def states_index_html(cfg, atlas, lib, courses=()) -> str:
    up = "../"
    statuses = {code: (atlas.get(code) or {}).get("status", "not_checked") for code in STATE_NAMES}
    counts: dict[str, int] = {}
    for st in statuses.values():
        counts[st] = counts.get(st, 0) + 1
    n_courses: dict[str, int] = {}
    for c in courses:
        if not c.versions:
            continue
        for layer in {c.mod.layer, *(v.layer for v in c.versions[1:])}:
            if layer.startswith("state/"):
                code = layer.split("/")[1].upper()
                n_courses[code] = n_courses.get(code, 0) + 1
    items = []
    for code, name in sorted(STATE_NAMES.items(), key=lambda kv: kv[1]):
        status = statuses[code]
        nc = n_courses.get(code, 0)
        extra = f'<span class="st-courses">{nc} state course{"s" if nc != 1 else ""}</span>' if nc else ""
        items.append(f'<li data-status="{status}"><a class="s-{status}" href="{code.lower()}/index.html">{e(name)}'
                     f'<span>{e(STATUS_LABELS[status])}</span>{extra}</a></li>')
    legend = "".join(
        f'<button type="button" class="lg s-{k}" data-status-filter="{k}" aria-pressed="false">'
        f'<span class="sw" aria-hidden="true"></span>{e(STATUS_LABELS[k])}<span class="n">{counts[k]}</span></button>'
        for k in STATUS_ORDER if counts.get(k))
    body = f"""<div class="wrap page">{certify_tabs(up, "states")}<div class="states-head"><h1 class="title">Requirements by state</h1>
<p class="lede">What each state's permits require of inspectors, SWPPP preparers and program staff.
Pick a color to see only those states, or a state to see its rules and courses.</p></div>
<div class="map-wrap" data-state-map>
<div class="map-side"><div class="state-legend" role="group" aria-label="Show states by requirement" data-status-legend>
<button type="button" class="lg all" data-status-filter="all" aria-pressed="true">All states<span class="n">{len(STATE_NAMES)}</span></button>{legend}</div>
<p class="small muted map-key"><svg width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="5" class="m-dot"/></svg> State courses written</p></div>
{_state_map(statuses, set(n_courses))}</div>
<h2 class="h3" style="margin-top:28px" id="list-h">Every state and DC <span class="muted small" data-status-count></span></h2>
<ul class="state-grid" aria-labelledby="list-h">{''.join(items)}</ul></div>"""
    return page(cfg, "Requirements by state", body, up, "certify")


def state_html(cfg, code: str, lib, atlas, roles, creds, courses) -> str:
    up = "../../"
    name = STATE_NAMES[code]
    st = atlas.get(code) or {}
    permit = st.get("permit") or {}
    rules = []
    for r in st.get("roles", []):
        progs = "".join(
            f'<li><a href="{up}credentials/{e(p)}/index.html">{e(creds[p]["name"])}</a></li>' if p in creds else f"<li>{e(p)}</li>"
            for p in r.get("programs", []))
        src = r.get("source") or {}
        rules.append(f"""<li><h3 class="h3" style="font-size:var(--t-h3)">{e(roles.get(r['role'], r['role']))}</h3>
<p style="margin-top:6px">{e(r.get('rule', ''))}</p>
{'<blockquote class="quote">' + e(r['quote']) + '</blockquote>' if r.get('quote') else ''}
{'<p class="small muted" style="margin-top:8px">Source: <a href="' + e(src['url']) + '">' + e(src.get('label') or src['url']) + '</a></p>' if src.get('url') else ''}
{'<ul class="src-list" style="margin-top:12px">' + progs + '</ul>' if progs else ''}</li>""")
    lid = f"state/{code.lower()}"
    here = [c for c in courses if c.mod.layer == lid or any(v.layer == lid for v in c.versions[1:])]
    course_items = "".join(
        f'<li><a class="course" href="{up}courses/{e(c.id)}/{(code.lower() + "/") if c.mod.layer != lid else ""}index.html">'
        f'<span class="c-main"><span class="c-title">{e(c.mod.title)}</span>'
        f'<span class="c-sum">{e(c.mod.meta.get("summary", ""))}</span></span><span class="c-meta">{_review_badge(_status(c.mod))}</span></a></li>'
        for c in here)
    checked = f" Checked {e(_date(st['checked']))}." if st.get("checked") else ""
    body = f"""<div class="wrap page">{certify_tabs(up, "states")}
{crumbs(up, [("credentials/index.html", "Get certified"), ("states/index.html", "Requirements by state")], name)}
<div class="row"><div class="main-col">
<p class="kicker">{e(STATUS_LABELS.get(st.get('status', 'not_checked'), ''))}</p>
<h1 class="title" style="margin-top:8px">{e(name)}</h1>
<p class="lede" style="margin-top:16px">{e(st.get('headline') or 'Not yet checked against the permit text.')}</p>
{'<p class="small muted" style="margin-top:10px">Permit: <a href="' + e(permit['url']) + '">' + e(permit.get('name', '')) + '</a>.' + checked + '</p>' if permit.get('url') else ''}
{'<h2 class="h2" style="margin-top:40px">Who needs what</h2><ul class="rule-list">' + ''.join(rules) + '</ul>' if rules else ''}
</div><aside class="side-col"><div class="panel state-courses"><h2>Courses for {e(name)}</h2>
{'<ul class="course-list compact" style="margin-top:12px">' + course_items + '</ul>' if course_items else '<p style="margin-top:8px">National courses apply here. State courses are in development. <a href="' + up + 'courses/index.html">Browse national courses</a>.</p>'}
</div></aside></div>
</div>"""
    return page(cfg, f"{name} stormwater requirements", body, up, "certify")


def municipalities_html(cfg) -> str:
    up = "../"
    if cfg.get("contact_email"):
        subject = urllib.parse.quote("Training program request")
        ask = f'<a class="btn sun" href="mailto:{e(cfg["contact_email"])}?subject={subject}">Request a program</a>'
    else:
        ask = '<p class="banner">Program requests open soon. The request form arrives with city workspaces.</p>'
    gets = [("A track for each role", "Inspectors, plan reviewers, SCM inspectors, field crews and program staff, with due dates and refreshers."),
            ("Lessons on your documents", "Your permit, ordinances and design manual, each lesson citing section and page."),
            ("Records for your annual report", "Who completed what and when, ready to attach. Coming with city workspaces."),
            ("No lock-in", "Export every course as SCORM 1.2, cmi5 or a Moodle backup for your own LMS.")]
    get_html = "".join(f"<li><b>{e(t)}</b><span>{e(d)}</span></li>" for t, d in gets)
    body = f"""<div class="wrap home-top programs-top">
<section class="hero-card" aria-labelledby="prog-h">
<div class="hero-text"><h1 id="prog-h" class="display">Training built around your permit and your manual</h1>
<p class="lede">A training program for your stormwater staff: a track for each role, lessons on your own permit,
ordinances and design manual, and records ready for your annual report.</p>
<div class="actions">{ask}</div>
<h2 class="sr-only">What you get</h2>
<ul class="gets">{get_html}</ul>
</div>
{art.ground_strip()}
</section>
<section class="start-panel-home" aria-labelledby="how">
<h2 id="how" class="h3">How it works</h2>
{_steps_html()}
<p class="small muted start-foot">See an example: <a href="{up}clients/index.html">client review sites</a>.</p></section></div>
"""
    return page(cfg, "For stormwater programs", body, up, "programs")


def about_html(cfg, counts) -> str:
    up = "../"
    partner = f"Outfall Academy is a free program of {e(cfg['partner'])}." if cfg.get("partner") else \
        "Outfall Academy is a free program run with a stormwater nonprofit."
    privacy_accounts = (" An account is optional. If you make one, we keep your email address, the name you choose for "
                        "certificates, the lessons you read, your quiz results and any city program you join, and nothing "
                        "else. You can delete your account and all of it from My learning.") if cfg.get("api_url") else ""
    contact = (f'<h2>Contact</h2>\n<p>Email <a href="mailto:{e(cfg["contact_email"])}">{e(cfg["contact_email"])}</a> '
               "for program requests, partner licenses or anything else.</p>\n") if cfg.get("contact_email") else ""
    body = f"""<div class="wrap page reading">
<h1 class="title squiggle">About Outfall Academy</h1>
<div class="prose">
<p>{partner} It exists because the people who inspect sites, review plans and keep municipal stormwater systems working
deserve good training that costs them nothing.</p>
<h2>How courses are made</h2>
<p>Every lesson is written from public documents: federal and state permits, regulations, design manuals and issuer
materials. Each lesson names its sources with section and page, and every quiz answer cites where it comes from.
A subject-matter reviewer, an engineer or regulator, checks each lesson against its sources before it is marked
reviewed. Until then it carries an "In expert review" label.</p>
<p>Today the academy has {counts['written']} written courses{f" and {counts['stubs']} more in development" if counts['stubs'] else ""}, covering
{counts['credentials']} credentials and the requirements of all 50 states and DC.</p>
<h2>Keeping it current</h2>
<p>Each source has an effective date and, where it has one, an expiry. When a permit is reissued or a manual is revised,
every lesson that cites it is re-checked. You can report a problem from any lesson.</p>
<h2>Your privacy</h2>
<p>There are no ads and no tracking. Without an account, your lesson and quiz progress is stored only in your own
browser; clearing your browser data, or the button on the My learning page, removes it.{privacy_accounts}</p>
<h2>Accessibility</h2>
<p>We aim to meet WCAG 2.2 AA. Pages work with a keyboard and screen readers, text can be enlarged, motion is reduced
when your device asks for it, and every lesson prints cleanly. If something does not work for you, please report it.</p>
<h2>Credits</h2>
<p>Credential and state requirement data come from <a href="https://stormwateratlas.com/training/">Stormwater Atlas</a>
under CC BY 4.0. Typefaces are Unbounded and Bricolage Grotesque, under the SIL Open Font License.</p>
<h2>License</h2>
<p>Course content is licensed under <a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a>, and the
code under the MIT License. Cities, agencies and nonprofits training their own staff are always welcome.
See <a href="{up}license/index.html">licensing and reuse</a>.</p>
{contact}</div></div>"""
    return page(cfg, "About", body, up, "about")


def progress_html(cfg) -> str:
    up = "../"
    body = """<div class="wrap page reading">
<h1 class="title squiggle">My learning</h1>
<div data-my-learning style="margin-top:20px"></div>
<h2 class="h3" style="margin-top:36px">Your progress</h2>
<div data-my-progress style="margin-top:20px"><noscript><p>Progress tracking needs JavaScript.</p></noscript></div>
<p class="small muted" style="margin-top:40px">Progress on this page is kept in this browser only.
<span data-api-on hidden><a href="../account/index.html">Sign in</a> to keep it on every device and earn certificates you can verify.</span></p>
<p style="margin-top:8px"><button type="button" class="linkish small" data-clear-progress>Clear my progress</button></p>
</div>"""
    return page(cfg, "My learning", body, up, "learning")


def clients_index_html(cfg, programs: list[dict]) -> str:
    up = "../"
    items = "".join(
        f'<li><a class="course" href="{e(p["client"]["id"])}/index.html"><span class="c-main">'
        f'<span class="c-title">{e((p.get("branding") or {}).get("title") or p["client"]["name"])}</span>'
        f'<span class="c-sum">{"Sign-in required. " if p.get("locked") else ""}{len(p["tracks"])} tracks, {len(p["modules"])} modules. Updated {e(_date(p["built_at"][:10]))}.</span></span></a></li>'
        for p in programs)
    body = f"""<div class="wrap page">{crumbs(up, [("municipalities/index.html", "For programs")], "Client review sites")}
<h1 class="title squiggle">Client review sites</h1>
<p class="lede" style="margin-top:14px">Each client program as its reviewer sees it before sign-off.</p>
<ul class="course-list" style="margin-top:24px">{items}</ul></div>"""
    return page(cfg, "Client review sites", body, up, "programs")


# ---------------------------------------------------------------- build

def _write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


LICENSING_FAQ = REPO_ROOT / "docs" / "licensing.md"
DISCLAIMER = REPO_ROOT / "docs" / "disclaimer.md"


def license_html(cfg) -> str:
    """The licensing FAQ from docs/licensing.md, with repo-relative links pointed at the repository."""
    from .render import md

    up = "../"
    text = LICENSING_FAQ.read_text(encoding="utf-8")
    text = re.sub(r"^# .*\n", "", text, count=1)
    repo = (cfg.get("repo_url") or "https://github.com/scott-jeffers/Outfall-Academy").rstrip("/")
    text = text.replace("](../CONTRIBUTING.md)", f"]({repo}/blob/main/CONTRIBUTING.md)")
    if cfg.get("licensing_email"):
        mail = e(cfg["licensing_email"])
        text = re.sub(r"Partner licensing contact details are coming soon\.[^\n]*\n[^\n]*\n",
                      f"Email [{mail}](mailto:{mail}?subject=Partner%20license).\n", text)
    links = (f'<p class="small muted" style="margin-top:32px">License texts: '
             f'<a href="{repo}/blob/main/LICENSE-CONTENT.md">content (CC BY-NC 4.0)</a> · '
             f'<a href="{repo}/blob/main/LICENSE">code (MIT)</a>.</p>')
    body = f"""<div class="wrap page reading">
<h1 class="title squiggle">Licensing and reuse</h1>
<div class="prose">{md(text)}</div>{links}</div>"""
    return page(cfg, "Licensing and reuse", body, up, "", "How Outfall Academy content and code may be reused.",
                notice=False)


def disclaimer_html(cfg) -> str:
    """docs/disclaimer.md, the full text behind the first-visit notice (assets/notice.js)."""
    from .render import md

    text = re.sub(r"^# .*\n", "", DISCLAIMER.read_text(encoding="utf-8"), count=1)
    text = text.replace("](licensing.md)", "](../license/index.html)")
    body = f"""<div class="wrap page reading">
<h1 class="title squiggle">Disclaimer and terms of use</h1>
<div class="prose">{md(text)}</div></div>"""
    return page(cfg, "Disclaimer and terms of use", body, "../", "", "The terms for using Outfall Academy.", notice=False)


def write_academy(out: Path, lib: Library | None = None, cfg: dict | None = None, repo_url: str | None = None,
                  media: Path | None = None) -> dict:
    """Write the public site into `out`. Returns counts."""
    lib = lib or Library()
    cfg = dict(cfg or load_site_config())
    if repo_url:
        cfg["repo_url"] = repo_url
    creds = load_credentials()
    atlas, roles = load_atlas()
    courses = build_courses(lib)
    by_id = {c.id: c for c in courses}
    sources = lib.sources()
    vscripts = scripts_by_lesson(lib) if media else {}
    vimages = images_by_id(lib.root) if media else {}
    videos: dict[tuple[str, str], dict] = {}
    for key, sc in vscripts.items():
        v = lesson_video(sc, vimages, media, cfg.get("video_base"))
        if v:
            videos[key] = v
    library: list[dict] = []
    cfg["_videos"] = bool(videos)

    assets = out / "assets"
    (assets / "fonts").mkdir(parents=True, exist_ok=True)
    for name in ("academy.css", "academy.js", "account.js", "qrcode.js", "figures.js", "notice.js"):
        shutil.copy(ASSETS / name, assets / name)
    for f in (ASSETS / "fonts").iterdir():
        shutil.copy(f, assets / "fonts" / f.name)

    _write(out / "index.html", home_html(cfg, courses, creds, lib, atlas))
    _write(out / "courses" / "index.html", catalog_html(cfg, courses, lib, creds))
    for c in courses:
        cdir = out / "courses" / c.id
        if not c.versions:
            _write(cdir / "index.html", stub_html(cfg, c, lib, creds))
            continue
        for v in c.versions:
            vdir = cdir / v.slug if v.slug else cdir
            _write(vdir / "index.html", course_html(cfg, c, v, lib, creds))
            for i, l in enumerate(v.data["lessons"]):
                vid = videos.get((c.mod.id, l["id"]))
                if vid and vid["script"].lesson.layer != l["layer"]:
                    vid = None   # an overlay replaced this lesson; the video no longer matches it
                if vid and not v.slug:
                    library.append({"video": vid, "course_id": c.id, "course_title": c.mod.title.split(":")[0],
                                    "topic": topic_of(c.mod), "n": i + 1,
                                    "lesson_title": vid["script"].module.title if vid["script"].overview else l["title"],
                                    "lesson_href": f"courses/{c.id}/{l['id']}/index.html"})
                _write(vdir / l["id"] / "index.html", lesson_html(cfg, c, v, i, sources, vid))
            if v.data["quiz"]:
                _write(vdir / "quiz" / "index.html", quiz_html(cfg, c, v))
    if videos:
        copy_media(list(videos.values()), media, out)
    if library:
        _write(out / "videos" / "index.html", library_html(cfg, library, page))
    _write(out / "credentials" / "index.html", credentials_index_html(cfg, creds, atlas, roles, by_id))
    _write(out / "credentials" / "all" / "index.html", credentials_all_html(cfg, creds, by_id))
    for cid, c in creds.items():
        _write(out / "credentials" / cid / "index.html", credential_html(cfg, c, roles, by_id))
    _write(out / "states" / "index.html", states_index_html(cfg, atlas, lib, courses))
    for code in STATE_NAMES:
        _write(out / "states" / code.lower() / "index.html", state_html(cfg, code, lib, atlas, roles, creds, courses))
    counts = {
        "written": sum(1 for c in courses if c.versions),
        "stubs": sum(1 for c in courses if not c.versions),
        "versions": sum(len(c.versions) for c in courses),
        "credentials": len(creds),
        "states": len(STATE_NAMES),
        "videos": len(videos),
    }
    _write(out / "municipalities" / "index.html", municipalities_html(cfg))
    _write(out / "about" / "index.html", about_html(cfg, counts))
    _write(out / "license" / "index.html", license_html(cfg))
    _write(out / "disclaimer" / "index.html", disclaimer_html(cfg))
    _write(out / "progress" / "index.html", progress_html(cfg))
    for slug, title, fn in (("account", "My learning", accounts.account_html), ("certificate", "Certificate", accounts.certificate_html),
                            ("verify", "Verify a certificate", accounts.verify_html), ("join", "Join a program", accounts.join_html),
                            ("manage", "Program dashboard", accounts.manage_html)):
        extra = '<script src="../assets/qrcode.js" defer></script>' if slug == "certificate" else ""
        _write(out / slug / "index.html", page(cfg, title, fn("../"), "../", "learning" if slug == "account" else "",
                                                     account_page=True, head_extra=extra,
                                                     notice=slug != "verify"))   # checking a certificate is not using the training
    from . import learn
    _write(out / "paths" / "index.html", learn.paths_index(cfg, courses, lib))
    for rid, label, _a in ROLES:
        _write(out / "paths" / learn.ROLE_SLUG[rid] / "index.html", learn.path_page(cfg, rid, label, courses, lib))
    _write(out / "search" / "index.html", learn.search_page(cfg))
    from .images import write_images
    counts["images"] = write_images(out, cfg, sources, lib.modules(), page, crumbs, lib.root, _figure_uses(courses))
    _write(out / "data" / "courses.json", learn.course_index(courses))
    _write(out / "data" / "search.json", learn.search_index(courses, creds, atlas,
                                                            list(images_by_id(lib.root).values()) if cfg.get("image_library") == "public" else [],
                                                            library))
    _write(out / "data" / "quizzes.json", json.dumps(quiz_keys(courses), separators=(",", ":"), sort_keys=True))
    not_found = page(cfg, "Page not found", '<div class="wrap page reading"><h1 class="title squiggle">Page not found</h1>'
                     '<p class="lede" style="margin-top:14px">That page has moved or does not exist. Search for it, or start from one of these.</p>'
                     '<form class="search-form" role="search" action="search/index.html" method="get" style="margin-top:20px">'
                     '<label for="q404" class="sr-only">Search the academy</label>'
                     '<input type="search" id="q404" name="q" placeholder="Try silt fence or CESSWI"><button class="btn dark" type="submit">Search</button></form>'
                     '<ul class="plain-links" style="margin-top:24px"><li><a href="paths/index.html">Paths</a></li>'
                     '<li><a href="courses/index.html">Courses</a></li><li><a href="credentials/index.html">Get certified</a></li>'
                     '<li><a href="index.html">Home</a></li></ul></div>', "")
    # GitHub Pages serves 404.html at whatever depth was asked for, so pin its links to the project site's root.
    # On a custom domain the site sits at the root; on <owner>.github.io it sits under /<repo>/.
    m = re.match(r"https://github\.com/[^/]+/([^/]+?)/?$", cfg.get("repo_url") or "")
    base = "/" if cfg.get("domain") else (f"/{m.group(1)}/" if m else "")
    if base:
        not_found = not_found.replace("<head>", f'<head><base href="{base}">', 1)
    _write(out / "404.html", not_found)
    if cfg.get("domain"):
        _write(out / "CNAME", cfg["domain"].strip() + "\n")
    return counts
