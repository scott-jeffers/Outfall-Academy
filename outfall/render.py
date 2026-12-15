"""Turn a resolved program into plain data and HTML pages."""
from __future__ import annotations

import datetime as dt
import html
import json
import subprocess
from pathlib import Path

import markdown

from .model import REPO_ROOT, Module, Program

ASSETS = Path(__file__).resolve().parent / "assets"
MD_EXTENSIONS = ["tables", "fenced_code", "sane_lists", "attr_list", "def_list"]


def md(text: str) -> str:
    return markdown.markdown(text, extensions=MD_EXTENSIONS, output_format="html")


def git_ref(root: Path = REPO_ROOT) -> str:
    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True,
                             text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "content", "clients"], cwd=root,
                               capture_output=True, text=True, check=True).stdout.strip()
        return sha + ("-dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def format_citation(cite: dict, sources: dict) -> dict:
    src = sources[cite["id"]]
    parts = [src.get("short") or src["title"]]
    if cite.get("section"):
        sec = cite["section"]
        parts.append(f"§ {sec}" if sec[:1].isdigit() else sec)
    if cite.get("pages"):
        parts.append(f"p. {cite['pages']}")
    return {
        "id": cite["id"],
        "text": ", ".join(parts),
        "title": src["title"],
        "publisher": src["publisher"],
        "edition": src.get("edition"),
        "url": src["url"],
        "note": cite.get("note"),
        "section": cite.get("section"),
        "pages": cite.get("pages"),
    }


def module_data(mod: Module, program: Program, passing_score: int | None = None) -> dict:
    sources = program.sources
    lessons = []
    for lesson in mod.lessons:
        lessons.append({
            "id": lesson.id,
            "title": lesson.title,
            "minutes": lesson.meta["minutes"],
            "html": md(lesson.body),
            "citations": [format_citation(c, sources) for c in lesson.meta["sources"]],
            "layer": lesson.layer,
        })
    quiz = None
    if mod.quiz:
        quiz = {
            "passing_score": passing_score if passing_score is not None else mod.quiz["passing_score"],
            "questions": [
                {
                    "id": q["id"],
                    "type": q["type"],
                    "prompt": q["prompt"],
                    "choices": q.get("choices") or ["True", "False"],
                    "answer": ([0] if q["answer"] else [1]) if q["type"] == "true_false"
                    else (q["answer"] if isinstance(q["answer"], list) else [q["answer"]]),
                    "explanation": q["explanation"],
                    "citation": format_citation(q["source"], sources),
                }
                for q in mod.quiz["questions"]
            ],
        }
    return {
        "id": mod.id,
        "title": mod.title,
        "summary": mod.meta["summary"],
        "version": mod.meta["version"],
        "review": mod.meta["review"],
        "objectives": mod.meta["objectives"],
        "audiences": mod.meta["audiences"],
        "prepares_for": mod.meta.get("prepares_for", []),
        "permit_requirements": mod.meta.get("permit_requirements", []),
        "layer": mod.layer,
        "overlays": mod.applied_overlays,
        "minutes": sum(l["minutes"] for l in lessons),
        "lessons": lessons,
        "quiz": quiz,
    }


def program_data(program: Program) -> dict:
    m = program.manifest
    track_pass = {}
    for t in m["tracks"]:
        for mid in t["modules"]:
            if "passing_score" in t:
                track_pass[mid] = max(track_pass.get(mid, 0), t["passing_score"])
    return {
        "client": m["client"],
        "branding": m.get("branding", {}),
        "layers": program.layers,
        "content_ref": m.get("content_ref"),
        "built_from": git_ref(),
        "built_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tracks": m["tracks"],
        "delivery": m.get("delivery", {}),
        "modules": {mid: module_data(mod, program, track_pass.get(mid)) for mid, mod in program.modules.items()},
    }


def _brand(data: dict) -> tuple[str, str]:
    b = data.get("branding") or {}
    return b.get("title") or f"{data['client']['name']} Stormwater Training", b.get("primary_color") or "#1f5f8b"


def player_html(mod: dict, data: dict, runtime: str) -> str:
    """One self-contained page per module. runtime is 'standalone', 'scorm12' or 'cmi5'."""
    title, color = _brand(data)
    payload = json.dumps({"module": mod, "runtime": runtime, "program": title,
                          "built_from": data["built_from"]}, ensure_ascii=False)
    payload = payload.replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(mod['title'])} | {html.escape(title)}</title>
<link rel="stylesheet" href="player.css">
<style>:root {{ --brand: {color}; }}</style>
</head>
<body>
<div id="app" aria-live="polite"><noscript>This course needs JavaScript.</noscript></div>
<script id="course-data" type="application/json">{payload}</script>
<script src="player.js"></script>
</body>
</html>
"""


DRAFT_BANNER = (
    "<p class=\"banner\" role=\"note\"><strong>Draft preview.</strong> {n} of {total} modules have not yet been "
    "approved by a subject-matter reviewer. Do not rely on this content for compliance decisions.</p>"
)


def site_index_html(data: dict) -> str:
    title, color = _brand(data)
    mods = data["modules"]
    parts = [f"<h1>{html.escape(title)}</h1>",
             f"<p class=\"meta\">Built from content {html.escape(data['built_from'])} on {data['built_at']}. "
             f"Layers: {html.escape(' → '.join(data['layers']))}.</p>"]
    drafts = sum(1 for m in mods.values() if m["review"]["status"] != "approved")
    if drafts:
        parts.insert(0, DRAFT_BANNER.format(n=drafts, total=len(mods)))
    for t in data["tracks"]:
        parts.append(f"<section class=\"track\"><h2>{html.escape(t['title'])}</h2>")
        if t.get("description"):
            parts.append(f"<p>{html.escape(t['description'])}</p>")
        parts.append("<ol>")
        for mid in t["modules"]:
            m = mods[mid]
            status = m["review"]["status"]
            parts.append(
                f"<li><a href=\"{mid}/index.html\">{html.escape(m['title'])}</a> "
                f"<span class=\"meta\">{m['minutes']} min · {html.escape(m['layer'])}"
                f"{' + ' + ', '.join(m['overlays']) if m['overlays'] else ''}</span>"
                f"{'' if status == 'approved' else f' <span class=badge>{status}</span>'}</li>"
            )
        parts.append("</ol></section>")
    body = "\n".join(parts)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title><link rel="stylesheet" href="player.css"><style>:root {{ --brand: {color}; }}</style></head>
<body><main class="index">{body}</main></body></html>
"""


def pages_index_html(programs: list[dict], repo_url: str | None, catalog: dict | None = None) -> str:
    """Landing page for the public preview site: one card per client program."""
    items = []
    for d in programs:
        title, _ = _brand(d)
        mods = d["modules"]
        drafts = sum(1 for m in mods.values() if m["review"]["status"] != "approved")
        minutes = sum(m["minutes"] for m in mods.values())
        items.append(
            f"<li><a href=\"clients/{html.escape(d['client']['id'])}/index.html\">{html.escape(title)}</a> "
            f"<span class=\"meta\">{len(d['tracks'])} tracks · {len(mods)} modules · about {round(minutes / 60, 1)} h"
            f"{' · ' + str(drafts) + ' draft' if drafts else ''}</span></li>")
    built = programs[0]["built_from"] if programs else "unknown"
    cat = ""
    if catalog:
        soon = '<span class="badge soon">Coming soon</span>'
        cat = (
            '<h2>Catalog</h2><p>What is written and what is planned. Placeholders are marked coming soon.</p>'
            '<ul class="cards">'
            f'<li><a href="catalog/index.html#core">Core curriculum</a><br><span class="meta">{catalog["core"]} modules · '
            'draft, awaiting review</span></li>'
            f'<li><a href="catalog/index.html#national">National exam prep</a><br><span class="meta">'
            f'{catalog["national"]} modules</span> {soon}</li>'
            f'<li><a href="catalog/index.html#credentials">Certifications</a><br><span class="meta">'
            f'{catalog["credentials"]} credentials, {catalog["credentials_verified"]} verified</span> {soon}</li>'
            f'<li><a href="catalog/index.html#states">State requirements</a><br><span class="meta">'
            f'{catalog["states"] - 1} states and DC, {catalog["states_written"]} written</span> {soon}</li>'
            '</ul>')
    repo = f' Source: <a href="{html.escape(repo_url)}">{html.escape(repo_url)}</a>.' if repo_url else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Outfall Academy</title><link rel="stylesheet" href="player.css"></head>
<body><main class="index">
<h1>Outfall Academy</h1>
<p class="banner" role="note"><strong>Draft preview.</strong> This site shows work-in-progress training content that
has not yet been approved by subject-matter reviewers. Example client programs are drafted from public documents and
have not been confirmed by those jurisdictions. Do not rely on it for compliance decisions.</p>
<p>Custom stormwater training for municipal stormwater programs. Every lesson cites the section and page of the
permit, rule or manual it teaches.</p>
<h2>Client programs</h2>
<ul>{''.join(items)}</ul>
{cat}
<p class="meta">Built from content {html.escape(built)}.{repo}</p>
</main></body></html>
"""
