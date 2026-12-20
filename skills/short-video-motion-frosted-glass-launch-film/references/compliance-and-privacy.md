# Compliance, Privacy & Number Audit (`VID-227`)

Every run generates `audit-report.json` and `audit-report.md` covering five mandatory checks:

1. **Privacy & Secret Leak Scan:**
   - Detects private key blocks, cloud/API tokens (`sk-...`, `ghp_...`, `AKIA...`, `AIza...`, `xox...`), Bearer credentials, database connection URIs with passwords, inline secret assignments, non-example email addresses, phone numbers, and local OS user paths.
   - High-severity secrets block execution by default (exit code `2`, zero partial outputs) unless `--redact-sensitive-text` is passed.
   - `--strict-privacy` blocks on both high and medium findings (including personal emails or OS paths) with exit code `2` and zero partial outputs.
2. **On-Screen Number Lineage (`sk_numbers.py` + Pure Audit):**
   - Every non-trivial number rendered in the Metrics scene, feature callouts, and subtitles is traced directly back to the input brief via both pure-core lineage checks and local `sk_numbers.trace()`.
   - Zero fabricated benchmarks, user counts, or speedups are ever invented.
3. **Trademark, Endorsement & Ad Compliance:**
   - Flags unauthorized official-endorsement phrases (e.g., "officially endorsed by Apple/Google...") and absolute unverified superlatives.
   - Flags mentions of third-party brands/trademarks so the publisher confirms strictly factual compatibility without implied partnership or logo reuse.
4. **AI-Generated Visual Disclosure:**
   - When `ai_generated_screens: true` is set in the brief, `audit-report.md` includes a reminder to apply platform-required AI-generated content labels before publishing.
5. **Audio Licensing & Workspace Path Security:**
   - Output MP4s are silent (`0` audio streams) by default. When `--bgm` is provided, the audio file is validated strictly within workspace boundaries (`Path.resolve().is_relative_to(...)`) and `audit-report.md` logs a commercial-license reminder.
   - All UI screenshots and brand logos must stay inside the current workspace and are bound strictly via `data-asset-id` + `HTMLParser`.
