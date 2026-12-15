"""The real content in this repository must validate and build."""
import json
import xml.etree.ElementTree as ET
import zipfile

from outfall.export import build
from outfall.model import Library, resolve_program
from outfall.render import program_data
from outfall.validate import validate_repo

from conftest import REPO


def test_repository_validates():
    report = validate_repo(REPO)
    assert report.ok, "\n".join(report.errors)
    assert report.stats["modules"] >= 13


def test_every_lesson_cites_a_source():
    lib = Library(REPO)
    for mod in lib.modules().values():
        for lesson in mod.lessons:
            assert lesson.meta["sources"], lesson.path


def test_shelby_county_build(tmp_path):
    lib = Library(REPO)
    program = resolve_program(lib, REPO / "clients" / "shelby-county-tn")
    data = program_data(program)
    out = tmp_path / "dist"
    build(data, program, out, ["html", "scorm12", "cmi5"])

    text = (out / "program.json").read_text()
    assert "{{" not in text, "unresolved placeholder in built program"
    built = json.loads(text)

    # Overlays from the TN and Shelby layers were applied.
    swmm = built["modules"]["swmm5-modeling"]
    assert "swmm-for-shelby-submittals" in [l["id"] for l in swmm["lessons"]]
    insp = built["modules"]["construction-site-stormwater-inspection"]
    ids = [l["id"] for l in insp["lessons"]]
    assert ids.index("tennessee-inspection-rules") == ids.index("inspecting-an-active-site") + 1

    for mid in built["modules"]:
        with zipfile.ZipFile(out / "scorm12" / f"{mid}.zip") as z:
            assert {"imsmanifest.xml", "index.html", "player.js", "player.css"} <= set(z.namelist())
            ET.fromstring(z.read("imsmanifest.xml"))
        with zipfile.ZipFile(out / "cmi5" / f"{mid}.zip") as z:
            ET.fromstring(z.read("cmi5.xml"))
    assert (out / "moodle" / "courses.csv").read_text().count("\n") == 1 + len(built["tracks"])
    assert (out / "site" / "index.html").exists()


def test_shelby_manual_is_never_called_swmm():
    for p in (REPO / "content").rglob("*.md"):
        t = p.read_text()
        for bad in ("SWMM 3.0", "Third Edition SWMM", "Stormwater Management Manual (SWMM)"):
            assert bad not in t, f"{p} says '{bad}'"


def test_pages_site(tmp_path):
    from outfall.cli import main

    out = tmp_path / "site"
    assert main(["pages", "--out", str(out), "--repo-url", "https://example.org/repo"]) == 0
    index = (out / "index.html").read_text()
    assert "Draft preview" in index
    assert (out / "clients" / "shelby-county-tn" / "index.html").exists()
    client_index = (out / "clients" / "shelby-county-tn" / "index.html").read_text()
    assert "Draft preview" in client_index
    assert (out / "player.css").exists() and (out / ".nojekyll").exists()


def test_pages_catalog(tmp_path):
    import re

    from outfall.cli import main

    out = tmp_path / "site"
    assert main(["pages", "--out", str(out)]) == 0
    index = (out / "index.html").read_text()
    assert "catalog/index.html" in index
    catalog = (out / "catalog" / "index.html").read_text()
    assert "Coming soon" in catalog
    assert (out / "library" / "core" / "index.html").exists()
    assert (out / "catalog" / "states" / "tn.html").exists()
    assert (out / "catalog" / "credentials" / "cesswi.html").exists()
    stub = (out / "catalog" / "modules" / "cesswi-prep.html").read_text()
    assert "Coming soon" in stub and "Placeholder" in stub
    # placeholders never get a player page
    assert not list(out.glob("library/*/cesswi-prep"))
    # every relative link resolves
    for page in out.rglob("*.html"):
        for href in re.findall(r'(?:href|src)="([^"#]+)', page.read_text()):
            if not href.startswith(("http", "mailto")):
                assert (page.parent / href).exists(), f"{page}: broken link {href}"
