"""Refresh the Atlas facts in catalog/credentials/*.yaml from data/stormwater-atlas/requirements.json.

`outfall scaffold-credentials` only adds records, so once a record exists its `atlas:` block and
`name` would never follow the Atlas again. `outfall refresh-credentials` rewrites just those two
parts of each existing record and leaves every field we write ourselves (eligibility, exam, cost,
renewal, notes and so on) exactly as it is, comments and formatting included.

Where we have checked the issuer and know an Atlas value is wrong, `catalog/atlas-overrides.yaml`
replaces it, with the reason and source recorded there. Tell the Atlas too, so the override can be
dropped once the Atlas is fixed.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from .model import REPO_ROOT, read_yaml
from .scaffold import _dump, _program_uses

OVERRIDES = Path("catalog") / "atlas-overrides.yaml"
OVERRIDABLE = {"name", "provider", "url"}


def load_overrides(root: Path = REPO_ROOT) -> dict[str, dict]:
    path = root / OVERRIDES
    if not path.exists():
        return {}
    data = read_yaml(path) or {}
    out = {}
    for pid, entry in (data.get("overrides") or {}).items():
        fields = {k: v for k, v in entry.items() if k in OVERRIDABLE}
        bad = set(entry) - OVERRIDABLE - {"reason", "source"}
        if bad:
            raise ValueError(f"{path}: {pid} has unknown keys {sorted(bad)}")
        if not entry.get("reason") or not entry.get("source"):
            raise ValueError(f"{path}: {pid} needs a reason and a source")
        out[pid] = fields
    return out


def atlas_block(p: dict, accepted: list[dict], local: list[dict], override: dict) -> dict:
    return {
        "provider": override.get("provider", p.get("provider")),
        "url": override.get("url", p.get("url")),
        "scope": p.get("scope"),
        "kind": p.get("kind"),
        "phase": p.get("phase"),
        "required_or_accepted_in": [{"state": a["state"], "role": a["role"]} for a in accepted],
        "local_rules": [{"jurisdiction": lr["jurisdiction"], "state": lr["state"], "role": lr["role"]}
                        for lr in local],
    }


_ATLAS_RE = re.compile(r"(?m)^atlas:\n(?:(?:[ \t].*|)\n)*?(?=^\S)")
_NAME_RE = re.compile(r"(?m)^name:.*\n(?:[ \t]+.*\n)*")


def _replace(text: str, name: str, block: dict) -> str:
    new_atlas = _dump({"atlas": block})
    new_name = _dump({"name": name})
    if not _ATLAS_RE.search(text) or not _NAME_RE.search(text):
        raise ValueError("record has no top-level name: or atlas: key")
    text = _ATLAS_RE.sub(lambda m: new_atlas, text, count=1)
    return _NAME_RE.sub(lambda m: new_name, text, count=1)


def plan_refresh(root: Path = REPO_ROOT) -> dict[Path, str]:
    """Return {record path: new text} for every record whose name or atlas block would change."""
    data = json.loads((root / "data" / "stormwater-atlas" / "requirements.json").read_text())
    accepted, local = _program_uses(data)
    overrides = load_overrides(root)
    unknown = set(overrides) - {p["id"] for p in data["programs"]}
    if unknown:
        raise ValueError(f"{OVERRIDES}: no Atlas program {sorted(unknown)}")
    changes = {}
    for p in data["programs"]:
        path = root / "catalog" / "credentials" / f"{p['id']}.yaml"
        if not path.exists():
            continue  # new credential: `outfall scaffold-credentials` writes it
        ov = overrides.get(p["id"], {})
        name = ov.get("name", p["name"])
        block = atlas_block(p, accepted.get(p["id"], []), local.get(p["id"], []), ov)
        current = yaml.safe_load(path.read_text(encoding="utf-8"))
        if current.get("name") == name and current.get("atlas") == block:
            continue
        text = path.read_text(encoding="utf-8")
        changes[path] = _replace(text, name, block)
    return changes


__all__ = ["plan_refresh", "load_overrides", "OVERRIDES"]
