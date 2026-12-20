# Platform Specifications

Platform sizing follows the long-form article series verified against official documentation on 2026-12-03. Items marked **Not published** use conservative defaults documented below.

| Platform | Published Fact | How This Skill Handles It | Reference |
|---|---|---|---|
| WeChat Official Accounts | One cover image per article; the editor crops both 2.35:1 (primary feed) and 1:1 (secondary / share square) from the centre unless repositioned. | `wechat-cover-2.35x1.png` (1800×766) locks the headline, kicker, bars, and byline inside the centre 1:1 square (`x=258..641` at 1x). `wechat-cover-centre-square.png` (766×766) previews that default crop. `wechat-cover-1x1.png` (900×900) provides a standalone square poster. | WeChat Official Accounts draft API (`2.35_1` and `1_1` crop fields) and editor JS API docs |
| WeChat Official Accounts (paste HTML) | Which inline CSS rules survive editor paste is **Not published**. | `opening.html` uses only `section`, `p`, `span`, `strong`, `br` and a conservative inline-style allowlist (`lint_html()`). Always inspect the WeChat editor preview after pasting. | — |
| note (Japan) | Header image (見出し画像) is `1280×670` px, up to 10 MB; other ratios are trimmed, and visible edges vary slightly across web and app views. | `note-header.png` renders at exactly `1280×670` px with 38–44 px minimum safe margins around every text element. | `help-note.com` article `360000231642` |
| Naver Blog (Korea) | File size limit is 10 MB per image (20 MB on a separate photo help page). Pixel dimensions for post headers are **Not published**. | `naver-header.png` renders at `1080×720` px, verified under 10 MB, with the headline locked inside the centre `720×720` square (`x=180..900`) in case a feed displays a square thumbnail (crop behaviour not verified). | `help.naver.com` service `5593`, contents `15407` and `15468` |

All raster deliverables are PNG and strictly verified under 10 MB. This Skill never logs into any publishing dashboard or uploads files automatically.
