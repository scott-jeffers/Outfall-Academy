import pytest

from outfall.model import ContentError, Library, resolve_program

from conftest import add_layer


def _overlay(root, layer_path, body, lessons=()):
    d = root / "content" / layer_path / "overlays" / "m1"
    (d / "lessons").mkdir(parents=True, exist_ok=True)
    (d / "overlay.yaml").write_text(body)
    for lid in lessons:
        (d / "lessons" / f"{lid}.md").write_text(
            f"---\nid: {lid}\ntitle: {lid}\nminutes: 2\nsources: [{{id: s1}}]\n---\n{lid} body\n")


def _manifest(root, layers, extra_vars=""):
    (root / "clients" / "c1" / "manifest.yaml").write_text(
        f"client: {{id: c1, name: C, state: TN}}\nlayers: {layers}\n{extra_vars}"
        "tracks:\n  - {id: t1, title: T, audience: inspector, modules: [m1]}\n")
    return root / "clients" / "c1"


def test_insert_replace_remove(mini_repo):
    add_layer(mini_repo, "state/tn", "state")
    _overlay(mini_repo, "state/tn",
             "target: m1\ninsert_lessons:\n  - {lesson: tn, after: a}\nreplace_lessons: {b: b2}\n", ["tn", "b2"])
    prog = resolve_program(Library(mini_repo), _manifest(mini_repo, "[core, state/tn]"))
    assert [l.id for l in prog.modules["m1"].lessons] == ["a", "tn", "b2"]
    assert prog.modules["m1"].applied_overlays == ["state/tn"]


def test_overlay_only_applies_when_layer_included(mini_repo):
    add_layer(mini_repo, "state/tn", "state")
    _overlay(mini_repo, "state/tn", "target: m1\nremove_lessons: [b]\n")
    prog = resolve_program(Library(mini_repo), _manifest(mini_repo, "[core]"))
    assert [l.id for l in prog.modules["m1"].lessons] == ["a", "b"]


def test_overlay_bad_anchor(mini_repo):
    add_layer(mini_repo, "state/tn", "state")
    _overlay(mini_repo, "state/tn", "target: m1\ninsert_lessons:\n  - {lesson: tn, after: zzz}\n", ["tn"])
    with pytest.raises(ContentError, match="anchor 'zzz'"):
        resolve_program(Library(mini_repo), _manifest(mini_repo, "[core, state/tn]"))


def test_layer_order_enforced(mini_repo):
    add_layer(mini_repo, "state/tn", "state")
    with pytest.raises(ContentError, match="must come before"):
        resolve_program(Library(mini_repo), _manifest(mini_repo, "[state/tn, core]"))


def test_vars_from_manifest_override_layer(mini_repo):
    prog = resolve_program(Library(mini_repo), _manifest(mini_repo, "[core]", "vars: {phone: '901-555-0199'}\n"))
    assert "901-555-0199" in prog.modules["m1"].lessons[0].body


def test_missing_var_fails(mini_repo):
    p = mini_repo / "content/core/modules/m1/lessons/02-b.md"
    p.write_text(p.read_text().replace("Body B.", "{{ vars.unset_thing }}"))
    with pytest.raises(ContentError, match="unset_thing"):
        resolve_program(Library(mini_repo), _manifest(mini_repo, "[core]"))


def test_impact_section_matching():
    from outfall.reports import _cites_section
    assert _cites_section("2.7.1; 4.8; 4.10.2", "4.8")
    assert _cites_section("4.8.2", "4.8")
    assert not _cites_section("4.80", "4.8")
    assert _cites_section("4.4, Table 4.1", "4.4")
