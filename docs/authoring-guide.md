# Authoring guide

## Start a module

Copy `templates/module-skeleton/` to `content/<layer>/modules/<module-id>/`. Module ids are
lowercase words joined by dashes and must be unique across all layers.

```
modules/<module-id>/
  module.yaml          title, summary, audiences, objectives, ordered lesson ids, version, review
  lessons/01-<id>.md   one file per lesson; the number only sorts files, order comes from module.yaml
  quiz.yaml            optional
```

## Register sources first

Every lesson and quiz question cites a source registered in some layer's `sources.yaml`:

```yaml
- id: tns000000-2022
  title: "General NPDES Permit for Discharges from Small MS4s, Permit No. TNS000000"
  short: "TN Small MS4 GP (TNS000000)"     # shown in citations
  publisher: TDEC Division of Water Resources
  kind: permit                              # statute | regulation | permit | manual | guidance | ...
  edition: "Issued 2022-08-01"
  effective: 2022-09-01
  expires: 2027-08-31
  url: https://...
  license: Public record; quote with attribution
```

Put the source in the most general layer that uses it. Record the reuse terms in `license`. For
documents we do not have rights to, teach in our own words and quote only short passages.

## Write a lesson

```markdown
---
id: training-and-credentials
title: Training deadlines and staff credentials
minutes: 12
sources:
  - id: tns000000-2022
    section: "4.2.6.1"      # the exact section taught
    pages: "46"             # the document's own page numbers
    note: optional context
---
Lesson text in Markdown. Tables, block quotes and fenced code are supported.
```

Guidelines:

- **Cite precisely.** Section and page, every time. This is what makes revisions cheap.
- **Teach the rule, then the field habit.** Say what the document requires, then what the learner
  does differently on the job. Block quotes (`> **Field tip:** ...`) work well for the second part.
- **Keep lessons short:** 5 to 15 minutes. Split longer topics.
- **Use variables for client details:** `{{ vars.report_line }}`. Give defaults in `layer.yaml`
  and client values in the manifest. Never hard-code a phone number in a shared layer.
- **Say what is pending.** If a value must be confirmed with a client, say "confirm at intake" in
  the variable, not in prose that might survive into a final version.
- **Naming:** "SWMM" means EPA's Storm Water Management Model. Call the Memphis/Shelby County
  manual "the Shelby manual". The validator enforces this.

## Write a quiz

```yaml
passing_score: 80
questions:
  - id: new-employee-deadline
    type: single                 # single | multiple | true_false
    prompt: How soon must a new employee be trained?
    choices:
      - Within 30 days
      - Within six months
    answer: 1                    # index; a list for multiple; true/false for true_false
    explanation: Why, in one or two sentences.
    source: {id: tns000000-2022, section: "4.2.6.1", pages: "46"}
```

Prefer block-style choice lists. In a `[flow, list]`, quote any choice containing a comma or it
will be split in two; the validator catches the usual cases.

Aim for four to seven questions that test decisions a learner will actually make, not trivia.

## Customize with an overlay

To change a module from a lower layer for one state, region or client, add
`content/<layer>/overlays/<target-module-id>/overlay.yaml`:

```yaml
target: construction-site-stormwater-inspection
reason: Why this layer needs a different version.
add_objectives: ["..."]
insert_lessons:
  - {lesson: tennessee-inspection-rules, after: inspecting-an-active-site}
replace_lessons: {old-lesson-id: new-lesson-id}
remove_lessons: [lesson-id]
quiz: quiz.yaml          # extra questions appended to the module quiz
```

Overlay lessons go in `overlays/<target>/lessons/`.

## Review workflow

1. Author on a branch; set `review.status: draft`. (A generated placeholder starts as `stub`; see
   [the certification program](certification-program.md) for turning one into a course.)
2. `outfall validate` and `pytest` must pass (CI runs both).
3. Open a pull request. The reviewer checks every claim against the cited section.
4. Set `review.status: approved`, `reviewed_by`, `last_reviewed`, and bump `version`.
5. When a source changes, run `outfall impact <source-id> --section <n>` and update what it lists.
