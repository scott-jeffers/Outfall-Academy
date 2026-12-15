"""The image library: diagrams we draw and free-licensed photos, each with a metadata record.

Layout: images/<id>.yaml describes images/<id>.<svg|jpg|png>. `outfall validate` checks every
record (see image_problems); `outfall pages` builds a browsable gallery at /images/.
"""
from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

from .model import REPO_ROOT, read_yaml, rel

IMAGES_DIR = REPO_ROOT / "images"

TOPICS = {
    "runoff-basics": "Runoff basics",
    "ms4-program": "MS4 program",
    "construction": "Construction sites",
    "post-construction": "Post-construction",
    "idde": "Illicit discharges and outfalls",
    "good-housekeeping": "Good housekeeping",
    "outreach": "Public outreach",
}

LICENSES = {
    "CC-BY-NC-4.0": ("CC BY-NC 4.0", "https://creativecommons.org/licenses/by-nc/4.0/"),
    "PD-USGov": ("Public domain (U.S. government work)", "https://www.usa.gov/government-copyright"),
    "PD-self": ("Public domain (released by the author)", "https://creativecommons.org/publicdomain/mark/1.0/"),
    "CC0-1.0": ("CC0 1.0 (public domain dedication)", "https://creativecommons.org/publicdomain/zero/1.0/"),
    "CC-BY-2.0": ("CC BY 2.0", "https://creativecommons.org/licenses/by/2.0/"),
    "CC-BY-2.5": ("CC BY 2.5", "https://creativecommons.org/licenses/by/2.5/"),
    "CC-BY-3.0": ("CC BY 3.0", "https://creativecommons.org/licenses/by/3.0/"),
    "CC-BY-4.0": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
    "CC-BY-SA-2.0": ("CC BY-SA 2.0", "https://creativecommons.org/licenses/by-sa/2.0/"),
    "CC-BY-SA-2.5": ("CC BY-SA 2.5", "https://creativecommons.org/licenses/by-sa/2.5/"),
    "CC-BY-SA-3.0": ("CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0/"),
    "CC-BY-SA-4.0": ("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
}
OWN_LICENSE = "CC-BY-NC-4.0"
MAX_PHOTO_BYTES = 600 * 1024
# Anything that could run, load or link from inside an SVG served as a file.
SVG_FORBIDDEN = re.compile(r"<script|<foreignObject|\bon[a-z]+\s*=|<image\b|href\s*=\s*\"(?!#)|@import|url\((?!#)", re.I)


def load_images(root: Path = REPO_ROOT) -> list[dict]:
    d = root / "images"
    if not d.is_dir():
        return []
    out = []
    for f in sorted(d.glob("*.yaml")):
        rec = read_yaml(f)
        if isinstance(rec, dict):
            rec["_path"] = f
            out.append(rec)
    order = list(TOPICS)
    out.sort(key=lambda r: (r.get("kind") != "diagram", order.index(r["topics"][0]) if r.get("topics") and r["topics"][0] in order else 99, r.get("id", "")))
    return out


def image_problems(images: list[dict], sources: dict, modules: dict, root: Path = REPO_ROOT) -> list[str]:
    """Rules the JSON schema can't express. Schema errors are reported separately."""
    errors = []
    seen_files = set()
    d = root / "images"
    for rec in images:
        where = rel(rec["_path"])
        rid, kind, lic, f = rec.get("id"), rec.get("kind"), rec.get("license"), rec.get("file", "")
        if rid != rec["_path"].stem:
            errors.append(f"{where}: id '{rid}' should match the file name")
        if f and Path(f).stem != rid:
            errors.append(f"{where}: file '{f}' should be named after the id ('{rid}.<ext>')")
        path = d / f
        seen_files.add(f)
        if not path.is_file():
            errors.append(f"{where}: image file '{f}' not found in images/")
            continue
        if kind == "diagram":
            if not f.endswith(".svg"):
                errors.append(f"{where}: diagrams are SVG files")
            if lic != OWN_LICENSE:
                errors.append(f"{where}: our own diagrams use the site content license {OWN_LICENSE}")
            if not rec.get("cites"):
                errors.append(f"{where}: a diagram must cite the sources for the facts it shows (cites)")
            text = path.read_text(encoding="utf-8")
            if SVG_FORBIDDEN.search(text):
                errors.append(f"{where}: the SVG must be plain shapes and text (no scripts, event handlers, embedded images or outside links)")
            if "<title" not in text or "<desc" not in text:
                errors.append(f"{where}: the SVG needs <title> and <desc> for screen readers")
        elif kind == "photo":
            if lic == OWN_LICENSE:
                errors.append(f"{where}: {OWN_LICENSE} is only for our own diagrams; a photo keeps its source license")
            src = rec.get("source")
            if not src:
                errors.append(f"{where}: a photo needs a source record (url, author, retrieved, license_check)")
            elif lic and lic.startswith("PD-USGov") and not re.search(
                    r"federal|U\.S\.|United States|EPA|USDA|NRCS|USGS|Army|Navy|Air Force|Corps|FHWA|NOAA|Fish and Wildlife|Forest Service",
                    src.get("license_check", "")):
                errors.append(f"{where}: a U.S. government public-domain photo must name the federal agency in license_check")
            if lic and lic.startswith("CC-BY") and src:
                if src.get("author", "") not in rec.get("credit", ""):
                    errors.append(f"{where}: the credit line must name the author ('{src.get('author')}') as the license requires")
                if LICENSES[lic][0] not in rec.get("credit", ""):
                    errors.append(f"{where}: the credit line must name the license ('{LICENSES[lic][0]}')")
            if path.stat().st_size > MAX_PHOTO_BYTES:
                errors.append(f"{where}: '{f}' is {path.stat().st_size // 1024} KB; resize to 1280 px wide or less (limit {MAX_PHOTO_BYTES // 1024} KB)")
        for c in rec.get("cites", []):
            if c.get("id") not in sources:
                errors.append(f"{where}: cites unknown source '{c.get('id')}'")
        for m in rec.get("modules", []):
            if m not in modules:
                errors.append(f"{where}: unknown module '{m}'")
    for p in sorted(d.glob("*")) if d.is_dir() else []:
        if p.suffix in (".svg", ".jpg", ".png") and p.name not in seen_files:
            errors.append(f"images/{p.name}: has no metadata record (images/{p.stem}.yaml)")
    return errors


# ---------------------------------------------------------------------------------------------
# Site pages

def _e(s) -> str:
    return html.escape(str(s), quote=True)


def _license_html(rec: dict) -> str:
    name, url = LICENSES[rec["license"]]
    return f'<a href="{url}" rel="license">{_e(name)}</a>'


def gallery_html(cfg: dict, images: list[dict], page) -> str:
    up = "../"
    counts = {t: sum(1 for r in images if t in r["topics"]) for t in TOPICS}
    chips = "".join(f'<button type="button" class="chip" data-img-topic="{t}" aria-pressed="false">{_e(label)} '
                    f'<span class="muted">{counts[t]}</span></button>' for t, label in TOPICS.items() if counts[t])
    kinds = ('<button type="button" class="chip" data-img-kind="diagram" aria-pressed="false">Diagrams</button>'
             '<button type="button" class="chip" data-img-kind="photo" aria-pressed="false">Photos</button>')
    cards = []
    for r in images:
        topics = " ".join(r["topics"])
        tag = "Diagram" if r["kind"] == "diagram" else "Photo"
        cards.append(
            f'<li data-topics="{topics}" data-kind="{r["kind"]}"><a class="img-card" href="{r["id"]}/index.html">'
            f'<span class="img-thumb"><img src="files/{_e(r["file"])}" alt="" loading="lazy"></span>'
            f'<span class="img-body"><span class="tag">{tag}</span><span class="c-title">{_e(r["title"])}</span>'
            f'<span class="img-credit">{_e(r["credit"])}</span></span></a></li>')
    body = f"""<div class="wrap page img-lib">
<div class="img-head"><h1 class="title">Image library</h1>
<p class="lede">Diagrams we draw from the cited rules and guidance, and real field photos that are free to reuse.
Every image lists its source, license and how to credit it.</p></div>
<div class="filters" role="group" aria-label="Filter images">
<button type="button" class="chip" data-img-topic="all" aria-pressed="true">All <span class="muted">{len(images)}</span></button>{chips}
<span class="img-sep" aria-hidden="true"></span>{kinds}</div>
<p class="small muted" data-img-count aria-live="polite"></p>
<ul class="img-grid">{''.join(cards)}</ul>
<p class="small muted" style="margin-top:28px">Our own diagrams are <a href="https://creativecommons.org/licenses/by-nc/4.0/" rel="license">CC BY-NC 4.0</a>, like the rest of the course content.
Photos keep their own licenses, shown on each one. Spot a mistake or a better photo? <a href="{_e((cfg.get('repo_url') or 'https://github.com/scott-jeffers/Outfall-Academy').rstrip('/'))}/issues">Tell us</a>.</p>
</div>
<script>
(function () {{
  var topic = "all", kind = "";
  var items = [].slice.call(document.querySelectorAll(".img-grid > li"));
  var tb = [].slice.call(document.querySelectorAll("[data-img-topic]"));
  var kb = [].slice.call(document.querySelectorAll("[data-img-kind]"));
  var count = document.querySelector("[data-img-count]");
  function apply() {{
    var n = 0;
    items.forEach(function (li) {{
      var ok = (topic === "all" || (" " + li.dataset.topics + " ").indexOf(" " + topic + " ") >= 0) && (!kind || li.dataset.kind === kind);
      li.hidden = !ok; if (ok) n++;
    }});
    tb.forEach(function (b) {{ b.setAttribute("aria-pressed", b.dataset.imgTopic === topic ? "true" : "false"); }});
    kb.forEach(function (b) {{ b.setAttribute("aria-pressed", b.dataset.imgKind === kind ? "true" : "false"); }});
    count.textContent = n + (n === 1 ? " image" : " images");
  }}
  tb.forEach(function (b) {{ b.addEventListener("click", function () {{ topic = b.dataset.imgTopic; apply(); }}); }});
  kb.forEach(function (b) {{ b.addEventListener("click", function () {{ kind = kind === b.dataset.imgKind ? "" : b.dataset.imgKind; apply(); }}); }});
  apply();
}})();
</script>"""
    return page(cfg, "Image library", body, up, "", "Stormwater diagrams and free-to-reuse field photos, with sources and credits.")


def image_html(cfg: dict, rec: dict, sources: dict, modules: dict, page, crumbs) -> str:
    up = "../../"
    f = rec["file"]
    cites = ""
    if rec.get("cites"):
        items = []
        for c in rec["cites"]:
            s = sources.get(c["id"], {})
            where = ", ".join(x for x in (c.get("section"), f"p. {c['pages']}" if c.get("pages") else "") if x)
            link = f'<a href="{_e(s.get("url"))}">{_e(s.get("title", c["id"]))}</a>' if s.get("url") else _e(s.get("title", c["id"]))
            items.append(f"<li>{link}{', ' + _e(where) if where else ''}{' (' + _e(c['note']) + ')' if c.get('note') else ''}</li>")
        cites = f'<h2 class="h3">Sources for what it shows</h2><ol class="img-cites">{"".join(items)}</ol>'
    src = rec.get("source") or {}
    facts = [("Type", "Diagram drawn by Outfall Academy" if rec["kind"] == "diagram" else "Photograph"),
             ("License", _license_html(rec))]
    if src:
        facts.append(("Author", _e(src["author"])))
        if src.get("date"):
            facts.append(("Taken", _e(src["date"])))
        facts.append(("Source", f'<a href="{_e(src["url"])}">{_e(src.get("publisher") or "Original page")}</a>'))
        if rec.get("changes"):
            facts.append(("Changes", _e(rec["changes"])))
    facts.append(("Topics", _e(", ".join(TOPICS[t] for t in rec["topics"]))))
    used = [m for m in rec.get("modules", []) if m in modules]
    if used:
        facts.append(("Fits", ", ".join(f'<a href="{up}courses/{m}/index.html">{_e(modules[m].meta.get("title", m))}</a>' for m in used)))
    facts_html = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts)
    status = (rec.get("review") or {}).get("status", "draft")
    review = ('<p class="small muted">In review: checked against the sources by its author, '
              'awaiting a subject-matter expert.</p>' if status in ("draft", "in_review") else "")
    body = f"""<div class="wrap page img-detail">
{crumbs(up, [("images/index.html", "Image library")], rec["title"])}
<h1 class="title" style="margin-top:12px">{_e(rec["title"])}</h1>
<div class="img-detail-grid">
<figure class="img-figure"><a href="../files/{_e(f)}"><img src="../files/{_e(f)}" alt="{_e(rec["alt"])}"></a>
<figcaption>{_e(rec["caption"])}</figcaption></figure>
<div class="img-side">
<div class="img-credit-box"><h2 class="h3">Credit line</h2><p>{_e(rec["credit"])}</p>
<p class="small"><a class="btn small" href="../files/{_e(f)}" download>Download {_e(f.rsplit(".", 1)[1].upper())}</a></p></div>
<dl class="img-facts">{facts_html}</dl>
{cites}{review}</div></div></div>"""
    return page(cfg, rec["title"], body, up, "", rec["caption"][:150])


def write_images(out: Path, cfg: dict, sources: dict, modules: dict, page, crumbs, root: Path = REPO_ROOT) -> int:
    images = load_images(root)
    if not images:
        return 0
    files = out / "images" / "files"
    files.mkdir(parents=True, exist_ok=True)
    for r in images:
        shutil.copy(root / "images" / r["file"], files / r["file"])
    (out / "images" / "index.html").write_text(gallery_html(cfg, images, page), encoding="utf-8")
    for r in images:
        p = out / "images" / r["id"] / "index.html"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(image_html(cfg, r, sources, modules, page, crumbs), encoding="utf-8")
    data = [{k: v for k, v in r.items() if not k.startswith("_")} for r in images]
    (out / "data").mkdir(parents=True, exist_ok=True)
    (out / "data" / "images.json").write_text(json.dumps(data, separators=(",", ":"), sort_keys=True, default=str), encoding="utf-8")
    return len(images)
