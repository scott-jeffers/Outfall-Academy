"""Reports: citation impact, program citations for review, and role/requirement matrix."""
from __future__ import annotations

from collections import defaultdict

from .model import Library, Program, rel


def citation_index(lib: Library) -> dict[str, list[dict]]:
    """Every place each source is cited, across all layers (lessons, overlay lessons and quiz questions)."""
    idx: dict[str, list[dict]] = defaultdict(list)
    for layer in lib.layers.values():
        holders = [(m.id, m.lessons, m.quiz, m.path / (m.meta.get("quiz") or "")) for m in layer.modules.values()]
        holders += [(f"{ov.target} (overlay in {layer.id})", list(ov.lessons.values()), ov.quiz,
                     ov.path / (ov.meta.get("quiz") or "")) for ov in layer.overlays]
        for owner, lessons, quiz, qpath in holders:
            for lesson in lessons:
                for c in lesson.meta.get("sources", []):
                    idx[c["id"]].append({"module": owner, "where": rel(lesson.path), "lesson": lesson.title,
                                         "section": c.get("section", ""), "pages": c.get("pages", "")})
            for q in (quiz or {}).get("questions", []):
                c = q["source"]
                idx[c["id"]].append({"module": owner, "where": f"{rel(qpath)}#{q['id']}", "lesson": "quiz question",
                                     "section": c.get("section", ""), "pages": c.get("pages", "")})
    # Diagrams in the image library cite sources too, so a source change flags the drawing.
    from .images import load_images
    for rec in load_images(lib.root):
        for c in rec.get("cites", []):
            idx[c["id"]].append({"module": "image library", "where": rel(rec["_path"]), "lesson": rec.get("title", ""),
                                 "section": c.get("section", ""), "pages": c.get("pages", "")})
    return idx


def _cites_section(section: str, prefix: str) -> bool:
    """True if any part of a section string like '2.7.1; 4.8; 4.10.2' or '4.4, Table 4.1' matches."""
    import re

    parts = [p.strip() for p in re.split(r"[;,]| and ", section)]
    return any(p == prefix or p.startswith(prefix + ".") or p.startswith(prefix + " ") or p.startswith(prefix + "(")
               for p in parts)


def impact_markdown(lib: Library, source_id: str | None = None, section_prefix: str | None = None) -> str:
    """What to update when a source changes, e.g. a new edition of the Shelby manual."""
    idx = citation_index(lib)
    sources = lib.sources()
    ids = [source_id] if source_id else sorted(idx)
    out = []
    for sid in ids:
        if sid not in sources:
            out.append(f"Unknown source '{sid}'.")
            continue
        rows = idx.get(sid, [])
        if section_prefix:
            rows = [r for r in rows if _cites_section(r["section"], section_prefix)]
        s = sources[sid]
        out.append(f"## {s['title']}" + (f" ({s['edition']})" if s.get("edition") else ""))
        out.append(f"`{sid}` · {s['publisher']} · {s['url']}\n")
        if not rows:
            out.append("_Not cited._\n")
            continue
        out.append("| Section | Pages | Module | Cited in |")
        out.append("|---|---|---|---|")
        for r in sorted(rows, key=lambda r: (r["section"], r["where"])):
            out.append(f"| {r['section']} | {r['pages']} | {r['module']} | `{r['where']}` |")
        out.append("")
    return "\n".join(out)


def citations_markdown(program: Program) -> str:
    """Every citation in a client's program, grouped by source, for subject-matter review."""
    by_source: dict[str, list[str]] = defaultdict(list)
    for mod in program.modules.values():
        for lesson in mod.lessons:
            for c in lesson.meta["sources"]:
                loc = ", ".join(x for x in (c.get("section") and f"§ {c['section']}", c.get("pages") and f"p. {c['pages']}") if x)
                by_source[c["id"]].append(f"- {mod.title} › {lesson.title}" + (f" — {loc}" if loc else ""))
    lines = [f"# Sources used in the {program.client['name']} program", ""]
    for sid in sorted(by_source):
        s = program.sources[sid]
        lines.append(f"## {s['title']}")
        meta = [s["publisher"]] + [x for x in (s.get("edition"), s.get("effective") and f"effective {s['effective']}") if x]
        lines.append(f"{' · '.join(str(m) for m in meta)}  \n<{s['url']}>")
        if s.get("license"):
            lines.append(f"\nLicense: {s['license']}")
        lines.append("")
        lines += sorted(set(by_source[sid]))
        lines.append("")
    return "\n".join(lines)


def matrix_markdown(program: Program) -> str:
    """Tracks x modules, with credentials and permit requirements each module supports."""
    m = program.manifest
    mods = program.modules
    lines = [f"# Training matrix: {program.client['name']}", "",
             f"Layers: {' → '.join(program.layers)}", ""]
    header = "| Module | " + " | ".join(t["title"] for t in m["tracks"]) + " | Prepares for | Permit requirements |"
    lines += [header, "|" + "---|" * (len(m["tracks"]) + 3)]
    for mid, mod in mods.items():
        cells = ["✔" if mid in t["modules"] else "" for t in m["tracks"]]
        lines.append(f"| {mod.title} | " + " | ".join(cells) + f" | {', '.join(mod.meta.get('prepares_for', []))} | "
                     f"{', '.join(mod.meta.get('permit_requirements', []))} |")
    lines.append("")
    for t in m["tracks"]:
        minutes = sum(l.meta["minutes"] for mid in t["modules"] for l in mods[mid].lessons)
        extra = []
        if t.get("due_within_days"):
            extra.append(f"due within {t['due_within_days']} days of assignment")
        if t.get("refresh_months"):
            extra.append(f"refresh every {t['refresh_months']} months")
        lines.append(f"- **{t['title']}**: {len(t['modules'])} modules, about {round(minutes / 60, 1)} h"
                     + (f"; {'; '.join(extra)}" if extra else ""))
    return "\n".join(lines) + "\n"
