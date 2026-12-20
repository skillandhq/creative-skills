# Brief JSON & Institution Profile Format (`PPT-110`)

Pass a UTF-8 JSON file as the first argument to `scripts/render.py`. Never invent metrics, p-values, citations, or limitations—copy user numbers verbatim and leave unknown optional metadata empty so it surfaces explicitly as `[TBC]` / `【待确认】`.

---

## 1. Top-Level Brief Schema

| Field | Type | Required | Description |
|---|---|---|---|
| `title` | string | Yes | Paper or research report title (cannot be blank or placeholder) |
| `subtitle` | string | No | Optional subtitle |
| `running_title` | string | No | Short running header title (auto-abbreviated from `title` when omitted) |
| `venue` | string | No | Journal, conference, workshop, or seminar name (shown in masthead and running head) |
| `degree` | string | No | Report or degree category (e.g. `M.S. Research Seminar`, `工学硕士学位论文汇报`) |
| `output_language` | `"en"\|"zh"\|"ja"\|"ko"` | No | Deck language (default `en`; must match `--language` if both supplied) |
| `preset` | `"journal-white"\|"slate-academic"\|"humanities-ivory"` | No | Paper Layout palette variant (default `journal-white`) |
| `size` | `"16:9"\|"4:3"` | No | Slide aspect ratio (default `16:9`; v1 does not support `A0`/`A1`) |
| `citation_style` | `"apa"\|"gbt7714"` | No | Bibliography format (`gbt7714` default when `zh`, otherwise `apa`) |
| `seed` | int `1..9999` | No | Cover variant / results variant / palette rotation selector (default `1`) |
| `chinese_degree_cover` | bool | No | Formal Chinese academic/degree cover grid (default `true` when `zh`, `false` otherwise) |
| `target_duration_min` | int `3..120` | No | Planned speaking duration in minutes (default `15`) |
| `author` (or `candidate`) | string | Recommended | Presenter / paper author(s); surfaces as `[TBC]` if omitted |
| `student_id` | string | No | Student ID (displayed on Chinese degree cover if supplied) |
| `advisor` | string | Recommended | Advisor / PI (recommended for Chinese degree cover) |
| `department`, `major` | string | Recommended | School/department and major |
| `institution`, `lab` | string | Recommended | University, institute, and laboratory |
| `date` | string | Recommended | Presentation or publication date |
| `committee`, `contact` | string | No | Panel/committee line and correspondence email |
| `abstract` | string or string[] | No | 1–2 concise sentences rendered in the Paper Layout cover Abstract box |
| `keywords` | string[] | No | 3–6 research keywords rendered in the cover metadata strip |
| `logo_file`, `logo_authorized` | string, bool | No | PNG/JPEG logo embedded only when `logo_authorized: true` |
| `footer` | string | No | Optional custom footer line (default: `venue/institution · author · date`) |
| `outline` | list | No | Up to 8 items (`string` or `{"title", "minutes", "section"}`); auto-generated if omitted |
| `background` (or `introduction`) | object | Yes | `{"motivation": [...], "research_questions": [...], "margin_note": "...", "notes": "..."}` |
| `methodology` | object | Yes | `{"pillars": [1..3 {"heading", "items", "section"}], "margin_note": "...", "setup_rows": [[dim, spec], ...], "notes": "..."}` |
| `results` | object | No | `{"metrics": [...], "margin_note": "...", "notes": "..."}` |
| `tables` | list | No | Sequential booktabs tables (`number` optional auto-numbered `1..N`, `title`, `columns`, `rows`, `highlight_rows`, `section`, `footnote`, `stated_totals`, `notes`) |
| `figures` | list | No | Sequential numbered figures (`number` optional `1..N`, `kind`: `"bar_chart"` or `"image"`, `title`, `caption`, `section`, `takeaways`, `unit`, `series`, `items`, `highlight`, `image_path`, `alt`, `notes`) |
| `conclusions` (or `findings`) | list or `{"items", "notes"}` | Yes | Each item: `{"id": "C1", "claim": "...", "evidence_refs": ["Table 1", "Fig. 1"], "metric_summary": "..."}` — **`evidence_refs` is strictly required** |
| `limitations_future` (or `discussion`) | object | No | `{"limitations": [...], "future_work": [...], "notes": "..."}`; omitted fields surface as `[TBC]` |
| `references` | list | Recommended | Sequential `id: 1..M`, `authors` (list or `;`-separated), 4-digit `year`, `title`, `venue`, optional `doc_type` (`J`/`C`/`M`/`D`/`R`/`S`/`P`/`EB`), `volume`, `issue`, `pages`, `doi` |
| `backup_slides` | list | Recommended | Independent supplementary slides: `kind`: `"qa"` (requires `question`, `answer`, `evidence_refs`), `"table"` (`Table S1..Sm`), `"figure"` (`Fig. S1..Sm`), or `"bullets"` (`items`) |

---

## 2. Quantitative Metric & Table Verification (`sk_numbers`)

Each item in `results.metrics` accepts:
- `name`, `value` (numeric), `baseline` (optional numeric), `unit`, `prefix`, `higher_is_better` (default `true`), `rate` (default `unit == "%"`), `decimals` (`0..4`), `p_value`, `evidence_ref` (required anchor such as `"Table 2"` or `"Fig. 1"`).
- Optional `stated_delta` and `stated_rel_pct`: checked with exact `Decimal` arithmetic; any disagreement hard-blocks with exit code `2` (`number_mismatch`).
- Tables support optional `stated_totals`: `[{"column": 2, "rows": [0, 1, 2], "stated": 100.0, "unit": "%", "label": "Weight sum"}]`.

---

## 3. Institution / Lab Profile (`--brand profile.json`)

Accepts either:
1. **`skilland.brand-profile/1`**: reads `brand.name`, `colors.accent`, `colors.accent_small_text`, `colors.on_accent`, `fonts.latin_display` / `fonts.latin_text` (applied only when on the PPT Latin OFL allowlist), `signature`, `logo_file`, `logo_authorized`, and optional `academic` block (`institution`, `department`, `lab`, `advisor`, `degree`, `venue`, `citation_style`, `footer`, `preset`, `size`).
2. **Flat academic profile**: `institution` (or `university`/`name`), `department`, `major`, `lab`, `advisor`, `author` (or `candidate`), `degree`, `venue`, `accent`, `footer`, `preset`, `size`, `output_language`, `citation_style`, `contact`, `logo_file`, `logo_authorized`, `heading_font`, `body_font`.

If the brand accent has `< 4.5:1` contrast against the paper canvas or CIEDE2000 ΔE `< 18` against semantic audit colours (`verified`, `partial`, `limitation`), it is limited to decorative rules while text retains the preset ink.

---

## 4. Hard-Block Error Codes (Exit Code `2`)

| Error Code | Trigger | How to Resolve |
|---|---|---|
| `missing_field` | Missing `title`, `background`, `research_questions`, `methodology`, or `conclusions` | Supply the required fields from the user's research material |
| `missing_evidence` | A finding/conclusion or Q&A backup slide omits `evidence_refs` | Attach at least one `Fig. N`, `Table N`, `[N]`, or section (`Sec. X.Y` / `§X.Y`) |
| `ungrounded_evidence` | `evidence_refs` text contains no recognizable Figure, Table, `[N]`, or section anchor | Format explicitly as `Table 1`, `Fig. 2`, `[1]`, or `Sec. 4.1` |
| `dangling_evidence_ref` | Cites `Table 3` / `Fig. 2` / `[5]` not declared in the brief | Add the referenced table/figure/reference or fix the index |
| `numbering_gap` / `numbering_duplicate` | Explicit `number` on tables, figures, or references skips or repeats | Omit `number` to auto-number sequentially, or fix explicit numbers |
| `incomplete_reference` | Reference lacks `authors`, valid 4-digit `year`, `title`, or `venue` | Complete bibliographic metadata from the user's source |
| `dangling_citation` | In-text `[N]` in abstract, body, margin note, table, caption, or backup has no matching reference | Add reference `N` or remove the unmatched citation |
| `number_mismatch` | `stated_delta`, `stated_rel_pct`, or `stated_totals` disagrees with exact `Decimal` arithmetic | Reconcile the discrepancy against raw research values |
| `unverified_content` | Placeholder or fabrication markers (`TBD`, `TODO`, `fake ref`, `p < xxx`, `假数据`, `待补文献`) | Replace with verified material or remove the unverified claim |
