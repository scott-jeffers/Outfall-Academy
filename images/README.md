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

## Thumbnails

Every photo has a 480 px thumbnail in `images/thumbs/<id>.jpg`, used on gallery cards and course pages.
After adding or replacing a photo, run `outfall thumbs` (needs Pillow: `pip install pillow`).
`outfall validate` fails when a photo has no thumbnail.

## Placing an image in a lesson

Put a figure block in the lesson's markdown where the image should appear:

```markdown
!!! figure "concrete-washout-area-illinois"
    Caption written for this lesson. Leave the indented line out to use the library caption.
```

- Figures are numbered in order (Fig. 1, Fig. 2), so the text can point to them. Mention every figure in the text near it.
- The image's `modules` list must include the lesson's course, or `outfall validate` fails.
- A caption that states a fact needs the same support as the lesson text: the lesson's sources must cover it.
- Keep it to about one figure per 400 words.
- The build adds an Enlarge button and a full-screen viewer, shows the course's figures under "In pictures"
  on the course page, lists the lesson under "Used in" on the image's page, and copies the image files into
  client sites and SCORM/cmi5 packages.

## Photos on a client page

A client's `page.yaml` can show up to four library photos under "Know your ground" or the history
timeline:

```yaml
history:
  photos:
    - image: memphis-flood-gauge-2011
      caption: The river gauge at Beale Street, May 14, 2011   # optional; defaults to the image title
```

Only finished photos are allowed (no diagrams or stubs). The build copies the files into the client
site's `images/` folder, and each credit links to the image's page on outfallacademy.org.
