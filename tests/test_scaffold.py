"""Placeholder (stub) content generated from Stormwater Atlas data."""
import re
import shutil

import pytest

from outfall.model import ContentError, Library, resolve_program
from outfall.scaffold import PLACEHOLDER_MARK, plan_scaffold, write_plan
from outfall.validate import validate_repo

from conftest import REPO


def test_scaffold_is_up_to_date_and_idempotent():
    """Everything the generator would write is already committed, so re-running it changes nothing."""
    plan = plan_scaffold(REPO)
    assert not plan.files, sorted(str(p) for p in plan.files)[:5]
    assert not plan.append_sources


def test_every_atlas_credential_is_catalogued():
    import json

    data = json.loads((REPO / "data/stormwater-atlas/requirements.json").read_text())
    for p in data["programs"]:
        assert (REPO / "catalog/credentials" / f"{p['id']}.yaml").exists(), p["id"]


def test_every_state_has_a_layer():
    lib = Library(REPO)
    states = [lid for lid, layer in lib.layers.items() if layer.meta["kind"] == "state"]
    assert len(states) == 51


def _copy_repo(tmp_path):
    root = tmp_path / "repo"
    for name in ("content", "catalog", "clients", "data", "schemas"):
        shutil.copytree(REPO / name, root / name)
    return root


def _national_stub(root):
    """Return the id of a national stub module, turning a written one back into a stub if needed.

    Once every national course is written there are no stubs left in that layer, so the test
    makes its own: status "stub" plus placeholder text in a lesson, the way the scaffold writes it.
    """
    lib = Library(root)
    national = {mid: m for mid, m in lib.modules().items() if m.layer == "national"}
    for mid, m in national.items():
        if m.meta["review"]["status"] == "stub":
            return mid
    mid = sorted(national)[0]
    mod_dir = root / "content/national/modules" / mid
    meta = mod_dir / "module.yaml"
    text = meta.read_text().replace("status: draft", "status: stub", 1)
    # Scaffolded stubs have no prerequisites; drop them so only the stub rule is under test.
    text = re.sub(r"(?m)^prerequisites:.*$", "prerequisites: []", text)
    meta.write_text(text)
    lesson = sorted((mod_dir / "lessons").glob("*.md"))[0]
    lesson.write_text(lesson.read_text() + f"\n{PLACEHOLDER_MARK}: written by a test -->\n")
    return mid


def test_stub_module_cannot_go_into_a_client_program(tmp_path):
    root = _copy_repo(tmp_path)
    mf = root / "clients/shelby-county-tn/manifest.yaml"
    text = mf.read_text()
    text = text.replace("layers: [core, ", "layers: [core, national, ", 1)
    assert "national" in text, "manifest layer list format changed; update this test"
    stub_id = _national_stub(root)
    text = text.replace("    modules:\n", f"    modules:\n      - {stub_id}\n", 1)
    mf.write_text(text)
    with pytest.raises(ContentError, match="placeholder"):
        resolve_program(Library(root), mf)


def test_placeholder_text_blocks_a_draft_module(tmp_path):
    root = _copy_repo(tmp_path)
    stub_id = _national_stub(root)
    mod = root / f"content/national/modules/{stub_id}/module.yaml"
    mod.write_text(mod.read_text().replace("status: stub", "status: draft"))
    report = validate_repo(root)
    assert any("placeholder text" in e for e in report.errors)


def test_scaffold_into_empty_layers_then_validates(tmp_path):
    root = _copy_repo(tmp_path)
    shutil.rmtree(root / "content/national")
    shutil.rmtree(root / "content/state/ga")
    shutil.rmtree(root / "catalog")
    plan = plan_scaffold(root)
    written = write_plan(plan)
    assert any("state/ga/modules/ga-stormwater-credentials" in str(p) for p in written)
    assert (root / "content/national/modules/cesswi-prep/lessons/01-about-the-credential.md").read_text().count(
        PLACEHOLDER_MARK) == 1
    report = validate_repo(root)
    assert report.ok, report.errors


def test_credential_records_match_the_atlas():
    """Every record's name and atlas block already match the Atlas data (plus our overrides)."""
    from outfall.refresh import plan_refresh

    changes = plan_refresh(REPO)
    assert not changes, sorted(p.name for p in changes)


def test_refresh_keeps_our_own_fields(tmp_path):
    import yaml

    from outfall.refresh import plan_refresh

    root = _copy_repo(tmp_path)
    path = root / "catalog/credentials/cpesc.yaml"
    before = yaml.safe_load(path.read_text())
    text = path.read_text().replace("url: https://envirocert.org/cpesc/", "url: https://example.org/old", 1)
    text = text.replace("  - state: AK\n    role: construction_inspector\n", "", 1)
    path.write_text(text)
    changes = plan_refresh(root)
    assert list(changes) == [path]
    after = yaml.safe_load(changes[path])
    assert after == before
    assert changes[path].startswith("# Credential record.")
