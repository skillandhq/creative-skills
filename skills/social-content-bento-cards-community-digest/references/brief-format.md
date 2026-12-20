# Brief Format & Guardrails (`brief.json`)

Provide one UTF-8 JSON brief per weekly issue. See `assets/brief.example.json` for a complete runnable example and `assets/community-profile.example.json` for recurring community defaults.

## Required Fields

- `community.name` (string): Community or group name (can also come from `--community-profile`). Optional: `handle`, `tagline`, `footer_note`, `logo` (workspace-relative image path or `--logo`).
- `issue` (object): `week` (e.g. `"WEEK 14"`), `number` (e.g. `"NO. 014"`), `date_range` (e.g. `"2026-04-06 to 2026-04-12"`), optional `timezone` (default `"UTC+0"`).
- `headline` & `subtitle` (strings): Concise issue title and 1-sentence lead.
- `highlights` (array of 2–5 objects): Each needs `channel`, `title`, `summary`, `author` (approved or anonymized nickname). Optional `attribution_clearance` (`approved`, `anonymized`, `pending`, `denied`).
- `quote` (object): `text`, `author`, optional `context`, optional `attribution_clearance`.
- `resources` (array of 2–5 objects): Each needs `kind`, `title`, `note`, `shared_by`.
- `upcoming_events` (array of 1–4 objects): Each needs `date`, `time`, `title`, `host`, optional `detail`.
- `next_action` (object): `title`, `detail`, optional `cta_label`, optional `qr_image` (or `--qr`).

## Optional Fields

- `metrics` (array of 0–3 objects): Each supplied KPI **must** include `label`, `value`, and explicit `source` (optional `delta`). Omit `metrics` if no verified weekly figures exist; never invent numbers. All rendered numbers are traced against the brief with `sk_numbers.py`.
- `lang` (`en`, `zh`, `ja`, `ko`): Auto-detected from headline if omitted.
- `theme` (`studio-porcelain`, `warm-sand`, `midnight-bento`), `accent` (`#RRGGBB`), `card_ratios` (`3x4`, `1x1`, `both`), `channel_sizes` (`line-square`, `kakao-wide`, `kakao-hero`, `all`).
- `strict_privacy` (boolean) / `--strict-privacy`: Hard-blocks with exit `2` and zero partial outputs if raw personal emails, phone numbers, national IDs, or private handles are detected (unless `pii_approved: true`). Default mode flags every hit prominently in `digest-check.md`.
- `copy_notes` (object): Optional `group_intro` and `share_hashtags` list.

## Hard-Block Guardrails (Exit Code 2, Zero Partial Outputs)

1. Missing required `community.name`, `issue`, `headline`, `highlights` (2–5), `quote`, `resources` (2–5), `upcoming_events` (1–4), or `next_action`.
2. Any metric missing an explicit `source`.
3. `attribution_clearance: "denied"` on brief, quote, highlight, or resource.
4. Raw unredacted personal phone, email, ID, or private handle when `--strict-privacy` is enabled (and `pii_approved` is not `true`).
5. `--logo`, `--qr`, or `--community-profile` path outside the workspace (`Path.resolve().is_relative_to(...)`).
6. Non-empty `--out` directory.
