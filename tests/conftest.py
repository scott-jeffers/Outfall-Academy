import shutil
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


@pytest.fixture
def mini_repo(tmp_path):
    """A tiny content tree: one core layer with one module, plus one client."""
    root = tmp_path
    core = root / "content" / "core"
    (core / "modules" / "m1" / "lessons").mkdir(parents=True)
    (core / "layer.yaml").write_text("id: core\nname: Core\nkind: core\nvars:\n  phone: '555-0100'\n")
    (core / "sources.yaml").write_text(
        "sources:\n  - id: s1\n    title: Source one\n    publisher: P\n    kind: guidance\n    url: https://example.org/s1\n")
    (core / "modules" / "m1" / "module.yaml").write_text(
        "id: m1\ntitle: Module one\nsummary: S\naudiences: [inspector]\nobjectives: [o]\n"
        "lessons: [a, b]\nquiz: quiz.yaml\nversion: 0.1.0\nreview: {status: draft}\n")
    (core / "modules" / "m1" / "lessons" / "01-a.md").write_text(
        "---\nid: a\ntitle: Lesson A\nminutes: 5\nsources:\n  - {id: s1, section: '1.1'}\n---\nCall {{ vars.phone }}.\n")
    (core / "modules" / "m1" / "lessons" / "02-b.md").write_text(
        "---\nid: b\ntitle: Lesson B\nminutes: 5\nsources:\n  - {id: s1}\n---\nBody B.\n")
    (core / "modules" / "m1" / "quiz.yaml").write_text(
        "passing_score: 80\nquestions:\n  - id: q1\n    type: single\n    prompt: P?\n    choices: [Yes, No]\n"
        "    answer: 0\n    explanation: E\n    source: {id: s1}\n")
    (root / "clients" / "c1").mkdir(parents=True)
    (root / "clients" / "c1" / "manifest.yaml").write_text(
        "client: {id: c1, name: Client One, state: TN}\nlayers: [core]\n"
        "tracks:\n  - {id: t1, title: Track, audience: inspector, modules: [m1]}\n")
    return root


def add_layer(root: Path, path: str, kind: str, requires=("core",)):
    d = root / "content" / path
    d.mkdir(parents=True, exist_ok=True)
    (d / "layer.yaml").write_text(f"id: {path}\nname: {path}\nkind: {kind}\nrequires: {list(requires)}\n")
    return d
