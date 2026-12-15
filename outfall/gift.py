"""Export module quizzes as Moodle GIFT, for a proctored or banked Moodle Quiz.

The SCORM player scores quizzes in the browser, which is fine for practice and completion but
not for assessments that must resist tampering. Importing GIFT into the Moodle question bank lets
a program run the same questions as a server-graded Moodle Quiz.
"""
from __future__ import annotations

SPECIAL = "~=#{}:"


def esc(text: str) -> str:
    out = text.replace("\\", "\\\\")
    for ch in SPECIAL:
        out = out.replace(ch, "\\" + ch)
    return out.replace("\n", " ")


def question_gift(module_id: str, q: dict) -> str:
    cite = q["citation"]["text"]
    feedback = esc(f"{q['explanation']} Source: {cite}.")
    name = esc(f"{module_id}/{q['id']}")
    head = f"::{name}::{esc(q['prompt'])}"
    if q["type"] == "true_false":
        return f"{head} {{{'T' if q['answer'] == [0] else 'F'}#{feedback}#{feedback}}}"
    if q["type"] == "single":
        opts = " ".join(("=" if i in q["answer"] else "~") + esc(c) for i, c in enumerate(q["choices"]))
        return f"{head} {{{opts} ####{feedback}}}"
    right = len(q["answer"])
    wrong = len(q["choices"]) - right
    parts = []
    for i, c in enumerate(q["choices"]):
        if i in q["answer"]:
            parts.append(f"~%{_pct(100, right)}%{esc(c)}")
        else:
            parts.append(f"~%-{_pct(100, wrong) if wrong else 100}%{esc(c)}")
    return f"{head} {{{' '.join(parts)} ####{feedback}}}"


def _pct(total: int, n: int) -> str:
    """Moodle accepts only certain percentages; these cover 1 to 5 options."""
    table = {1: "100", 2: "50", 3: "33.33333", 4: "25", 5: "20"}
    return table.get(n, f"{total / n:.5f}")


def module_gift(mod: dict) -> str:
    if not mod.get("quiz"):
        return ""
    lines = [f"// {mod['title']} (module {mod['id']} v{mod['version']}); passing score {mod['quiz']['passing_score']}%",
             f"$CATEGORY: $course$/Outfall Academy/{mod['id']}", ""]
    for q in mod["quiz"]["questions"]:
        lines.append(question_gift(mod["id"], q))
        lines.append("")
    return "\n".join(lines)
