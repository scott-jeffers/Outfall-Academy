"""Narrated lesson videos: scripts validate against their lesson, names track content, pages show a
player only for a current render."""
from pathlib import Path

import yaml

from outfall.figures import images_by_id
from outfall.model import Library
from outfall.validate import validate_repo
from outfall.video import (SCENE_TAIL, TITLE_SECONDS, card_html, lesson_video, load_scripts, media_name,
                           spoken, timeline, video_problems, vtt, vtt_duration)

CGP = "content/national/modules/epa-cgp-inspector-prep"


def test_spoken_text_spells_out_acronyms_but_leaves_words_alone():
    assert spoken("EPA's 2022 CGP and the SWPPP") == "E P A's 2022 C G P and the swip"
    assert spoken("TN CGP") == "Tennessee C G P"
    assert spoken("a Phase I MS4, not Phase II") == "a Phase 1 M S 4, not Phase 2"
    assert spoken("EPAX CGPs repair") == "EPAX CGPs repair"


def test_every_cgp_lesson_has_a_valid_script():
    lib = Library()
    scripts = [s for s in load_scripts(lib) if s.module.id == "epa-cgp-inspector-prep"]
    assert {s.data["lesson"] for s in scripts} == {l.id for l in scripts[0].module.lessons}
    assert video_problems(lib, images_by_id()) == []


def test_timeline_and_captions_follow_the_spoken_lengths():
    lib = Library()
    s = next(x for x in load_scripts(lib) if x.data["lesson"] == "controls-and-deadlines")
    durations = [[2.0] * len(sc["say"]) for sc in s.data["scenes"]]
    spans, cues, total = timeline(s, durations)
    assert spans[0] == (0.0, TITLE_SECONDS)
    assert len(cues) == sum(len(sc["say"]) for sc in s.data["scenes"])
    assert all(a < b for a, b, _ in cues) and all(cues[i][1] < cues[i + 1][0] for i in range(len(cues) - 1))
    assert spans[-1][1] == total
    text = vtt(cues)
    assert text.startswith("WEBVTT") and cues[0][2] in text
    assert abs(vtt_duration(text) - (cues[-1][1] + SCENE_TAIL)) < 0.002


def test_name_changes_when_the_script_changes(tmp_path):
    lib = Library()
    s = next(x for x in load_scripts(lib) if x.data["lesson"] == "controls-and-deadlines")
    images = images_by_id()
    before = media_name(s, images)
    assert before.startswith("epa-cgp-inspector-prep--controls-and-deadlines-")
    copy = tmp_path / s.path.name
    copy.write_text(s.path.read_text() + "\n# edited\n")
    s.path = copy
    assert media_name(s, images) != before


def test_script_must_cite_the_lessons_own_sources_and_cleared_images(tmp_path):
    from test_scaffold import _copy_repo
    import shutil
    root = _copy_repo(tmp_path)
    shutil.copytree(Path(__file__).resolve().parent.parent / "images", root / "images")
    f = root / CGP / "videos" / "controls-and-deadlines.yaml"
    data = yaml.safe_load(f.read_text())
    data["scenes"][0]["cite"] = {"id": "epa-swppp-guide"}
    data["scenes"][1]["image"] = "wolf-river-harbor-memphis"
    f.write_text(yaml.safe_dump(data, sort_keys=False))
    (root / CGP / "videos" / "no-such-lesson.yaml").write_text(
        "lesson: no-such-lesson\nreview: {status: draft}\nscenes:\n  - heading: H\n    points: [P]\n"
        "    cite: {id: epa-cgp-2022-text}\n    say: [Line.]\n")
    errors = "\n".join(validate_repo(root).errors)
    assert "is not one of the lesson's sources" in errors
    assert "does not list module 'epa-cgp-inspector-prep'" in errors
    assert "has no lesson 'no-such-lesson'" in errors


def test_lesson_page_shows_the_player_only_for_a_current_render(tmp_path):
    from outfall.academy import load_site_config, write_academy
    lib = Library()
    images = images_by_id()
    s = next(x for x in load_scripts(lib) if x.data["lesson"] == "controls-and-deadlines")
    media = tmp_path / "media"
    media.mkdir()
    assert lesson_video(s, images, media, None) is None
    name = media_name(s, images)
    (media / f"{name}.mp4").write_bytes(b"mp4")
    (media / f"{name}.jpg").write_bytes(b"jpg")
    (media / f"{name}.vtt").write_text("WEBVTT\n\n1\n00:00:02.000 --> 00:01:58.000\nHello\n")
    (media / "epa-cgp-inspector-prep--controls-and-deadlines-0000000000.mp4").write_bytes(b"stale")
    v = lesson_video(s, images, media, None)
    assert v and round(v["duration"]) == 119
    card = card_html(v, "../../../", [{"id": "epa-cgp-2022-text"}], lib.sources())
    assert "Watch the 2-minute overview" in card and 'href="#src-1"' in card
    assert f'src="../../../media/videos/{name}.mp4"' in card and 'kind="captions"' in card

    out = tmp_path / "site"
    counts = write_academy(out, lib, load_site_config(), media=media)
    assert counts["videos"] == 1
    page = (out / "courses" / "epa-cgp-inspector-prep" / "controls-and-deadlines" / "index.html").read_text()
    assert "lesson-video" in page and f"{name}.mp4" in page
    other = (out / "courses" / "epa-cgp-inspector-prep" / "about-the-credential" / "index.html").read_text()
    assert "lesson-video" not in other
    assert sorted(p.name for p in (out / "media" / "videos").iterdir()) == [f"{name}.jpg", f"{name}.mp4", f"{name}.vtt"]
    library = (out / "videos" / "index.html").read_text()
    assert f'id="{name}"' in library and "1 videos" not in library and "Video library" in library
    assert "videos/index.html" in (out / "index.html").read_text()   # footer link
    import json
    found = [x for x in json.loads((out / "data" / "search.json").read_text()) if x["k"] == "Video"]
    assert [x["h"] for x in found] == [f"videos/index.html#{name}"]

    bare = tmp_path / "site3"
    write_academy(bare, lib, load_site_config())
    assert not (bare / "videos").exists() and "videos/index.html" not in (bare / "index.html").read_text()

    hosted = tmp_path / "site2"
    write_academy(hosted, lib, dict(load_site_config(), video_base="https://media.example.org/v"), media=media)
    page = (hosted / "courses" / "epa-cgp-inspector-prep" / "controls-and-deadlines" / "index.html").read_text()
    assert f'src="https://media.example.org/v/{name}.mp4"' in page
    assert not (hosted / "media" / "videos" / f"{name}.mp4").exists()


def test_module_overview_cites_any_lesson_but_sits_on_the_first(tmp_path):
    from test_scaffold import _copy_repo
    import shutil
    root = _copy_repo(tmp_path)
    shutil.copytree(Path(__file__).resolve().parent.parent / "images", root / "images", dirs_exist_ok=True)
    vdir = root / "content/region/memphis-shelby/modules/shelby-manual-orientation/videos"
    lib = Library(root)
    s = next(x for x in load_scripts(lib) if x.module.id == "shelby-manual-orientation")
    assert s.overview and s.lesson_index == 0
    # a scene citing a source only the second lesson lists is fine for an overview
    assert video_problems(lib, images_by_id(root)) == []
    # but the overview must belong to the first lesson
    data = yaml.safe_load((vdir / "about-the-shelby-manual.yaml").read_text())
    data["lesson"] = "active-and-passive-systems"
    (vdir / "about-the-shelby-manual.yaml").unlink()
    (vdir / "active-and-passive-systems.yaml").write_text(yaml.safe_dump(data, sort_keys=False))
    errs = video_problems(Library(root), images_by_id(root))
    assert any("module's first lesson" in e for e in errs)
    # and a lesson script (no scope) may cite only its own lesson's sources
    del data["scope"]
    data["scenes"] = [{"heading": "x", "points": ["y"], "cite": {"id": "memphis-manual-page"}, "say": ["z"]}]
    (vdir / "active-and-passive-systems.yaml").write_text(yaml.safe_dump(data, sort_keys=False))
    errs = video_problems(Library(root), images_by_id(root))
    assert any("not one of the lesson's sources" in e for e in errs)


def test_client_module_player_gets_the_video_only_for_a_current_render(tmp_path):
    from outfall.model import REPO_ROOT, resolve_program
    from outfall.render import program_data
    from outfall.video import attach_player_videos

    lib = Library()
    program = resolve_program(lib, REPO_ROOT / "clients" / "shelby-county-tn" / "manifest.yaml")
    mid, lid = "shelby-county-program-orientation", "county-program-at-a-glance"
    script = next(s for s in load_scripts(lib) if s.module.id == mid and s.data["lesson"] == lid)
    data = program_data(program)
    assert attach_player_videos(data, lib, tmp_path, None, "../../../media/videos/") == []
    assert not any("video" in l for m in data["modules"].values() for l in m["lessons"])

    name = media_name(script, images_by_id())
    (tmp_path / f"{name}.mp4").write_bytes(b"")
    (tmp_path / f"{name}.vtt").write_text("WEBVTT\n\n1\n00:00:00.000 --> 00:01:40.000\nHi\n", encoding="utf-8")
    data = program_data(program)
    found = attach_player_videos(data, lib, tmp_path, None, "../../../media/videos/")
    assert [v["name"] for v in found] == [name]
    v = data["modules"][mid]["lessons"][0]["video"]
    assert v["mp4"] == f"../../../media/videos/{name}.mp4" and v["overview"] and v["minutes"] == 2
    assert v["transcript"][0]["cite"].startswith("Shelby County, County Engineer page")
