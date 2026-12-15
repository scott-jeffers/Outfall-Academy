"""Load content layers, sources, modules and overlays, and resolve client programs."""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.S)
VAR = re.compile(r"\{\{\s*vars\.([a-z0-9_]+)\s*\}\}")


class _Loader(yaml.SafeLoader):
    """Safe loader that keeps dates as strings so they validate and serialise as written."""


_Loader.yaml_implicit_resolvers = {
    k: [r for r in v if r[0] not in ("tag:yaml.org,2002:timestamp", "tag:yaml.org,2002:bool")]
    for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
# Only true/false are booleans, so quiz choices like Yes, No, On and Off stay strings.
_Loader.add_implicit_resolver(
    "tag:yaml.org,2002:bool", re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"), list("tTfF"))


def yaml_load(text):
    return yaml.load(text, Loader=_Loader)


class ContentError(Exception):
    """A problem in the content that stops loading or building."""


def read_yaml(path: Path):
    try:
        with path.open(encoding="utf-8") as fh:
            return yaml_load(fh)
    except yaml.YAMLError as exc:
        raise ContentError(f"{rel(path)}: invalid YAML: {exc}") from exc


def rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


@dataclass
class Lesson:
    id: str
    meta: dict
    body: str
    path: Path
    layer: str

    @property
    def title(self) -> str:
        return self.meta["title"]


@dataclass
class Module:
    id: str
    meta: dict
    path: Path
    layer: str
    lessons: list[Lesson] = field(default_factory=list)
    quiz: dict | None = None
    applied_overlays: list[str] = field(default_factory=list)

    @property
    def title(self) -> str:
        return self.meta["title"]


@dataclass
class Overlay:
    target: str
    meta: dict
    path: Path
    layer: str
    lessons: dict[str, Lesson] = field(default_factory=dict)
    quiz: dict | None = None


@dataclass
class Layer:
    id: str
    meta: dict
    path: Path
    sources: dict[str, dict] = field(default_factory=dict)
    modules: dict[str, Module] = field(default_factory=dict)
    overlays: list[Overlay] = field(default_factory=list)


def load_lesson(path: Path, layer: str) -> Lesson:
    text = path.read_text(encoding="utf-8")
    m = FRONT_MATTER.match(text)
    if not m:
        raise ContentError(f"{rel(path)}: lesson is missing YAML front matter")
    try:
        meta = yaml_load(m.group(1)) or {}
    except yaml.YAMLError as exc:
        raise ContentError(f"{rel(path)}: invalid front matter: {exc}") from exc
    return Lesson(id=meta.get("id", path.stem), meta=meta, body=m.group(2), path=path, layer=layer)


def _load_lessons(folder: Path, layer: str) -> dict[str, Lesson]:
    lessons = {}
    if folder.is_dir():
        for p in sorted(folder.glob("*.md")):
            lesson = load_lesson(p, layer)
            lessons[lesson.id] = lesson
    return lessons


def load_layer(path: Path) -> Layer:
    meta = read_yaml(path / "layer.yaml") or {}
    layer = Layer(id=meta.get("id", ""), meta=meta, path=path)
    src_file = path / "sources.yaml"
    if src_file.exists():
        for s in (read_yaml(src_file) or {}).get("sources", []):
            layer.sources[s["id"]] = s
    for mdir in sorted((path / "modules").glob("*/")):
        mfile = mdir / "module.yaml"
        if not mfile.exists():
            continue
        mmeta = read_yaml(mfile) or {}
        mod = Module(id=mmeta.get("id", mdir.name), meta=mmeta, path=mdir, layer=layer.id)
        by_id = _load_lessons(mdir / "lessons", layer.id)
        for lid in mmeta.get("lessons", []):
            if lid not in by_id:
                raise ContentError(f"{rel(mfile)}: lesson '{lid}' not found in {rel(mdir / 'lessons')}")
            mod.lessons.append(by_id[lid])
        unused = set(by_id) - set(mmeta.get("lessons", []))
        if unused:
            raise ContentError(f"{rel(mfile)}: lesson files not listed in module.yaml: {sorted(unused)}")
        if mmeta.get("quiz"):
            mod.quiz = read_yaml(mdir / mmeta["quiz"])
        layer.modules[mod.id] = mod
    for odir in sorted((path / "overlays").glob("*/")):
        ofile = odir / "overlay.yaml"
        if not ofile.exists():
            continue
        ometa = read_yaml(ofile) or {}
        ov = Overlay(target=ometa.get("target", odir.name), meta=ometa, path=odir, layer=layer.id)
        ov.lessons = _load_lessons(odir / "lessons", layer.id)
        if ometa.get("quiz"):
            ov.quiz = read_yaml(odir / ometa["quiz"])
        layer.overlays.append(ov)
    return layer


class Library:
    """Every layer under content/."""

    def __init__(self, root: Path = REPO_ROOT):
        self.root = root
        self.layers: dict[str, Layer] = {}
        for lfile in sorted((root / "content").glob("**/layer.yaml")):
            layer = load_layer(lfile.parent)
            expected = str(lfile.parent.relative_to(root / "content"))
            if layer.id != expected:
                raise ContentError(f"{rel(lfile)}: id '{layer.id}' should be '{expected}' (its path under content/)")
            self.layers[layer.id] = layer

    def sources(self) -> dict[str, dict]:
        out: dict[str, dict] = {}
        for layer in self.layers.values():
            for sid, s in layer.sources.items():
                if sid in out:
                    raise ContentError(f"source id '{sid}' is defined in more than one layer")
                out[sid] = {**s, "_layer": layer.id}
        return out

    def modules(self) -> dict[str, Module]:
        out: dict[str, Module] = {}
        for layer in self.layers.values():
            for mid, m in layer.modules.items():
                if mid in out:
                    raise ContentError(
                        f"module id '{mid}' is defined in both {out[mid].layer} and {layer.id}; "
                        "use an overlay to customise a module from a lower layer"
                    )
                out[mid] = m
        return out

    def expand_layers(self, names: list[str]) -> list[str]:
        """Return the layers in order, checking each one exists and its requirements are present."""
        for n in names:
            if n not in self.layers:
                raise ContentError(f"unknown layer '{n}' (known: {', '.join(sorted(self.layers))})")
            for req in self.layers[n].meta.get("requires", []):
                if req not in names:
                    raise ContentError(f"layer '{n}' requires layer '{req}'")
                if names.index(req) > names.index(n):
                    raise ContentError(f"layer '{req}' must come before '{n}' (layers go general to specific)")
        return names


def apply_overlay(mod: Module, ov: Overlay) -> Module:
    out = copy.copy(mod)
    out.meta = copy.deepcopy(mod.meta)
    out.lessons = list(mod.lessons)
    out.quiz = copy.deepcopy(mod.quiz)
    out.applied_overlays = mod.applied_overlays + [ov.layer]
    meta = ov.meta
    where = rel(ov.path / "overlay.yaml")
    for k, v in (meta.get("set") or {}).items():
        out.meta[k] = v
    out.meta["objectives"] = out.meta.get("objectives", []) + meta.get("add_objectives", [])
    ids = lambda: [l.id for l in out.lessons]  # noqa: E731

    def overlay_lesson(lid: str) -> Lesson:
        if lid not in ov.lessons:
            raise ContentError(f"{where}: lesson '{lid}' not found in {rel(ov.path / 'lessons')}")
        return ov.lessons[lid]

    for lid in meta.get("remove_lessons", []):
        if lid not in ids():
            raise ContentError(f"{where}: cannot remove '{lid}', not in module '{mod.id}'")
        out.lessons = [l for l in out.lessons if l.id != lid]
    for old, new in (meta.get("replace_lessons") or {}).items():
        if old not in ids():
            raise ContentError(f"{where}: cannot replace '{old}', not in module '{mod.id}'")
        out.lessons[ids().index(old)] = overlay_lesson(new)
    for ins in meta.get("insert_lessons", []):
        lesson = overlay_lesson(ins["lesson"])
        if "after" in ins:
            if ins["after"] not in ids():
                raise ContentError(f"{where}: anchor '{ins['after']}' not in module '{mod.id}'")
            out.lessons.insert(ids().index(ins["after"]) + 1, lesson)
        elif "before" in ins:
            if ins["before"] not in ids():
                raise ContentError(f"{where}: anchor '{ins['before']}' not in module '{mod.id}'")
            out.lessons.insert(ids().index(ins["before"]), lesson)
        else:
            out.lessons.append(lesson)
    if ov.quiz:
        if out.quiz is None:
            out.quiz = copy.deepcopy(ov.quiz)
        else:
            out.quiz["questions"] = out.quiz["questions"] + ov.quiz["questions"]
    return out


def substitute(text: str, variables: dict, where: str) -> str:
    def repl(m):
        key = m.group(1)
        if key not in variables:
            raise ContentError(f"{where}: placeholder '{{{{ vars.{key} }}}}' has no value; set it in the client manifest")
        return str(variables[key])

    return VAR.sub(repl, text)


@dataclass
class Program:
    """A client's program with every module resolved through its layers."""

    manifest: dict
    path: Path
    layers: list[str]
    variables: dict
    modules: dict[str, Module]
    sources: dict[str, dict]

    @property
    def client(self) -> dict:
        return self.manifest["client"]


def load_manifest(path: Path) -> dict:
    if path.is_dir():
        path = path / "manifest.yaml"
    if not path.exists():
        raise ContentError(f"no manifest at {rel(path)}")
    return read_yaml(path)


def resolve_program(lib: Library, manifest_path: Path, manifest: dict | None = None) -> Program:
    """Resolve a client manifest. Pass `manifest` to resolve an in-memory manifest (manifest_path is
    then only used in error messages)."""
    if manifest is None:
        manifest_path = manifest_path / "manifest.yaml" if manifest_path.is_dir() else manifest_path
        manifest = load_manifest(manifest_path)
    layers = lib.expand_layers(manifest["layers"])
    variables: dict = {}
    for lid in layers:
        variables.update(lib.layers[lid].meta.get("vars") or {})
    variables.update(manifest.get("vars") or {})

    available: dict[str, Module] = {}
    for lid in layers:
        for mid, mod in lib.layers[lid].modules.items():
            if mid in available:
                raise ContentError(f"module '{mid}' defined in both {available[mid].layer} and {lid}")
            available[mid] = mod
        for ov in lib.layers[lid].overlays:
            if ov.target not in available:
                raise ContentError(
                    f"{rel(ov.path)}: overlay targets '{ov.target}', which is not in a lower included layer"
                )
            available[ov.target] = apply_overlay(available[ov.target], ov)

    wanted: list[str] = []
    for track in manifest["tracks"]:
        for mid in track["modules"]:
            if mid not in available:
                raise ContentError(
                    f"{rel(manifest_path)}: track '{track['id']}' uses module '{mid}', "
                    f"which is not in layers {layers}"
                )
            for pre in available[mid].meta.get("prerequisites", []):
                if pre not in track["modules"]:
                    raise ContentError(
                        f"{rel(manifest_path)}: track '{track['id']}' includes '{mid}' but not its prerequisite '{pre}'"
                    )
                if track["modules"].index(pre) > track["modules"].index(mid):
                    raise ContentError(
                        f"{rel(manifest_path)}: track '{track['id']}' lists '{mid}' before its prerequisite '{pre}'"
                    )
            if available[mid].meta.get("review", {}).get("status") == "stub":
                raise ContentError(
                    f"{rel(manifest_path)}: track '{track['id']}' uses module '{mid}', which is a placeholder "
                    "(review.status: stub); write it before adding it to a client program"
                )
            if mid not in wanted:
                wanted.append(mid)

    sources = lib.sources()
    resolved: dict[str, Module] = {}
    for mid in wanted:
        mod = copy.copy(available[mid])
        mod.lessons = []
        for lesson in available[mid].lessons:
            l2 = copy.copy(lesson)
            l2.body = substitute(lesson.body, variables, rel(lesson.path))
            l2.meta = dict(lesson.meta, title=substitute(lesson.meta["title"], variables, rel(lesson.path)))
            mod.lessons.append(l2)
        resolved[mid] = mod
    return Program(manifest=manifest, path=manifest_path, layers=layers, variables=variables,
                   modules=resolved, sources=sources)
