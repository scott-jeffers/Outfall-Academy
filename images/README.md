# Image library

One metadata record per image: `images/<id>.yaml` describes `images/<id>.<svg|jpg|png>`.
The schema is `schemas/image.schema.json`; `outfall validate` checks every record, and
`outfall pages` builds the gallery at `/images/`. Where an image goes in a lesson is decided later
(`modules` only says which modules it suits).

## Diagrams (ours)

- Drawn in code in `outfall/diagrams.py`, in the Learn with Rainy style. Run `outfall diagrams` to
  redraw them after an edit; a test fails if a committed SVG is stale.
- Every fact a diagram shows must be in its `cites` (registered sources, with section and pages).
  `outfall impact <source>` lists diagrams too, so a new permit or manual edition flags them.
- License: CC BY-NC 4.0, like the rest of the course content.

## Photos (theirs)

- Real photos only. No AI-generated photorealistic images, because a made-up "field" photo could
  mislead inspection training.
- Allowed: U.S. federal government work (public domain), CC0 or public-domain dedications, CC BY and
  CC BY-SA. Not allowed: NC (non-commercial) or ND (no derivatives) licenses.
- Record the source page, author, date, license and how the license was checked
  (`source.license_check`). Show the `credit` line wherever the photo is used.
- **Check who actually took a photo on a federal site or labeled "EPA" on Wikimedia.** Federal
  fact sheets often reuse photos from states, counties and companies. Example: two Commons files
  labeled public-domain EPA (`Silt_fence_&_chain_link_support.png`, `Static_slicing_machine.png`)
  come from EPA's silt fence fact sheet, whose photo credits name Fairfax County and a private
  contractor. Those are not public domain and are not in this library.
- Resize to 1280 px wide or less (limit 600 KB) and say so in `changes`.
