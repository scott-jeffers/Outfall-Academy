"""The real content in this repository must validate and build."""
import json
import xml.etree.ElementTree as ET
import zipfile

import pytest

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


def _pages(tmp_path):
    from outfall.cli import main

    out = tmp_path / "site"
    assert main(["pages", "--out", str(out), "--repo-url", "https://github.com/example/repo"]) == 0
    return out


def test_pages_site(tmp_path):
    out = _pages(tmp_path)
    index = (out / "index.html").read_text()
    assert "courses/index.html" in index and "noindex" in index
    assert (out / "assets" / "academy.css").exists() and (out / "assets" / "fonts" / "unbounded-latin.woff2").exists()
    assert (out / ".nojekyll").exists() and (out / "404.html").exists()
    # every page sets the laptop scale before its stylesheet; pages that only forward have none
    for f in out.rglob("*.html"):
        text = f.read_text()
        if 'http-equiv="refresh"' not in text:
            assert 0 < text.find('"shrunk"') < text.find("</head>"), f
    # custom domain: CNAME written and the 404 page links from the site root
    assert (out / "CNAME").read_text().strip() == "outfallacademy.org"
    assert '<base href="/">' in (out / "404.html").read_text()
    # client review sites still build
    client_index = (out / "clients" / "shelby-county-tn" / "index.html").read_text()
    assert "waiting for expert review" in client_index and "Reviewer preview" in client_index
    assert "shelby-county-tn/index.html" in (out / "clients" / "index.html").read_text()
    # old preview addresses redirect
    assert "courses/index.html" in (out / "catalog" / "index.html").read_text()


def test_pages_courses_lessons_and_quiz(tmp_path):
    out = _pages(tmp_path)
    course = out / "courses" / "construction-site-stormwater-inspection"
    assert (course / "index.html").exists()
    tn = (course / "tn" / "index.html").read_text()
    assert "Tennessee" in tn
    quiz = (course / "tn" / "quiz" / "index.html").read_text()
    assert "data-quiz" in quiz and "data-answer" in quiz
    # every lesson page lists its sources and never calls the Shelby manual SWMM
    lessons = [p for p in (out / "courses").rglob("index.html")
               if 'data-lesson="' in p.read_text()]
    assert len(lessons) > 30
    for p in lessons:
        t = p.read_text()
        assert "Sources" in t, f"{p} has no sources"
        for bad in ("SWMM 3.0", "Third Edition SWMM", "Stormwater Management Manual (SWMM)"):
            assert bad not in t


def test_pages_stub_course_is_listed_without_lessons(tmp_path):
    # Every course is written now, so turn one back into a placeholder in a copy of the repo.
    from outfall.academy import load_site_config, write_academy
    from test_scaffold import _copy_repo, _national_stub

    root = _copy_repo(tmp_path)
    stub_id = _national_stub(root)
    out = tmp_path / "site"
    write_academy(out, Library(root), load_site_config())
    catalog = (out / "courses" / "index.html").read_text()
    assert 'data-status="stub"' in catalog
    stub_dir = out / "courses" / stub_id
    assert "in development" in (stub_dir / "index.html").read_text()
    assert [p.name for p in stub_dir.iterdir()] == ["index.html"]


def test_pages_credentials_and_states(tmp_path):
    out = _pages(tmp_path)
    assert "finder-data" in (out / "credentials" / "index.html").read_text()
    assert (out / "credentials" / "cesswi" / "index.html").exists()
    tn = (out / "states" / "tn" / "index.html").read_text()
    assert "TNEPSC Level I" in tn
    assert len(list((out / "states").glob("*/index.html"))) == 51


def test_paths_and_search(tmp_path):
    import json

    from outfall.learn import PATHS, ROLE_SLUG

    out = _pages(tmp_path)
    courses = json.loads((out / "data" / "courses.json").read_text())
    for role, spec in PATHS.items():
        assert (out / "paths" / ROLE_SLUG[role] / "index.html").exists()
        for cid in spec["core"] + spec["exams"]:
            assert cid in courses, f"{role} path names {cid}, which is not a written course"
    inspector = (out / "paths" / "inspector" / "index.html").read_text()
    assert 'data-path-state="tn"' in inspector
    items = json.loads((out / "data" / "search.json").read_text())
    kinds = {i["k"] for i in items}
    assert {"Course", "Lesson", "Credential", "State"} <= kinds
    assert all((out / i["h"]).exists() for i in items)


def test_pages_links_resolve(tmp_path):
    import re

    out = _pages(tmp_path)
    for page in out.rglob("*.html"):
        if page.name == "404.html":
            continue  # served at any depth; uses links from the site root
        for href in re.findall(r'(?:href|src)="([^"#?]+)', page.read_text()):
            if not href.startswith(("http", "mailto", "data:")):
                assert (page.parent / href).exists(), f"{page}: broken link {href}"


def test_licensing_pages(tmp_path):
    from outfall.cli import main

    repo = REPO
    assert (repo / "LICENSE").read_text().startswith("MIT License")
    assert "Attribution-NonCommercial 4.0 International" in (repo / "LICENSE-CONTENT.md").read_text()
    out = tmp_path / "site"
    assert main(["pages", "--out", str(out)]) == 0
    home = (out / "index.html").read_text()
    assert "CC BY-NC 4.0" in home and "license/index.html" in home
    faq = (out / "license" / "index.html").read_text()
    assert "always welcome" in faq and "public domain" in faq and "Stormwater Atlas" in faq


def test_first_visit_notice(tmp_path):
    out = _pages(tmp_path)
    assert (out / "assets" / "notice.js").exists()
    for p in ("index.html", "courses/index.html", "404.html", "clients/shelby-county-tn/index.html",
              "clients/shelby-county-tn/shelby-county-program-orientation/index.html"):
        assert (out / p).read_text().count("assets/notice.js") == 1, p
    # the terms can be read, and a certificate checked, without agreeing first
    for p in ("disclaimer", "license", "verify"):
        assert "notice.js" not in (out / p / "index.html").read_text(), p
    text = (out / "disclaimer" / "index.html").read_text()
    assert "at your own risk" in text and "not liable" in text and "CC BY-NC 4.0" in text
    assert "disclaimer/index.html" in (out / "index.html").read_text()


def test_account_pages_and_quiz_keys(tmp_path):
    out = _pages(tmp_path)
    for slug in ("account", "certificate", "verify", "join", "manage"):
        t = (out / slug / "index.html").read_text()
        assert "assets/account.js" in t and "data-api-off" in t
    cert = (out / "certificate" / "index.html").read_text()
    assert "assets/qrcode.js" in cert and "not a license" in cert
    # with no api_url, accounts are off: no API meta tag, header keeps My progress
    from outfall.academy import load_site_config, write_academy
    off = tmp_path / "off"
    write_academy(off, cfg=dict(load_site_config(), api_url=None))
    home = (off / "index.html").read_text()
    assert 'name="oa-api"' not in home and "progress/index.html" in home and "assets/account.js" not in home
    # the API grades against these keys; they must match the quiz pages
    keys = json.loads((out / "data" / "quizzes.json").read_text())
    assert "cesswi-prep/base" in keys and "construction-site-stormwater-inspection/tn" in keys
    q = keys["construction-site-stormwater-inspection/tn"]
    assert q["pass"] > 0 and q["minutes"] > 0 and q["status"] in ("draft", "in_review", "approved")
    page = (out / "courses" / "construction-site-stormwater-inspection" / "tn" / "quiz" / "index.html").read_text()
    import re
    on_page = [[int(x) for x in a.split(",")] for a in re.findall(r'data-answer="([^"]+)"', page)]
    assert [sorted(a) for a in on_page] == [sorted(a) for a in q["answers"]]


def test_account_header_when_api_on(tmp_path):
    from outfall.academy import load_site_config, write_academy

    cfg = dict(load_site_config(), api_url="https://api.outfallacademy.org/")
    out = tmp_path / "site"
    write_academy(out, cfg=cfg)
    home = (out / "index.html").read_text()
    assert '<meta name="oa-api" content="https://api.outfallacademy.org">' in home
    assert "account/index.html" in home and "assets/account.js" in home


def test_shelby_county_home_page(tmp_path):
    lib = Library(REPO)
    program = resolve_program(lib, REPO / "clients" / "shelby-county-tn")
    data = program_data(program)
    build(data, program, tmp_path, ["html"])
    page = (tmp_path / "site" / "index.html").read_text()
    for text in ("From the bluff to the big river.", "Know your ground", "Where the Shelby manual applies",
                 "Sources for this page", "Unincorporated Shelby County"):
        assert text in page
    # Every track is listed with a start link, and every module is linked.
    for t in data["tracks"]:
        assert f'id="track-{t["id"]}"' in page
    for mid in data["modules"]:
        assert f'href="{mid}/index.html"' in page
    # Every citation marker points at an entry in the page's numbered source list.
    import re
    marks = set(re.findall(r'<a href="#note-(\d+)"', page))
    listed = set(re.findall(r'<li id="note-(\d+)"', page))
    assert marks and marks <= listed
    assert (tmp_path / "site" / "client.css").exists()
    assert (tmp_path / "site" / "fonts" / "unbounded-latin.woff2").exists()
    assert page.count("<script") == 1 and "seal" not in page.lower()   # only the laptop scale (scale.js)


def test_shelby_track_and_module_pages_are_themed(tmp_path):
    lib = Library(REPO)
    program = resolve_program(lib, REPO / "clients" / "shelby-county-tn")
    data = program_data(program)
    build(data, program, tmp_path, ["html", "scorm12"])
    site = tmp_path / "site"
    home = (site / "index.html").read_text()
    assert 'rel="icon"' in home
    for t in data["tracks"]:
        assert f'href="tracks/{t["id"]}/index.html"' in home
        page = (site / "tracks" / t["id"] / "index.html").read_text()
        assert 'rel="icon"' in page and "../../client.css" in page and t["title"] in page
        for mid in t["modules"]:
            assert f'href="../../{mid}/index.html"' in page
    for mid in data["modules"]:
        player = (site / mid / "index.html").read_text()
        assert 'rel="icon"' in player and "client-player.css" in player and "Program home" in player
        assert (site / mid / "fonts" / "bricolage-latin.woff2").exists()
        with zipfile.ZipFile(tmp_path / "scorm12" / f"{mid}.zip") as z:
            names = set(z.namelist())
            assert {"client-player.css", "fonts/unbounded-latin.woff2"} <= names
            packaged = z.read("index.html").decode()
            assert "Program home" not in packaged  # no links out of an LMS package
            # packages run in a frame on another training system, so they never scale themselves to a laptop
            assert '"shrunk"' not in packaged and "player-scale.css" not in packaged and "player-scale.css" not in names
        assert '"shrunk"' in player and "player-scale.css" in player and (site / mid / "player-scale.css").exists()


@pytest.mark.parametrize("name", ["academy.css", "client.css"])
def test_window_sizes_and_small_text_follow_the_laptop_scale(name):
    """Plain vw/vh and small px text come out wrong on a scaled laptop page; use --vw, --vh and --text-min (scale.js)."""
    import re
    css = (REPO / "outfall" / "assets" / name).read_text()
    for line in css.splitlines():
        if line.startswith(".cert-") or "--vw: calc(" in line:   # certificates keep their full size
            continue
        assert not re.search(r"[0-9](vw|vh|svh|dvh)\b", line), line
    screen = re.sub(r"@media (print|\(max-width: \d+px\))[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", css)
    small = [m for m in re.findall(r"font(?:-size)?: ?(?:\d{3} )?([0-9.]+)px", screen) if float(m) < 15]
    assert not small, small
