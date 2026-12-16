# Narrated lesson videos

Each lesson can have a short narrated overview: about two minutes of slides with a voice, captions
and a transcript. The lesson text stays the lesson. The video is a summary for people who would
rather listen, or who are on a phone in the field.

## Writing a script

A script sits next to the lesson it summarizes, named after the lesson id:

```
content/<layer>/modules/<module>/videos/<lesson-id>.yaml
```

```yaml
lesson: controls-and-deadlines
voice: af_heart
review:
  status: draft
scenes:
  - heading: Perimeter controls                 # shown on the slide, 60 characters at most
    image: silt-fence-installation              # an image-library picture, used as it is...
    cite: {id: epa-cgp-2022-text, section: "Part 2.2.3", pages: "13"}
    say:
      - Perimeter controls, such as silt fence or compost filter socks, go downslope of disturbed areas.
  - heading: The inspector's habit
    points:                                     # ...or up to five key points instead of a picture
      - Is the control there?
      - Is it installed correctly?
      - Is it working?
    cite: {id: epa-cgp-2022-text, section: "Part 5.1", pages: "36"}
    say:                                        # one line per point: each point appears as it is read
      - For every control, ask three questions. First, is it there?
      - Second, is it installed correctly?
      - And third, is it working?
```

Rules, checked by `outfall validate`:

- Every line restates the lesson. A script adds no facts the lesson doesn't have.
- Each scene cites one of the **lesson's own sources**, with the section and page of what that scene says.
- A picture must be in the image library and list the module in its `modules`, the same rule as
  lesson figures. Videos never use new or edited art.
- Aim for 250 to 320 words, which is about two minutes.
- Write numbers and units the way they should be read. The voice spells out acronyms listed in
  `SAY` in `outfall/video.py` (EPA, CGP, SWPPP and so on); captions keep the written form. Add to
  `SAY` when a new acronym is read as a word.

## Rendering

```bash
sudo apt-get install ffmpeg            # once
npm ci --prefix tools/video            # Kokoro-82M voice and Playwright (slides)
outfall video --lesson controls-and-deadlines --out dist/videos
outfall video --module epa-cgp-inspector-prep --out dist/videos
outfall pages --out _site --media dist/videos     # lessons with a current video get a player
```

Each script makes three files named `<module>--<lesson>-<hash>`: an `.mp4` (1080p, about 2 to 5
MB), a `.vtt` caption file and a `.jpg` poster. The hash covers the script, the lesson and course
titles, the pictures and the renderer, so any change gives a new name. The site only shows a video
whose current file exists, never a stale one. `--motion` adds a slow push-in to each scene but makes
files about three times larger. After changing how slides look or sound in `outfall/video.py`, bump
`RENDERER_VERSION` so every video is rendered again.

The voice is [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) (Apache 2.0) with its
"Heart" voice, run on the CPU through `kokoro-js`. It is the same model, voice and loudness
clean-up as the YugeWeather forecast voice. A two-minute video takes about a minute on four cores.

## Module overviews

A script with `scope: module` is a narrated overview of a whole module instead of one lesson. It is
named after, and shown on, the module's **first** lesson, and its scenes may cite any source that
any of the module's lessons cite. The title card reads "Module overview" and the lesson card says
"Watch the N-minute module overview". The Shelby manual modules use these.

## Video library

`outfall pages --media` also writes `/videos/`, a library of every current lesson video grouped by
course, with search and a course filter. Each poster turns into the player in place, and links to
its lesson for the transcript and sources. The footer links to it, and site search lists each video.

## Client module pages

`outfall pages --media DIR` also gives each client review site's module player the video of any
lesson it teaches (client modules included, such as the Shelby County orientation): the player shows
the same "Watch the overview" card with a transcript and sources, and the files come from the
site's `media/videos/`. LMS exports (`outfall build`) carry no videos.

## Publishing

On every push to `main` that touches scripts, lessons, images or the renderer, the **Course videos**
workflow renders only what's missing and uploads it to the GitHub release `course-videos`. It also
deletes files that no script needs any more. When it finishes, the **Pages** workflow downloads
the release and builds the site with `--media`, so the videos are served from the site itself at
`/media/videos/`.

To serve the MP4s from somewhere else later, such as a Cloudflare R2 bucket, set `video_base` in
`site.yaml` to that address and copy the MP4s there. Captions and posters stay on the site.
Client builds (SCORM, cmi5, review sites) don't include videos yet.
