# Mid-Century Poster Style Test Brief & Verification Checklist

Use this test brief and checklist to verify that the Mid-Century Poster visual specification holds across platforms, motifs, palettes, and languages.

## 1. Standard Test Brief (English Baseline)

A runnable copy ships at `assets/brief.example.json`:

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
  "motif": "arch"
}
```

## 2. Twelve-Point Visual & Technical Verification Checklist

| # | Check | Pass Criterion |
|---|---|---|
| 1 | Flat geometric discipline | No gradients, drop shadows, or photographic raster textures appear on any canvas. |
| 2 | Warm archival paper ground | Background matches the selected warm paper token (`#F5EFE2`, `#F4EEDF`, or `#F5F1E8`); text contrast is clear. |
| 3 | Top 5:3:2 stripe & framing | Every canvas shows the three-colour stripe and crisp `2px` geometric panel dividers. |
| 4 | WeChat 2.35:1 centre square | In `wechat-cover-centre-square.png` (766×766), the full `short_title`, kicker, bars, and byline sit cleanly inside with zero clipping. |
| 5 | WeChat 1:1 balance | In `wechat-cover-1x1.png` (900×900), the headline, standfirst, and corner motif frame never collide (`keepout-overlap = 0`). |
| 6 | note 1280×670 safe margins | `note-header.png` is exactly 1280×670; all text stays inside 38–44 px margins; right art panel fills the frame cleanly. |
| 7 | Naver Blog 1080×720 centre lock | `naver-header.png` is 1080×720, under 10 MB, and its headline stays inside x=180..900 between the flanking motif strips. |
| 8 | In-article pull-quote card | When `quote` is given, `quote-card.png` renders at 1080×720 with the geometric quote mark and balanced text. |
| 9 | Palette & motif responsiveness | Switching `--palette` (`terracotta` / `ochre` / `cobalt`) or `--motif` (`arch` / `sunburst` / `blocks` / `orbit`) visibly changes the output PNGs. |
| 10 | Multilingual & CJK kinsoku | `zh`, `ja`, and `ko` editions load Noto Sans SC/JP/KR with zero missing glyphs, zero orphan last lines, and zero forbidden line-start punctuation. |
| 11 | Pasteable HTML safety | `opening.html` passes `lint_html()` (only `section`, `p`, `span`, `strong`, `br` and safe inline CSS; 6-digit hex colours only). |
| 12 | Strict error stops | Missing `title`/`point`, over-limit `short_title`, invalid hex `accent`, or mismatched edition language exits with code 2 and writes zero output files. |
