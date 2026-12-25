"""Turn a resolved program into plain data and HTML pages."""
from __future__ import annotations

import datetime as dt
import html
import json
import subprocess
from pathlib import Path

import markdown

from .client_page import load_page, player_theme
from .figures import PUBLIC_SITE, localize, place_figures
from .model import REPO_ROOT, Module, Program
from .scale import player_scale_tags

ASSETS = Path(__file__).resolve().parent / "assets"
# "admonition" gives lessons a state-difference box: `!!! state "How X differs from EPA's CGP"`
# followed by an indented body. Blockquotes are Rainy's speech bubbles (field tips).
MD_EXTENSIONS = ["tables", "fenced_code", "sane_lists", "attr_list", "def_list", "admonition"]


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
        body, figs = place_figures(md(lesson.body))
        lessons.append({
            "id": lesson.id,
            "title": lesson.title,
            "minutes": lesson.meta["minutes"],
            "html": body,
            "figures": figs,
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
        "page": load_page(program),
    }


def _brand(data: dict) -> tuple[str, str]:
    b = data.get("branding") or {}
    return b.get("title") or f"{data['client']['name']} Stormwater Training", b.get("primary_color") or "#1f5f8b"


def player_html(mod: dict, data: dict, runtime: str) -> str:
    """One self-contained page per module. runtime is 'standalone', 'scorm12' or 'cmi5'."""
    title, color = _brand(data)
    theme_head, theme_bar = player_theme(data, mod["id"], runtime)
    # Only our own review site scales itself to laptops; packages sit in a frame on another training system.
    scale_head = player_scale_tags() if runtime == "standalone" else ""
    payload = json.dumps({"module": mod, "runtime": runtime, "program": title,
                          "built_from": data["built_from"]}, ensure_ascii=False)
    payload = payload.replace("</", "<\\/")
    # Figures: the image files travel with the page (see export.build); their source pages are on the public site.
    payload = localize(payload, "images/", PUBLIC_SITE + "images/")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(mod['title'])} | {html.escape(title)}</title>
<link rel="stylesheet" href="player.css">
<style>:root {{ --brand: {color}; }}</style>
{theme_head}
{scale_head}</head>
<body>
{theme_bar}
<div id="app" aria-live="polite"><noscript>This course needs JavaScript.</noscript></div>
<script id="course-data" type="application/json">{payload}</script>
<script src="player.js"></script>
<script src="figures.js"></script>
</body>
</html>
"""
