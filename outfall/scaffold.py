"""Generate placeholder ("stub") content for the certification program from Stormwater Atlas data.

`outfall scaffold-credentials` reads data/stormwater-atlas/requirements.json and writes:

- catalog/credentials/<program-id>.yaml   one record per credential the Atlas lists, with the
                                          Atlas facts filled in and our own fields left blank
- content/national/                       a layer of exam-prep module stubs for national credentials
- content/state/<xx>/                     for every state without a layer yet: a credential
                                          requirements module stub, plus exam-prep stubs for that
                                          state's own credentials

It never overwrites a file. Re-running it after an Atlas refresh only adds what is new: new
credential records, new modules and new sources (appended to an existing sources.yaml).
A state layer that already exists keeps its hand-written modules; only prep stubs for credentials
no module in that layer prepares for are added.

Every generated module has review.status "stub". `outfall validate` counts stubs, and a client
manifest that uses a stub module fails to build, so a placeholder can never reach a learner.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .model import REPO_ROOT, Library, read_yaml, rel

PLACEHOLDER_MARK = "<!-- placeholder"
ATLAS_SOURCE = "stormwater-atlas-training"

STATE_NAMES = {
    "AK": "Alaska", "AL": "Alabama", "AR": "Arkansas", "AZ": "Arizona", "CA": "California",
    "CO": "Colorado", "CT": "Connecticut", "DC": "District of Columbia", "DE": "Delaware",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "IA": "Iowa", "ID": "Idaho", "IL": "Illinois",
    "IN": "Indiana", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "MA": "Massachusetts",
    "MD": "Maryland", "ME": "Maine", "MI": "Michigan", "MN": "Minnesota", "MO": "Missouri",
    "MS": "Mississippi", "MT": "Montana", "NC": "North Carolina", "ND": "North Dakota",
    "NE": "Nebraska", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NV": "Nevada",
    "NY": "New York", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
    "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee",
    "TX": "Texas", "UT": "Utah", "VA": "Virginia", "VT": "Vermont", "WA": "Washington",
    "WI": "Wisconsin", "WV": "West Virginia", "WY": "Wyoming",
}

# Atlas role -> (lesson id, lesson title, module audiences it implies)
ROLES = {
    "construction_inspector": ("construction-site-inspectors", "Construction site inspectors",
                               ["inspector", "contractor"]),
    "swppp_preparer": ("swppp-preparers", "SWPPP preparers", ["contractor", "engineer"]),
    "site_responsible_person": ("responsible-person-on-site", "The responsible person on site",
                                ["contractor"]),
    "program_staff": ("agency-program-staff", "Agency program staff", ["municipal_staff"]),
    "post_construction_inspector": ("post-construction-inspectors", "Post-construction inspectors",
                                    ["inspector", "field_crew"]),
}

PREP_LESSONS = [
    ("about-the-credential", "About the credential",
     ["Who issues it, and which states and roles accept or require it (see the Atlas notes below).",
      "Eligibility: education, experience and any prerequisite courses.",
      "Cost, how to apply, and how long it takes.",
      "Renewal period and continuing-education requirements."]),
    ("exam-content-outline", "What the exam covers",
     ["The issuer's current body of knowledge or exam outline, domain by domain, with weights.",
      "Exam format: number of questions, time allowed, passing score, open or closed book, proctoring.",
      "Split this lesson into one lesson per domain once the outline is confirmed."]),
    ("study-plan-and-practice", "Study plan and practice",
     ["A study plan mapped to the exam domains, pointing to the Outfall Academy modules that teach each one.",
      "Practice questions (add a quiz.yaml; every question cites its source).",
      "What to bring and expect on exam day."]),
]


def _dump(data) -> str:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100, default_flow_style=False)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _safe(text: str | None) -> str:
    """Text for a Markdown body: no stray HTML comment closers."""
    return (text or "").replace("-->", "-- >").strip()


def _source_kind(label: str, url: str) -> str:
    low = f"{label} {url}".lower()
    if re.search(r"\bcode of|statute|§|\bact\b", low):
        return "statute"
    if re.search(r"\b\d+vac|\bcomar\b|\bhar\b|\brule\b|\bregulation|admin", low):
        return "regulation"
    if re.search(r"permit|\bcgp\b|\bgp\b|general permit|npdes|\bms4\b", low):
        return "permit"
    if "training" in low or "course" in low:
        return "course"
    return "web_page"


@dataclass
class Plan:
    """Files to write, as path -> text, and sources to append to existing sources.yaml files."""

    root: Path
    files: dict[Path, str] = field(default_factory=dict)
    append_sources: dict[Path, list[dict]] = field(default_factory=dict)
    skipped: list[str] = field(default_factory=list)

    def add(self, path: Path, text: str):
        if path.exists():
            self.skipped.append(rel(path))
        else:
            self.files[path] = text


def _lesson(lid: str, title: str, sources: list[dict], body: str, minutes: int = 10) -> str:
    fm = _dump({"id": lid, "title": title, "minutes": minutes, "sources": sources}).rstrip()
    # The minutes value is a guess until the lesson is written.
    fm = fm.replace(f"minutes: {minutes}", f"minutes: {minutes}  # estimate; update when written", 1)
    return f"---\n{fm}\n---\n{body.rstrip()}\n"


def _placeholder_body(heading: str, cover: list[str], notes: list[str]) -> str:
    lines = [
        f"{PLACEHOLDER_MARK}: generated by `outfall scaffold-credentials`. Write the lesson, delete this",
        "     comment and the author notes, then set the module's review.status to draft. -->",
        "",
        f"## {heading}",
        "",
        "**Placeholder.** This lesson has not been written yet.",
        "",
        "### To cover",
        "",
        *[f"- [ ] {c}" for c in cover],
    ]
    if notes:
        lines += ["", "### Author notes (delete before review)", "", *notes]
    return "\n".join(lines) + "\n"


def _module_yaml(mid: str, title: str, summary: str, audiences: list[str], objectives: list[str],
                 lessons: list[str], prepares_for: list[str] | None = None, note: str = "") -> str:
    data = {
        "id": mid,
        "title": title,
        "summary": summary,
        "audiences": audiences,
    }
    if prepares_for:
        data["prepares_for"] = prepares_for
    data |= {
        "objectives": objectives,
        "lessons": lessons,
        "version": "0.0.0",
        "review": {"status": "stub", "reviewed_by": None, "last_reviewed": None,
                   "notes": note or "Placeholder generated from Stormwater Atlas data; not written yet."},
    }
    return _dump(data)


def _atlas_notes_for_program(p: dict, accepted: list[dict], local: list[dict]) -> list[str]:
    notes = [f"- Issuer: {p.get('provider') or 'unknown'} <{p.get('url')}>",
             f"- Atlas id `{p['id']}`, scope {p.get('scope')}, kind {p.get('kind')}"
             + (f", phase {p['phase']}" if p.get("phase") else "")]
    if accepted:
        notes.append("- Named in these state rules (Stormwater Atlas):")
        for a in accepted:
            notes.append(f"  - {a['state']} ({ROLES.get(a['role'], (a['role'], a['role']))[1].lower()}): {_safe(a['rule'])}")
    if local:
        notes.append("- Named in these local rules:")
        for lr in local:
            notes.append(f"  - {lr['jurisdiction']}, {lr['state']}: {_safe(lr['rule'])}")
    notes.append("- Verify everything against the issuer's current pages before writing.")
    return notes


def _program_uses(data: dict) -> tuple[dict[str, list[dict]], dict[str, list[dict]]]:
    accepted: dict[str, list[dict]] = {}
    local: dict[str, list[dict]] = {}
    for s in data["states"]:
        for r in s["roles"]:
            for pid in r.get("programs", []):
                accepted.setdefault(pid, []).append({"state": s["state"], "role": r["role"], "rule": r["rule"]})
    for lr in data.get("local", []):
        for pid in lr.get("programs", []):
            local.setdefault(pid, []).append(lr)
    return accepted, local


def _catalog_record(p: dict, accepted: list[dict], local: list[dict], prep_modules: list[str]) -> str:
    rec = {
        "id": p["id"],
        "name": p["name"],
        "status": "stub",
        "atlas": {
            "provider": p.get("provider"),
            "url": p.get("url"),
            "scope": p.get("scope"),
            "kind": p.get("kind"),
            "phase": p.get("phase"),
            "required_or_accepted_in": [{"state": a["state"], "role": a["role"]} for a in accepted],
            "local_rules": [{"jurisdiction": lr["jurisdiction"], "state": lr["state"], "role": lr["role"]}
                            for lr in local],
        },
        "eligibility": None,
        "exam": {
            "format": None,
            "questions": None,
            "minutes": None,
            "passing_score": None,
            "open_book": None,
            "proctoring": None,
            "body_of_knowledge": [],
        },
        "cost": None,
        "renewal": {"period_years": None, "continuing_education": None},
        "reciprocity": None,
        "prep_modules": prep_modules,
        "last_verified": None,
        "notes": None,
    }
    head = ("# Credential record. The atlas block comes from Stormwater Atlas (CC BY 4.0); every other\n"
            "# field is ours to fill in from the issuer's current pages. Set status to verified, and\n"
            "# last_verified to the date, once the blanks are filled and checked.\n")
    return head + _dump(rec)


def _existing_prep_modules(lib: Library) -> dict[str, list[str]]:
    """Credential id -> existing exam-prep modules (ids ending in -prep) that prepare for it."""
    out: dict[str, list[str]] = {}
    for m in lib.modules().values():
        if m.id.endswith("-prep"):
            for cid in m.meta.get("prepares_for", []):
                out.setdefault(cid, []).append(m.id)
    return out


def _existing_prepares_for(lib: Library) -> dict[str, set[str]]:
    """Layer id -> credential ids its modules already prepare for."""
    out: dict[str, set[str]] = {}
    for lid, layer in lib.layers.items():
        for m in layer.modules.values():
            out.setdefault(lid, set()).update(m.meta.get("prepares_for", []))
    return out


def _prep_module(plan: Plan, layer_dir: Path, p: dict, accepted: list[dict], local: list[dict],
                 source_id: str) -> str:
    mid = f"{p['id']}-prep"
    mdir = layer_dir / "modules" / mid
    phase_post = p.get("phase") == "post_construction"
    audiences = ["inspector", "field_crew"] if phase_post else ["inspector", "contractor"]
    if p["id"] == "arcsa-inspector":
        audiences = ["inspector"]
    if mdir.exists():
        plan.skipped.append(rel(mdir))
        return mid
    notes = _atlas_notes_for_program(p, accepted, local)
    lesson_ids = []
    for i, (lid, title, cover) in enumerate(PREP_LESSONS, 1):
        lesson_ids.append(lid)
        sources = [{"id": source_id}]
        if lid == "about-the-credential":
            sources.append({"id": ATLAS_SOURCE, "note": f"program {p['id']}"})
        body = _placeholder_body(title, cover, notes if lid == "about-the-credential" else [])
        plan.add(mdir / "lessons" / f"{i:02d}-{lid}.md", _lesson(lid, title, sources, body))
    plan.add(mdir / "module.yaml", _module_yaml(
        mid,
        f"{p['name']}: exam prep",
        f"Preparation for {p['name']}, issued by {p.get('provider') or 'its issuing body'}. Placeholder: "
        "the exam outline, study plan and practice questions are still to be written.",
        audiences,
        [f"Explain who issues {p['name']}, who needs it and how to qualify.",
         "Placeholder: add one objective per exam domain once the outline is confirmed."],
        lesson_ids,
        prepares_for=[p["id"]],
        note="Placeholder generated from Stormwater Atlas data. Outfall Academy prepares learners; "
             "the credential is issued by its own program.",
    ))
    return mid


def _program_source(p: dict) -> dict:
    return {
        "id": f"{p['id']}-program",
        "title": f"{p['name']}: program page",
        "short": p["name"],
        "publisher": p.get("provider") or "Unknown",
        "kind": "course" if p.get("kind") in ("state", "university", "federal", "local") else "web_page",
        "url": p["url"],
        "retrieved": "2026-12-15",
        "notes": "URL from Stormwater Atlas training data; confirm it is the issuer's current page.",
    }


def _state_sources(s: dict, pc_note: dict | None) -> tuple[list[dict], dict[str, str]]:
    """Sources for a state's credential module, and a map from (role or 'permit'/'pc') to source id."""
    st = s["state"].lower()
    sources: list[dict] = []
    by_url: dict[str, str] = {}
    ids: dict[str, str] = {}

    def add(key: str, sid: str, title: str, url: str, kind: str):
        if url in by_url:
            ids[key] = by_url[url]
            return
        sources.append({
            "id": sid, "title": title,
            "publisher": f"State of {STATE_NAMES.get(s['state'], s['state'])}" if s["state"] != "DC"
            else "District of Columbia",
            "kind": kind, "url": url, "retrieved": "2026-12-15",
            "notes": f"Cited by Stormwater Atlas (checked {s.get('checked')}); confirm the current version "
                     "and fill in publisher, edition and dates.",
        })
        by_url[url] = sid
        ids[key] = sid

    add("permit", f"{st}-construction-permit", s["permit"]["name"], s["permit"]["url"],
        _source_kind(s["permit"]["name"], s["permit"]["url"]))
    for r in s["roles"]:
        lid = ROLES[r["role"]][0]
        add(r["role"], f"{st}-{lid}-rule", r["source"]["label"], r["source"]["url"],
            _source_kind(r["source"]["label"], r["source"]["url"]))
    if pc_note and pc_note.get("source"):
        add("pc", f"{st}-post-construction-rule", pc_note["source"]["label"], pc_note["source"]["url"],
            _source_kind(pc_note["source"]["label"], pc_note["source"]["url"]))
    return sources, ids


def _state_module(plan: Plan, layer_dir: Path, s: dict, data: dict, pc_note: dict | None,
                  ids: dict[str, str], progs: dict[str, dict]) -> None:
    st = s["state"]
    name = STATE_NAMES.get(st, st)
    mid = f"{st.lower()}-stormwater-credentials"
    mdir = layer_dir / "modules" / mid
    if mdir.exists():
        plan.skipped.append(rel(mdir))
        return
    status_text = data["statuses"].get(s["status"], s["status"])
    lessons: list[str] = []
    audiences: list[str] = ["municipal_staff"]

    overview_notes = [
        f"- Atlas status: **{s['status']}**. {status_text}",
        f"- Headline: {_safe(s['headline'])}",
        f"- Permit: {s['permit']['name']} <{s['permit']['url']}>",
        f"- Checked by Stormwater Atlas: {s.get('checked')}",
    ]
    if s.get("notes"):
        overview_notes.append(f"- Atlas note: {_safe(s['notes'])}")
    lessons.append("who-needs-a-credential")
    plan.add(mdir / "lessons" / "01-who-needs-a-credential.md", _lesson(
        "who-needs-a-credential", f"Who needs a stormwater credential in {name}",
        [{"id": ids["permit"]}, {"id": ATLAS_SOURCE, "note": f"{st} entry"}],
        _placeholder_body(
            f"Who needs a stormwater credential in {name}",
            [f"Which roles {name}'s rules cover and which credential or training each needs.",
             "Who issues the permit and when it expires or is next reissued.",
             "Local programs or state DOT rules that add requirements in this state."],
            overview_notes)))

    by_role: dict[str, list[dict]] = {}
    for r in s["roles"]:
        by_role.setdefault(r["role"], []).append(r)
    if pc_note and "post_construction_inspector" not in by_role:
        by_role["post_construction_inspector"] = []

    n = 2
    for role, entries in sorted(by_role.items(), key=lambda kv: list(ROLES).index(kv[0])):
        lid, title, auds = ROLES[role]
        audiences += [a for a in auds if a not in audiences]
        notes: list[str] = []
        cites: list[dict] = []
        for e in entries:
            notes.append(f"- Rule{(' (' + _safe(e['applies_to']) + ')') if e.get('applies_to') else ''}: "
                         f"{_safe(e['rule'])}")
            notes.append(f"- Quote ({e.get('quote_check')} match in source): \"{_safe(e['quote'])}\"")
            notes.append(f"- Source: {e['source']['label']} <{e['source']['url']}>")
            for pid in e.get("programs", []):
                p = progs.get(pid, {"name": pid, "url": ""})
                notes.append(f"- Credential: {p['name']} (`{pid}`) <{p.get('url', '')}>")
            if {"id": ids[role]} not in cites:
                cites.append({"id": ids[role]})
        if not entries and pc_note:
            notes.append(f"- No post-construction credential named. Atlas note: {_safe(pc_note.get('note'))}")
            if pc_note.get("source"):
                notes.append(f"- Source: {pc_note['source']['label']} <{pc_note['source']['url']}>")
                cites.append({"id": ids["pc"]})
        if not cites:
            cites.append({"id": ids["permit"]})
        cites.append({"id": ATLAS_SOURCE, "note": f"{st} entry, {role}"})
        cover = [f"What {name} requires of {title.lower()}, in our own words, citing section and page.",
                 "Which credentials qualify, how to get them and how often they renew.",
                 "A short scenario and quiz questions for this role."]
        lessons.append(lid)
        plan.add(mdir / "lessons" / f"{n:02d}-{lid}.md",
                 _lesson(lid, f"{title} in {name}", cites, _placeholder_body(f"{title} in {name}", cover, notes)))
        n += 1

    plan.add(mdir / "module.yaml", _module_yaml(
        mid,
        f"{name} stormwater credentials",
        f"Who must hold a stormwater credential or training in {name}, for which roles, and how to get it. "
        "Placeholder: lessons are still to be written.",
        audiences,
        [f"Name who must hold a stormwater credential or training in {name}, and for which roles.",
         f"Identify the credentials {name} accepts and where to get them."],
        lessons,
    ))


def _sources_yaml(sources: list[dict]) -> str:
    head = "# Sources for this layer. Generated entries came from Stormwater Atlas; fill in the blanks.\n"
    return head + _dump({"sources": sources})


def plan_scaffold(root: Path = REPO_ROOT) -> Plan:
    data = json.loads((root / "data" / "stormwater-atlas" / "requirements.json").read_text())
    plan = Plan(root=root)
    lib = Library(root)
    known_sources = set(lib.sources())
    prepared = _existing_prepares_for(lib)
    progs = {p["id"]: p for p in data["programs"]}
    accepted, local = _program_uses(data)
    pc_notes = {n["state"]: n for n in data.get("post_construction_no_credential", [])}
    prep_for: dict[str, str] = {}

    def queue_sources(layer_dir: Path, sources: list[dict]):
        new = [s for s in sources if s["id"] not in known_sources]
        known_sources.update(s["id"] for s in new)
        if not new:
            return
        sfile = layer_dir / "sources.yaml"
        if sfile.exists():
            plan.append_sources.setdefault(sfile, []).extend(new)
        elif sfile in plan.files:
            existing = (read_yaml_text(plan.files[sfile]) or {}).get("sources", [])
            plan.files[sfile] = _sources_yaml(existing + new)
        else:
            plan.files[sfile] = _sources_yaml(new)

    # National credentials: one layer of exam-prep stubs.
    nat_dir = root / "content" / "national"
    if not (nat_dir / "layer.yaml").exists():
        plan.files[nat_dir / "layer.yaml"] = _dump({
            "id": "national",
            "name": "National credential prep",
            "kind": "national",
            "description": "Exam preparation for national stormwater credentials (CESSWI, CPESC, CPSWQ, CISEC, "
                           "NGICP, the EPA CGP inspector course and others). Generated as placeholders from "
                           "Stormwater Atlas data; each module is filled in as its exam outline is confirmed.",
            "requires": ["core"],
        })
    for p in data["programs"]:
        if p.get("scope") != "national" or p["id"] in prepared.get("national", set()):
            continue
        src = _program_source(p)
        queue_sources(nat_dir, [src])
        prep_for[p["id"]] = _prep_module(plan, nat_dir, p, accepted.get(p["id"], []), local.get(p["id"], []),
                                         src["id"])

    # States.
    for s in data["states"]:
        st = s["state"].lower()
        layer_dir = root / "content" / "state" / st
        layer_exists = (layer_dir / "layer.yaml").exists()
        if not layer_exists:
            plan.files[layer_dir / "layer.yaml"] = _dump({
                "id": f"state/{st}",
                "name": STATE_NAMES.get(s["state"], s["state"]),
                "kind": "state",
                "description": f"{STATE_NAMES.get(s['state'], s['state'])} permits and stormwater credentials. "
                               "Generated as placeholders from Stormwater Atlas data.",
                "requires": ["core"],
            })
            sources, ids = _state_sources(s, pc_notes.get(s["state"]))
            queue_sources(layer_dir, sources)
            _state_module(plan, layer_dir, s, data, pc_notes.get(s["state"]), ids, progs)
        for p in data["programs"]:
            if p.get("scope") != s["state"] or p.get("kind") == "local":
                continue
            if p["id"] in prepared.get(f"state/{st}", set()):
                continue
            src = _program_source(p)
            queue_sources(layer_dir, [src])
            prep_for[p["id"]] = _prep_module(plan, layer_dir, p, accepted.get(p["id"], []),
                                             local.get(p["id"], []), src["id"])

    # Credential catalog: every Atlas program, including local ones.
    existing_prep = _existing_prep_modules(lib)
    for p in data["programs"]:
        preps = existing_prep.get(p["id"], []) + ([prep_for[p["id"]]] if p["id"] in prep_for else [])
        plan.add(root / "catalog" / "credentials" / f"{p['id']}.yaml",
                 _catalog_record(p, accepted.get(p["id"], []), local.get(p["id"], []), sorted(set(preps))))
    return plan


def read_yaml_text(text: str):
    from .model import yaml_load
    return yaml_load(text)


def write_plan(plan: Plan) -> list[Path]:
    written = []
    for path, text in sorted(plan.files.items()):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        written.append(path)
    for path, sources in plan.append_sources.items():
        text = path.read_text(encoding="utf-8").rstrip("\n") + "\n"
        block = _dump(sources)
        text += "  # Added by outfall scaffold-credentials from Stormwater Atlas data\n"
        text += "".join(f"  {line}\n" if line else "\n" for line in block.splitlines())
        path.write_text(text, encoding="utf-8")
        written.append(path)
    return written


def placeholder_lessons(lessons) -> list:
    return [l for l in lessons if PLACEHOLDER_MARK in l.body]


__all__ = ["plan_scaffold", "write_plan", "PLACEHOLDER_MARK", "placeholder_lessons", "read_yaml"]
