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
