"""Narrated lesson videos: a short, cited overview of a lesson, read by an open-source voice.

A script lives beside the lesson it summarizes:

    content/<layer>/modules/<module>/videos/<lesson-id>.yaml

Each scene has a heading, one of the lesson's own citations, the lines to say, and either an
image-library picture or a short list of key points. Nothing is drawn for a video: the pictures
come from the image library as they are.

`outfall video` renders each script to an MP4 with captions (WebVTT) and a poster image. The voice
is Kokoro-82M (Apache 2.0), voice "Heart", run on the CPU by tools/video/render.mjs; slides are
HTML pages screenshotted there too. ffmpeg puts it all together.

Output names carry a hash of everything that goes into the video (script, titles, pictures,
renderer version), so a changed script gets a new file and the site never shows a stale video.
`outfall pages --media <dir>` adds a player to each lesson whose current video is in <dir>.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
import subprocess
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path

from .art import rainy
from .model import REPO_ROOT, Library, Module, read_yaml, rel

# Bump when the look, timing or voice settings change, so every video is rendered again.
RENDERER_VERSION = "2"   # 2: poster is the title card (the hash also covers the spoken text)
FPS = 30
WIDTH, HEIGHT = 1920, 1080
TITLE_SECONDS = 2.4      # silent title card
SCENE_LEAD = 0.25        # silence before a scene's first line
LINE_GAP = 0.35          # breath between lines
SCENE_TAIL = 0.8         # pause at the end of a scene, where it fades
FADE = 0.3
ZOOM = 0.025             # slow push-in over each scene
GROUND = "F2FAFD"
TOOLS = REPO_ROOT / "tools" / "video"
FONTS = REPO_ROOT / "outfall" / "assets" / "fonts"

# The voice reads all-caps words as words ("EPA" comes out "eppa"). Captions keep the written form.
SAY = {
    "EPA": "E P A", "CGP": "C G P", "TN CGP": "Tennessee C G P", "SWPPP": "swip", "SWPPPs": "swips",
    "MS4": "M S 4", "MS4s": "M S 4s", "NPDES": "N P D E S", "IDDE": "I D D E", "BMP": "B M P",
    "BMPs": "B M Ps", "TMDL": "T M D L", "SCM": "S C M", "SCMs": "S C Ms", "CESSWI": "SESS-wee",
    "CPESC": "C P E S C", "CPSWQ": "C P S W Q", "CISEC": "SIGH-sek", "NGICP": "N G I C P",
    "TDEC": "T deck", "SWMM": "swim", "SWMM5": "swim 5", "AI": "A I", "DC": "D C", "TSS": "T S S", "ASSE": "A S S E",
    "ECI": "E C I", "IECA": "I E C A", "GED": "G E D", "GPS": "G P S", "ID": "I D", "IT": "I T",
    "NRCS": "N R C S", "USDA": "U S D A", "NTU": "N T U", "RUSLE": "R U S L E", "LS": "L S",
    "TR": "T R", "TMDLs": "T M D Ls", "OSHA": "OH-shuh", "CADDIS": "caddis", "Phase II": "Phase 2", "Phase I": "Phase 1", "OpenSWMM": "Open swim", "GIS": "G I S", "USGS": "U S G S", "PCBs": "P C Bs", "R1A": "R 1 A", "R1B": "R 1 B", "35-10": "35 10", "35-21": "35 21",
    "DEQ": "D E Q", "VDOT": "V dot", "RLD": "R L D", "RLDs": "R L Ds", "ESC": "E S C", "SWM": "S W M",
    "VAR10": "V A R 10", "VAR04": "V A R oh 4", "VESCP": "V E S C P", "VSMP": "V S M P", "VESMP": "V E S M P",
}
_SAY_RE = re.compile(r"\b(" + "|".join(sorted(map(re.escape, SAY), key=len, reverse=True)) + r")\b")

BANDS = {"construction": "#FFF0C2", "permits": "#E2ECFF", "design": "#D6F5F3", "field": "#DDF3E8",
         "operations": "#FFE3DC", "credentials": "#F1E6FF"}


def spoken(text: str) -> str:
    """What the voice is given for a written line."""
    return _SAY_RE.sub(lambda m: SAY[m.group(1)], text)


@dataclass
class Script:
    path: Path
    data: dict
    module: Module
    lesson_index: int

    @property
    def lesson(self):
        return self.module.lessons[self.lesson_index]

    @property
    def overview(self) -> bool:
        """True for a module overview (scope: module), which is shown on the module's first lesson."""
        return self.data.get("scope") == "module"

    @property
    def slug(self) -> str:
        return f"{self.module.id}--{self.data['lesson']}"


def script_files(root: Path = REPO_ROOT) -> list[Path]:
    return sorted((root / "content").glob("**/modules/*/videos/*.yaml"))


def load_scripts(lib: Library) -> list[Script]:
    mods = {}
    for layer in lib.layers.values():
        for m in layer.modules.values():
            mods[m.path.resolve()] = m
    out = []
    for f in script_files(lib.root):
        mod = mods.get(f.parent.parent.resolve())
        data = read_yaml(f) or {}
        if mod is None or not isinstance(data, dict):
            continue
        ids = [l.id for l in mod.lessons]
        if data.get("lesson") in ids:
            out.append(Script(f, data, mod, ids.index(data["lesson"])))
    return out


def video_problems(lib: Library, images: dict[str, dict]) -> list[str]:
    """Checks beyond the schema: the lesson exists, citations are the lesson's own, pictures exist
    and are cleared for the course."""
    errors = []
    mods = {m.path.resolve(): m for layer in lib.layers.values() for m in layer.modules.values()}
    for f in script_files(lib.root):
        where = rel(f)
        data = read_yaml(f) or {}
        mod = mods.get(f.parent.parent.resolve())
        if mod is None:
            errors.append(f"{where}: videos/ must sit in a module folder next to module.yaml")
            continue
        lid = data.get("lesson")
        if lid != f.stem:
            errors.append(f"{where}: lesson '{lid}' should match the file name")
        lesson = next((l for l in mod.lessons if l.id == lid), None)
        if lesson is None:
            errors.append(f"{where}: module '{mod.id}' has no lesson '{lid}'")
            continue
        if data.get("scope") == "module":
            if lesson is not mod.lessons[0]:
                errors.append(f"{where}: a module overview belongs to the module's first lesson, '{mod.lessons[0].id}'")
            own = {c["id"] for l in mod.lessons for c in l.meta.get("sources", [])}
            whose = "the module's lessons'"
        else:
            own = {c["id"] for c in lesson.meta.get("sources", [])}
            whose = "the lesson's"
        for n, sc in enumerate(data.get("scenes") or [], 1):
            cid = (sc.get("cite") or {}).get("id")
            if cid not in own:
                errors.append(f"{where}: scene {n} cites '{cid}', which is not one of {whose} sources {sorted(own)}")
            iid = sc.get("image")
            if iid:
                rec = images.get(iid)
                if not rec:
                    errors.append(f"{where}: scene {n} image '{iid}' is not in the image library")
                elif mod.id not in (rec.get("modules") or []):
                    errors.append(f"{where}: scene {n} image '{iid}' does not list module '{mod.id}' in images/{iid}.yaml modules")
    return errors


# ---------------------------------------------------------------- hashing and names

def _course_label(mod: Module) -> str:
    return mod.title.split(":")[0]


def video_hash(s: Script, images: dict[str, dict], root: Path = REPO_ROOT) -> str:
    h = hashlib.sha256()
    h.update(RENDERER_VERSION.encode())
    h.update(s.path.read_bytes())
    h.update(f"{_course_label(s.module)}|{s.module.title if s.overview else s.lesson.title}|{s.lesson_index}|{len(s.module.lessons)}".encode())
    for sc in s.data["scenes"]:  # so a change to SAY re-renders only the videos it affects
        for line in sc["say"]:
            h.update(spoken(line).encode())
    for sc in s.data["scenes"]:
        if sc.get("image") and sc["image"] in images:
            h.update((root / "images" / images[sc["image"]]["file"]).read_bytes())
    for f in ("render.mjs", "package-lock.json"):
        p = root / "tools" / "video" / f
        if p.exists():
            h.update(p.read_bytes())
    return h.hexdigest()[:10]


def media_name(s: Script, images: dict[str, dict], root: Path = REPO_ROOT) -> str:
    """File stem shared by the .mp4, .vtt and .jpg of a script's current video."""
    return f"{s.slug}-{video_hash(s, images, root)}"


# ---------------------------------------------------------------- slides

def _e(s) -> str:
    return html.escape(str(s or ""), quote=True)


def _cite_text(cite: dict, sources: dict) -> str:
    src = sources.get(cite["id"], {})
    parts = [src.get("short") or src.get("title") or cite["id"]]
    if cite.get("section"):
        sec = cite["section"]
        parts.append(("Section " + sec) if sec[:1].isdigit() else sec)
    if cite.get("pages"):
        p = str(cite["pages"])
        parts.append(("pp. " if "-" in p or "," in p else "p. ") + p)
    return ", ".join(parts)


_SLIDE_CSS = """
@font-face { font-family: Unbounded; src: url("{fonts}/unbounded-latin.woff2") format("woff2"); font-weight: 200 900; }
@font-face { font-family: Bricolage; src: url("{fonts}/bricolage-latin.woff2") format("woff2"); font-weight: 200 800; }
* { box-sizing: border-box; margin: 0; }
body { width: 1920px; height: 1080px; overflow: hidden; background: #F2FAFD; color: #13294B;
  font-family: Bricolage, system-ui, sans-serif; display: flex; flex-direction: column; }
.top { display: flex; align-items: center; gap: 16px; padding: 34px 72px 0; font-size: 26px; font-weight: 700; color: #2A3F5F; }
.top .brand { font-family: Unbounded, sans-serif; font-weight: 800; color: #13294B; font-size: 24px; letter-spacing: -0.01em; }
.top .course { margin-left: auto; padding: 8px 20px; border-radius: 999px; background: var(--band); border: 2px solid #13294B; font-size: 22px; }
h1 { font-family: Unbounded, sans-serif; font-weight: 800; font-size: 54px; letter-spacing: -0.02em; line-height: 1.1; padding: 26px 72px 0; }
.stage { flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center; padding: 26px 72px 18px; }
.stage img { max-width: 100%; max-height: 100%; border-radius: 22px; background: #fff; border: 3px solid #C9DCE8; }
.points { list-style: none; padding: 0; width: 100%; max-width: 1500px; display: flex; flex-direction: column; gap: 24px; }
.points li { display: flex; gap: 28px; align-items: center; background: #fff; border: 3px solid #C9DCE8; border-radius: 24px;
  padding: 26px 36px; font-size: 44px; line-height: 1.25; font-weight: 600; }
.points li .n { flex: 0 0 72px; height: 72px; border-radius: 50%; background: #FFC845; border: 3px solid #13294B;
  display: flex; align-items: center; justify-content: center; font-family: Unbounded, sans-serif; font-weight: 800; font-size: 34px; }
.points li.later { visibility: hidden; }
.points li.now { border-color: #13294B; box-shadow: 0 6px 0 #3FD0C9; }
.foot { display: flex; gap: 40px; justify-content: space-between; padding: 0 72px 30px; font-size: 24px; color: #4A6283; }
.foot b { color: #0E7A75; }
.bar { height: 12px; background: #E3F4FC; } .bar i { display: block; height: 100%; background: #3FD0C9; }
.title { flex: 1; display: flex; align-items: center; gap: 80px; padding: 0 140px; background: var(--band); border-bottom: 6px solid #13294B; }
.title .kick { font-size: 32px; font-weight: 700; color: #2A3F5F; }
.title h2 { font-family: Unbounded, sans-serif; font-weight: 800; font-size: 80px; line-height: 1.06; letter-spacing: -0.03em; margin-top: 22px; max-width: 18ch; }
.title .sub { margin-top: 30px; font-size: 30px; font-weight: 600; color: #0E7A75; }
.title .rainy { flex: 0 0 auto; }
.title-foot { padding: 30px 140px; display: flex; align-items: center; gap: 16px; font-size: 26px; font-weight: 700; }
"""


def _page(body: str, band: str) -> str:
    css = _SLIDE_CSS.replace("{fonts}", FONTS.resolve().as_uri())
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head>'
            f'<body style="--band:{band}">{body}</body></html>')


def title_slide(s: Script, band: str) -> str:
    n, total = s.lesson_index + 1, len(s.module.lessons)
    if s.overview:   # the course label is often the module title itself, so the kicker says what this is
        kick, title = "Module overview", s.module.title
        sub = f"{total} lesson{'s' if total != 1 else ''} &middot; narrated overview"
    else:
        kick, title, sub = _course_label(s.module), s.lesson.title, f"Lesson {n} of {total} &middot; narrated overview"
    body = (f'<div class="title"><div><p class="kick">{_e(kick)}</p>'
            f'<h2>{_e(title)}</h2><p class="sub">{sub}</p></div>'
            f'{rainy(260)}</div>'
            f'<div class="title-foot"><span class="brand" style="font-family:Unbounded,sans-serif;font-weight:800">Outfall Academy</span></div>')
    return _page(body, band)


def scene_slide(s: Script, i: int, line: int, images: dict, sources: dict, band: str) -> str:
    sc = s.data["scenes"][i]
    total = len(s.data["scenes"])
    if sc.get("image"):
        rec = images[sc["image"]]
        src = (REPO_ROOT / "images" / rec["file"]).resolve().as_uri()
        stage = f'<img src="{src}" alt="">'
        credit = rec.get("credit", "")
    else:
        stepwise = len(sc["points"]) == len(sc["say"])
        items = []
        for k, p in enumerate(sc["points"]):
            cls = ("later" if k > line else "now" if k == line else "") if stepwise else ""
            items.append(f'<li class="{cls}"><span class="n">{k + 1}</span><span>{_e(p)}</span></li>')
        stage = f'<ol class="points">{"".join(items)}</ol>'
        credit = ""
    body = (f'<div class="bar"><i style="width:{100 * (i + 1) / total:.1f}%"></i></div>'
            f'<div class="top"><span class="brand">Outfall Academy</span><span class="course">{_e(_course_label(s.module))}</span></div>'
            f'<h1>{_e(sc["heading"])}</h1><div class="stage">{stage}</div>'
            f'<div class="foot"><span><b>Source:</b> {_e(_cite_text(sc["cite"], sources))}</span><span>{_e(credit)}</span></div>')
    return _page(body, band)


# ---------------------------------------------------------------- timing, captions, audio

def _ts(t: float) -> str:
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"


def timeline(s: Script, durations: list[list[float]]) -> tuple[list[tuple[float, float]], list[tuple[float, float, str]], float]:
    """Scene spans, caption cues and total length, from each line's spoken length in seconds."""
    t = TITLE_SECONDS
    spans, cues = [(0.0, t)], []
    for sc, durs in zip(s.data["scenes"], durations):
        start = t
        t += SCENE_LEAD
        for k, (line, d) in enumerate(zip(sc["say"], durs)):
            cues.append((t, t + d, line))
            t += d + (SCENE_TAIL if k == len(durs) - 1 else LINE_GAP)
        spans.append((start, t))
    return spans, cues, t


def vtt(cues: list[tuple[float, float, str]]) -> str:
    out = ["WEBVTT", ""]
    for n, (a, b, text) in enumerate(cues, 1):
        out += [str(n), f"{_ts(a)} --> {_ts(b)}", text, ""]
    return "\n".join(out)


def vtt_duration(text: str) -> float:
    ends = re.findall(r"--> (\d+):(\d+):(\d+)\.(\d+)", text)
    if not ends:
        return 0.0
    h, m, s, ms = map(int, ends[-1])
    return h * 3600 + m * 60 + s + ms / 1000 + SCENE_TAIL


def _read_wav(p: Path) -> tuple[bytes, int]:
    with wave.open(str(p), "rb") as w:
        return w.readframes(w.getnframes()), w.getframerate()


def mix_audio(out: Path, cues_wavs: list[tuple[float, Path]], total: float):
    rate = None
    clips = []
    for at, p in cues_wavs:
        pcm, r = _read_wav(p)
        rate = rate or r
        clips.append((at, pcm))
    rate = rate or 24000
    buf = bytearray(2 * int(round(total * rate)) + 2)
    for at, pcm in clips:
        i = 2 * int(round(at * rate))
        buf[i:i + len(pcm)] = pcm
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(buf[: 2 * int(round(total * rate))]))


# ---------------------------------------------------------------- render

def _ffmpeg(*args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)


def _scene_clip(frames: list[tuple[Path, float]], n_frames: int, out: Path, motion: bool):
    lst = out.with_suffix(".txt")
    lines = []
    for png, d in frames:
        lines += [f"file '{png}'", f"duration {d:.4f}"]
    lines.append(f"file '{frames[-1][0]}'")
    lst.write_text("\n".join(lines) + "\n")
    dur = n_frames / FPS
    vf = [f"fps={FPS}"]
    if motion:
        vf += [f"scale={WIDTH * 2}:{HEIGHT * 2}:flags=lanczos",
               f"zoompan=z='1+{ZOOM}*on/{max(n_frames - 1, 1)}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={WIDTH}x{HEIGHT}:fps={FPS}"]
    vf += [f"fade=t=in:st=0:d={FADE}:color=0x{GROUND}", f"fade=t=out:st={max(dur - FADE, 0):.3f}:d={FADE}:color=0x{GROUND}",
           "format=yuv420p"]
    _ffmpeg("-f", "concat", "-safe", "0", "-i", str(lst), "-vf", ",".join(vf), "-frames:v", str(n_frames),
            "-c:v", "libx264", "-preset", "medium", "-tune", "stillimage", "-crf", "20", "-r", str(FPS), str(out))


def render(s: Script, images: dict, sources: dict, topic: str, out_dir: Path, motion: bool = False,
           root: Path = REPO_ROOT) -> Path:
    """Render one script to <out_dir>/<name>.mp4, .vtt and .jpg. Returns the MP4 path."""
    if not (TOOLS / "node_modules").is_dir():
        raise RuntimeError("run `npm ci` in tools/video first (installs Kokoro and Playwright)")
    name = media_name(s, images, root)
    band = BANDS.get(topic, BANDS["permits"])
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="oa-video-") as tmp:
        work = Path(tmp)
        slides, lines, plan = [], [], []   # plan: per scene, [(slide index, line index)]
        (work / "title.html").write_text(title_slide(s, band), encoding="utf-8")
        slides.append({"html": str(work / "title.html"), "png": str(work / "title.png")})
        for i, sc in enumerate(s.data["scenes"]):
            per_line = sc.get("points") and len(sc["points"]) == len(sc["say"])
            scene_plan = []
            for k, line in enumerate(sc["say"]):
                if per_line or k == 0:
                    h = work / f"s{i}_{k}.html"
                    h.write_text(scene_slide(s, i, k, images, sources, band), encoding="utf-8")
                    slides.append({"html": str(h), "png": str(h.with_suffix(".png"))})
                wav_path = work / f"l{i}_{k}.wav"
                lines.append({"say": spoken(line), "wav": str(wav_path)})
                scene_plan.append((len(slides) - 1, len(lines) - 1))
            plan.append(scene_plan)
        job = work / "job.json"
        job.write_text(json.dumps({"voice": s.data.get("voice", "af_heart"), "lines": lines, "slides": slides}))
        subprocess.run(["node", str(TOOLS / "render.mjs"), str(job)], check=True, cwd=TOOLS)

        def secs(p):
            with wave.open(p, "rb") as w:
                return w.getnframes() / w.getframerate()
        durations = [[secs(lines[li]["wav"]) for _, li in sp] for sp in plan]
        spans, cues, total = timeline(s, durations)

        # Audio: every line at its cue time.
        flat = [Path(lines[li]["wav"]) for sp in plan for _, li in sp]
        mix_audio(work / "voice.wav", [(c[0], p) for c, p in zip(cues, flat)], total)

        # Video: one clip per scene, cut on whole frames so audio and pictures never drift apart.
        clips = []
        bounds = [round(a * FPS) for a, _ in spans] + [round(total * FPS)]
        title_png = Path(slides[0]["png"])
        clip = work / "c0.mp4"
        _scene_clip([(title_png, TITLE_SECONDS)], bounds[1] - bounds[0], clip, motion)
        clips.append(clip)
        cue_i = 0
        for i, sp in enumerate(plan):
            frames = []
            a, b = spans[i + 1]
            for k, (si, _li) in enumerate(sp):
                start = a if k == 0 else cues[cue_i + k][0]
                end = b if k == len(sp) - 1 else cues[cue_i + k + 1][0]
                png = Path(slides[si]["png"])
                if frames and frames[-1][0] == png:
                    frames[-1] = (png, frames[-1][1] + end - start)
                else:
                    frames.append((png, end - start))
            cue_i += len(sp)
            clip = work / f"c{i + 1}.mp4"
            _scene_clip(frames, bounds[i + 2] - bounds[i + 1], clip, motion)
            clips.append(clip)
        (work / "clips.txt").write_text("".join(f"file '{c}'\n" for c in clips))
        _ffmpeg("-f", "concat", "-safe", "0", "-i", str(work / "clips.txt"), "-i", str(work / "voice.wav"),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", "-shortest",
                "-movflags", "+faststart", str(out_dir / f"{name}.mp4"))
        (out_dir / f"{name}.vtt").write_text(vtt(cues), encoding="utf-8")
        _ffmpeg("-i", str(title_png), "-vf", "scale=1280:-2",
                "-q:v", "4", str(out_dir / f"{name}.jpg"))
    return out_dir / f"{name}.mp4"


# ---------------------------------------------------------------- the lesson page

def scripts_by_lesson(lib: Library) -> dict[tuple[str, str], Script]:
    return {(s.module.id, s.data["lesson"]): s for s in load_scripts(lib)}


def lesson_video(s: Script, images: dict, media: Path | None, video_base: str | None) -> dict | None:
    """What the lesson page needs to show the video, or None when its current render is missing."""
    if media is None:
        return None
    name = media_name(s, images)
    mp4, vt = media / f"{name}.mp4", media / f"{name}.vtt"
    if not (mp4.exists() and vt.exists()):
        return None
    return {"name": name, "script": s, "duration": vtt_duration(vt.read_text(encoding="utf-8")),
            "base": video_base.rstrip("/") + "/" if video_base else None}


def card_html(v: dict, up: str, citations: list[dict], sources: dict) -> str:
    local = f"{up}media/videos/"
    base = v["base"] or local   # the MP4 may sit on a media host; captions and poster are always local
    name = v["name"]
    mins = max(1, round(v["duration"] / 60))
    ov = v["script"].overview
    what = "module " if ov else ""
    intro = ("A narrated summary of the whole module, with captions (turn them on with CC). The lessons follow, starting below."
             if ov else "A narrated summary with captions (turn them on with CC). The full lesson is below.")
    order = {c["id"]: n for n, c in enumerate(citations, 1)}
    paras = []
    for sc in v["script"].data["scenes"]:
        c = sc["cite"]
        n = order.get(c["id"])
        where = ", ".join(x for x in [c.get("section"), (("pp. " if "-" in str(c["pages"]) or "," in str(c["pages"]) else "p. ")
                                                         + str(c["pages"])) if c.get("pages") else None] if x)
        if n:
            ref = f' <a class="lv-cite" href="#src-{n}">[{n}{", " + _e(where) if where else ""}]</a>'
        else:   # a module overview can cite another lesson's source: name it in full
            rec = sources.get(c["id"]) or {}
            label = rec.get("title") or c["id"]
            ref = f' <span class="lv-cite">[{_e(label)}{", " + _e(where) if where else ""}]</span>'

        paras.append(f'<h3>{_e(sc["heading"])}</h3><p>{_e(" ".join(sc["say"]))}{ref}</p>')
    return (f'<section class="lesson-video" aria-labelledby="lv-h">'
            f'<div class="lv-head">{rainy(40)}<div><h2 id="lv-h">Watch the {mins}-minute {what}overview</h2>'
            f'<p>{intro}</p></div></div>'
            f'<div class="lv-frame"><video controls playsinline preload="none" poster="{local}{name}.jpg">'
            f'<source src="{base}{name}.mp4" type="video/mp4">'
            f'<track kind="captions" src="{local}{name}.vtt" srclang="en" label="English"></video></div>'
            f'<details class="lv-transcript"><summary>Transcript and sources</summary>{"".join(paras)}'
            f'<p class="lv-voice">Voice: Kokoro-82M, an open-source text-to-speech model. '
            f'Every line comes from this {"module" if ov else "lesson"} and its sources.</p></details></section>')


def player_video(v: dict, sources: dict, prefix: str) -> dict:
    """What a client module player (assets/player.js) needs to show a lesson's video.
    prefix is the path from the player page to the site's media/videos/ folder."""
    name = v["name"]
    base = v["base"] or prefix
    return {
        "mp4": f"{base}{name}.mp4", "vtt": f"{prefix}{name}.vtt", "poster": f"{prefix}{name}.jpg",
        "minutes": max(1, round(v["duration"] / 60)), "overview": v["script"].overview,
        "transcript": [{"heading": sc["heading"], "text": " ".join(sc["say"]), "cite": _cite_text(sc["cite"], sources)}
                       for sc in v["script"].data["scenes"]],
    }


def attach_player_videos(data: dict, lib: Library, media: Path, video_base: str | None, prefix: str) -> list[dict]:
    """Give each lesson of a client program that has a current video a 'video' entry (see player_video).
    Returns the videos, for copy_media."""
    from .figures import images_by_id

    scripts = scripts_by_lesson(lib)
    images = images_by_id(lib.root)
    sources = lib.sources()
    found = []
    for mid, mod in data["modules"].items():
        for lesson in mod["lessons"]:
            s = scripts.get((mid, lesson["id"]))
            if s is None or s.lesson.layer != lesson["layer"]:
                continue   # no script, or an overlay replaced the lesson the video was made from
            v = lesson_video(s, images, media, video_base)
            if v:
                lesson["video"] = player_video(v, sources, prefix)
                found.append(v)
    return found


def copy_media(videos: list[dict], media: Path, out: Path):
    dest = out / "media" / "videos"
    dest.mkdir(parents=True, exist_ok=True)
    for v in videos:
        exts = (".vtt", ".jpg") if v["base"] else (".mp4", ".vtt", ".jpg")
        for ext in exts:
            src = media / f"{v['name']}{ext}"
            if src.exists():
                shutil.copy(src, dest / src.name)


# ---------------------------------------------------------------- the video library

PLAY_ICON = ('<svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="22" fill="#FFC845" stroke="#13294B" '
             'stroke-width="3"/><path d="M19 15 34 24 19 33z" fill="#13294B"/></svg>')


def library_html(cfg: dict, entries: list[dict], page) -> str:
    """/videos/: every lesson video, grouped by course. Each plays in place and links to its lesson.
    entries: {"video", "course_id", "course_title", "topic", "lesson_title", "lesson_href", "n"}"""
    up = "../"
    groups: dict[str, list[dict]] = {}
    for x in entries:
        groups.setdefault(x["course_id"], []).append(x)
    opts, sections = [], []
    total_min = 0
    for cid, xs in sorted(groups.items(), key=lambda kv: kv[1][0]["course_title"].lower()):
        xs.sort(key=lambda x: x["n"])
        title = xs[0]["course_title"]
        opts.append(f'<option value="{_e(cid)}">{_e(title)} ({len(xs)})</option>')
        cards = []
        for x in xs:
            v = x["video"]
            local = f"{up}media/videos/"
            src = (v["base"] or local) + f'{v["name"]}.mp4'
            mins = max(1, round(v["duration"] / 60))
            total_min += v["duration"] / 60
            words = " ".join([x["lesson_title"], title] + [" ".join(sc["say"]) for sc in v["script"].data["scenes"]]).lower()
            cards.append(
                f'<li class="vid-card" id="{_e(v["name"])}" data-words="{_e(words)}">'
                f'<button type="button" class="vid-poster" data-play data-src="{_e(src)}" data-vtt="{local}{_e(v["name"])}.vtt" '
                f'aria-label="Play: {_e(x["lesson_title"])}"><img src="{local}{_e(v["name"])}.jpg" alt="" loading="lazy">'
                f'<span class="vid-play">{PLAY_ICON}</span><span class="vid-len">{mins} min</span></button>'
                f'<div class="vid-body"><span class="muted small">{"Module overview" if x["video"]["script"].overview else "Lesson " + str(x["n"])}</span>'
                f'<span class="c-title">{_e(x["lesson_title"])}</span>'
                f'<a class="small" href="{up}{x["lesson_href"]}">Open the lesson, transcript and sources</a></div></li>')
        sections.append(f'<section class="vid-course t-{_e(xs[0]["topic"])}" data-course="{_e(cid)}">'
                        f'<h2 class="h3"><a href="{up}courses/{_e(cid)}/index.html">{_e(title)}</a></h2>'
                        f'<ul class="vid-grid">{"".join(cards)}</ul></section>')
    body = f"""<div class="wrap page vid-lib">
<div class="img-head"><h1 class="title squiggle">Video library</h1>
<p class="lede">Short narrated overviews of lessons, with captions. Each one restates its lesson and cites the
same sources. Open the lesson for the full text, the transcript and the source list.</p>
<p class="small muted" style="margin-top:8px">{len(entries)} video{"" if len(entries) == 1 else "s"}, about {max(1, round(total_min))} minute{"" if max(1, round(total_min)) == 1 else "s"} in all.
Voice: Kokoro-82M, an open-source text-to-speech model.</p></div>
<div class="img-tools">
<label class="img-search"><span class="sr-only">Search videos</span><input type="search" data-vid-q placeholder="Search, e.g. silt fence" autocomplete="off"></label>
<label class="img-course"><span class="sr-only">Show videos for a course</span><select data-vid-course><option value="">All courses</option>{"".join(opts)}</select></label>
</div>
<p class="small muted" data-vid-count aria-live="polite"></p>
{"".join(sections)}
<p class="small muted img-empty" data-vid-empty hidden>No videos match. Clear the search or pick another course.</p>
</div>
<script>
(function () {{
  var cards = [].slice.call(document.querySelectorAll(".vid-card"));
  var secs = [].slice.call(document.querySelectorAll(".vid-course"));
  var qs = document.querySelector("[data-vid-q]"), cs = document.querySelector("[data-vid-course]");
  var count = document.querySelector("[data-vid-count]"), empty = document.querySelector("[data-vid-empty]");
  var p = new URLSearchParams(location.search);
  if (p.get("course")) {{ cs.value = p.get("course"); }}
  function apply() {{
    var words = qs.value.toLowerCase().split(/\\s+/).filter(Boolean), course = cs.value, n = 0;
    secs.forEach(function (s) {{
      var shown = 0;
      [].forEach.call(s.querySelectorAll(".vid-card"), function (li) {{
        var ok = (!course || s.dataset.course === course) && words.every(function (w) {{ return li.dataset.words.indexOf(w) >= 0; }});
        li.hidden = !ok; if (ok) shown++;
      }});
      s.hidden = shown === 0; n += shown;
    }});
    count.textContent = n + (n === 1 ? " video" : " videos");
    empty.hidden = n > 0;
  }}
  qs.addEventListener("input", apply);
  cs.addEventListener("change", function () {{
    var u = new URL(location.href);
    if (cs.value) u.searchParams.set("course", cs.value); else u.searchParams.delete("course");
    history.replaceState(null, "", u); apply();
  }});
  document.addEventListener("click", function (ev) {{
    var b = ev.target.closest("[data-play]"); if (!b) return;
    var v = document.createElement("video");
    v.controls = true; v.playsInline = true; v.preload = "auto"; v.src = b.dataset.src;
    var t = document.createElement("track");
    t.kind = "captions"; t.srclang = "en"; t.label = "English"; t.src = b.dataset.vtt;
    v.appendChild(t);
    var img = b.querySelector("img"); if (img) v.poster = img.src;
    b.replaceWith(v); v.play();
  }});
  apply();
}})();
</script>"""
    return page(cfg, "Video library", body, up, "courses", description="Narrated lesson overviews from Outfall Academy, with captions and sources.")
