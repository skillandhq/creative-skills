# Compliance rules

These rules are enforced in the core step. A stopped run names the code and the field, writes nothing and can be repeated with the same task ID after the brief is fixed.

## Images and people

- `IMAGE_RIGHTS_UNCONFIRMED`: any image needs `rights.images_cleared: true`. Use only pictures you made, licensed or were given permission to publish.
- `PORTRAIT_CONSENT_REQUIRED`: `rights.people_in_images` must be answered. When people are recognisable, `rights.people_consent` must be `true`, meaning each person agreed to this use. The agent asks the user and records the user's answer; it does not answer for the user.
- `AI_LABEL_REMINDER`: with `rights.contains_ai_imagery: true` the run reminds you to add the label each platform requires. The video itself carries no label.
- Images are read on this machine only. The core step receives whether a card has an image and its width and height.

## Sound

- No music is added and none is bundled. A `music` field stops the run with `MUSIC_NOT_INCLUDED`; add a licensed track later in your editor if you want one.
- `--voiceover` adds your own narration file as the audio track. It needs `voice` timestamps (`VOICEOVER_NEEDS_TIMESTAMPS`), so that the type follows the speech. Use only recordings you have the right to publish.

## Timing and motion safety

- `VOICE_PARTIAL`, `VOICE_ORDER`: timestamps cover every card and the closing, ascend and do not overlap.
- `CUE_TOO_DENSE`: sentence starts are at least 0.4 s apart. Together with the tempo range (`TEMPO_OUT_OF_RANGE`, 60 to 140 BPM) this keeps the motion at no more than 3 scale hits in any second. The style has no full-frame luminance flashes; cuts are wipes.
- `CARD_TOO_SHORT`: a card stays at least 1.6 s. `DURATION_TOO_LONG`: the video is at most 90 s.
- `READING_SPEED` (reminder): a sentence is spoken faster than a caption can comfortably be read.

## Text

- On-screen text and captions carry the wording and digits of the brief unchanged. The only transformation is capitals for Latin display lines. The audit report lists every on-screen item, and the browser audit confirms each is present.
- `TEXT_TOO_LONG`, `TEXT_DOES_NOT_FIT`: type is never shrunk below the floor of a frame (see `references/style-spec.md`); shorten the named field instead.
- `UNSAFE_TEXT`: control characters and markup brackets are refused.
- A web address is shown as plain text. The video contains no links, scripts or external resources.

## Publishing

The skill renders files on your machine. It does not post, schedule or send anything; review the video and publish it yourself (`PUBLISH_BY_HAND`).

## Fonts

Barlow, Barlow Condensed, DM Serif Display and the Noto Sans families are under the SIL Open Font License. They are not bundled; see `references/fonts.md`.
