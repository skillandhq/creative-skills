# Brief & Channel Profile Format

Pass a UTF-8 JSON file to `render.py` as the first positional argument. Every field is checked before rendering so you can resolve issues in one pass.

## Minimal example (with screenshot)

```json
{
  "topic": "Add an Open-Source Skill to Your Agent in 3 Steps",
  "lang": "en",
  "theme": "studio-light",
  "variant": "A",
  "text": {
    "main": "Add a Skill|in 3 Steps",
    "accent": "3 Steps",
    "badge": "3 STEPS",
    "duration": "4 MIN",
    "outcome": "Find by task on skilland.app"
  },
  "steps": ["Name the task", "Browse by workflow", "Add to your Agent"],
  "highlights": ["Open-source", "4 Languages", "Auto-checked"],
  "tools": ["SKILL.md", "Agent CLI"],
  "brand": {
    "channel": "Skilland",
    "colors": { "accent": "#1D56C8" }
  },
  "facts": [
    "3 steps in the walkthrough",
    "4 minutes total runtime",
    "4 languages supported on skilland.app"
  ],
  "screenshots": [
    {
      "file": "skilland-portal.png",
      "source": "own",
      "label": "skilland.app — Browse by Task",
      "focus": [0.04, 0.04, 0.92, 0.92],
      "redact": [[0.76, 0.02, 0.22, 0.06]]
    }
  ]
}
```

## Field reference

| Field | Type | Rules & Defaults |
|---|---|---|
| `topic` | string (required) | Exact tutorial title as published (`<= 120` chars). Numbers on the cover may cite `topic`. |
| `lang` | `"en" \| "zh" \| "ja" \| "ko"` | Auto-detected from `text.main` / `topic` if omitted. |
| `theme` | `"studio-light" \| "warm-paper" \| "obsidian-dark"` | Default `studio-light`. Overridden by `--theme`. |
| `variant` | `"A" \| "B"` | Default `A`. Overridden by `--variant`. |
| `formats` | string or list | Default `["16x9", "9x16", "3x4"]`. Overridden by `--formats`. |
| `text.main` | string | Up to 7 English words or 14 CJK chars; use `|` for up to 3 manual lines. |
| `text.accent` | string | Substring of `text.main` styled in the Bento accent colour. |
| `text.badge` | string | Step count or headline metric (`<= 4` Latin words / `10` CJK chars). At least one of `badge` or `outcome` is required. |
| `text.duration` | string | Optional duration pill (`<= 16` chars), e.g. `4 MIN`, `5 分钟`. |
| `text.outcome` | string | Clear result summary (`<= 9` Latin words / `20` CJK chars). |
| `steps` | list of strings | Up to 4 short labels (`<= 36` chars each). Required when `no_screenshot: true`. |
| `highlights` | list of strings | Up to 4 concise highlight tags (`<= 20` chars each). |
| `tools` | list of strings | Up to 3 tool badges (`<= 18` chars each). |
| `screenshots` | list (1-2 items) | Required unless `no_screenshot: true`. Each needs `file`, `source` (`own`, `licensed`, or `permitted`), optional `focus` `[l,t,w,h]`, `redact` boxes, `people` (`self`/`consented`/`stranger`), `label`, `window_chrome`. |
| `no_screenshot` | boolean | Set `true` to render a modular Bento step-grid tile instead of a screenshot. |
| `cutout` | object | Optional transparent PNG/WebP (`file`, `kind`: `person`/`product`/`mascot`/`object`, plus `who`: `self`/`consented` when `kind == "person"`). |
| `brand` | object | Optional `channel` (`<= 24` chars), `logo` path, `colors` (`accent`, `accent_2`, `ink` hex). |
| `facts` | list of strings | Supporting source statements for any numbers shown on the cover. |
| `confirmed_claims` | list of strings | Explicit confirmation for any word in the `absolute` guard list that is factually verified. |

## Reusable channel profile (`--profile`)

Every render writes `channel-profile.json` inside the output directory:

```json
{
  "theme": "studio-light",
  "lang": "en",
  "brand": {
    "channel": "Skilland",
    "colors": { "accent": "#1D56C8" }
  }
}
```

Pass `--profile path/to/channel-profile.json` on future episodes so theme, language, channel name and brand palette stay locked unless overridden in the new brief.
