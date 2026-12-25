"""Write a resolved program out as a review site, SCORM 1.2 packages, cmi5 packages and Moodle files."""
from __future__ import annotations

import csv
import json
import shutil
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from .client_page import client_home_html, photo_files, track_page_html
from .figures import images_by_id
from .gift import module_gift
from .images import IMAGES_DIR
from .render import ASSETS, player_html
from .reports import citations_markdown, matrix_markdown

ACTIVITY_BASE = "https://outfall.academy/activities"


def _write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _copy_assets(dest: Path, themed: bool = False):
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("player.js", "player.css", "figures.js"):
        shutil.copy(ASSETS / name, dest / name)
    if themed:  # the client's theme page: Rainy-look player with self-hosted fonts
        shutil.copy(ASSETS / "client-player.css", dest / "client-player.css")
        shutil.copytree(ASSETS / "fonts", dest / "fonts", dirs_exist_ok=True)


def _copy_figures(dest: Path, mod: dict):
    """Copy the image files a module's lessons show, so the page works offline (SCORM/cmi5 in an LMS)."""
    images = images_by_id()
    for lesson in mod["lessons"]:
        for iid in lesson.get("figures", []):
            f = images[iid]["file"]
            (dest / "images").mkdir(parents=True, exist_ok=True)
            shutil.copy(IMAGES_DIR / f, dest / "images" / f)


def _zip_dir(src: Path, zpath: Path):
    zpath.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(src.rglob("*")):
            if f.is_file():
                info = zipfile.ZipInfo(str(f.relative_to(src)), date_time=(2020, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                zf.writestr(info, f.read_bytes())


def scorm12_manifest(mod: dict, client_id: str) -> str:
    ident = f"outfall-{client_id}-{mod['id']}"
    mastery = f"<adlcp:masteryscore>{mod['quiz']['passing_score']}</adlcp:masteryscore>" if mod["quiz"] else ""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<manifest identifier={quoteattr(ident)} version={quoteattr(mod['version'])}
  xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2"
  xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
  xsi:schemaLocation="http://www.imsproject.org/xsd/imscp_rootv1p1p2 imscp_rootv1p1p2.xsd http://www.imsglobal.org/xsd/imsmd_rootv1p2p1 imsmd_rootv1p2p1.xsd http://www.adlnet.org/xsd/adlcp_rootv1p2 adlcp_rootv1p2.xsd">
  <metadata><schema>ADL SCORM</schema><schemaversion>1.2</schemaversion></metadata>
  <organizations default="org">
    <organization identifier="org">
      <title>{escape(mod['title'])}</title>
      <item identifier="item-1" identifierref="res-1" isvisible="true">
        <title>{escape(mod['title'])}</title>
        {mastery}
      </item>
    </organization>
  </organizations>
  <resources>
    <resource identifier="res-1" type="webcontent" adlcp:scormtype="sco" href="index.html">
      <file href="index.html"/>
      <file href="player.js"/>
      <file href="player.css"/>
    </resource>
  </resources>
</manifest>
"""


def cmi5_xml(mod: dict, client_id: str) -> str:
    course_id = f"{ACTIVITY_BASE}/{client_id}/{mod['id']}"
    mastery = f' masteryScore="{mod["quiz"]["passing_score"] / 100:.2f}"' if mod["quiz"] else ""
    move_on = "CompletedAndPassed" if mod["quiz"] else "Completed"
    return f"""<?xml version="1.0" encoding="utf-8"?>
<courseStructure xmlns="https://w3id.org/xapi/profiles/cmi5/v1/CourseStructure.xsd">
  <course id={quoteattr(course_id)}>
    <title><langstring lang="en-US">{escape(mod['title'])}</langstring></title>
    <description><langstring lang="en-US">{escape(mod['summary'])}</langstring></description>
  </course>
  <au id={quoteattr(course_id + '/au')} moveOn="{move_on}"{mastery} launchMethod="AnyWindow">
    <title><langstring lang="en-US">{escape(mod['title'])}</langstring></title>
    <description><langstring lang="en-US">{escape(mod['summary'])}</langstring></description>
    <url>index.html</url>
  </au>
</courseStructure>
"""


def moodle_courses_csv(data: dict) -> str:
    """CSV for Moodle's Upload courses tool (Site administration > Courses > Upload courses)."""
    from io import StringIO

    client = data["client"]
    category = (data.get("delivery") or {}).get("moodle_category") or f"Clients / {client['name']}"
    buf = StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["shortname", "fullname", "category_path", "summary", "format", "enablecompletion", "idnumber"])
    for t in data["tracks"]:
        mods = [data["modules"][m]["title"] for m in t["modules"]]
        summary = (t.get("description", "") + "<p>Modules:</p><ol>" + "".join(f"<li>{escape(m)}</li>" for m in mods) + "</ol>")
        w.writerow([f"{client['id']}-{t['id']}", t["title"], category, summary, "topics", 1,
                    f"outfall:{client['id']}:{t['id']}"])
    return buf.getvalue()


def moodle_readme(data: dict) -> str:
    lines = [f"# Moodle import for {data['client']['name']}", "",
             "1. Upload `courses.csv` at *Site administration > Courses > Upload courses* (creates one course per track).",
             "2. In each course, add one **SCORM package** activity per module below, in order, using the zip from `../scorm12/`.",
             "   Suggested activity settings: Grading method *Highest grade*, Attempts *Unlimited*,",
             "   Completion *Require status: Passed or Completed*, Display *Current window*.",
             "3. Turn on course completion: *all activities complete*. Attach the certificate (tool_certificate / mod_coursecertificate) to course completion.",
             "4. For a server-graded or proctored exam, import `question-bank/<module>.gift.txt` into the course",
             "   question bank (format: GIFT) and build a Moodle Quiz from it.",
             "See docs/deployment/moodle.md for tenancy, certificates and refresh cycles.", ""]
    for t in data["tracks"]:
        lines += [f"## {t['title']} (`{data['client']['id']}-{t['id']}`)", ""]
        for i, mid in enumerate(t["modules"], 1):
            m = data["modules"][mid]
            lines.append(f"{i}. {m['title']} — `scorm12/{mid}.zip`, {m['minutes']} min")
        lines.append("")
    return "\n".join(lines)


def build(data: dict, program, out: Path, formats: list[str]) -> list[Path]:
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    written: list[Path] = []
    client_id = data["client"]["id"]
    themed = bool(data.get("page"))

    _write(out / "program.json", json.dumps(data, indent=2, ensure_ascii=False))
    _write(out / "citations.md", citations_markdown(program))
    _write(out / "matrix.md", matrix_markdown(program))
    written += [out / "program.json", out / "citations.md", out / "matrix.md"]

    if "html" in formats:
        site = out / "site"
        _copy_assets(site)
        shutil.copy(ASSETS / "client.css", site / "client.css")
        shutil.copytree(ASSETS / "fonts", site / "fonts", dirs_exist_ok=True)
        _write(site / "index.html", client_home_html(data))
        for f in photo_files(data.get("page")):
            (site / "images").mkdir(exist_ok=True)
            shutil.copy(IMAGES_DIR / f, site / "images" / f)
        for i, t in enumerate(data["tracks"]):
            _write(site / "tracks" / t["id"] / "index.html", track_page_html(data, i))
        for mid, mod in data["modules"].items():
            _copy_assets(site / mid, themed)
            shutil.copy(ASSETS / "player-scale.css", site / mid / "player-scale.css")
            _copy_figures(site / mid, mod)
            _write(site / mid / "index.html", player_html(mod, data, "standalone"))
        written.append(site / "index.html")

    for fmt in ("scorm12", "cmi5"):
        if fmt not in formats:
            continue
        stage = out / f".stage-{fmt}"
        for mid, mod in data["modules"].items():
            d = stage / mid
            _copy_assets(d, themed)
            _copy_figures(d, mod)
            _write(d / "index.html", player_html(mod, data, fmt))
            if fmt == "scorm12":
                _write(d / "imsmanifest.xml", scorm12_manifest(mod, client_id))
            else:
                _write(d / "cmi5.xml", cmi5_xml(mod, client_id))
            z = out / fmt / f"{mid}.zip"
            _zip_dir(d, z)
            written.append(z)
        shutil.rmtree(stage)

    if (data.get("delivery") or {}).get("lms", "moodle") == "moodle":
        _write(out / "moodle" / "courses.csv", moodle_courses_csv(data))
        _write(out / "moodle" / "README.md", moodle_readme(data))
        for mid, mod in data["modules"].items():
            if mod["quiz"]:
                _write(out / "moodle" / "question-bank" / f"{mid}.gift.txt", module_gift(mod))
        written.append(out / "moodle" / "courses.csv")
    return written
