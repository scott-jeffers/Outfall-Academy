"""Catalog pages for the preview site: core curriculum, state layers, national exam prep, credentials.

Written content (review.status draft or approved) in the core and state layers is built into readable
"library" programs with the same player the client sites use. Placeholders (review.status stub) and
credential records that are not verified yet get an outline page marked "Coming soon", so the plan is
visible without a placeholder ever looking like finished training.
"""
from __future__ import annotations

import html
import json
import shutil
from pathlib import Path

from .model import REPO_ROOT, Library, Module, read_yaml, resolve_program
from .scaffold import STATE_NAMES

ATLAS_JSON = REPO_ROOT / "data" / "stormwater-atlas" / "requirements.json"
ATLAS_CREDIT = (
    'Credential facts and state requirement summaries come from '
    '<a href="https://stormwateratlas.com/training/">Stormwater Atlas</a> (CC BY 4.0).'
)
SOON = '<span class="badge soon">Coming soon</span>'
e = html.escape


def _status(mod: Module) -> str:
    return (mod.meta.get("review") or {}).get("status", "draft")


def _is_stub(mod: Module) -> bool:
    return _status(mod) == "stub"


def _with_prereqs(lib_mods: dict[str, Module], ids: list[str]) -> list[str]:
    """Order modules so each comes after its prerequisites, adding prerequisites that are missing."""
    out: list[str] = []

    def visit(mid: str):
        if mid in out:
            return
        for pre in lib_mods[mid].meta.get("prerequisites", []):
            visit(pre)
        out.append(mid)

    for mid in ids:
        visit(mid)
    return out


def library_programs(lib: Library) -> list[tuple[str, str, list[str], object]]:
    """(slug, title, own module ids, Program) for the core layer and each state layer with written modules."""
    mods = lib.modules()
    out = []
    plans = [("core", "Core stormwater curriculum", ["core"])]
    for lid in sorted(lib.layers):
        if lid.startswith("state/") and any(not _is_stub(m) for m in lib.layers[lid].modules.values()):
            code = lid.split("/")[1]
            plans.append((f"state-{code}", f"{STATE_NAMES.get(code.upper(), code.upper())} state modules",
                          ["core", lid]))
    for slug, title, layers in plans:
        own = [mid for mid, m in lib.layers[layers[-1]].modules.items() if not _is_stub(m)]
        if not own:
            continue
        manifest = {
            "client": {"id": f"library-{slug}", "name": title},
            "layers": layers,
            "branding": {"title": f"Outfall Academy: {title}"},
            "tracks": [{"id": "all", "title": title, "audience": "all", "modules": _with_prereqs(mods, own)}],
            "delivery": {"lms": "none"},
        }
        program = resolve_program(lib, REPO_ROOT / "catalog" / f"{slug}.preview", manifest)
        out.append((slug, title, own, program))
    return out


def load_credentials(root: Path = REPO_ROOT) -> dict[str, dict]:
    creds = {}
    for f in sorted((root / "catalog" / "credentials").glob("*.yaml")):
        c = read_yaml(f) or {}
        if c.get("id"):
            creds[c["id"]] = c
    return creds


def load_atlas_states(path: Path = ATLAS_JSON) -> tuple[dict[str, dict], dict, dict]:
    """(state code -> Atlas entry, status descriptions, role labels)."""
    if not path.exists():
        return {}, {}, {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {s["state"]: s for s in data.get("states", [])}, data.get("statuses", {}), data.get("roles", {})


def _page(title: str, body: str, depth: int) -> str:
    up = "../" * depth
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} · Outfall Academy</title><link rel="stylesheet" href="{up}player.css"></head>
<body><main class="index">
<p class="crumbs"><a href="{up}index.html">Outfall Academy</a>{'' if depth < 2 else f' › <a href="{up}catalog/index.html">Catalog</a>'}</p>
{body}
<p class="meta">{ATLAS_CREDIT}</p>
</main></body></html>
"""


def _layer_label(layer: str) -> str:
    if layer == "national":
        return "National exam prep"
    if layer.startswith("state/"):
        return STATE_NAMES.get(layer.split("/")[1].upper(), layer)
    return layer


def stub_module_html(mod: Module, creds: dict[str, dict]) -> str:
    m = mod.meta
    parts = [f"<h1>{e(mod.title)} {SOON}</h1>",
             '<p class="banner" role="note"><strong>Placeholder.</strong> This module is planned but not written yet. '
             'The outline below shows what it will cover.</p>',
             f"<p>{e(m['summary'])}</p>",
             f"<p class=\"meta\">Layer: {e(_layer_label(mod.layer))} · For: {e(', '.join(m.get('audiences', [])))}</p>"]
    if m.get("prepares_for"):
        links = [f'<a href="../credentials/{e(c)}.html">{e(creds[c]["name"])}</a>' if c in creds else e(c)
                 for c in m["prepares_for"]]
        parts.append(f"<p>Prepares for: {', '.join(links)}</p>")
    parts.append("<h2>Planned objectives</h2><ul>" + "".join(f"<li>{e(o)}</li>" for o in m["objectives"]) + "</ul>")
    parts.append("<h2>Planned lessons</h2><ol>" + "".join(f"<li>{e(l.title)}</li>" for l in mod.lessons) + "</ol>")
    return _page(mod.title, "\n".join(parts), 2)


def _fact(label: str, value) -> str:
    shown = e(str(value)) if value not in (None, "", []) else '<span class="tbd">To be confirmed</span>'
    return f"<tr><th>{e(label)}</th><td>{shown}</td></tr>"


def credential_html(c: dict, mods: dict[str, Module], roles: dict) -> str:
    a = c.get("atlas") or {}
    verified = c.get("status") == "verified"
    parts = [f"<h1>{e(c['name'])}{'' if verified else ' ' + SOON}</h1>"]
    if not verified:
        parts.append('<p class="banner" role="note"><strong>Placeholder.</strong> We have not yet checked this '
                     "credential against its issuer's current pages. Fields marked \"To be confirmed\" are still blank.</p>")
    provider = e(a.get("provider") or "")
    if a.get("url"):
        provider = f'<a href="{e(a["url"])}">{provider or e(a["url"])}</a>'
    exam = c.get("exam") or {}
    renewal = c.get("renewal") or {}
    parts.append("<table class=\"facts\">"
                 f"<tr><th>Issued by</th><td>{provider or '<span class=tbd>To be confirmed</span>'}</td></tr>"
                 + _fact("Scope", a.get("scope"))
                 + _fact("Eligibility", c.get("eligibility"))
                 + _fact("Exam format", exam.get("format"))
                 + _fact("Questions / minutes", f"{exam['questions']} / {exam['minutes']}"
                         if exam.get("questions") and exam.get("minutes") else None)
                 + _fact("Passing score", exam.get("passing_score"))
                 + _fact("Cost", c.get("cost"))
                 + _fact("Renewal", f"every {renewal['period_years']} years" if renewal.get("period_years") else None)
                 + _fact("Continuing education", renewal.get("continuing_education"))
                 + _fact("Last verified", c.get("last_verified"))
                 + "</table>")
    where = a.get("required_or_accepted_in") or []
    if where:
        parts.append("<h2>Required or accepted in</h2><ul>" + "".join(
            f'<li><a href="../states/{e(w["state"].lower())}.html">{e(STATE_NAMES.get(w["state"], w["state"]))}</a>'
            f' · {e(roles.get(w.get("role"), w.get("role") or ""))}</li>' for w in where) + "</ul>")
    prep = [p for p in c.get("prep_modules") or [] if p in mods]
    if prep:
        parts.append("<h2>Outfall Academy prep</h2><ul>" + "".join(_module_li(mods[p], depth=2) for p in prep) + "</ul>")
    return _page(c["name"], "\n".join(parts), 2)


def _module_href(mod: Module, depth: int, library_slug: dict[str, str]) -> str:
    up = "../" * depth
    if _is_stub(mod):
        return f"{up}catalog/modules/{mod.id}.html"
    slug = library_slug.get(mod.id)
    return f"{up}library/{slug}/{mod.id}/index.html" if slug else ""


_LIB_SLUG: dict[str, str] = {}


def _module_li(mod: Module, depth: int) -> str:
    href = _module_href(mod, depth, _LIB_SLUG)
    title = f'<a href="{e(href)}">{e(mod.title)}</a>' if href else e(mod.title)
    status = _status(mod)
    badge = SOON if status == "stub" else ("" if status == "approved" else f' <span class="badge">{e(status)}</span>')
    return f"<li>{title} {badge}</li>"


def state_html(code: str, lib: Library, creds: dict[str, dict], atlas: dict, statuses: dict, roles: dict) -> str:
    name = STATE_NAMES.get(code, code)
    layer = lib.layers.get(f"state/{code.lower()}")
    st = atlas.get(code) or {}
    parts = [f"<h1>{e(name)}</h1>"]
    if st:
        parts.append(f"<p>{e(st.get('headline', ''))}</p>")
        permit = st.get("permit") or {}
        if permit.get("name"):
            p = e(permit["name"])
            if permit.get("url"):
                p = f'<a href="{e(permit["url"])}">{p}</a>'
            parts.append(f"<p class=\"meta\">Permit: {p}"
                         f" · Atlas status: {e(st.get('status', ''))}"
                         f"{' (' + e(statuses[st['status']]) + ')' if st.get('status') in statuses else ''}"
                         f"{' · checked ' + e(st['checked']) if st.get('checked') else ''}</p>")
        if st.get("roles"):
            parts.append("<h2>Roles and requirements</h2><ul>" + "".join(
                f"<li><strong>{e(roles.get(r['role'], r['role']))}:</strong> {e(r.get('rule', ''))}</li>"
                for r in st["roles"]) + "</ul>")
    if layer and layer.modules:
        parts.append("<h2>Outfall Academy modules</h2><ul>"
                     + "".join(_module_li(m, depth=2) for m in layer.modules.values()) + "</ul>")
    else:
        parts.append(f"<h2>Outfall Academy modules</h2><p>{SOON}</p>")
    here = [c for c in creds.values()
            if any(w.get("state") == code for w in (c.get("atlas") or {}).get("required_or_accepted_in") or [])]
    if here:
        parts.append("<h2>Credentials required or accepted here</h2><ul>" + "".join(
            f'<li><a href="../credentials/{e(c["id"])}.html">{e(c["name"])}</a>'
            f'{"" if c.get("status") == "verified" else " " + SOON}</li>' for c in here) + "</ul>")
    return _page(name, "\n".join(parts), 2)


def catalog_index_html(lib: Library, libs, creds: dict[str, dict], atlas: dict) -> str:
    mods = lib.modules()
    parts = ["<h1>Catalog</h1>",
             "<p>Everything Outfall Academy has written or planned. Modules marked <span class=\"badge\">draft</span> "
             f"are written and waiting for subject-matter review. Items marked {SOON} are placeholders: the outline "
             "is in place and the content is still to be written.</p>",
             '<p class="toc"><a href="#core">Core curriculum</a> · <a href="#national">National exam prep</a> · '
             '<a href="#credentials">Certifications</a> · <a href="#states">States</a></p>']

    parts.append('<section id="core"><h2>Core curriculum</h2><p>Federal framework and field practice that applies '
                 'everywhere. Every client program starts from these modules.</p><ul>'
                 + "".join(_module_li(m, depth=1) for m in lib.layers["core"].modules.values()) + "</ul></section>")

    if "national" in lib.layers:
        nat = lib.layers["national"].modules.values()
        parts.append('<section id="national"><h2>National exam prep</h2><p>Preparation for national credentials. '
                     'Each module is written once its exam outline is confirmed with the issuer.</p><ul>'
                     + "".join(_module_li(m, depth=1) for m in nat) + "</ul></section>")

    rows = []
    for c in sorted(creds.values(), key=lambda c: ((c.get("atlas") or {}).get("scope") != "national", c["name"])):
        a = c.get("atlas") or {}
        states = sorted({w["state"] for w in a.get("required_or_accepted_in") or []})
        rows.append(
            f'<tr><td><a href="credentials/{e(c["id"])}.html">{e(c["name"])}</a></td>'
            f'<td>{e(a.get("provider") or "")}</td><td>{e(a.get("scope") or "")}</td>'
            f'<td>{e(", ".join(states))}</td>'
            f'<td>{"Verified" if c.get("status") == "verified" else SOON}</td></tr>')
    parts.append(f'<section id="credentials"><h2>Certifications ({len(creds)})</h2>'
                 '<p>Each credential gets a record (issuer, eligibility, exam format, cost, renewal) and an exam-prep '
                 'module. Records are filled in from the issuer\'s current pages before they are marked verified.</p>'
                 '<table class="catalog"><thead><tr><th>Credential</th><th>Issued by</th><th>Scope</th>'
                 '<th>States</th><th>Status</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></section>")

    srows = []
    for code in sorted(STATE_NAMES, key=lambda c: STATE_NAMES[c]):
        layer = lib.layers.get(f"state/{code.lower()}")
        state_mods = list(layer.modules.values()) if layer else []
        written = sum(1 for m in state_mods if not _is_stub(m))
        status = (f'<span class="badge">{written} written</span>' if written else "") + (
            (" " + SOON) if len(state_mods) > written or not state_mods else "")
        srows.append(f'<tr><td><a href="states/{code.lower()}.html">{e(STATE_NAMES[code])}</a></td>'
                     f'<td>{len(state_mods)}</td><td>{status}</td>'
                     f'<td>{e((atlas.get(code) or {}).get("headline", ""))}</td></tr>')
    parts.append('<section id="states"><h2>States</h2><p>Each state gets a requirements module (who needs which '
                 'credential) and prep for its own credentials. Regional and municipal content (for example the '
                 'Shelby manual) is built into client programs.</p>'
                 '<table class="catalog"><thead><tr><th>State</th><th>Modules</th><th>Status</th><th>Requirement'
                 '</th></tr></thead><tbody>' + "".join(srows) + "</tbody></table></section>")
    return _page("Catalog", "\n".join(parts), 1)


def write_catalog(out: Path, lib: Library | None = None) -> dict:
    """Build library programs and catalog pages under `out`. Returns counts for the landing page."""
    from .export import build
    from .render import program_data

    global _LIB_SLUG
    lib = lib or Library()
    mods = lib.modules()
    creds = load_credentials()
    atlas, statuses, roles = load_atlas_states()

    libs = library_programs(lib)
    _LIB_SLUG = {}
    for slug, _title, own, program in libs:
        stage = out / ".build-library" / slug
        build(program_data(program), program, stage, ["html"])
        shutil.copytree(stage / "site", out / "library" / slug)
        for mid in program.modules:
            _LIB_SLUG.setdefault(mid, slug)
    if (out / ".build-library").exists():
        shutil.rmtree(out / ".build-library")

    cat = out / "catalog"
    for sub in ("modules", "credentials", "states"):
        (cat / sub).mkdir(parents=True, exist_ok=True)
    stubs = [m for m in mods.values() if _is_stub(m)]
    for m in stubs:
        (cat / "modules" / f"{m.id}.html").write_text(stub_module_html(m, creds), encoding="utf-8")
    for c in creds.values():
        (cat / "credentials" / f"{c['id']}.html").write_text(credential_html(c, mods, roles), encoding="utf-8")
    for code in STATE_NAMES:
        (cat / "states" / f"{code.lower()}.html").write_text(
            state_html(code, lib, creds, atlas, statuses, roles), encoding="utf-8")
    (cat / "index.html").write_text(catalog_index_html(lib, libs, creds, atlas), encoding="utf-8")

    state_layers = [l for l in lib.layers if l.startswith("state/")]
    return {
        "core": len(lib.layers["core"].modules),
        "national": len(lib.layers["national"].modules) if "national" in lib.layers else 0,
        "credentials": len(creds),
        "credentials_verified": sum(1 for c in creds.values() if c.get("status") == "verified"),
        "states": len(STATE_NAMES),
        "states_written": sum(1 for l in state_layers if any(not _is_stub(m) for m in lib.layers[l].modules.values())),
        "stubs": len(stubs),
    }
