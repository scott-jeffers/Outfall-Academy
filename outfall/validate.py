"""Check every layer, module, lesson, quiz, overlay and client manifest."""
from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

from .figures import figure_problems
from .client_page import page_problems
from .scaffold import PLACEHOLDER_MARK
from .model import (
    REPO_ROOT,
    ContentError,
    Library,
    load_lesson,
    read_yaml,
    rel,
    resolve_program,
)

SCHEMA_DIR = REPO_ROOT / "schemas"

# "SWMM" means EPA's Storm Water Management Model in this project. The Memphis/Shelby County
# design manual is "the Shelby manual". These patterns catch the manual being called SWMM.
NAMING_RULES = [
    (re.compile(r"\bSWMM\s*(?:3\.0|3rd|2\.0|2nd|4\.0)"), "calls the Shelby manual 'SWMM'; write 'the Shelby manual'"),
    (re.compile(r"\b(?:Third|Second|First) Edition SWMM\b"), "calls the Shelby manual 'SWMM'; write 'the Shelby manual'"),
    (re.compile(r"Stormwater Management Manual \(SWMM\)"), "abbreviates the Shelby manual as SWMM; write 'the Shelby manual'"),
]


def _registry() -> Registry:
    reg = Registry()
    for p in SCHEMA_DIR.glob("*.schema.json"):
        schema = json.loads(p.read_text())
        reg = reg.with_resource(schema["$id"], Resource.from_contents(schema))
        reg = reg.with_resource(p.name, Resource.from_contents(schema))
    return reg


_REG = None
_VALIDATORS: dict[str, Draft202012Validator] = {}


def validator(name: str) -> Draft202012Validator:
    global _REG
    if _REG is None:
        _REG = _registry()
    if name not in _VALIDATORS:
        schema = json.loads((SCHEMA_DIR / f"{name}.schema.json").read_text())
        _VALIDATORS[name] = Draft202012Validator(schema, registry=_REG, format_checker=FormatChecker())
    return _VALIDATORS[name]


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    def check(self, name: str, data, where: str):
        for e in sorted(validator(name).iter_errors(data), key=lambda e: list(e.path)):
            loc = "/".join(str(p) for p in e.path) or "(root)"
            self.errors.append(f"{where}: {loc}: {e.message}")

    @property
    def ok(self) -> bool:
        return not self.errors


def _check_citation(report: Report, cite: dict, sources: dict, where: str):
    if cite.get("id") not in sources:
        report.errors.append(f"{where}: cites unknown source '{cite.get('id')}'")


def _check_quiz(report: Report, quiz: dict, sources: dict, where: str):
    report.check("quiz", quiz, where)
    seen = set()
    for q in quiz.get("questions", []):
        qw = f"{where}: question '{q.get('id')}'"
        if q.get("id") in seen:
            report.errors.append(f"{qw}: duplicate question id")
        seen.add(q.get("id"))
        t, ans, choices = q.get("type"), q.get("answer"), q.get("choices") or []
        if t == "true_false":
            if not isinstance(ans, bool):
                report.errors.append(f"{qw}: true_false answer must be true or false")
        elif t == "single":
            if not isinstance(ans, int) or isinstance(ans, bool) or not 0 <= ans < len(choices):
                report.errors.append(f"{qw}: answer must be an index into choices (0-{len(choices) - 1})")
        elif t == "multiple":
            if not isinstance(ans, list) or not ans or any(not isinstance(a, int) or not 0 <= a < len(choices) for a in ans):
                report.errors.append(f"{qw}: answer must be a non-empty list of indexes into choices")
        if t in ("single", "multiple") and len(choices) < 2:
            report.errors.append(f"{qw}: needs at least two choices")
        if len(choices) > 6:
            report.errors.append(f"{qw}: more than six choices")
        for c in choices:
            if isinstance(c, str) and c[:1].islower():
                report.errors.append(
                    f"{qw}: choice '{c}' starts in lower case; if it was split at a comma in a [flow, list], quote it")
        if isinstance(q.get("source"), dict):
            _check_citation(report, q["source"], sources, qw)


def _lint_text(report: Report, text: str, where: str):
    for pattern, message in NAMING_RULES:
        for m in pattern.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            report.errors.append(f"{where}:{line}: '{m.group(0)}' {message}")


def validate_repo(root: Path = REPO_ROOT, today: dt.date | None = None) -> Report:
    report = Report()
    today = today or dt.date.today()
    content = root / "content"

    # Schema checks on raw files first, so structural problems are reported clearly.
    for f in sorted(content.glob("**/layer.yaml")):
        report.check("layer", read_yaml(f), rel(f))
    for f in sorted(content.glob("**/sources.yaml")):
        report.check("sources", read_yaml(f), rel(f))
    for f in sorted(content.glob("**/modules/*/module.yaml")):
        report.check("module", read_yaml(f), rel(f))
    for f in sorted(content.glob("**/overlays/*/overlay.yaml")):
        report.check("overlay", read_yaml(f), rel(f))
    for f in sorted(content.glob("**/lessons/*.md")):
        try:
            lesson = load_lesson(f, "")
        except ContentError as exc:
            report.errors.append(str(exc))
            continue
        report.check("lesson", lesson.meta, rel(f))
        if lesson.meta.get("id") != f.stem.split("-", 1)[-1] and lesson.meta.get("id") != f.stem:
            report.errors.append(f"{rel(f)}: id '{lesson.meta.get('id')}' should match the file name")
        _lint_text(report, f.read_text(encoding="utf-8"), rel(f))
    if report.errors:
        return report

    try:
        lib = Library(root)
        sources = lib.sources()
        modules = lib.modules()
    except ContentError as exc:
        report.errors.append(str(exc))
        return report

    for sid, s in sources.items():
        if s.get("expires"):
            exp = dt.date.fromisoformat(str(s["expires"]))
            if exp < today:
                report.warnings.append(f"source '{sid}' expired on {exp}; check for a reissued version")
            elif (exp - today).days < 180:
                report.warnings.append(f"source '{sid}' expires on {exp}; plan the content refresh")

    cited: set[str] = set()
    for layer in lib.layers.values():
        lessons_by_file = []
        for mod in layer.modules.values():
            lessons_by_file += mod.lessons
            where = rel(mod.path / "module.yaml")
            for pre in mod.meta.get("prerequisites", []):
                if pre not in modules:
                    report.errors.append(f"{where}: unknown prerequisite '{pre}'")
            if mod.quiz is not None:
                _check_quiz(report, mod.quiz, sources, rel(mod.path / mod.meta["quiz"]))
                cited.update(q["source"]["id"] for q in mod.quiz.get("questions", []))
        for ov in layer.overlays:
            lessons_by_file += list(ov.lessons.values())
            if ov.quiz is not None:
                _check_quiz(report, ov.quiz, sources, rel(ov.path / ov.meta["quiz"]))
                cited.update(q["source"]["id"] for q in ov.quiz.get("questions", []))
        # Figures need the image library; a bare content copy (some tests) has none to check against.
        for mod in layer.modules.values() if (root / "images").is_dir() else ():
            for lesson in mod.lessons:
                report.errors.extend(figure_problems(lesson.body, mod.id, rel(lesson.path), root))
        for ov in layer.overlays if (root / "images").is_dir() else ():
            for lesson in ov.lessons.values():
                report.errors.extend(figure_problems(lesson.body, ov.target, rel(lesson.path), root))
        for lesson in lessons_by_file:
            for c in lesson.meta.get("sources", []):
                _check_citation(report, c, sources, rel(lesson.path))
                cited.add(c["id"])

    # Narrated videos: schema, then the lesson, its sources and the image library.
    from .figures import images_by_id
    from .video import script_files, video_problems
    for f in script_files(root):
        script = read_yaml(f)
        report.check("video", script, rel(f))
        _lint_text(report, f.read_text(encoding="utf-8"), rel(f))
    if (root / "images").is_dir():
        report.errors.extend(video_problems(lib, images_by_id(root)))

    # Placeholders: a stub module is fine on its own, but its placeholder text must be gone before
    # the module moves on to draft, and every credential a module prepares for must be catalogued.
    catalog = {}
    for f in sorted((root / "catalog" / "credentials").glob("*.yaml")):
        rec = read_yaml(f)
        report.check("credential", rec, rel(f))
        if isinstance(rec, dict):
            if rec.get("id") != f.stem:
                report.errors.append(f"{rel(f)}: id '{rec.get('id')}' should match the file name")
            catalog[rec.get("id")] = rec
    for mod in modules.values():
        where = rel(mod.path / "module.yaml")
        status = mod.meta.get("review", {}).get("status")
        if status != "stub":
            for lesson in mod.lessons:
                if PLACEHOLDER_MARK in lesson.body:
                    report.errors.append(
                        f"{rel(lesson.path)}: still has placeholder text but module '{mod.id}' is '{status}'; "
                        "finish the lesson or set the module back to stub")
        if catalog:
            for cid in mod.meta.get("prepares_for", []):
                if cid not in catalog:
                    report.errors.append(f"{where}: prepares_for '{cid}' has no record in catalog/credentials/")
    for cid, rec in catalog.items():
        for mid in rec.get("prep_modules") or []:
            if mid not in modules:
                report.errors.append(f"catalog/credentials/{cid}.yaml: prep module '{mid}' does not exist")

    # Image library: schema first, then the rules the schema can't express.
    from .images import image_problems, load_images
    images = load_images(root)
    before = len(report.errors)
    for rec in images:
        report.check("image", {k: v for k, v in rec.items() if not k.startswith("_")}, rel(rec["_path"]))
    if len(report.errors) == before:
        report.errors.extend(image_problems(images, sources, modules, root))
    for rec in images:
        cited.update(c.get("id") for c in rec.get("cites", []))

    for sid in sorted(set(sources) - cited):
        report.warnings.append(f"source '{sid}' is registered but no lesson or question cites it")

    statuses: dict[str, int] = {}
    for mod in modules.values():
        st = mod.meta.get("review", {}).get("status", "draft")
        statuses[st] = statuses.get(st, 0) + 1
    report.stats = {
        "layers": len(lib.layers),
        "modules": len(modules),
        "lessons": sum(len(m.lessons) for m in modules.values()),
        "questions": sum(len((m.quiz or {}).get("questions", [])) for m in modules.values()),
        "sources": len(sources),
        "credentials": len(catalog),
        "images": len(images),
        "review_status": statuses,
    }

    for mf in sorted((root / "clients").glob("*/manifest.yaml")):
        data = read_yaml(mf)
        report.check("manifest", data, rel(mf))
        if report.errors:
            continue
        try:
            program = resolve_program(lib, mf)
        except ContentError as exc:
            report.errors.append(str(exc))
            continue
        page_name = (data.get("branding") or {}).get("page")
        if page_name:
            page_path = mf.parent / page_name
            if not page_path.exists():
                report.errors.append(f"{rel(mf)}: branding.page '{page_name}' not found")
                continue
            page = read_yaml(page_path)
            before = len(report.errors)
            report.check("client-page", page, rel(page_path))
            if len(report.errors) == before:
                report.errors.extend(page_problems(page, program, page_path))
    for intake in sorted((root / "clients").glob("*/intake.yaml")):
        report.check("intake", read_yaml(intake), rel(intake))
    return report
