from outfall.validate import validate_repo


def test_mini_repo_is_valid(mini_repo):
    report = validate_repo(mini_repo)
    assert report.ok, report.errors


def test_unknown_source_is_an_error(mini_repo):
    p = mini_repo / "content/core/modules/m1/lessons/02-b.md"
    p.write_text(p.read_text().replace("id: s1", "id: nope"))
    report = validate_repo(mini_repo)
    assert any("unknown source 'nope'" in e for e in report.errors)


def test_lesson_without_sources_is_an_error(mini_repo):
    p = mini_repo / "content/core/modules/m1/lessons/02-b.md"
    p.write_text("---\nid: b\ntitle: Lesson B\nminutes: 5\nsources: []\n---\nBody\n")
    assert not validate_repo(mini_repo).ok


def test_bad_quiz_answer_index(mini_repo):
    q = mini_repo / "content/core/modules/m1/quiz.yaml"
    q.write_text(q.read_text().replace("answer: 0", "answer: 5"))
    report = validate_repo(mini_repo)
    assert any("index into choices" in e for e in report.errors)


def test_comma_split_choice_is_caught(mini_repo):
    q = mini_repo / "content/core/modules/m1/quiz.yaml"
    q.write_text(q.read_text().replace("choices: [Yes, No]", "choices: [Yes, No, and maybe, Never]"))
    report = validate_repo(mini_repo)
    assert any("lower case" in e for e in report.errors)


def test_naming_lint(mini_repo):
    p = mini_repo / "content/core/modules/m1/lessons/02-b.md"
    p.write_text(p.read_text() + "\nSee SWMM 3.0 chapter 4.\n")
    report = validate_repo(mini_repo)
    assert any("Shelby manual" in e for e in report.errors)


def test_unlisted_lesson_file_is_an_error(mini_repo):
    (mini_repo / "content/core/modules/m1/lessons/03-c.md").write_text(
        "---\nid: c\ntitle: C\nminutes: 1\nsources: [{id: s1}]\n---\nx\n")
    report = validate_repo(mini_repo)
    assert any("not listed in module.yaml" in e for e in report.errors)


def test_expiring_source_warns(mini_repo):
    import datetime as dt
    s = mini_repo / "content/core/sources.yaml"
    s.write_text(s.read_text() + "    expires: 2027-01-01\n")
    report = validate_repo(mini_repo, today=dt.date(2026, 12, 1))
    assert any("expires on 2027-01-01" in w for w in report.warnings)


def test_client_page_problems(tmp_path):
    from outfall.client_page import page_problems
    from outfall.model import Library, resolve_program

    from conftest import REPO

    program = resolve_program(Library(REPO), REPO / "clients" / "shelby-county-tn")
    (tmp_path / "ok.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"><rect width="1" height="1"/></svg>')
    (tmp_path / "bad.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" onload="x()"></svg>')
    page_path = tmp_path / "page.yaml"
    good = {"map": {"title": "t", "svg": "ok.svg"},
            "facts": [{"value": "1", "label": "x", "cites": [{"id": "shelby-manual-3e"}]}]}
    assert page_problems(good, program, page_path) == []
    bad = {"map": {"title": "t", "svg": "bad.svg"},
           "ground": {"heading": "g", "svg": "../ok.svg", "photos": [{"image": "no-such-photo"}]},
           "history": {"heading": "h", "events": [], "photos": [{"image": "wet-pond"}]},
           "facts": [{"value": "1", "label": "x", "cites": [{"id": "no-such-source"}]}],
           "sources": [{"id": "shelby-manual-3e", "title": "t", "publisher": "p", "url": "https://x.org", "kind": "web_page"}]}
    problems = " | ".join(page_problems(bad, program, page_path))
    assert "no-such-source" in problems
    assert "plain shapes" in problems
    assert "not found" in problems
    assert "already registered" in problems
    assert "unknown image 'no-such-photo'" in problems
    assert "'wet-pond' must be a finished photo" in problems
