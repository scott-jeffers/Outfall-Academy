"""Learning paths, the course index My learning reads, and the site-wide search index.

Paths give each role an ordered route through the catalog: the national core courses in order, then the
courses for the learner's own state, then the certification exams that fit the role. The state step is
rendered for every state and academy.js shows the one for the learner's saved state.
"""
from __future__ import annotations

import html
import json
import re

from . import art
from .academy import (ROLE_BLURBS, ROLE_ICONS, ROLE_SLUG, ROLES, Course, _course_href, _layer_kind, _minutes, _roles_of,
                      _split_title, _state_of, _state_options, crumbs, e, page)
from .scaffold import STATE_NAMES

# The national part of each path, in the order to take it, and the exam prep courses that fit the role.
PATHS = {
    "inspector": {
        "core": ["stormwater-regulatory-foundations", "construction-site-stormwater-inspection",
                 "post-construction-scm-inspection", "epa-cgp-inspector-prep"],
        "exams": ["cesswi-prep", "cisec-prep", "cpesc-prep"],
    },
    "plan_reviewer": {
        "core": ["stormwater-regulatory-foundations", "construction-site-stormwater-inspection",
                 "post-construction-scm-inspection", "swmm5-modeling"],
        "exams": ["cpesc-prep", "cpswq-prep"],
    },
    "program_manager": {
        "core": ["stormwater-regulatory-foundations", "illicit-discharge-detection", "ms4-idde-field-screening",
                 "municipal-pollution-prevention", "ms4-good-housekeeping", "ms4-public-outreach", "ms4-annual-reporting",
                 "post-construction-scm-inspection"],
        "exams": ["cpswq-prep", "cesswi-prep"],
    },
    "field_crew": {
        "core": ["stormwater-regulatory-foundations", "illicit-discharge-detection", "post-construction-scm-inspection",
                 "municipal-pollution-prevention"],
        "exams": ["ngicp-prep", "cisec-prep"],
    },
    "contractor": {
        "core": ["stormwater-regulatory-foundations", "construction-site-stormwater-inspection"],
        "exams": ["epa-cgp-inspector-prep", "cesswi-prep"],
    },
}


def path_href(role: str, up: str = "") -> str:
    return f"{up}paths/{ROLE_SLUG[role]}/index.html"


def _step(c: Course, up: str, n: int | None, lib=None) -> str:
    """One course on a path, with a progress bar academy.js fills in from this browser's progress."""
    versions = {}
    for v in c.versions[1:]:
        st = _state_of(lib, v.layer) if lib else ""
        if st:
            versions[st] = _course_href(c, v, up)
    marker = f'<span class="n" aria-hidden="true">{n}</span>' if n else f'<span class="n opt" aria-hidden="true"></span>'
    return (f'<li class="step" data-course="{e(c.id)}" data-total="{len(c.base.data["lessons"])}"'
            f'{" data-versions=" + chr(39) + e(json.dumps(versions)) + chr(39) if versions else ""}>'
            f'{marker}<a class="step-card" href="{_course_href(c, None, up)}"><span class="s-title">{_split_title(c.mod.title)}</span>'
            f'<span class="s-meta">{_minutes(c)} min, {len(c.base.data["lessons"])} lessons<span class="s-state" data-step-status></span></span>'
            f'<span class="s-bar" aria-hidden="true"><span></span></span></a></li>')


def _state_rank(c: Course) -> tuple:
    # The state overview first, then exam prep, then everything else, then regional courses
    return (c.id.endswith("-stormwater-credentials") is False, not c.id.endswith("-prep"), c.mod.layer.startswith("region"),
            c.mod.title)


def path_page(cfg, role: str, label: str, courses: list[Course], lib) -> str:
    up = "../../"
    by_id = {c.id: c for c in courses if c.versions}
    spec = PATHS[role]
    core = [by_id[i] for i in spec["core"] if i in by_id]
    exams = [by_id[i] for i in spec["exams"] if i in by_id]
    n = len(core)
    core_html = "".join(_step(c, up, i, lib) for i, c in enumerate(core, 1))
    states: dict[str, list[Course]] = {}
    for c in courses:
        if not c.versions or _layer_kind(lib, c.mod.layer) not in ("state", "region"):
            continue
        if role not in _roles_of(c.mod):
            continue
        st = _state_of(lib, c.mod.layer)
        if st:
            states.setdefault(st, []).append(c)
    state_blocks = "".join(
        f'<ol class="path-steps" data-path-state="{e(st)}" hidden start="{n + 1}">'
        + "".join(_step(c, up, n + i, lib) for i, c in enumerate(sorted(cs, key=_state_rank), 1)) + "</ol>"
        for st, cs in sorted(states.items()))
    have = ", ".join(STATE_NAMES.get(st.upper(), st) for st in sorted(states))
    state_section = f"""<section class="path-part" aria-labelledby="ps-h">
<h2 id="ps-h" class="h3">Then: the rules in your state</h2>
<div class="state-prompt" data-path-prompt hidden>{art.rainy(40, "curious")}<p><b>Which state do you work in?</b>
State courses are written for {e(have)} so far.</p>
<select data-state-field aria-label="Your state"><option value="">Choose a state</option>{_state_options()}</select></div>
<p class="state-note" data-path-none hidden>No {e(ROLES_LABEL[role].lower())} courses for <span data-path-state-name></span> yet.
Check <a href="{up}credentials/index.html">what your state requires</a>; the national courses above apply everywhere.
<button type="button" class="linkish" data-change-state>Change state</button></p>
<p class="state-note" data-path-showing hidden>Courses for <b data-path-state-name></b>.
<button type="button" class="linkish" data-change-state>Change state</button></p>
{state_blocks}</section>"""
    exam_html = "".join(_step(c, up, None, lib) for c in exams)
    body = f"""<div class="wrap page path-page">
{crumbs(up, [("paths/index.html", "Paths")], label)}
<div class="row"><div class="main-col">
<div class="path-head">{art.icon(ROLE_ICONS[role], 72)}<div><h1 class="title">{e(label)}</h1>
<p class="lede" style="margin-top:10px">{e(ROLE_BLURBS[role])}</p></div></div>
<section class="path-part" aria-labelledby="pc-h"><h2 id="pc-h" class="h3">First: the national courses, in order</h2>
<ol class="path-steps">{core_html}</ol></section>
{state_section}
{'<section class="path-part" aria-labelledby="px-h"><h2 id="px-h" class="h3">Then, if you want a credential: pick one exam</h2><p class="muted" style="margin-top:6px">Check <a href="' + up + 'credentials/index.html">what your state requires</a> before you choose.</p><ul class="path-steps opt">' + exam_html + '</ul></section>' if exams else ''}
<nav class="path-other" aria-label="Other paths"><b>Other paths:</b> {' '.join(f'<a href="{path_href(r, up)}">{e(l)}</a>' for r, l, _a in ROLES if r != role)}</nav>
</div><aside class="side-col"><div class="panel path-summary"><h2>Your path</h2>
<p style="margin-top:6px">{n} national courses, about {round(sum(_minutes(c) for c in core) / 60, 1):g} hours, then the courses for your state{" and an exam if you want a credential" if exams else ""}.</p>
<p class="path-progress" data-path-progress></p></div></aside></div>
</div>"""
    return page(cfg, f"{label} path", body, up, "paths", f"An ordered training path for {label.lower()}s.")


ROLES_LABEL = {rid: label for rid, label, _a in ROLES}


def paths_index(cfg, courses: list[Course], lib) -> str:
    up = "../"
    by_id = {c.id: c for c in courses if c.versions}
    cards = []
    for rid, label, _a in ROLES:
        core = [by_id[i] for i in PATHS[rid]["core"] if i in by_id]
        mins = sum(_minutes(c) for c in core)
        cards.append(f'<li><a class="path-card" href="{path_href(rid, up)}">{art.icon(ROLE_ICONS[rid], 56)}'
                     f'<span><b>{e(label)}</b><span>{e(ROLE_BLURBS[rid])}</span>'
                     f'<span class="s-meta">{len(core)} national courses, about {round(mins / 60, 1):g} hours, then your state'
                     f'{" and an exam" if PATHS[rid]["exams"] else ""}</span></span></a></li>')
    body = f"""<div class="wrap page">
<h1 class="title squiggle">Paths</h1>
<p class="lede" style="margin-top:14px">Pick the work you do and follow the courses in order: the national rules first,
then your state's, then an exam if you want a credential. Your progress shows on each step.</p>
<ul class="path-grid">{''.join(cards)}
<li class="path-note"><p><b>Not sure which path?</b> Every path starts with
<a href="{up}courses/stormwater-regulatory-foundations/index.html">Stormwater regulatory foundations</a>.</p></li></ul>
</div>"""
    return page(cfg, "Paths", body, up, "paths", "Training paths for stormwater inspectors, plan reviewers, MS4 managers, field crews and contractors.")


def course_index(courses: list[Course]) -> str:
    """Titles, lesson ids and links for every written course: My learning builds its lists from this."""
    out = {}
    for c in courses:
        if not c.versions:
            continue
        out[c.id] = {"t": c.mod.title, "n": len(c.base.data["lessons"]), "h": f"courses/{c.id}/index.html",
                     "l": [l["id"] for l in c.base.data["lessons"]]}
    return json.dumps(out, separators=(",", ":"), sort_keys=True)


def _plain(h: str) -> str:
    text = re.sub(r"<[^>]+>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def search_index(courses: list[Course], creds: dict, atlas: dict, images: list[dict] = (), videos: list[dict] = ()) -> str:
    """Everything a visitor might look for: courses, lessons (full text), credentials, states and images."""
    items = []
    for c in courses:
        href = f"courses/{c.id}/index.html"
        items.append({"k": "Course" if c.versions else "Course outline", "t": c.mod.title, "h": href,
                      "x": c.mod.meta.get("summary", "")})
        if not c.versions:
            continue
        for v in c.versions:
            base = f"courses/{c.id}/{v.slug + '/' if v.slug else ''}"
            for l in v.data["lessons"]:
                if v.slug and l["layer"] == c.mod.layer:
                    continue  # the national lessons are already indexed from the base version
                items.append({"k": "Lesson", "t": l["title"], "h": f"{base}{l['id']}/index.html",
                              "c": c.mod.title + (f" ({v.label})" if v.slug else ""), "x": _plain(l["html"])})
    for cid, c in creds.items():
        a = c.get("atlas") or {}
        items.append({"k": "Credential", "t": c["name"], "h": f"credentials/{cid}/index.html",
                      "x": " ".join(x for x in [a.get("provider") or "", c.get("eligibility") or ""] if x)})
    for code, name in STATE_NAMES.items():
        st = atlas.get(code) or {}
        items.append({"k": "State", "t": f"{name} requirements", "h": f"states/{code.lower()}/index.html",
                      "x": st.get("headline") or ""})
    for r in images:
        items.append({"k": "Diagram" if r["kind"] == "diagram" else "Photo", "t": r["title"],
                      "h": f"images/{r['id']}/index.html", "x": r["caption"]})
    for x in videos:
        items.append({"k": "Video", "t": x["lesson_title"], "h": f"videos/index.html#{x['video']['name']}",
                      "c": x["course_title"], "x": " ".join(" ".join(sc["say"]) for sc in x["video"]["script"].data["scenes"])})
    return json.dumps(items, separators=(",", ":"))


def search_page(cfg) -> str:
    up = "../"
    body = f"""<div class="wrap page reading">
<h1 class="title squiggle">Search</h1>
<form class="search-form" role="search" data-site-search action="index.html" method="get">
<label for="q" class="sr-only">Search courses, lessons, credentials and states</label>
<input type="search" id="q" name="q" autocomplete="off" placeholder="Try silt fence or CESSWI" autofocus>
<button class="btn primary" type="submit">Search</button></form>
<p class="small muted" style="margin-top:10px" data-search-status aria-live="polite">Searches every course, lesson, credential and state.</p>
<ol class="search-results" data-search-results></ol>
<noscript><p>Search needs JavaScript. Browse <a href="{up}courses/index.html">all courses</a> instead.</p></noscript>
</div>"""
    return page(cfg, "Search", body, up, "search", "Search Outfall Academy.")
