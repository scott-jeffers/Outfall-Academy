# Client intake: interview to program

1. **Prepare.** `outfall new-client <id>` creates `clients/<id>/intake.yaml` and a draft manifest.
   Run `outfall credentials <STATE>`, find the client's permit and design manual, and check whether
   a region layer already exists. Use [templates/interview-guide.md](../templates/interview-guide.md).
2. **Interview.** 60 to 90 minutes with the stormwater manager and the leads for inspection, plan
   review and field operations. Fill `intake.yaml` as you go: permit, documents, one entry per
   role with headcount and credentials, priorities in the client's words, delivery needs, and open
   questions.
3. **Draft the program.** In `manifest.yaml`, choose layers and build one track per role. Start
   from the client's permit requirements (the `permit_requirements` field on modules helps) and
   their stated priorities.
4. **Write the municipal layer.** Register the client's documents in
   `content/municipality/<id>/sources.yaml`, add municipal modules, overlays and variables
   (contacts, phone lines, office names).
5. **Build and send for review.** `outfall build clients/<id>`; send the client `matrix.md`,
   `citations.md` and the review site. Their reviewer marks up content; we revise through pull
   requests.
6. **Pilot.** Run one track with a small group in Moodle, collect feedback, fix.
7. **Sign off and pin.** Tag the content (`git tag <id>-v1`), set `content_ref`, and deliver.
8. **Refresh.** Re-check at each permit reissuance, manual revision, or annual report cycle;
   `outfall validate` warns before sources expire.

## Example: Shelby County, Tennessee

`clients/shelby-county-tn/` is an example drafted from public sources before an interview. Its
`intake.yaml` lists the open questions to resolve with the County, and its municipal layer uses
placeholder variables marked "confirm at intake".

## The client's home page (optional)

A client program's home page uses the Learn with Rainy look. `branding.page` in the manifest can
name a `page.yaml` beside it (schema: `schemas/client-page.schema.json`) that layers a theme on top:
a palette from the client's own landscape, a plain-text wordmark (never the client's seal or logo
unless they approve co-branding), a hero, a map, a few local facts, a "know your ground" drawing,
local history and a card saying where the local manual applies. Every fact carries `cites`, which
point at a registered content source or at one listed in the page's own `sources`; `outfall
validate` rejects unknown citations and any drawing that is not plain SVG shapes and text. See
`clients/shelby-county-tn/page.yaml` for a full example. Without a page file, the home page shows
the program's tracks in the standard look.
