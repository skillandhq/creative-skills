# Brief Format — Storybook Lesson Deck

Write a UTF-8 JSON object and pass it to `scripts/render.py`.

## Top-level fields

| Field | Type | Required | Description |
|---|---|---|---|
| `output_language` | `"en" \| "zh" \| "ja" \| "ko"` | Optional (matches `--language`) | Delivery language for slides, handout, answer key and labels. |
| `palette` | `"warm-cream" \| "forest-tale" \| "sunny-picnic"` | Optional (`"warm-cream"`) | Warm watercolor storybook paper palette. Overridden by `--palette`. |
| `character` | string | Optional (`"little-fox"`) | Original storybook character on the cover & A4 handout header (see list below). |
| `title` | string | **Yes** | Lesson title. |
| `subtitle` | string | Optional | Gentle storybook subtitle shown on the cover spread. |
| `subject` | string | Recommended | Subject name (e.g. `"Nature Science"`). |
| `grade` / `age` | string / number | Recommended | Age band selector (`K`, `Grade 1-2` -> `k2`; `Grade 3-5` -> `g35`; `Grade 6-8` -> `g68`; `Grade 9+`/`Adult` -> `g9`). Defaults to `g35`. |
| `duration` | number | Optional | Lesson length in minutes (1-600). |
| `teacher`, `school`, `date` | string | Optional | Cover and handout metadata. |
| `sources` | string[] | Recommended | Curriculum or science references for `fact-check.md` and `check-report.md`. |
| `room` | `{screen_height_m, last_row_m}` | Optional | Classroom projection geometry (`S_min = max(24, ceil(3.8 * D / H))`, max 32 pt). |
| `seed` | integer ≥ 0 | Optional (`1`) | Deterministic decoration seed. |
| `profile` | string | Optional | Relative path to a previous `deck-profile.json` to reuse across a semester. |
| `brand` | `{accent?, logo?}` | Optional | Hex `#RRGGBB` class/school accent (auto-adjusted for watercolor contrast) and optional school logo (`file`, `alt`, `permission: true`). |
| `objectives` | string[] | Recommended | Chapter Goals (supports `**bold highlight**`). |
| `warmup` / `warmup_minutes` | string / number | Optional | Story Opening prompt slide. |
| `concepts` | Concept[] | At least 1 concept or exercise | Core concept slides, optional `takeaway` (Storybook Note) or `story_scene` (Story Scene box), native `table`, `diagram`, `myth`/`fact` pair, `character`/`prop` or licensed `image`. |
| `activities` | Activity[] | Optional | Hands-on story activity cards (`name`, `type`: `solo`/`pair`/`group`, `minutes`, `steps`, `materials`). |
| `examples` | Example[] | Optional | Worked examples (`question`, `steps`, `answer`, optional `check: {expr, unit?, show?}`). |
| `exercises` | Exercise[] | Recommended | Practice exercises (`type`: `choice`, `truefalse`, `fill`, `short`, `calc`, `match`, `open`; `question`, `choices`/`pairs`, `answer`, `explanation`, optional `hint`, optional `check: {expr, unit?, show?}`). |
| `summary` | string[] | Optional | Story Recap takeaways. |
| `homework` | string[] | Optional | Home & Family Extension items. |
| `family_tip` | string | Optional | Dedicated parent/caregiver extension note shown on the homework slide, A4 student handout and teacher answer key. |
| `answers_in_deck` | boolean | Optional (`true`) | Include Answer Key divider and answer slides at the end of `deck.pptx`. |
| `allow_tbc_answers` | boolean | Optional (`false`) | Allow unfinished drafts with missing reference answers. |
| `allow_sensitive_terms` | boolean | Optional (`false`) | Override K-8 child safety guardrail only for approved safety-education lessons. |
| `allow_character_mentions` | boolean | Optional (`false`) | Override third-party copyrighted picture-book/cartoon character block only for text-only literature discussion (visuals remain 100% original). |

## 24 Original Storybook Characters & Props (100% Original, Zero Text)

- **12 Characters (`Woodland & Sky Friends`):** `little-fox`, `paper-plane`, `book-sprite`, `cloud-floater`, `hedge-pal`, `acorn-owl`, `snail-post`, `sprout-deer`, `lantern-firefly`, `kite-bird`, `turtle-boat`, `moon-bear`
- **12 Storybook Props:** `compass-star`, `watering-can`, `feather-quill`, `magic-seed`, `rainbow-arch`, `magnifying-leaf`, `sun-clock`, `campfire-glow`, `telescope-sky`, `picnic-basket`, `story-ribbon`, `maple-bookmark`
