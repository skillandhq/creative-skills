# Visual Style Specification — Chalkboard Mechanism Explainer Cards

100% original classroom chalkboard visual craft designed for immediate legibility on both widescreen presentations and mobile social feeds.

## 1. Built-in Themes (WCAG AAA `>= 7:1` Verified)

All chalk foreground colors (primary text, secondary text, input/process/control/output/store/feedback chalk strokes, and inverted pill badges) are mathematically verified against each board's lightest center surface (`board_center`) to guarantee contrast `>= 7.0:1`.

| Theme | Ground (`center -> edge`) | Chalk Accent Roles | Best For |
|---|---|---|---|
| `classic-slate` (default) | Deep forest-green slate (`#1D342B -> #11201A`) | Warm white `#F6F4EA`, Yellow `#FFE07D` (input), Mint `#8EF0D4` (process), Coral `#FFA69E` (control/feedback), Sky `#9AD8FF` (output) | Science, workflows, classroom teaching, Skilland explainers |
| `charcoal-studio` | Matte carbon charcoal (`#22262E -> #121419`) | Crisp white `#F8FAFC`, Amber `#FFD166` (input), Electric cyan `#7EE8FA` (process), Coral `#FF9E8A` (control/feedback), Lilac `#C7D2FE` (output) | Engineering hardware, thermal/mechanical systems, developer guides |
| `midnight-lecture` | Deep navy lecture slate (`#1B2E4B -> #0E1A2E`) | Milk white `#F7F6F0`, Butter yellow `#FDE488` (input), Mint `#8CF0C8` (process), Coral `#FFA596` (control/feedback), Ice blue `#9ED4FF` (output) | Distributed systems, software architecture, evening lecture notes |

## 2. Hand-Drawn Chalkboard Architecture

- **Board Frame & Chalk Tray:** Every card sits inside a layered wooden chalkboard frame (`18px` bezel) with subtle inner shadow, faint chalk-dust dot matrix, soft chalk smudge arcs, and a bottom wooden chalk tray holding three theme-matched chalk sticks and a felt eraser.
- **Organic Double-Stroke Chalk Boxes:** Component nodes render with deterministic micro-wobbled cubic/quadratic paths (`2.6px` main chalk stroke + `1.2px` offset chalk echo at 34% opacity) — genuinely hand-drawn while remaining byte-for-byte deterministic.
- **Arrow Semantics:**
  - **Forward causal links (`causal`):** Solid chalk curves (`3.2px` + soft chalk halo) with hand-sketched V-arrowheads and dark-backed chalk label pills (`01 · verb` + optional condition).
  - **Feedback & self-loops (`feedback`):** Dashed coral chalk curves (`stroke-dasharray="11 8"`) routed along dedicated outer/corridor lanes so they never collide with unrelated components or labels.

## 3. Native Four-Ratio Reflow Rules

- `16x9` (`1600×900`): Spacious horizontal row (3 parts) or serpentine 2-row chalkboard loop (4–8 parts), keeping every component box wide and readable even at 320px thumbnail width.
- `3x4` (`1080×1440`) & `4x5` (`1080×1350`): Clean vertical classroom stack (3–5 parts) with a dedicated right-hand outer channel for feedback arcs, or 2-column vertical serpentine (6–8 parts).
- `1x1` (`1080×1080`): Balanced 2×2 serpentine (4 parts) or compact 2-row grid (5–8 parts) with zero label overlap.
