from pathlib import Path

from outfall.diagrams import DIAGRAMS
from outfall.images import load_images
from outfall.validate import validate_repo

SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><title>T</title><desc>D</desc>'
       '<rect width="10" height="10"/></svg>')
DIAGRAM = """id: d1
title: A test diagram
kind: diagram
file: d1.svg
alt: A square that stands in for a diagram in tests.
caption: A caption long enough to pass the schema check.
topics: [ms4-program]
modules: [m1]
cites:
  - id: s1
license: CC-BY-NC-4.0
credit: "Diagram: Outfall Academy, CC BY-NC 4.0"
review: {status: draft}
"""
PHOTO = """id: p1
title: A test photo
kind: photo
file: p1.jpg
alt: A photo that stands in for a field photo in tests.
caption: A caption long enough to pass the schema check.
topics: [construction]
license: CC-BY-SA-4.0
credit: "Photo: Jane Doe, CC BY-SA 4.0, via Wikimedia Commons"
source:
  url: https://commons.wikimedia.org/wiki/File:Example.jpg
  author: Jane Doe
  retrieved: "2026-12-15"
  license_check: File page carries self cc-by-sa-4.0 with own source.
review: {status: draft}
"""


def _add(repo: Path, name: str, text: str, data: bytes | str, thumb: bool = True):
    d = repo / "images"
    d.mkdir(exist_ok=True)
    (d / f"{name}.yaml").write_text(text)
    ext = "svg" if "kind: diagram" in text else "jpg"
    f = d / f"{name}.{ext}"
    f.write_bytes(data) if isinstance(data, bytes) else f.write_text(data)
    if ext == "jpg" and thumb:
        (d / "thumbs").mkdir(exist_ok=True)
        (d / "thumbs" / f"{name}.jpg").write_bytes(b"\xff\xd8 thumb")


def _errors(repo):
    return validate_repo(repo).errors


def test_valid_library(mini_repo):
    _add(mini_repo, "d1", DIAGRAM, SVG)
    _add(mini_repo, "p1", PHOTO, b"\xff\xd8 not really a jpeg")
    assert _errors(mini_repo) == []
    assert [r["id"] for r in load_images(mini_repo)] == ["d1", "p1"]


def test_diagram_must_cite_registered_sources(mini_repo):
    _add(mini_repo, "d1", DIAGRAM.replace("- id: s1", "- id: nope"), SVG)
    assert any("unknown source 'nope'" in e for e in _errors(mini_repo))
    _add(mini_repo, "d1", DIAGRAM.replace("cites:\n  - id: s1\n", ""), SVG)
    assert any("must cite" in e for e in _errors(mini_repo))


def test_noncommercial_or_noderivs_photo_is_refused(mini_repo):
    _add(mini_repo, "p1", PHOTO.replace("license: CC-BY-SA-4.0", "license: CC-BY-NC-4.0"), b"x")
    assert any("only for our own diagrams" in e for e in _errors(mini_repo))
    _add(mini_repo, "p1", PHOTO.replace("license: CC-BY-SA-4.0", "license: CC-BY-ND-4.0"), b"x")
    assert _errors(mini_repo)


def test_photo_needs_source_and_full_credit(mini_repo):
    _add(mini_repo, "p1", PHOTO.split("source:")[0] + "review: {status: draft}\n", b"x")
    assert any("needs a source record" in e for e in _errors(mini_repo))
    _add(mini_repo, "p1", PHOTO.replace('credit: "Photo: Jane Doe, CC BY-SA 4.0', 'credit: "Photo: Wikimedia'), b"x")
    errs = _errors(mini_repo)
    assert any("name the author" in e for e in errs) and any("name the license" in e for e in errs)


def test_federal_public_domain_must_name_agency(mini_repo):
    _add(mini_repo, "p1", PHOTO.replace("license: CC-BY-SA-4.0", "license: PD-USGov"), b"x")
    assert any("federal agency" in e for e in _errors(mini_repo))


def test_svg_with_script_or_orphan_file_is_refused(mini_repo):
    _add(mini_repo, "d1", DIAGRAM, SVG.replace("</svg>", "<script>alert(1)</script></svg>"))
    assert any("plain shapes" in e for e in _errors(mini_repo))
    _add(mini_repo, "d1", DIAGRAM, SVG)
    (mini_repo / "images" / "stray.jpg").write_bytes(b"x")
    assert any("no metadata record" in e for e in _errors(mini_repo))


def test_committed_diagrams_match_the_generator():
    root = Path(__file__).resolve().parents[1] / "images"
    for id_, fn in DIAGRAMS.items():
        assert (root / f"{id_}.svg").read_text(encoding="utf-8") == fn(), f"run `outfall diagrams` ({id_}.svg is stale)"


def test_photo_needs_a_thumbnail(mini_repo):
    _add(mini_repo, "p1", PHOTO, b"\xff\xd8 x", thumb=False)
    assert any("no thumbnail" in e for e in _errors(mini_repo))


def test_figures_render_and_validate(tmp_path):
    from outfall.figures import IMG_BASE, PAGE_BASE, figure_problems, localize, place_figures
    from outfall.render import md
    from outfall.images import load_images
    repo = tmp_path
    _add(repo, "d1", DIAGRAM, SVG)
    text = 'Intro.\n\n!!! figure "d1"\n    Why it matters *here*.\n\nMore text.\n\n!!! figure "d1"\n'
    out, used = place_figures(md(text), repo)
    assert used == ["d1", "d1"]
    assert "Fig. 1" in out and "Fig. 2" in out and "Why it matters <em>here</em>." in out
    assert "A caption long enough" in out  # second figure falls back to the library caption
    assert 'class="admonition' not in out
    page = localize(out, "../files/", "../")
    assert IMG_BASE not in page and PAGE_BASE not in page and 'src="../files/d1.svg"' in page
    assert figure_problems(text, "m1", "lesson.md", repo) == []
    assert any("does not list module 'm2'" in e for e in figure_problems(text, "m2", "lesson.md", repo))
    assert any("not in the image library" in e for e in figure_problems('!!! figure "nope"\n', "m1", "x.md", repo))
