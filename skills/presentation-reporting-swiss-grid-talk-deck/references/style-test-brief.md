# Swiss Grid Talk Deck — QA & Style Verification Brief

Use this checklist when auditing any generated Swiss Grid talk deck before stage rehearsal or delivery:

1. **Grid & Hairline Discipline:**
   - Top hairline and `26 × 2.5 pt` single-accent index mark sit on identical coordinates across all slides.
   - Asymmetric vertical hairlines (`4+8` cover/agenda/divider/speaker, `5+7` compare, `8+4` closing) align cleanly with zero text touching or crossing a rule.
2. **Strict Single Accent:**
   - Verify `style-run.json` lists one accent hex (`single_accent`) and one same-hue high-contrast small-label shade (`single_accent_text`).
   - Confirm multi-accent briefs (`brand.secondary_accent` or >1 `brand.accents`) fail with exit code `2` and zero output files.
3. **Oversized Typography & Back-Row Readability:**
   - Check `check.md` reports `0` errors and `0` overlap/contrast warnings.
   - Check `delivery-notes.md` for any stage-distance legibility notices; shorten overly dense titles if flagged.
4. **Four-Language Wrapping (`en`, `zh`, `ja`, `ko`):**
   - Confirm long titles break naturally without split English words or stranded CJK single-character lines.
5. **Stage Safe Zones & Aspect Ratios:**
   - Confirm `--size both` writes clean `16x9/` and `4x3/` decks.
   - Confirm `--stage-safe subtitles`, `ultrawide-21x9`, and `ultrawide-32x9` keep all text inside the dashed safe-zone guides.
6. **Portrait Rights & QR Placeholder:**
   - Confirm unpermitted portraits fail with exit code `2` and zero output.
   - Confirm slides without portraits render the geometric monogram frame (no fabricated faces).
   - Confirm closing slides without a QR image render the editable corner-bracket QR placeholder frame.
7. **Native Editability & Offline Degradation:**
   - Open `deck.pptx` in LibreOffice Impress (or PowerPoint), edit a title/speaker text, save and reopen to confirm all boxes and shapes remain editable.
   - Confirm `--no-preview` skips PNG/PDF cleanly and explains so in `delivery-notes.md`.
