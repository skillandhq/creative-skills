# Privacy pass

A screen recording usually shows more than the user meant to share. Before writing the brief, look for private details, ask the user, and mask only what they agree to. Do this every time, even when the user says "it's fine": they may have missed a pop-up.

## 1. Look at every frame you extracted

Use the gridded frames from `--inspect` (one per second by default). For fast recordings or many pop-ups, run `--inspect` again with `--every 0.5`. Count how many frames you looked at; it goes into `privacy_review.frames_inspected`.

Look for:

- Email addresses, names, usernames, avatars with initials, phone numbers, postal addresses.
- API keys, tokens, passwords, recovery codes, licence numbers, account and customer IDs, invoice numbers.
- Notifications, chat and mail pop-ups, calendar reminders, system toasts (they appear for a second or two).
- Other browser tabs, bookmarks, address-bar history and autocomplete lists.
- File paths and window titles containing a user or company name (for example `C:\Users\anna.k\...`).
- Documents, spreadsheets or dashboards visible in the background, webcam overlays with faces.
- Text the user types during the recording (it appears letter by letter, so the box grows: use `keyframes`).

## 2. Ask once, with a short table

List each candidate with what it is, where and when, and a suggested mode. Example wording (use the conversation language):

> I found these in your recording that might be private. Which should I hide?
> 1. Sync key (top right, whole video) — solid box suggested
> 2. Message notification "Dana: about rent…" (bottom right, 8.4–10.6 s) — mosaic
> 3. Housemate's email while typing (invite field, 9.9–11.2 s) — mosaic
> 4. Second browser tab "Bank statement — October" (tab bar, whole video) — mosaic
> Reply with the numbers to hide, or "all".

Do not add anything to the masks that the user did not agree to. Keep the rest in the brief with `"confirmed": false` so the review page lists them.

## 3. Choose the mode

- `solid` for anything that must not be guessable: keys, tokens, passwords, codes. Short secrets can sometimes be read through a mosaic.
- `mosaic` for names, emails, notifications and tabs, where the shape of the screen should stay recognisable.
- Pad each box by 8–16 px and each time range by about 0.1 s. When the item moves (scrolling, typing, a pop-up sliding in), add keyframes at the start and end of the movement.

## 4. Check, then render

Run `--mask-preview brief.json: it writes frames with the confirmed masks applied (green outline) and the unconfirmed candidates (orange dashed, not applied). Show them to the user; fix boxes and times until they are happy. After `--render`, `project/checks.json` → `masks` confirms each applied mask was solid or 16 px blocks in sampled frames.

## Limits to tell the user

- Masks hide pixels only. If the narration says the private detail aloud, the audio still contains it; offer to re-record that part or trim it.
- The masks are burned into the delivered video and cards; the original recording is not changed.
- `--keep-work` keeps intermediate frames (already masked) in `output/.work`; without it they are deleted.
