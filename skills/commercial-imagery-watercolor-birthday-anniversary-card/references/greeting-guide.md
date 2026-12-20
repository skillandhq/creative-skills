# Greeting wording guide

## What the built-in wording is

When the brief leaves `headline`, `message` or `signoff` empty, the card uses built-in lines. They are common standard expressions for birthdays and anniversaries in English, Simplified Chinese, Japanese and Korean, composed mechanically from the occasion, the milestone, the tone and the names. They are a careful starting point, and the sender is the one who knows the relationship: please read every line once before printing or sending, and adjust anything that does not fit your relationship or local custom.

`greeting-notes.md` in the output folder lists every line on the card and marks it as "built-in common expression" or "your brief".

## Patterns

| Situation | English | 中文 | 日本語 | 한국어 |
|---|---|---|---|---|
| Birthday with age | Happy 30th, | 三十岁生日快乐 | 30歳のお誕生日おめでとう | 30번째 생일 축하해요 |
| Birthday | Happy Birthday, | 生日快乐 | お誕生日おめでとう | 생일 축하해요 |
| Wedding anniversary with years | Happy 10th Anniversary, | 结婚十周年快乐 | 結婚10周年おめでとう | 결혼 10주년 축하해요 |
| Together, with years | Happy 3rd Anniversary, | 相恋三周年快乐 | 3周年記念日おめでとう | 3주년 축하해요 |
| Salutation (warm) | name on its own line | 亲爱的… | …へ | …에게 |
| Sign-off (warm) | With love, … | —— … | …より | … 드림 |

`--tone formal` switches to the polite register: "Happy 30th Birthday,", "With warm wishes, …", 「致 …」「… 敬贺」, 「…おめでとうございます」, 「…을 축하드립니다」「… 올림」.

## Conventions the skill follows

- English ordinals: 1st, 2nd, 3rd, 4th, 11th, 12th, 13th, 21st, 22nd, 23rd.
- Chinese headlines write the number in Chinese numerals (十, 二十五, 一百零一); the wreath and the date line use Arabic digits.
- Dates: `18 October 2027`, `2027年10月18日`, `2027년 10월 18일`. The date comes from `event_date`; the birth date or wedding date is never printed.
- Japanese and Korean salutations attach to the name exactly as given. Add the honorific you want in `recipient` (for example `美咲さん`, `김 선생님`); the skill does not add さん or 님 for you.
- Traditional wedding-anniversary names (paper, wood, tin, crystal, china, silver, pearl, ruby, golden, diamond) follow a widely used list and appear only with `show_tradition: true`. Lists differ between countries; the run adds a `TRADITION_REVIEW` note.

## Words flagged for a second look

Your own text is never rewritten. When it contains wording that some people avoid on a celebration card, the run adds a `SENSITIVE_WORD` note and continues. Examples: 「死」「离别」「分手」 in Chinese; 「別れ」「切れ」「終わ」 in Japanese (traditional wedding taboo words); 「이별」「헤어」 in Korean; "funeral", "divorce", "over the hill" in English. The list is short and literal, so it can miss things and can flag harmless phrases. You decide.

## Things worth checking yourself

- Age on a card: in some families and cultures stating the age is welcome, in others it is not. Leave out `milestone` to avoid the number.
- Formal relationships (a manager, a client, an elder): use `--tone formal` and consider writing your own `message`.
- Korean and Japanese politeness levels depend on the relationship; the built-in warm tone is friendly-polite, the formal tone is honorific.
- Spelling of names, the number and the date. The skill checks that the number agrees with the dates; it cannot know whether the dates themselves are right.

## Photos of people

Use a photo only when you have the right to use it, and confirm that with `photo_authorized: true`. For a photo of a minor, also set `subject_is_minor: true` and `guardian_consent: true`. The photo never leaves your device; only a yes/no flag for the photo slot is sent for layout assembly.

## Sending

The skill produces files. It does not send, post or schedule anything, and it refuses briefs that ask for lists of recipients or bulk sending. Print the PDF or share the e-card image yourself.
