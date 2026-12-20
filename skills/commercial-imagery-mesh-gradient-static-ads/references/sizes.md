# Supported Ad Sizes, Safe Zones & Caps

Pass `--sizes <preset|ids>` to render one preset or any comma-separated subset.

## Presets

- `feed`: `1080x1080`, `1080x1350`, `1080x1920` (core social feed trio)
- `wide`: `1920x1080`, `1200x630` (widescreen hero / outdoor screen & link preview card)
- `display`: `300x250`, `728x90` (classic display ad banners)
- `all` (default): all 7 sizes above + `contact-sheet_<lang>.png` (1600×1000)

## Size matrix

| Size ID | Ratio | Group | Placement | Safe Margins `[T, R, B, L]` | Keepout No-Text Zones | Text Share Cap | Weight Cap |
|---|---|---|---|---|---|---|---|
| `1080x1080` | `1:1` | `feed` | Feed Square 1:1 | `60, 64, 60, 64` | Product stage | `<= 20%` | `1024 KB` |
| `1080x1350` | `4:5` | `feed` | Feed Portrait 4:5 | `64, 68, 64, 68` | Product stage | `<= 20%` | `1024 KB` |
| `1080x1920` | `9:16` | `feed` | Stories / Reels / TikTok 9:16 | `269, 64, 672, 64` | Top `0..269` (14%) + Bottom `1248..1920` (35%) | `<= 20%` | `1024 KB` |
| `1920x1080` | `16:9` | `wide` | Widescreen Hero & Screen Ad | `64, 80, 64, 80` | Product stage | `<= 25%` | `1024 KB` |
| `1200x630` | `1.91:1` | `wide` | Link Share & Social Card | `44, 52, 94, 52` | Bottom-left `0..480, 540..630` | `<= 25%` | `300 KB` |
| `300x250` | `6:5` | `display` | Medium Rectangle Display | `10, 12, 10, 12` | Product stage | `<= 32%` | `150 KB` |
| `728x90` | `8.09:1` | `display` | Leaderboard Display | `8, 12, 8, 12` | Product stage | `<= 38%` | `150 KB` |

## Auto-format weight enforcement

With `--format auto` (default), images are saved as crisp PNG when file size is within the KB cap and automatically switched to optimized JPEG (quality stepped 92 → 86 → 80 → 72) whenever a PNG exceeds the placement cap (such as the 150 KB display ad limit).
