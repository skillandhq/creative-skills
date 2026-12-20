# Swiss Grid Talk Deck — Written Visual & Stage Specification (`PPT-136`)

## 1. Visual Identity & Product-Line Positioning

- **Style Family:** Grid & Editorial (`grid-editorial`) — International Typographic Style (Swiss Grid) adapted for conference talks, keynotes and product launches.
- **Core Principles:**
  1. **Strict 12-Column Asymmetric Grid:** Every slide sits on mathematical 12-column coordinates (`48 pt` outer margin and `16 pt` gutter on 16:9; `36 pt` margin and `12 pt` gutter on 4:3) with recurring asymmetric splits (`4+8`, `5+7`, `8+4`, `2+10`).
  2. **Oversized Bold Sans-Serif Hierarchy:** Pure sans-serif typography (`Noto Sans` Latin + `Noto Sans SC / JP / KR` CJK) sized for back-row auditorium legibility (`54 pt` cover title, `46 pt` thesis claim, `92 pt` section numerals, `58 pt` milestone numbers).
  3. **Prominent Section Numerals & Hairline Rules:** `01 / 02 / 03` coordinates, `0.75 pt` horizontal and vertical hairline dividers, and a recurring `26 × 2.5 pt` single-accent index mark at the top-left grid origin.
  4. **Strict Single High-Saturation Accent Rule:** Each deck uses **exactly one** high-saturation accent color alongside neutral paper/ink/hairline tones. Multi-accent inputs are rejected with exit code `2`.

## 2. Three Built-In Palettes

| Key | Name | Canvas | Surface | Ink | Hairline | Single Accent (Display / Small Label) |
|---|---|---|---|---|---|---|
| `signal-red` *(default)* | Signal Red on Swiss Paper | `#F7F6F2` | `#ECEAE4` | `#111111` | `#C9C6BE` | `#E11D48` / `#BE123C` |
| `cobalt-dark` | International Cobalt on Stage Black | `#111318` | `#1B1F28` | `#F5F6F8` | `#313846` | `#2563EB` / `#60A5FA` |
| `warm-orange` | Burnt Orange on Swiss Warm Grey | `#EFECE6` | `#E4E0D8` | `#141413` | `#C5C0B6` | `#EA580C` / `#B83B08` |

Custom `brand.accent` overrides the single accent after verifying contrast ≥ `3.0:1` against the canvas (auto-deriving a same-hue small-label shade at ≥ `4.5:1`).

## 3. Stage Ratios & Safe-Zone Modes

- Underlying `.pptx` slide geometry supports standard `16:9` (`960 × 540 pt`, `1920 × 1080 px`) and `4:3` (`720 × 540 pt`, `1440 × 1080 px`), or `both` in one task.
- `--stage-safe` protects venue displays without breaking standard PowerPoint/LibreOffice playback:
  - `none`: full presentation margins.
  - `subtitles`: reserves `56 pt` bottom clearance for live captions / simultaneous interpretation with dashed safe-zone guides.
  - `ultrawide-21x9`: centers all content inside a `21:9` vertical safe band (`42 pt` top/bottom margin) for wide stage LED screens.
  - `ultrawide-32x9`: centers content inside a `32:9` center-screen safe band (`44 pt` top/bottom, `20 pt` left/right).

## 4. Portrait Rights & Stage Legibility Guardrails

- Speaker or guest photos require explicit `"portrait_permission": true` or `"image_permission": true`. Unverified photos fail cleanly with exit code `2` and zero output. When no portrait is supplied, the layout renders a clean geometric monogram frame instead of inventing a likeness.
- Four-language long headlines wrap automatically without breaking words or stranding CJK orphans. Any headline or body auto-fitted below auditorium distance floors (`cover_title < 32 pt`, `thesis_headline < 30 pt`, `divider_title < 28 pt`, `spread_title < 24 pt`, `body < 15 pt` on standard 16:9) triggers a clear notice in `delivery-notes.md` and `style-run.json`.
