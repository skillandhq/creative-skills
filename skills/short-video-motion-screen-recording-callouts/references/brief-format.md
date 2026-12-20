# Brief format

`brief.json` is UTF-8 JSON. Paths are relative to the brief's folder or absolute. Times are seconds in the recording (not in the finished video). Boxes are `[x, y, w, h]` in recording pixels, read from the `--inspect` grid. `render.py` reports every problem at once, with the field name, in English and Chinese.

## Example

```json
{
  "recording": "ferncount-demo.mp4",
  "product_name": "Ferncount",
  "guide_title": "Set up a watering reminder",
  "doc_version": "Ferncount 3.2",
  "lang": "en",
  "preset": "studio-spotlight",
  "seed": 1,
  "canvas": ["16x9", "9x16"],
  "steps": [
    {"title": "Open Plants", "detail": "In the left sidebar.", "t_click": 1.4, "target": [24, 568, 392, 80]},
    {"title": "Set watering every 7 days", "kind": "type", "t_click": 5.4, "t_result": 6.0, "target": [1400, 600, 168, 88]},
    {"title": "Open search", "kind": "shortcut", "keys": ["Ctrl", "K"], "t_click": 6.4, "target": [560, 123, 800, 53]},
    {"title": "Drag the note into Archive", "kind": "drag", "from": [320, 400, 693, 85], "t_click": 8.3, "t_result": 9.8,
     "target": [1493, 693, 373, 160], "tip": "Archived notes stay searchable."}
  ],
  "masks": [
    {"label": "Sync key", "category": "token", "mode": "solid", "box": [2064, 196, 580, 68], "confirmed": true},
    {"label": "Message notification", "mode": "mosaic", "start": 8.4, "end": 10.6, "box": [2132, 1448, 712, 208], "confirmed": true},
    {"label": "Email while typing", "mode": "mosaic", "start": 9.9, "end": 11.2,
     "keyframes": [{"t": 9.9, "box": [1400, 1032, 300, 88]}, {"t": 11.2, "box": [1400, 1032, 720, 88]}], "confirmed": true}
  ],
  "privacy_review": {"frames_inspected": 17, "user_answered": true},
  "captions": {"mode": "script", "script": [{"start": 0.15, "text": "Open Plants from the sidebar."}, {"step": 2, "text": "Set watering to every seven days."}]}
}
```

## Top level

| Field | Default | Meaning |
|---|---|---|
| `recording` | required | The user's screen recording. Any format FFmpeg reads; rotation metadata is applied. |
| `guide_title` | required | One line naming the task. Shown in the header, recap, cards and `help.md`; also names the files. |
| `product_name`, `doc_version` | empty | Shown in the header, title block and cards when given. Never invent a version. |
| `lang` | `en` | `en`, `zh`, `ja` or `ko`: captions, step texts and the words drawn on screen. |
| `preset` | `studio-spotlight` | `studio-spotlight`, `blueprint-annotator` or `marker-coach` (`references/styles.md`). |
| `variant` | `auto` | `A`, `B` (and `C` for Studio Spotlight). `auto` lets `seed` choose; Studio Spotlight uses `C` when the recording is too small to zoom. |
| `palette` | `auto` | `main`, `r1` or `r2`; `auto` follows `seed`. |
| `seed` | 1 | Integer. Same seed, same choices. |
| `canvas` | both | `["16x9"]`, `["9x16"]`, `["16x9", "9x16"]` or `"both"`. Cards are always 1920×1080. |
| `agenda` | auto | `true` adds a 2 s list of steps before the recording; `false` leaves it out. When left out, only Studio Spotlight variant B has it. |
| `recap` | `true` | 2.5 s summary after the recording. |
| `steps_confirmed` | `false` | Must be `true` when any step has `"source": "agent_confirmed"`, after the user approved the step table. |
| `brand_profile` | none | `{"accent": "#1A7F5A", "logo": "logo.png"}` or the path of a JSON file with those keys. The accent keeps its hue; only its lightness changes when contrast is too low (noted in `delivery-notes.md`). Logo: PNG, SVG, JPEG or WebP. |
| `recording_info` | none | Only for `--plan` without FFprobe: `{"width": 1920, "height": 1080, "duration": 12.0}`. |

## Steps (at most 9 per video)

| Field | Default | Meaning |
|---|---|---|
| `title` | required | Short imperative, as the user would say it: "Turn on reminders". Keep under about 40 characters (20 for zh/ja). |
| `detail` | empty | One short line under the title (where to find it, what to type). |
| `t_click` | required | When the click, key press or drag happens: the last frame before the screen reacts, while the control is still visible (the spotlight and click mark land here). For a drag, when the item is picked up. Steps must be in time order. |
| `t_result` | `t_click + 0.4` | The first frame that shows the result (dialog open or closed, typing finished, page loaded, item dropped). The tick lands on this frame. |
| `t_start` | auto | When this step's caption starts; default 1.5 s before the click, after the previous result. |
| `target` | required | The control or area that matters, a little larger than the control itself. |
| `kind` | `click` | `click`, `type` (blinking caret), `shortcut` (keycaps, needs `keys`), `drag` (needs `from`), `scroll`. |
| `keys` | none | For shortcuts, e.g. `["Ctrl", "K"]` or `["⌘", "K"]`. |
| `from` | none | For drags: the box where the drag starts; `target` is where it ends. The camera keeps both in view for the whole drag (a drag across the screen stays wide), and a dashed path runs from `from` to `target` between `t_click` and `t_result`. |
| `label` | kind word | Overrides the small label at the leader line ("Click", "Type"…). |
| `tip` | empty | One extra sentence for `help.md`. |
| `source` | `user` | `user` when the user gave the time and box; `agent_confirmed` when you read them from frames. |

## Masks

Masks are applied to the recording before zooming, so they hold at every zoom level and in every card. Only masks with `"confirmed": true` are applied; the others are listed as not applied in `delivery-notes.md` and on the mask preview.

| Field | Default | Meaning |
|---|---|---|
| `label` | "Mask N" | What it hides, in the user's words ("Account email"). |
| `mode` | `mosaic` | `mosaic` (16 px blocks) or `solid` (the style's dark colour). Use `solid` for keys, tokens and passwords. |
| `box` | – | Fixed box for the whole time range. |
| `keyframes` | – | For moving or growing items: `[{"t": 3.0, "box": [...]}, {"t": 4.0, "box": [...]}]`; the box moves linearly between keyframes and its size is the larger of the two. |
| `start`, `end` | 0, end of recording | Time range in the recording. Pad by about 0.1 s on each side. |
| `category` | empty | Optional note: `email`, `name`, `token`, `notification`, `tab`, `path`, `face`, `other`. |
| `confirmed` | `false` | `true` only after the user agreed to hide it. |

`privacy_review` is required by `--render`: `{"frames_inspected": N, "user_answered": true}` where N is how many frames you actually looked at, counting each recording moment once (frames on contact sheets and from a second `--inspect` pass count; the same moment seen twice does not). It is reported in `delivery-notes.md` as given; the renderer cannot verify it.

## Captions

| `mode` | Uses |
|---|---|
| `titles` (default) | Each step's title (and detail), from its `t_start` until the next step. |
| `script` | `script`: a list of `{"start": s, "text": "..."}` or `{"step": n, "text": "..."}` (starts with that step); optional `end`. Text is kept verbatim and only split into lines and cues. |
| `srt` | `srt`: path of an SRT file timed to the recording. Lines that already fit are kept. |
| `none` | No captions and no SRT. |

`"burn": false` keeps the SRT but leaves the captions off the video. Line limits: 16:9 — 42 characters (en), 20 (zh/ja), 22 (ko); 9:16 — 32, 14, 16. At most 2 lines, each cue 1–6 s.
