# Brief Format (`brief.json`)

UTF-8 JSON object. Only `title` and `point` are required. Text is rendered exactly as supplied (leading and trailing whitespace is trimmed).

```json
{
  "language": "en",
  "title": "Why Task-First Discovery Beats Searching Skills by Name",
  "short_title": "Find Skills by Task, Not Name",
  "point": "Skilland gathers open-source AI agent skills into one four-language portal so you can find skills for everyday work and add them to your agent.",
  "cover_point": "Find open-source skills by everyday task and add them to your agent.",
  "kicker": "FEATURE",
  "column": "Skilland Field Notes",
  "issue": "04",
  "date": "2027-03-10",
  "author": "Skilland Editorial",
  "quote": "Find skills for everyday work and add them to your agent.",
  "quote_by": "Skilland",
  "palette": "terracotta",
  "motif": "arch",
  "editions": {
    "wechat": { "language": "zh", "title": "…", "short_title": "…", "point": "…" },
    "note": { "language": "ja", "title": "…", "point": "…" },
    "naver": { "language": "ko", "title": "…", "point": "…" }
  }
}
```

## Fields

| Field | Meaning | Limit |
|---|---|---|
| `language` | `en`, `zh`, `ja`, or `ko`. If omitted, inferred from the script of `title` and `point` (Hangul → `ko`, kana → `ja`, Han → `zh`, otherwise `en`). | — |
| `title` | Main article headline. Use `\n` for an explicit line break; each line is balanced on its own. | en 78, zh/ja 30, ko 34 (in CJK, ASCII counts as 0.5) |
| `short_title` | Headline for the WeChat 2.35:1 cover, which keeps the title inside the centre 1:1 square. | en 40, zh/ja 16, ko 18 |
| `point` (aliases: `deck`, `standfirst`, `core_point`) | Core argument of the article in one or two sentences. | en 210, zh/ja 90, ko 100 |
| `cover_point` | Shorter summary for the left panel of the WeChat 2.35:1 cover. If omitted, `point` is used when within limit; otherwise the cover omits the summary and notes why. | en 150, zh/ja 68, ko 78 |
| `kicker` | Small label above the headline. Defaults: `FEATURE` / `深度` / `特集` / `기획`. | en 32, zh/ja 14, ko 16 |
| `column` | Column or publication name in the folio line. | Same as label limit |
| `issue` | Issue number string only (for example `"04"`); formatted per language (`NO. 04` / `第 04 期` / `第04号` / `제04호`). | 6 characters |
| `date` | ISO date `YYYY-MM-DD`; formatted according to the edition language. | — |
| `author` | Author or desk name (`By …` / `文 / …` / `文・…` / `글 …`). | Same as label limit |
| `quote` | Pull quote from the article for `quote-card.png` and `opening.html`. Must be the author's own words or properly credited. | en 130, zh/ja 50, ko 56 |
| `quote_by` | Attribution below the quote. Defaults to `author`. | — |
| `palette` | `terracotta` (default), `ochre`, or `cobalt`. Used unless `--palette` is passed on the command line. | — |
| `motif` | `arch` (default), `sunburst`, `blocks`, or `orbit`. Used unless `--motif` is passed on the command line. | — |
| `accent` | Custom 6-digit hex brand colour `#RRGGBB`. Replaces primary accent; small text darkens automatically if contrast against paper is under 4.5:1. | `#RRGGBB` |
| `editions` | Optional per-platform overrides keyed by `wechat`, `note`, or `naver`. | — |

## Multi-Language `editions` Rules

- An edition in the **same language** as the base brief inherits every base field and overrides only the keys it sets.
- An edition in a **different language** inherits only `issue` and `date`. It must supply its own `title` and `point`; `column`, `author`, and `kicker` are not carried across languages unless explicitly written in that edition.
- `quote-card.png`, `opening.html`, and `opening.md` use the `wechat` edition if present, otherwise the first requested platform.
- Unknown JSON fields are ignored and listed in `report.json` notes so typos are visible.

## Command Options

| Option | Meaning |
|---|---|
| `--check-env` | Offline tool and font check only (does not read brief or contact licence server; exit 2 on gaps). |
| `--check-env` | Runs tool check, authorizes one task, and prints the . |
| `--out DIR` | New or empty output folder (required for rendering). |
| `--language LIST` | Comma list of `en`, `zh`, `ja`, `ko` to check fonts for (default `en`). Must cover every language used in the brief. |
| `--palette NAME` | `terracotta`, `ochre`, or `cobalt`. |
| `--motif NAME` | `arch`, `sunburst`, `blocks`, or `orbit`. |
| `--platforms LIST` | Comma list of `wechat`, `note`, `naver` (default `wechat,note,naver`). |
| `--fonts-dir DIR` | Extra local folder containing font files (repeatable). |
| `--browser PATH` | Explicit Chrome or Edge path if not auto-detected. |
| , `--agent` | Task ID from `--check-env` and agent name; reuse the same  across revisions of the same article. |

Exit codes: `0` success; `1` automated layout or HTML check failed (nothing written); `2` input or tool problem.
