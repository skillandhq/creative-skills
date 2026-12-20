# Paper Layout Style Specification (`PPT-110`)

- **Schema ID:** `skilland.paper-layout-style/1`
- **Owner Skill:** `PPT-110` — `presentation-reporting-paper-layout-academic-deck` (`0.9.0`)
- **Product Line / Family:** Academic & Defense (`学术与答辩`) · Business & Academic — Paper Layout (`论文版式`)
- **Anchor Lineage:** Inherits academic evidence traceability, `sk_numbers` exact verification, sequential `Fig. N` / `Table N` numbering, and `skilland.brand-profile/1` compatibility from `PPT-106` (`skilland.academic-anchor/1`), while replacing generic presentation styling with a dedicated **academic journal / monograph visual specification**.
- **Cross-Format Reuse:** Design tokens (`assets/styles/presentation-reporting-paper-layout-academic-deck.json`) and rules below are written so future document, handout, poster (`A0`/`A1` once v2 custom sizes land), and research-brief skills can share one coherent **Paper Layout** look.

---

## 1. Visual Philosophy

A Paper Layout deck translates the discipline of a peer-reviewed journal article (LaTeX `article` / `booktabs` / Tufte-style marginalia) directly to `16:9` and `4:3` presentation slides:

1. **Serif editorial hierarchy:** Every slide title, cover title, and section subheading uses **`Noto Serif`** (bold, tight leading `1.15–1.16`), paired with **`Noto Sans`** for body text, data tables, captions, and margin notes.
2. **Rule-driven structure over decorative chrome:** Avoid heavy rounded corporate boxes, gradients, or drop shadows. Establish hierarchy with **editorial double rules** (`2.25 pt` primary ink + `0.6 pt` hairline), **vertical column hairlines** (`0.75 pt`), **accent ticks** (`48 × 3 pt`), and **square-cornered paper-tint panels**.
3. **Authentic academic table & figure conventions:**
   - **Tables** carry their numbered caption **above** the top rule (`Table 1. ...` / `表 1  ...`), follow **LaTeX `booktabs`** (`1.5 pt` toprule, `0.85 pt` midrule under header, `1.5 pt` bottomrule, no vertical grid lines), and place source/statistical footnotes **below** the bottom rule.
   - **Figures** frame plots or charts inside a crisp `0.75 pt` hairline border, pair optional right-hand **Margin Reading Notes** on `16:9`, and place the numbered caption **below** the figure (`Fig. 1. ...` / `图 1  ...`).
4. **Running header & folio discipline:** Every content slide carries a top running header (section running head on the left, short running paper title/venue on the right, separated by a `0.6 pt` hairline) and a bottom folio hairline separating slide content from author/venue/date + page number.

---

## 2. Geometry & Canvas Grid (v1)

| Property | `16:9` (Default) | `4:3` (Optional) |
|---|---|---|
| Canvas size | `960 × 540 pt` (`1920 × 1080` PNG) | `720 × 540 pt` (`1440 × 1080` PNG) |
| Outer margins (`margin_x`) | `48 pt` (`cw = 864 pt`) | `40 pt` (`cw = 640 pt`) |
| Running header zone | `y = 10..30 pt`, hairline at `y = 32 pt` | Same |
| Serif title placeholder (`title`) | `y = 36..98 pt`, `1.35 pt` rule at `y = 103 pt` | Same |
| Content frame | `y = 114..488 pt` (`h = 374 pt`) | Same |
| Footer folio | Hairline `y = 496 pt`, footer/page number `y = 504 pt` | Same |
| Two-column split (`introduction`, `discussion`) | `53% / 47%` or `50% / 50%` with `26 pt` gutter + center vertical hairline | Same |
| Margin note rail (`methodology`, `figure`) | Right rail (`216 pt` on methodology; `35%` on figures) with `3 pt` left accent rule | Collapses cleanly to bottom strip or full-width figure |
| Out of scope in v1 | `A0`/`A1` academic posters (requires custom canvas engine v2); native PowerPoint chart objects | Same |

---

## 3. Built-In Paper Layout Palette Variants (3 Presets)

All three variants lock onto **`Noto Serif`** headings and enforce **WCAG AA ≥ 4.5:1** contrast for all body/caption/header text, while keeping semantic audit colours (`verified`, `partial`, `limitation`) protected by CIEDE2000 ΔE ≥ 18 against brand overrides.

| Preset Key | Names (EN / ZH) | Canvas | Primary Ink / Title | Accent | Margin / Surface Tint | Fonts (Head / Body / Num) | Best Used For |
|---|---|---|---|---|---|---|---|
| `journal-white` *(default)* | Journal Paper White / 经典期刊纸白 | `#FFFFFF` | `#1F2937` / `#111827` | `#1B4965` (Oxford ink blue) | `#F7F9FB` / `#F8FAFC` | Noto Serif / Noto Sans / Noto Serif | STEM, computer science, engineering & medicine journal reports |
| `slate-academic` | Slate Academic Grey / 石板学术灰 | `#F6F7F9` | `#1F2937` / `#0F172A` | `#0F6B66` (Muted slate teal) | `#EFF3F7` / `#FFFFFF` | Noto Serif / Noto Sans / Noto Sans | Policy, economics, quantitative social science & lab seminars |
| `humanities-ivory` | Humanities Ivory Warm / 人文象牙暖调 | `#FAF6EE` | `#2B241D` / `#1F1914` | `#7F1D2C` (Archival oxblood) | `#F2E9DB` / `#F4EDE1` | Noto Serif / Noto Sans / Noto Serif | Humanities, history, architecture, law & Chinese thesis reports |

---

## 4. Typography Scale & Minimum Floors

| Role | Preferred (pt) | Minimum Floor (pt) | Leading (Latin / CJK) | Notes |
|---|---|---|---|---|
| Cover / Closing Title | `36` | `18.0` | `1.15` | `Noto Serif` Bold; CJK titles scaled by `0.92` |
| Slide Title | `26` | `18.0` | `1.16` | Native OOXML `title` placeholder (`Noto Serif` Bold) |
| Hero Metric Number | `44–46` | `24.0` | `1.05` | Single-line, tabular alignment |
| Section Subheading (`card_title`) | `16.5` | `12.5` | `1.25` | `Noto Serif` Bold |
| Body / Bullets | `14.5–16.5` | `12.5` | `1.36–1.38` / `1.50–1.54` | `Noto Sans` Regular |
| Margin Notes / Reading Notes | `12.5–13.0` | `10.5` | `1.35` / `1.46` | `Noto Sans` in muted/primary ink inside `margin_bg` |
| Table Header / Body | `13.5` / `13.0` | `11.5` | `1.25–1.28` | Native `<a:tbl>`, auto-paginates when overflowing |
| Captions / References / Running Head | `10.5–12.5` | `10.0` | `1.20–1.34` | Never drops below `skilland_pptx.styles.FLOOR_SIZE` (`10.0 pt`) |

---

## 5. Cover, Numbering, Citation & Integrity Contracts

1. **Cover Modes:**
   - **International Journal Masthead (`paper-masthead`):** Top double editorial rule, venue/institution masthead, serif paper title, author & affiliation line, and bottom booktabs-ruled **Abstract & Keywords** box.
   - **Asymmetric Abstract Split (`paper-abstract-split`, `16:9`):** Left editorial title & author column paired with a full-height right margin abstract & keywords dossier.
   - **Chinese Academic / Degree Cover (`formal-degree`, default when `lang == "zh"`):** Top double rule, institution/lab header, degree or academic track badge, serif paper title, structured two-column metadata panel (`汇报人 / 作者`、`学号`、`指导教师`、`学院 / 专业`、`培养单位 / 机构`、`汇报日期`、`评审组`), and bottom keywords line.
2. **Sequential Figure & Table Numbering:**
   - Main deck: `Fig. 1..N` / `图 1..N` / `図 1..N` / `그림 1..N` and `Table 1..N` / `表 1..N` / `表 1..N` / `표 1..N`.
   - Supplementary backup slides: `Fig. S1..Sm` / `附图 1..m` and `Table S1..Sm` / `附表 1..m`.
   - Explicit duplicates or gaps hard-block with exit code `2`.
3. **Bibliographic Standards:**
   - `apa`: `[1] Author (Year). Title. Venue, Vol(Issue), Pages.` (default for `en`, `ja`, `ko`).
   - `gbt7714`: `[1] Author. Title[J]. Venue, Year, Vol(Issue): Pages.` (default for `zh`).
   - Incomplete references (`authors`, 4-digit `year`, `title`, `venue`) and dangling in-text `[N]` citations across abstract, body, margin notes, captions, table cells, findings, or backups hard-block with exit code `2`.
4. **No Ghostwriting & Exact Numerical Traceability:**
   - Organizes only user-supplied research materials; placeholder markers (`TBD`, `TODO`, `fake ref`, `p < xxx`, `假数据`, `待补文献`) hard-block with exit code `2`.
   - Every finding (`C1..Ck` / `F1..Fk`) and Q&A backup slide requires explicit `evidence_refs` resolving to a declared Table, Figure, Reference `[N]`, or Paper Section.
   - All deltas, relative `%` gains, and stated table totals are verified via `sk_numbers` exact `Decimal` arithmetic; every rendered number across slides and speaker notes must trace back to brief inputs or `numbers.json`.
