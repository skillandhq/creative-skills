# Compliance & Safety Guards (VID-164)

1. **Event Fact Accuracy Guard (`EVENT_FACTS_INCOMPLETE`, `EVENT_DATE_INVALID`, `EVENT_DATE_INVERTED`):** Hard-blocks missing or placeholder event name, date, timezone, or venue/format, as well as invalid or inverted date ranges. Outputs `event-fact-sheet.md` proving 100% parity between brief inputs and rendered screens.
2. **Portrait Rights Guard (`PORTRAIT_RIGHTS_UNCONFIRMED`):** If attached photos declare `contains_portraits: true` (in JSON or via `--contains-portraits`), hard-blocks unless `portrait_rights_confirmed: true` (or `--portrait-rights-confirmed`) is explicitly set.
3. **Photosensitive Safety Guard (`PHOTOSENSITIVE_FLASH_LIMIT_EXCEEDED`):** Hard-blocks any kinetic pulse cadence above `2.5 Hz` (`--beat-hz > 2.5` or unscaled `--bpm > 150`).
4. **Default Silent & Music License Guard (`MUSIC_LICENSE_UNCONFIRMED`):** Video exports silent by default. Passing `--music` requires `--music-license-confirmed`.
5. **Local Asset & Workspace Boundary:** All local inputs (`--brief`, `--brand-profile`, `--venue-photo`, `--event-logo`, `--qr-image`, `--music`) must resolve inside the active workspace (`Path.resolve().is_relative_to(...)`). Local images bind strictly via `data-asset-id` and stdlib `HTMLParser` after pure-core assembly.
