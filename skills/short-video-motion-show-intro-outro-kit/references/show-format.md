# show.json

One UTF-8 JSON file per episode. Only `show` and `host` are required. Write exactly what the user gave;
leave out what they did not give rather than guessing.

## Example

```json
{
  "show": "Second Draft",
  "lang": "en",
  "host": {"name": "Mara Quill", "title": "Host and editor"},
  "episode": {"number": 12, "title": "The messy middle"},
  "guests": [
    {"name": "Ilya Fenn", "title": "Editor"}
  ],
  "chapters": ["Opening the notebook", "The messy middle", "What we cut"],
  "next_episode": "Cutting the first chapter",
  "handle": "@seconddraftshow",
  "brand": {"accent": "#2A9D8F"},
  "options": {"lower_third_seconds": 6, "outro_seconds": 5}
}
```

A mixed-language show:

```json
{
  "show": "夜读笔记",
  "lang": "zh",
  "host": {"name": "林知夏", "title": "主持人", "romanized": "Lin Zhixia"},
  "guests": [
    {"name": "佐藤 美咲", "title": "翻訳家", "lang": "ja"},
    {"name": "김서윤", "title": "편집자"},
    {"name": "Ilya Fenn", "title": "Editor"}
  ],
  "chapters": ["开场", "为什么重读"]
}
```

## Fields

| Field | Type, limit | Used for |
|---|---|---|
| `show` | text, ≤ 60 characters, required | intro, outro, corner bug |
| `lang` | `en`, `zh`, `ja` or `ko` (default `en`) | language of the default lines (subtitle, outro, chapter labels) |
| `host` | name text, or `{name, title, label, romanized, lang}`, required | intro subtitle, the first lower third |
| `host.name` | text, ≤ 48 | exactly as given |
| `host.title` | text, ≤ 60 | second line of the lower third |
| `host.label` | text, ≤ 16 | small tag above the name (default "Host" in the show's language) |
| `host.romanized` | text, ≤ 48 | Latin spelling under a Chinese, Japanese or Korean name (Broadcast Desk) |
| `host.lang` | `en`, `zh`, `ja`, `ko` | only when the name's script is ambiguous (for example Japanese names in kanji only) |
| `episode` | number, or `{number, title}`; number up to 4 digits plus an optional letter | "EP 12" block, default subtitle |
| `guests` | list of names or objects like `host`, ≤ 12 | one lower third each, label "Guest" by default |
| `chapters` | list of titles (or `{title}`), ≤ 20, each ≤ 70 | one full-frame card and one corner card each, labelled "Part 1" … |
| `subtitle` | text, ≤ 70 | replaces the default "with <host> · Episode <n>" line |
| `next_episode` | text, ≤ 70 | outro main line, labelled "Next episode" |
| `outro_line` | text, ≤ 70 | replaces the outro main line and its label |
| `handle` | text, ≤ 48 | outro small line and corner bug, after the show name |
| `brand` | object, or the path of a brand JSON next to show.json | `accent` (#RRGGBB) and `handle`; other keys are ignored |
| `options.lower_third_seconds` | 4.2–11.2 (default 6) | total length of each lower third; about 3–10 s fully on screen |
| `options.outro_seconds` | 5, 10 or 20 (default 5) | outro length, for end screens of different lengths |
| `options.lowercase_title` | true / false | sets the show name in lower case |
| `look` | written by the kit | the season look: preset, seed, palette, rhythm and card; keep it for the next episode |

## Default lines

When a line is not given the kit fills it from a fixed table in the show's language and lists it under
"Default lines used" in the run summary and `TEMPLATE.md`:

| Line | en | zh | ja | ko |
|---|---|---|---|---|
| Subtitle | with &lt;host&gt; · Episode 12 | 主持：&lt;host&gt; · 第 12 期 | ホスト：&lt;host&gt;・第12回 | 진행: &lt;host&gt; · 12회 |
| Outro label, line | Thanks for watching / See you next time | 感谢收看 / 下期见 | ご視聴ありがとうございました / また次回 | 시청해 주셔서 감사합니다 / 다음에 또 만나요 |
| Outro label with `next_episode` | Next episode | 下期预告 | 次回予告 | 다음 회 |
| Chapter label | Part 2 | 第 2 章 | 第2章 | 2장 |
| Person tags | Host / Guest | 主持 / 嘉宾 | ホスト / ゲスト | 진행 / 게스트 |

Names, titles, the show name, chapter titles and episode facts are never filled in.

## Errors the kit stops on

- `show` or `host` missing, or a guest or chapter without a name or title: the summary lists every missing
  field at once.
- A text longer than its limit, or containing invisible control characters.
- A text that does not fit its plate at the smallest size step: the run names the element and the text;
  shorten it or give a second-line title.
- A character that no installed font for that language can draw.
- `lang`, `episode.number`, `brand.accent` or an option outside the values above.
