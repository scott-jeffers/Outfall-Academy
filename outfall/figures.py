"""Figures: image-library images placed inside lessons.

An author writes, in a lesson's markdown,

    !!! figure "concrete-washout-area-illinois"
        Caption written for this lesson (optional; the library caption is used without it).

The admonition extension renders that as a div; `place_figures` swaps it for a numbered <figure>.
Image and image-page links are written with placeholders (IMG_BASE, PAGE_BASE) because the same
lesson HTML is served from pages at different depths, from client sites and from SCORM packages:
`localize` fills them in for each place.
"""
from __future__ import annotations

import html
import re
from functools import lru_cache
from pathlib import Path

from .model import REPO_ROOT

IMG_BASE = "@@OA-IMG@@"
PAGE_BASE = "@@OA-IMGPAGE@@"
PUBLIC_SITE = "https://outfallacademy.org/"

REF_RE = re.compile(r'^!!!\s+figure\s+"([^"]+)"', re.M)
_DIV_RE = re.compile(
    r'<div class="admonition figure">\s*<p class="admonition-title">(.*?)</p>(.*?)</div>', re.S)

ZOOM_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" '
             'stroke-linecap="round" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/>'
             '<path d="M15.5 15.5 21 21M10.5 7.5v6M7.5 10.5h6"/></svg>')


def figure_refs(markdown_text: str) -> list[str]:
    """Image ids a lesson's markdown places, in order."""
    return REF_RE.findall(markdown_text)


@lru_cache(maxsize=4)
def _images(root: str) -> dict[str, dict]:
    from .images import load_images
    return {r["id"]: r for r in load_images(Path(root))}


def images_by_id(root: Path = REPO_ROOT) -> dict[str, dict]:
    return _images(str(root))


def _e(s) -> str:
    return html.escape(str(s or ""), quote=True)


def figure_html(rec: dict, n: int, caption_html: str = "") -> str:
    kind = "diagram" if rec["kind"] == "diagram" else "photo"
    cap = caption_html.strip() or _e(rec["caption"])
    return (
        f'<figure class="fig {kind}" data-fig data-fig-id="{_e(rec["id"])}" data-fig-title="{_e(rec["title"])}">'
        f'<div class="fig-media"><img src="{IMG_BASE}{_e(rec["file"])}" alt="{_e(rec["alt"])}" loading="lazy"></div>'
        f'<figcaption><span class="fig-num">Fig. {n}</span><span class="fig-cap">{cap}</span>'
        f'<button type="button" class="fig-zoom" aria-label="Enlarge figure {n}: {_e(rec["title"])}">'
        f'{ZOOM_ICON}<span>Enlarge</span></button>'
        f'<span class="fig-credit">{_e(rec["credit"])}. '
        f'<a href="{PAGE_BASE}{_e(rec["id"])}/index.html">Source and license</a></span></figcaption></figure>')


def place_figures(lesson_html: str, root: Path = REPO_ROOT) -> tuple[str, list[str]]:
    """Swap rendered `!!! figure` blocks for <figure> markup. Returns the HTML and the image ids used.
    Unknown ids are left out here; `outfall validate` reports them."""
    images = images_by_id(root)
    used: list[str] = []

    def swap(m):
        iid = html.unescape(m.group(1)).strip()
        rec = images.get(iid)
        if not rec:
            return ""
        used.append(iid)
        body = re.sub(r"^\s*<p>(.*)</p>\s*$", r"\1", m.group(2).strip(), flags=re.S)
        return figure_html(rec, len(used), body)

    out = _DIV_RE.sub(swap, lesson_html)
    return out, used


def localize(text: str, img_base: str, page_base: str) -> str:
    return text.replace(IMG_BASE, img_base).replace(PAGE_BASE, page_base)


def figure_problems(markdown_text: str, module_id: str, where: str, root: Path = REPO_ROOT) -> list[str]:
    images = images_by_id(root)
    errors = []
    for iid in figure_refs(markdown_text):
        rec = images.get(iid)
        if not rec:
            errors.append(f"{where}: figure '{iid}' is not in the image library (images/{iid}.yaml)")
            continue
        if (rec.get("review") or {}).get("status") == "stub":
            errors.append(f"{where}: figure '{iid}' is still a stub")
        if module_id not in (rec.get("modules") or []):
            errors.append(f"{where}: figure '{iid}' does not list module '{module_id}' in images/{iid}.yaml modules")
    return errors
