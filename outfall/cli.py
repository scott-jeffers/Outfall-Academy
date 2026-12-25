"""outfall: command-line tools for Outfall Academy content.

  outfall validate                    check all content and client manifests
  outfall list                        list layers and modules
  outfall build clients/<id>          build a client's program into dist/<id>/
  outfall impact <source-id> [--section 4.6]
                                      list every lesson/question citing a source (for revisions)
  outfall credentials <STATE>         show a state's credential requirements (Stormwater Atlas data)
  outfall new-client <id>             start clients/<id>/ from the intake template
  outfall pages [--out _site]         build the public preview site (every client's review site)
  outfall scaffold-credentials [--dry-run]
                                      add placeholder credential records and modules from
                                      Stormwater Atlas data (never overwrites a file)
  outfall refresh-credentials [--dry-run]
                                      update each credential record's name and atlas block
                                      from Stormwater Atlas data (keeps our own fields)
  outfall stubs [--layer state/ga]    list placeholder modules still to be written
  outfall video [--module ID] [--lesson ID] [--out dist/videos] [--have names.txt] [--list]
                                      render narrated lesson videos (needs ffmpeg, Node and
                                      `npm ci` in tools/video); --list prints current file names
  outfall pages --media DIR           also add each lesson's video found in DIR
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from .model import REPO_ROOT, ContentError, Library, rel, resolve_program
from .validate import validate_repo


def cmd_validate(args) -> int:
    report = validate_repo()
    for w in report.warnings:
        print(f"warning: {w}")
    for e in report.errors:
        print(f"error: {e}")
    if report.stats:
        s = report.stats
        print(f"{s['layers']} layers, {s['modules']} modules, {s['lessons']} lessons, "
              f"{s['questions']} quiz questions, {s['sources']} sources, {s['credentials']} credentials; "
              f"review status {s['review_status']}")
    print("OK" if report.ok else f"{len(report.errors)} error(s)")
    return 0 if report.ok else 1


def cmd_list(args) -> int:
    lib = Library()
    for lid, layer in lib.layers.items():
        print(f"{lid}  ({layer.meta['kind']}: {layer.meta['name']})")
        for mid, m in layer.modules.items():
            mins = sum(l.meta["minutes"] for l in m.lessons)
            print(f"  {mid:44} {len(m.lessons)} lessons, {mins:3d} min, {m.meta['review']['status']}")
        for ov in layer.overlays:
            print(f"  overlay -> {ov.target}")
    return 0


def cmd_build(args) -> int:
    from .export import build
    from .render import program_data

    report = validate_repo()
    if not report.ok:
        for e in report.errors:
            print(f"error: {e}")
        print("Fix validation errors before building.")
        return 1
    lib = Library()
    manifest = Path(args.client)
    if not manifest.exists() and (REPO_ROOT / "clients" / args.client).exists():
        manifest = REPO_ROOT / "clients" / args.client
    program = resolve_program(lib, manifest)
    data = program_data(program)
    formats = args.formats.split(",") if args.formats else (program.manifest.get("delivery") or {}).get(
        "formats", ["html", "scorm12"])
    out = Path(args.out) if args.out else REPO_ROOT / "dist" / program.client["id"]
    written = build(data, program, out, formats)
    print(f"Built {program.client['name']}: {len(data['modules'])} modules, {len(data['tracks'])} tracks -> {out}")
    for p in written:
        print(f"  {p.relative_to(out)}")
    return 0


def cmd_impact(args) -> int:
    from .reports import impact_markdown

    print(impact_markdown(Library(), args.source, args.section))
    return 0


def cmd_credentials(args) -> int:
    data = json.loads((REPO_ROOT / "data" / "stormwater-atlas" / "requirements.json").read_text())
    st = args.state.upper()
    progs = {p["id"]: p for p in data["programs"]}
    found = [s for s in data["states"] if s["state"] == st]
    if not found:
        print(f"No entry for {st}.")
        return 1
    s = found[0]
    print(f"{st}: {data['statuses'].get(s['status'], s['status'])}")
    print(s["headline"])
    print(f"Permit: {s['permit']['name']} <{s['permit']['url']}>  (checked {s.get('checked')})")
    for r in s.get("roles", []):
        print(f"\n  {data['roles'].get(r['role'], r['role'])}: {r['rule']}")
        for pid in r.get("programs", []):
            p = progs.get(pid, {"name": pid, "url": ""})
            print(f"    - {p['name']} <{p.get('url', '')}>")
        if r.get("quote"):
            print(f"    quote: \"{r['quote']}\"")
            print(f"    source: {r['source']['label']} <{r['source']['url']}>")
    print("\nData: Stormwater Atlas (stormwateratlas.com/training), CC BY 4.0. See data/stormwater-atlas/README.md.")
    return 0


def cmd_new_client(args) -> int:
    dest = REPO_ROOT / "clients" / args.id
    if dest.exists():
        print(f"{dest} already exists")
        return 1
    dest.mkdir(parents=True)
    text = (REPO_ROOT / "templates" / "intake.yaml").read_text().replace("client-id-here", args.id)
    (dest / "intake.yaml").write_text(text)
    shutil.copy(REPO_ROOT / "templates" / "manifest.yaml", dest / "manifest.draft.yaml")
    print(f"Created {dest}/intake.yaml and manifest.draft.yaml. Fill the intake during the interview,")
    print("then rename manifest.draft.yaml to manifest.yaml once its modules are chosen.")
    return 0


def cmd_scaffold(args) -> int:
    from .scaffold import plan_scaffold, write_plan

    plan = plan_scaffold()
    new = sorted(plan.files)
    appended = sorted(plan.append_sources)
    if args.dry_run:
        for p in new:
            print(f"would write  {rel(p)}")
        for p in appended:
            print(f"would append {len(plan.append_sources[p])} source(s) to {rel(p)}")
        print(f"{len(new)} new file(s), {len(appended)} sources.yaml file(s) to extend; nothing written (--dry-run)")
        return 0
    write_plan(plan)
    print(f"Wrote {len(new)} file(s) and extended {len(appended)} sources.yaml file(s); "
          f"{len(plan.skipped)} existing path(s) left alone. Run `outfall validate` next.")
    return 0


def cmd_refresh(args) -> int:
    from .refresh import plan_refresh

    changes = plan_refresh()
    for path in sorted(changes):
        print(f"{'would update' if args.dry_run else 'updated'} {rel(path)}")
    if not args.dry_run:
        for path, text in changes.items():
            path.write_text(text, encoding="utf-8")
    print(f"{len(changes)} credential record(s) {'to refresh (--dry-run)' if args.dry_run else 'refreshed'}; "
          "only name and the atlas block change.")
    return 0


def cmd_stubs(args) -> int:
    lib = Library()
    rows = []
    for lid, layer in lib.layers.items():
        if args.layer and lid != args.layer:
            continue
        for mid, m in layer.modules.items():
            if m.meta["review"]["status"] == "stub":
                rows.append((lid, mid, len(m.lessons), ", ".join(m.meta.get("prepares_for", []))))
    for lid, mid, n, prep in rows:
        print(f"{lid:16} {mid:40} {n} lessons  {prep}")
    print(f"{len(rows)} placeholder module(s)")
    return 0


REVIEW_BAR = ('<div style="background:#13294B;color:#D7ECFF;font:600 max(14px, var(--text-min, 0px))/1.4 system-ui,sans-serif;padding:8px 20px">'
              'Reviewer preview of {name}. <a href="{root}clients/index.html" style="color:#fff">All client review sites</a></div>')


def _add_review_bar(site: Path, data: dict) -> None:
    """Client review sites are LMS exports; on the public preview they get a bar that says where you are and links back."""
    import html as _html
    name = _html.escape((data.get("branding") or {}).get("title") or data["client"]["name"])
    for f in site.rglob("*.html"):
        depth = len(f.relative_to(site).parts) + 1  # clients/<id>/... back to the site root
        root = "../" * depth
        text = f.read_text(encoding="utf-8")
        draft = '<p class="draft" role="note"><b>Draft preview.</b>'
        if draft in text:  # one line, not two: fold the reviewer note into the draft banner
            text = text.replace(draft, f'<p class="draft" role="note"><b>Reviewer preview of {name}</b> '
                                       f'(<a href="{root}clients/index.html">all client review sites</a>).', 1)
        else:
            text = text.replace("<body>", "<body>" + REVIEW_BAR.format(root=root, name=name), 1)
        f.write_text(text, encoding="utf-8")


def cmd_video(args) -> int:
    from .academy import topic_of
    from .figures import images_by_id
    from .video import load_scripts, media_name, render

    report = validate_repo()
    if not report.ok:
        for e in report.errors:
            print(f"error: {e}")
        return 1
    lib = Library()
    images = images_by_id()
    sources = lib.sources()
    scripts = [s for s in load_scripts(lib)
               if (not args.module or s.module.id == args.module) and (not args.lesson or s.data["lesson"] == args.lesson)]
    if args.list:
        for s in scripts:
            print(media_name(s, images))
        return 0
    have = set()
    if args.have and Path(args.have).exists():
        have = {Path(x.strip()).stem for x in Path(args.have).read_text().split() if x.strip()}
    out = Path(args.out)
    made = 0
    for s in scripts:
        name = media_name(s, images)
        if name in have or (out / f"{name}.mp4").exists():
            print(f"have  {name}")
            continue
        path = render(s, images, sources, topic_of(s.module), out, motion=args.motion)
        made += 1
        print(f"made  {rel(path)}")
    print(f"{made} rendered, {len(scripts) - made} already current")
    return 0


def _add_notice(site: Path, out: Path):
    """Load the first-visit notice on a client review site too. Only the published copy gets it, not SCORM or cmi5 packages."""
    for f in site.rglob("index.html"):
        up = "../" * len(f.parent.relative_to(out).parts)
        text = f.read_text(encoding="utf-8")
        f.write_text(text.replace("</body>", f'<script src="{up}assets/notice.js" defer></script>\n</body>'), encoding="utf-8")


def cmd_pages(args) -> int:
    from .academy import clients_index_html, load_site_config, write_academy
    from .export import build
    from .render import program_data
    from .video import attach_player_videos, copy_media

    report = validate_repo()
    if not report.ok:
        for e in report.errors:
            print(f"error: {e}")
        return 1
    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    lib = Library()
    cfg = load_site_config()
    if args.repo_url:
        cfg["repo_url"] = args.repo_url
    counts = write_academy(out, lib, cfg, media=Path(args.media) if args.media else None)
    programs = []
    for mf in sorted((REPO_ROOT / "clients").glob("*/manifest.yaml")):
        program = resolve_program(lib, mf)
        data = program_data(program)
        if args.media:   # module players sit at clients/<id>/<module>/index.html
            vids = attach_player_videos(data, lib, Path(args.media), cfg.get("video_base"), "../../../media/videos/")
            copy_media(vids, Path(args.media), out)
        stage = out / ".build" / program.client["id"]
        build(data, program, stage, ["html"])
        shutil.copytree(stage / "site", out / "clients" / program.client["id"])
        _add_review_bar(out / "clients" / program.client["id"], data)
        _add_notice(out / "clients" / program.client["id"], out)
        if (program.manifest.get("access") or {}).get("login"):
            from .lock import env_name, lock_site
            b = data.get("branding") or {}
            ok = lock_site(out / "clients" / program.client["id"], client_id=program.client["id"],
                           title=b.get("title") or program.client["name"], accent=b.get("primary_color") or "#13294B")
            data["locked"] = True
            if not ok:
                print(f"warning: {program.client['id']} needs a login but {env_name(program.client['id'])} is not set; "
                      "published a locked notice only")
        programs.append(data)
    if (out / ".build").exists():
        shutil.rmtree(out / ".build")
    (out / "clients" / "index.html").write_text(clients_index_html(cfg, programs), encoding="utf-8")
    # The first preview had /catalog/ and /library/; keep those addresses working.
    for old in ("catalog", "library"):
        (out / old).mkdir(parents=True, exist_ok=True)
        (out / old / "index.html").write_text(
            '<!doctype html><meta charset="utf-8"><title>Moved</title>'
            '<meta http-equiv="refresh" content="0; url=../courses/index.html">'
            '<p>This page has moved to <a href="../courses/index.html">Courses</a>.</p>', encoding="utf-8")
    (out / ".nojekyll").write_text("")
    print(f"Built the academy ({counts['written']} courses in {counts['versions']} versions, {counts['stubs']} coming soon, "
          f"{counts['credentials']} credentials, {counts['states']} states) and {len(programs)} client review site(s) -> {out}")
    return 0


def cmd_diagrams(args) -> int:
    from .diagrams import write_diagrams

    for p in write_diagrams(REPO_ROOT / "images"):
        print(f"wrote {p.relative_to(REPO_ROOT)}")
    print("Check each drawing against the cites in its images/<id>.yaml, then run `outfall validate`.")
    return 0


def cmd_thumbs(args) -> int:
    from .images import make_thumbs
    n = make_thumbs(force=args.force)
    print(f"wrote {n} thumbnail(s) to images/thumbs/")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="outfall", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate").set_defaults(fn=cmd_validate)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    b = sub.add_parser("build")
    b.add_argument("client", help="clients/<id> folder or manifest file")
    b.add_argument("--formats", help="comma list of html,scorm12,cmi5 (default: manifest delivery.formats)")
    b.add_argument("--out", help="output folder (default dist/<client-id>)")
    b.set_defaults(fn=cmd_build)
    i = sub.add_parser("impact")
    i.add_argument("source", nargs="?", help="source id; omit for all sources")
    i.add_argument("--section", help="only citations whose section starts with this, e.g. 4.6")
    i.set_defaults(fn=cmd_impact)
    c = sub.add_parser("credentials")
    c.add_argument("state", help="two-letter state code")
    c.set_defaults(fn=cmd_credentials)
    n = sub.add_parser("new-client")
    n.add_argument("id")
    n.set_defaults(fn=cmd_new_client)
    sc = sub.add_parser("scaffold-credentials")
    sc.add_argument("--dry-run", action="store_true", help="list what would be written")
    sc.set_defaults(fn=cmd_scaffold)
    rf = sub.add_parser("refresh-credentials",
                        help="update name and the atlas block of each credential record from the Atlas data")
    rf.add_argument("--dry-run", action="store_true", help="list what would change")
    rf.set_defaults(fn=cmd_refresh)
    stb = sub.add_parser("stubs")
    stb.add_argument("--layer", help="only this layer, e.g. national or state/ga")
    stb.set_defaults(fn=cmd_stubs)
    th = sub.add_parser("thumbs", help="write 480 px thumbnails for the library's photos (needs Pillow)")
    th.add_argument("--force", action="store_true")
    th.set_defaults(fn=cmd_thumbs)
    sub.add_parser("diagrams", help="redraw the library's SVG diagrams from outfall/diagrams.py").set_defaults(fn=cmd_diagrams)
    pg = sub.add_parser("pages")
    pg.add_argument("--out", default=str(REPO_ROOT / "_site"), help="output folder (default _site)")
    pg.add_argument("--repo-url", help="link to the source repository on the landing page")
    pg.add_argument("--media", help="folder of rendered videos (outfall video --out); lessons with a current video get a player")
    pg.set_defaults(fn=cmd_pages)
    vd = sub.add_parser("video", help="render narrated lesson videos")
    vd.add_argument("--module", help="only this module")
    vd.add_argument("--lesson", help="only this lesson id")
    vd.add_argument("--out", default=str(REPO_ROOT / "dist" / "videos"))
    vd.add_argument("--have", help="file listing names already rendered (one per line); those are skipped")
    vd.add_argument("--list", action="store_true", help="print each script's current file name and stop")
    vd.add_argument("--motion", action="store_true", help="add a slow push-in to each scene (about 3x larger files)")
    vd.set_defaults(fn=cmd_video)
    args = ap.parse_args(argv)
    try:
        return args.fn(args)
    except ContentError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
