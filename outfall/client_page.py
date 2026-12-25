"""A client program's home page: the Learn with Rainy look with a per-client theme on top.

The theme and page content live in clients/<id>/page.yaml (schemas/client-page.schema.json), named by
the manifest's `branding.page`. Every fact on the page cites a source, either one registered in the
content layers or one listed in the page file's own `sources`. Drawings are SVG files beside the page
file, inlined so the page works offline and inside an LMS export.
"""
from __future__ import annotations

import html
import re
import urllib.parse
from pathlib import Path

from .art import DROP, rainy, rainy_g
from .model import ContentError, Program, read_yaml, rel
from .scale import scale_tag

e = html.escape

DEFAULT_PALETTE = {
    "accent": "#1FA9A2", "earth": "#8FD3FF", "earth_dark": "#3FD0C9", "earth_ink": "#0E7A75",
    "earth_wash": "#E3F4FC", "green": "#1B7F5A", "deep": "#13294B",
}
TRACK_COLORS = ["#13294B", "#FF6B4A", "#1FA9A2", "{green}", "#FFC845", "{accent}", "{deep}"]
UNSAFE_SVG = re.compile(r"<script|<foreignObject|\son[a-z]+\s*=|javascript:|<image|xlink:href|href\s*=", re.I)


def client_dir(program: Program) -> Path:
    return program.path if program.path.is_dir() else program.path.parent


def _iter_cites(page: dict):
    """Every citation list in a page, with where it sits (for error messages)."""
    def walk(node, where):
        if isinstance(node, dict):
            for k, v in node.items():
                if k == "cites":
                    yield where, v
                elif k != "sources":
                    yield from walk(v, f"{where}.{k}" if where else k)
        elif isinstance(node, list):
            for i, v in enumerate(node):
                yield from walk(v, f"{where}[{i}]")
    yield from walk(page, "")


def page_problems(page: dict, program: Program, page_path: Path) -> list[str]:
    """Problems schema validation cannot see: unknown citations, missing or unsafe drawings."""
    where = rel(page_path)
    errors = []
    own = {s["id"] for s in page.get("sources") or []}
    for sid in sorted(own & set(program.sources)):
        errors.append(f"{where}: page source '{sid}' is already registered in a content layer; cite that one")
    known = own | set(program.sources)
    for loc, cites in _iter_cites(page):
        for c in cites:
            if c.get("id") not in known:
                errors.append(f"{where}: {loc} cites unknown source '{c.get('id')}'")
    from .figures import images_by_id
    images = None
    for loc in ("ground", "history"):
        for i, ph in enumerate((page.get(loc) or {}).get("photos") or []):
            images = images if images is not None else images_by_id()
            rec = images.get(ph["image"])
            if not rec:
                errors.append(f"{where}: {loc}.photos[{i}] names unknown image '{ph['image']}'")
            elif rec["kind"] != "photo" or rec.get("review", {}).get("status") == "stub":
                errors.append(f"{where}: {loc}.photos[{i}] '{ph['image']}' must be a finished photo")
    for loc, block in (("map", page.get("map")), ("ground", page.get("ground"))):
        svg = (block or {}).get("svg")
        if not svg:
            continue
        f = (page_path.parent / svg).resolve()
        if page_path.parent.resolve() not in f.parents or not f.exists():
            errors.append(f"{where}: {loc}.svg '{svg}' not found under {rel(page_path.parent)}")
        elif UNSAFE_SVG.search(f.read_text(encoding="utf-8")):
            errors.append(f"{rel(f)}: drawings must be plain shapes and text (no scripts, links, images or event handlers)")
    return errors


def load_page(program: Program) -> dict | None:
    """The client's page.yaml with drawings inlined and citations resolved, or None if it has none."""
    name = (program.manifest.get("branding") or {}).get("page")
    if not name:
        return None
    path = client_dir(program) / name
    if not path.exists():
        raise ContentError(f"{rel(path)}: named by branding.page but missing")
    page = read_yaml(path)
    problems = page_problems(page, program, path)
    if problems:
        raise ContentError("; ".join(problems))
    sources = {s["id"]: s for s in page.get("sources") or []}
    sources.update(program.sources)
    used: list[str] = []
    notes: list[dict] = []  # one numbered note per distinct source + section + page, in page order
    note_no: dict[tuple, int] = {}

    def resolve(cites):
        out = []
        for c in cites:
            src = sources[c["id"]]
            where = ", ".join(x for x in [str(c["section"]) if c.get("section") else "",
                                          f"p. {c['pages']}" if c.get("pages") else ""] if x)
            label = (src.get("short") or src["title"]) + (f" {where}" if where else "")
            if c["id"] not in used:
                used.append(c["id"])
            key = (c["id"], str(c.get("section") or ""), str(c.get("pages") or ""))
            if key not in note_no:
                note_no[key] = len(notes) + 1
                first = not any(n["id"] == c["id"] for n in notes)
                # The first note for a source gives its full title and publisher; later ones use the short name.
                notes.append({"n": note_no[key], "id": c["id"], "where": where,
                              "title": src["title"] if first else (src.get("short") or src["title"]),
                              "url": src["url"], "publisher": src["publisher"] if first else ""})
            out.append({"id": c["id"], "label": label, "n": note_no[key]})
        return out

    def walk(node):
        if isinstance(node, dict):
            return {k: (resolve(v) if k == "cites" else walk(v)) for k, v in node.items() if k != "sources"}
        if isinstance(node, list):
            return [walk(v) for v in node]
        return node

    data = walk(page)
    for block in ("map", "ground"):
        if (data.get(block) or {}).get("svg"):
            text = (path.parent / data[block]["svg"]).read_text(encoding="utf-8")
            data[block]["svg"] = re.sub(r"<\?xml[^>]*\?>", "", text).strip()
    if any((data.get(b) or {}).get("photos") for b in ("ground", "history")):
        from .figures import images_by_id
        images = images_by_id()
        for b in ("ground", "history"):
            for ph in (data.get(b) or {}).get("photos") or []:
                rec = images[ph["image"]]
                ph.update({"file": rec["file"], "alt": rec["alt"], "credit": rec["credit"],
                           "caption": ph.get("caption") or rec["title"]})
    data["notes"] = notes
    data["palette"] = {**DEFAULT_PALETTE, **(page.get("palette") or {})}
    data["sources"] = [{"id": sid, "title": sources[sid]["title"], "publisher": sources[sid]["publisher"],
                        "url": sources[sid]["url"], "edition": sources[sid].get("edition"),
                        "retrieved": str(sources[sid].get("retrieved") or "")} for sid in used]
    return data


# ---------------------------------------------------------------- rendering

def opt(fmt: str, value) -> str:
    """fmt with the escaped value in it, or nothing when the value is empty."""
    return fmt.format(e(str(value))) if value else ""


def _cites(cites: list[dict]) -> str:
    """Small numbered markers, one per source, that link to the numbered list at the foot of the page."""
    if not cites:
        return ""
    links = ",".join(f'<a href="#note-{c["n"]}" title="{e(c["label"])}" aria-label="Source {c["n"]}: {e(c["label"])}">{c["n"]}</a>'
                     for c in cites)
    return f'<sup class="cn">{links}</sup>'



def photo_files(page: dict | None) -> list[str]:
    """Image files the client page shows, for the export to copy into the site's images/ folder."""
    return [ph["file"] for b in ("ground", "history") for ph in ((page or {}).get(b) or {}).get("photos") or []]


def _photos(items: list[dict]) -> str:
    """A row of captioned photos. Each links to the full image; the credit links to its license page."""
    if not items:
        return ""
    from .figures import PUBLIC_SITE
    cards = "".join(
        f'<figure class="c-photo"><a href="images/{e(ph["file"])}"><img src="images/{e(ph["file"])}" alt="{e(ph["alt"])}" loading="lazy"></a>'
        f'<figcaption><span>{e(ph["caption"])}</span><span class="c-credit">{e(ph["credit"])}. '
        f'<a href="{PUBLIC_SITE}images/{e(ph["image"])}/index.html">Source and license</a></span></figcaption></figure>'
        for ph in items)
    return f'<div class="c-photos">{cards}</div>'


def _minutes(total: int) -> str:
    h, m = divmod(total, 60)
    return f"about {h} hr {m} min" if h else f"about {m} min"


def _track_html(t: dict, mods: dict, color: str) -> str:
    total = sum(mods[mid]["minutes"] for mid in t["modules"])
    meta = [f'{len(t["modules"])} modules · {_minutes(total)}']
    rules = []
    if t.get("passing_score"):
        rules.append(f'pass at {t["passing_score"]}%')
    if t.get("due_within_days"):
        rules.append(f'due within {t["due_within_days"]} days')
    if t.get("refresh_months"):
        rules.append(f'refresh every {t["refresh_months"]} months')
    if rules:
        meta.append(" · ".join(rules).capitalize())
    items = []
    for mid in t["modules"]:
        m = mods[mid]
        status = m["review"]["status"]
        layer = m["layer"] + (" + " + ", ".join(m["overlays"]) if m["overlays"] else "")
        badge = "" if status == "approved" else f' <span class="badge">{e(status)}</span>'
        items.append(f'<li><a href="{e(mid)}/index.html">{e(m["title"])}</a> '
                     f'<span class="muted">{m["minutes"]} min · {e(layer)}</span>{badge}</li>')
    return f"""<article class="track" id="track-{e(t['id'])}">
<svg class="trib" viewBox="0 0 40 20" aria-hidden="true"><path d="M40 10 Q30 2 20 10 T0 10" fill="none" stroke="{color}" stroke-width="5" stroke-linecap="round"/></svg>
<div class="track-main"><h3>{e(t['title'])}</h3>{opt('<p>{}</p>', t.get('description'))}</div>
<p class="track-meta">{'<br>'.join(e(x) for x in meta)}</p>
<a class="btn dark" href="tracks/{e(t['id'])}/index.html">Start track<span class="sr-only">: {e(t['title'])}</span></a>
<details class="track-mods"><summary>See the {len(t['modules'])} modules</summary><ol>{''.join(items)}</ol></details>
</article>"""


def _drop_svg(size: int, fill: str, stroke: str = "#13294B") -> str:
    return (f'<svg viewBox="-30 -40 60 80" width="{round(size * .75)}" height="{size}" aria-hidden="true">'
            f'<path d="{DROP}" fill="{fill}" stroke="{stroke}" stroke-width="4"/></svg>')


def client_home_html(data: dict) -> str:
    page = data.get("page") or {}
    pal = page.get("palette") or DEFAULT_PALETTE
    b = data.get("branding") or {}
    client = data["client"]
    title = b.get("title") or f"{client['name']} Stormwater Training"
    mark = page.get("wordmark") or {"name": client["name"], "tagline": "Stormwater training program"}
    hero = page.get("hero") or {"headline": title}
    mods = data["modules"]
    tone = {"ink": "#13294B", "accent": pal["accent"], "earth": pal["earth_ink"], "green": pal["green"],
            "water": "#0E7A75", "sun": "#FFC845", "aquifer": "#0E7A75"}
    tone_on = {"ink": "#FFFFFF", "accent": "#FFFFFF", "green": "#FFFFFF", "sun": "#13294B"}

    nav_html = program_nav(data, "")

    banner = _draft_banner(data, list(mods))

    # Hero
    rainy_box = ""
    if hero.get("rainy"):
        rainy_box = (f'<div class="rainy-says">{rainy(46, "happy")}<p><b>Rainy says:</b> {e(hero["rainy"]["text"])}'
                     f'{_cites(hero["rainy"]["cites"])}</p></div>')
    hero_html = f"""<div class="hero-card">
{opt('<p class="eyebrow">{}</p>', hero.get('eyebrow'))}
<h1>{e(hero['headline'])}</h1>
{opt('<p class="lede">{}</p>', hero.get('lede'))}
<p class="actions"><a class="btn sun" href="#tracks">Find your track</a>{'<a class="btn ghost" href="#jurisdiction">Where the rules apply</a>' if page.get('jurisdiction') else ''}</p>
{rainy_box}
<svg class="hero-ground" viewBox="0 0 600 40" preserveAspectRatio="none" aria-hidden="true"><path d="M0 18 C80 6 160 30 260 20 S440 8 600 22 V40 H0 Z" fill="{pal['earth_dark']}"/><path d="M0 28 C90 20 200 38 300 30 S480 22 600 32 V40 H0 Z" fill="{pal['accent']}"/></svg>
</div>"""
    side = ""
    if page.get("map"):
        mp = page["map"]
        cap = f'<p class="small">{e(mp["caption"]["text"])}{_cites(mp["caption"]["cites"])}</p>' if mp.get("caption") else ""
        side = (f'<figure class="map-card"><figcaption><b>{e(mp["title"])}</b>'
                f'{opt("<span>{}</span>", mp.get("note"))}</figcaption>{mp["svg"]}{cap}</figure>')
    facts = ""
    if page.get("facts"):
        cells = []
        for f in page["facts"]:
            cls = " earth" if f.get("tone") == "earth" else ""
            unit = f' <span>{e(f["unit"])}</span>' if f.get("unit") else ""
            cells.append(f'<div class="fact{cls}"><p class="fact-v">{e(f["value"])}{unit}</p>'
                         f'<p>{e(f["label"])}{_cites(f["cites"])}</p></div>')
        facts = f'<div class="facts">{"".join(cells)}</div>'

    # Tracks
    tp = page.get("tracks") or {}
    colors = [c.format(**pal) for c in TRACK_COLORS]
    tracks = "\n".join(_track_html(t, mods, colors[i % len(colors)]) for i, t in enumerate(data["tracks"]))
    outlet = (f'<p class="outlet"><svg viewBox="0 0 34 20" width="34" height="20" aria-hidden="true"><path d="M19 0 V10 Q19 16 26 16 H34" fill="none" stroke="{pal["accent"]}" stroke-width="10"/></svg>'
              f'{e(tp["outlet"])}</p>') if tp.get("outlet") else ""
    tracks_html = f"""<section id="tracks" class="wrap sec">
<div class="sec-head"><h2>{e(tp.get('heading') or 'Pick your track')}</h2>{opt('<p>{}</p>', tp.get('intro'))}</div>
<p class="muted small">Layers: {e(' → '.join(data['layers']))}. Built from content {e(data['built_from'])} on {e(data['built_at'])}.</p>
<div class="river"><div class="stem" aria-hidden="true"></div>{tracks}{outlet}</div>
</section>"""

    # Know your ground
    ground_html = ""
    if page.get("ground"):
        g = page["ground"]
        cards = "".join(
            f'<div class="g-card{" aquifer" if c.get("tone") == "aquifer" else ""}"><h3 style="color:{tone.get(c.get("tone"), "#13294B")}">{e(c["title"])}</h3>'
            f'<p>{e(c["text"])}{_cites(c["cites"])}</p></div>' for c in g.get("cards") or [])
        ground_html = f"""<section id="ground" class="wrap sec"><div class="panel">
<div class="sec-head"><h2>{e(g['heading'])}</h2>{opt('<p>{}</p>', g.get('intro'))}</div>
{f'<div class="drawing">{g["svg"]}</div>' if g.get('svg') else ''}
<div class="g-cards">{cards}</div>{_photos(g.get("photos"))}</div></section>"""

    # Why it matters here
    history_html = ""
    if page.get("history"):
        h = page["history"]
        evs = []
        for ev in h["events"]:
            t = ev.get("tone")
            style = f' style="background:{tone[t]};color:{tone_on.get(t, "#13294B")}"' if t in tone_on else ""
            evs.append(f'<li><span class="dot"{style}>{e(ev["year"])}</span><b>{e(ev["title"])}</b>'
                       f'<p>{e(ev["text"])}{_cites(ev["cites"])}</p></li>')
        tip = ""
        if h.get("tip"):
            tip = (f'<div class="tip">{rainy(50, "curious")}<p><b>Rainy\'s field tip:</b> {e(h["tip"]["text"])}'
                   f'{_cites(h["tip"]["cites"])}</p></div>')
        history_html = f"""<section id="history" class="wrap sec">
<div class="sec-head"><h2>{e(h['heading'])}</h2>{opt('<p>{}</p>', h.get('intro'))}</div>
<ol class="timeline">{''.join(evs)}</ol>{_photos(h.get("photos"))}{tip}</section>"""

    # Where the rules apply
    jur_html = ""
    if page.get("jurisdiction"):
        j = page["jurisdiction"]
        applies = "".join(f"<li>{e(x)}</li>" for x in j.get("applies") or [])
        note = f'<p class="small">{e(j["note"]["text"])}{_cites(j["note"]["cites"])}</p>' if j.get("note") else ""
        check = ""
        if j.get("check_first"):
            cf = j["check_first"]
            places = "".join(f"<li>{e(x)}</li>" for x in cf["places"])
            check = (f'<div class="check"><h3>{e(cf["heading"])}</h3>{opt("<p>{}</p>", cf.get("text"))}'
                     f'<ul class="places">{places}</ul><p class="small">Sources{_cites(cf["cites"])}</p></div>')
        jur_html = f"""<section id="jurisdiction" class="wrap sec"><div class="jur">
<div class="applies"><h2>{e(j['heading'])}</h2><p>{e(j['text'])}{_cites(j['cites'])}</p>
{f'<ul class="pills">{applies}</ul>' if applies else ''}{note}</div>{check}</div></section>"""

    # Sources: the numbered notes the markers point to
    src_html = ""
    if page.get("notes"):
        rows = "".join(
            f'<li id="note-{n["n"]}"><span class="n" aria-hidden="true">{n["n"]}</span><div><a href="{e(n["url"])}">{e(n["title"])}</a>'
            f'{", " + e(n["where"]) if n["where"] else ""}{"<span class=src-meta>" + e(n["publisher"]) + "</span>" if n["publisher"] else ""}</div></li>'
            for n in page["notes"])
        src_html = (f'<section id="sources" class="wrap sec"><h2 class="h-small">Sources for this page</h2>'
                    f'<p class="small muted">Each small number on this page points to its source here.</p><ol class="notes">{rows}</ol></section>')

    body = f"""<section class="wrap hero">{hero_html}{side}</section>
<div class="wrap">{facts}</div>
{tracks_html}
{ground_html}
{history_html}
{jur_html}
{src_html}"""
    return _shell(data, title, body, root="", nav_html=nav_html, banner=banner)


# ---------------------------------------------------------------- shared shell, track pages, player theme

def favicon_link() -> str:
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-30 -40 60 80">{rainy_g()}</svg>'
    return f'<link rel="icon" href="data:image/svg+xml,{urllib.parse.quote(svg)}">'


def _theme(data: dict) -> tuple[dict, dict, str]:
    page = data.get("page") or {}
    pal = page.get("palette") or DEFAULT_PALETTE
    client = data["client"]
    mark = page.get("wordmark") or {"name": client["name"], "tagline": "Stormwater training program"}
    title = (data.get("branding") or {}).get("title") or f"{client['name']} Stormwater Training"
    return pal, mark, title


def _css_vars(pal: dict) -> str:
    return ";".join(f"--{k.replace('_', '-')}:{v}" for k, v in pal.items())


def _wordmark(pal: dict, mark: dict) -> str:
    return (f'<span class="wordmark"><svg viewBox="0 0 40 28" width="40" height="28" aria-hidden="true">'
            f'<path d="M2 24 L12 24 C15 24 15 8 20 7 L38 6" fill="none" stroke="{pal["earth_dark"]}" stroke-width="3.5" stroke-linecap="round"/>'
            f'<path d="M2 26 Q8 22 14 26" fill="none" stroke="{pal["accent"]}" stroke-width="2.5" stroke-linecap="round"/></svg>'
            f'<span><b>{e(mark["name"])}</b>{opt("<small>{}</small>", mark.get("tagline"))}</span></span>')


def program_nav(data: dict, root: str, current: str = "") -> str:
    """The same program links on every client page: the home page's sections, from wherever you are."""
    page = data.get("page") or {}
    nav = [("tracks", "Tracks")]
    for key, label in (("ground", "Your ground"), ("history", "Local history"), ("jurisdiction", "Where rules apply")):
        if page.get(key):
            nav.append((key, label))
    cur = ' aria-current="page"'
    return "".join(f'<a href="{root}index.html#{k}"{cur if k == current else ""}>{e(v)}</a>' for k, v in nav)


def _shell(data: dict, page_title: str, body: str, root: str, nav_html: str, banner: str = "") -> str:
    pal, mark, title = _theme(data)
    client = data["client"]
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(page_title)}</title>
{favicon_link()}
{scale_tag()}<link rel="stylesheet" href="{root}client.css">
<style>:root{{{_css_vars(pal)}}}</style>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{banner}
<header class="head"><div class="wrap head-row">
<a class="oa" href="{root}index.html">{_drop_svg(30, "#3FD0C9")}<span>Outfall Academy</span><span class="sr-only">: {e(title)} home</span></a>
<span class="divider" aria-hidden="true"></span>
{_wordmark(pal, mark)}
<nav aria-label="Program">{nav_html}</nav>
</div>
<svg class="wave" viewBox="0 0 1440 16" preserveAspectRatio="none" aria-hidden="true"><path d="M0 0 H1440 V6 Q1380 16 1320 6 T1200 6 T1080 6 T960 6 T840 6 T720 6 T600 6 T480 6 T360 6 T240 6 T120 6 T0 6 Z" fill="#FFFFFF"/></svg>
</header>
<main id="main">
{body}
</main>
<footer class="foot">
<svg class="land" viewBox="0 0 1440 150" preserveAspectRatio="none" aria-hidden="true"><path d="M0 150 L0 96 C120 92 200 96 280 94 C320 92 330 40 370 34 C470 24 620 40 760 36 C900 32 1060 48 1200 40 C1300 36 1380 44 1440 42 L1440 150 Z" fill="{pal['earth']}"/><path d="M0 150 L0 120 C200 112 400 126 600 118 C800 110 1000 124 1200 116 C1320 112 1400 118 1440 116 L1440 150 Z" fill="{pal['green']}"/><path d="M0 150 L0 132 C160 126 320 138 520 132 C720 126 980 140 1200 132 C1320 128 1400 134 1440 132 L1440 150 Z" fill="#13294B"/></svg>
<div class="foot-band"><div class="wrap"><p><b>{e(title)}</b><br>A program built for {e(client['name'])} on Outfall Academy. Every lesson cites the permit, manual or rule it teaches, down to the section and page.</p></div></div>
</footer>
</body>
</html>
"""


LAYER_NAMES = {"core": "Core skills", "region/memphis-shelby": "Shelby manual"}


def _layer_label(m: dict) -> str:
    def one(lid):
        if lid in LAYER_NAMES:
            return LAYER_NAMES[lid]
        kind, _, rest = lid.partition("/")
        return {"state": rest.upper() + " rules", "municipality": "Local program", "region": "Regional manual"}.get(kind, lid)
    names = [one(m["layer"])] + [one(o.split(":")[0]) for o in m["overlays"]]
    return " + ".join(dict.fromkeys(names))


def _track_rules(t: dict) -> list[str]:
    rules = []
    if t.get("passing_score"):
        rules.append(f'Pass each quiz at {t["passing_score"]}%')
    if t.get("due_within_days"):
        rules.append(f'Due within {t["due_within_days"]} days')
    if t.get("refresh_months"):
        rules.append(f'Refresh every {t["refresh_months"]} months')
    return rules


def track_page_html(data: dict, index: int) -> str:
    """One page per track: the modules in order, as steps down to the river."""
    pal, mark, title = _theme(data)
    mods = data["modules"]
    tracks = data["tracks"]
    t = tracks[index]
    colors = [c.format(**pal) for c in TRACK_COLORS]
    color = colors[index % len(colors)]
    total = sum(mods[mid]["minutes"] for mid in t["modules"])
    root = "../../"
    steps = []
    for n, mid in enumerate(t["modules"], 1):
        m = mods[mid]
        status = m["review"]["status"]
        badge = "" if status == "approved" else f' <span class="badge">{e(status)}</span>'
        objectives = "".join(f"<li>{e(o)}</li>" for o in m["objectives"])
        quiz = " · quiz" if m["quiz"] else ""
        steps.append(f"""<li class="step">
<span class="step-n" aria-hidden="true">{n}</span>
<div class="step-card">
<p class="step-meta">Module {n} of {len(t['modules'])} · {m['minutes']} min · {len(m['lessons'])} lessons{quiz} · {e(_layer_label(m))}{badge}</p>
<h3><a href="{root}{e(mid)}/index.html">{e(m['title'])}</a></h3>
<p>{e(m['summary'])}</p>
<details><summary>What you will learn</summary><ul>{objectives}</ul></details>
</div></li>""")
    rules = "".join(f"<li>{e(r)}</li>" for r in _track_rules(t))
    others = "".join(f'<li><a href="../{e(o["id"])}/index.html">{e(o["title"])}</a></li>'
                     for o in tracks if o["id"] != t["id"])
    body = f"""<nav class="wrap crumbs" aria-label="Breadcrumb"><a href="{root}index.html">Program home</a> <span aria-hidden="true">/</span> <a href="{root}index.html#tracks">Tracks</a> <span aria-hidden="true">/</span> <span aria-current="page">{e(t['title'])}</span></nav>
<section class="wrap hero track-hero">
<div class="hero-card">
<p class="eyebrow">Track {index + 1} of {len(tracks)}</p>
<h1>{e(t['title'])}</h1>
{opt('<p class="lede">{}</p>', t.get('description'))}
<p class="actions"><a class="btn sun" href="{root}{e(t['modules'][0])}/index.html">Start with module 1</a></p>
<svg class="hero-ground" viewBox="0 0 600 40" preserveAspectRatio="none" aria-hidden="true"><path d="M0 18 C80 6 160 30 260 20 S440 8 600 22 V40 H0 Z" fill="{pal['earth_dark']}"/><path d="M0 28 C90 20 200 38 300 30 S480 22 600 32 V40 H0 Z" fill="{pal['accent']}"/></svg>
</div>
<aside class="track-facts">
<p class="fact-v">{len(t['modules'])} <span>modules</span></p>
<p class="fact-v">{e(_minutes(total).replace('about ', ''))}</p>
<ul>{rules}</ul>
<div class="rainy-tip">{rainy(40, "happy")}<p>Take the modules in order. Your progress saves as you go, and every lesson lists the sources it teaches from.</p></div>
</aside>
</section>
<section class="wrap sec">
<div class="sec-head"><h2>The route</h2><p>Each module flows into the next, ending where the work does: in the field, on the plans or at the permit.</p></div>
<ol class="steps" style="--track:{color}">{''.join(steps)}</ol>
</section>
<section class="wrap sec"><h2 class="h-small">Other tracks</h2><ul class="other-tracks">{others}</ul></section>"""
    nav_html = program_nav(data, root, "tracks")
    return _shell(data, f"{t['title']} | {title}", body, root=root, nav_html=nav_html, banner=_draft_banner(data, t["modules"]))


def _draft_banner(data: dict, module_ids) -> str:
    mods = [data["modules"][m] for m in module_ids]
    drafts = sum(1 for m in mods if m["review"]["status"] != "approved")
    if not drafts:
        return ""
    return (f'<p class="draft" role="note"><b>Draft preview.</b> {drafts} of {len(mods)} modules are waiting for expert review. '
            f'Do not rely on them for compliance decisions.</p>')


def player_theme(data: dict, mod_id: str, runtime: str) -> tuple[str, str]:
    """(extra head tags, bar above the player) for a module page. Empty when the client has no theme page."""
    if not data.get("page"):
        return favicon_link(), ""
    pal, mark, title = _theme(data)
    head = (f'{favicon_link()}\n<link rel="stylesheet" href="client-player.css">\n'
            f'<style>:root{{{_css_vars(pal)};--brand:{pal["deep"]}}}</style>')
    links, trail = "", ""
    if runtime == "standalone":
        links = f'<nav class="cp-links" aria-label="Program">{program_nav(data, "../")}</nav>'
        tracks = [t for t in data["tracks"] if mod_id in t["modules"]]
        via = (f' <span aria-hidden="true">/</span> <a href="../tracks/{e(tracks[0]["id"])}/index.html">{e(tracks[0]["title"])}</a>'
               if len(tracks) == 1 else "")
        trail = (f'<nav class="cp-crumbs" aria-label="Breadcrumb"><a href="../index.html">Program home</a>{via}'
                 f' <span aria-hidden="true">/</span> <span aria-current="page">{e(data["modules"][mod_id]["title"])}</span></nav>')
    bar = (f'<div class="cp-bar"><div class="cp-row"><span class="oa">{_drop_svg(26, "#3FD0C9")}<span>Outfall Academy</span></span>'
           f'<span class="divider" aria-hidden="true"></span>{_wordmark(pal, mark)}{links}</div>{trail}</div>')
    return head, bar
