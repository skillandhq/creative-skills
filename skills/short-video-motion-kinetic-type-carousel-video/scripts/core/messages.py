"""Guard and reminder messages in the four delivery languages."""

from __future__ import annotations

MESSAGES = {
    "MISSING_FIELD": {
        "en": "`{field}` is required.", "zh": "缺少必填项 `{field}`。",
        "ja": "`{field}` は必須です。", "ko": "`{field}` 항목이 필요합니다."},
    "INVALID_OPTION": {
        "en": "`{field}` must be one of: {allowed}.", "zh": "`{field}` 只能取：{allowed}。",
        "ja": "`{field}` は次のいずれかにしてください：{allowed}。", "ko": "`{field}` 값은 {allowed} 중 하나여야 합니다."},
    "CARD_COUNT": {
        "en": "Give 2 to 12 cards (got {n}).", "zh": "卡片数量需要 2 到 12 张（现在是 {n} 张）。",
        "ja": "カードは 2〜12 枚にしてください（現在 {n} 枚）。", "ko": "카드는 2~12장이어야 합니다(현재 {n}장)."},
    "POINT_COUNT": {
        "en": "A card takes at most 3 points (got {n}).", "zh": "每张卡片最多 3 条要点（现在是 {n} 条）。",
        "ja": "1 枚のカードの要点は 3 つまでです（現在 {n}）。", "ko": "카드 한 장의 요점은 최대 3개입니다(현재 {n}개)."},
    "TEXT_TOO_LONG": {
        "en": "`{field}` is {n} characters; the limit for big type is {limit}. Shorten it.",
        "zh": "`{field}` 有 {n} 个字符，大字版式上限是 {limit}，请缩短。",
        "ja": "`{field}` は {n} 文字です。大きな文字組みの上限は {limit} 文字なので短くしてください。",
        "ko": "`{field}` 은(는) {n}자입니다. 큰 글자 레이아웃 한도는 {limit}자이니 줄여 주세요."},
    "TEXT_DOES_NOT_FIT": {
        "en": "`{field}` would be set below {limit} px in {ratio}. Shorten it or remove a point.",
        "zh": "`{field}` 在 {ratio} 画幅里会小于 {limit} px，请缩短文字或减少一条要点。",
        "ja": "`{field}` は {ratio} で {limit} px 未満になります。短くするか要点を減らしてください。",
        "ko": "`{field}` 은(는) {ratio} 에서 {limit} px 미만이 됩니다. 문구를 줄이거나 요점을 하나 빼 주세요."},
    "UNSAFE_TEXT": {
        "en": "`{field}` contains control characters or markup brackets.", "zh": "`{field}` 含有控制字符或尖括号。",
        "ja": "`{field}` に制御文字またはタグ用の括弧が含まれています。", "ko": "`{field}` 에 제어 문자나 꺾쇠괄호가 들어 있습니다."},
    "IMAGE_RIGHTS_UNCONFIRMED": {
        "en": "Set `rights.images_cleared` to true once you hold the right to publish every image.",
        "zh": "确认每张图片都有权发布后，把 `rights.images_cleared` 设为 true。",
        "ja": "すべての画像を公開する権利を確認したうえで `rights.images_cleared` を true にしてください。",
        "ko": "모든 이미지의 게시 권리를 확인한 뒤 `rights.images_cleared` 를 true 로 설정하세요."},
    "PORTRAIT_CONSENT_REQUIRED": {
        "en": "The images show people: set `rights.people_consent` to true after each person agreed to this use.",
        "zh": "图片里有人物：取得每位人物对本次用途的授权后，把 `rights.people_consent` 设为 true。",
        "ja": "画像に人物が写っています。本人の同意を得たうえで `rights.people_consent` を true にしてください。",
        "ko": "이미지에 인물이 있습니다. 각 인물의 동의를 받은 뒤 `rights.people_consent` 를 true 로 설정하세요."},
    "IMAGE_TOO_SMALL": {
        "en": "`{field}` is {w}x{h} px; use at least 640x400 so it stays sharp.",
        "zh": "`{field}` 只有 {w}x{h} px，至少需要 640x400 才能保持清晰。",
        "ja": "`{field}` は {w}x{h} px です。鮮明さを保つには 640x400 以上にしてください。",
        "ko": "`{field}` 은(는) {w}x{h} px 입니다. 선명도를 위해 640x400 이상을 사용하세요."},
    "VOICE_PARTIAL": {
        "en": "Give `voice` timestamps for every card and the closing, or for none.",
        "zh": "`voice` 时间戳要么每张卡片和结尾都给，要么都不给。",
        "ja": "`voice` のタイムスタンプは全カードとエンディングに付けるか、すべて省略してください。",
        "ko": "`voice` 타임스탬프는 모든 카드와 엔딩에 주거나 전부 생략하세요."},
    "VOICE_ORDER": {
        "en": "`{field}`: timestamps must ascend without overlap (start < end, each start at or after the previous end).",
        "zh": "`{field}`：时间戳必须递增且不重叠（start < end，且不早于上一句的 end）。",
        "ja": "`{field}`：タイムスタンプは重ならず昇順にしてください（start < end、前の end 以降）。",
        "ko": "`{field}`: 타임스탬프는 겹치지 않고 오름차순이어야 합니다(start < end, 이전 end 이후)."},
    "CUE_TOO_DENSE": {
        "en": "`{field}` starts {gap} s after the previous sentence; hits closer than 0.4 s would flicker.",
        "zh": "`{field}` 距上一句只有 {gap} 秒；间隔小于 0.4 秒的顿点会造成闪烁。",
        "ja": "`{field}` は前の文から {gap} 秒後です。0.4 秒未満の間隔はちらつきの原因になります。",
        "ko": "`{field}` 은(는) 앞 문장 뒤 {gap}초에 시작합니다. 0.4초 미만 간격은 깜박임을 일으킵니다."},
    "CARD_TOO_SHORT": {
        "en": "`{field}` lasts {sec} s; a card needs at least 1.6 s on screen.",
        "zh": "`{field}` 只有 {sec} 秒；每张卡片至少在画面上停留 1.6 秒。",
        "ja": "`{field}` は {sec} 秒です。カードは 1.6 秒以上表示してください。",
        "ko": "`{field}` 은(는) {sec}초입니다. 카드는 최소 1.6초 동안 보여야 합니다."},
    "TEMPO_OUT_OF_RANGE": {
        "en": "`bpm` must be between 60 and 140 (got {n}).", "zh": "`bpm` 需在 60 到 140 之间（现在是 {n}）。",
        "ja": "`bpm` は 60〜140 にしてください（現在 {n}）。", "ko": "`bpm` 은 60~140 사이여야 합니다(현재 {n})."},
    "DURATION_TOO_LONG": {
        "en": "The video would run {sec} s; the limit is 90 s. Use fewer cards or split it.",
        "zh": "视频将长达 {sec} 秒，上限是 90 秒。请减少卡片或拆成两条。",
        "ja": "動画は {sec} 秒になります。上限は 90 秒です。カードを減らすか分割してください。",
        "ko": "영상 길이가 {sec}초가 됩니다. 한도는 90초이니 카드를 줄이거나 나눠 주세요."},
    "MUSIC_NOT_INCLUDED": {
        "en": "This skill adds no music. Remove `music`; add your own track later in your editor.",
        "zh": "本款不配乐。请删除 `music` 字段；需要音乐请之后在剪辑软件里自行添加。",
        "ja": "このスキルは音楽を追加しません。`music` を削除し、必要なら後で編集ソフトで追加してください。",
        "ko": "이 스킬은 음악을 넣지 않습니다. `music` 을 삭제하고 필요하면 나중에 편집기에서 추가하세요."},
    "VOICEOVER_NEEDS_TIMESTAMPS": {
        "en": "A voice-over file was given without `voice` timestamps; add them so the type can follow the speech.",
        "zh": "提供了配音文件但没有 `voice` 时间戳；请补上逐句时间戳，大字才能跟着语音走。",
        "ja": "ナレーション音声がありますが `voice` のタイムスタンプがありません。文字を音声に合わせるため追加してください。",
        "ko": "보이스오버 파일은 있지만 `voice` 타임스탬프가 없습니다. 글자가 음성을 따라가도록 추가하세요."},
    "JOB_TOO_LARGE": {
        "en": "This job is too large for one run ({n} bytes, budget {limit}). Use fewer cards or fewer ratios.",
        "zh": "本次任务超出单次体积预算（{n} 字节，预算 {limit}）。请减少卡片或画幅。",
        "ja": "このジョブは 1 回の実行には大きすぎます（{n} バイト、上限 {limit}）。カードか比率を減らしてください。",
        "ko": "이 작업은 한 번에 처리하기에 너무 큽니다({n}바이트, 한도 {limit}). 카드나 비율을 줄여 주세요."},
    "AI_LABEL_REMINDER": {
        "en": "Images are marked as AI-generated: add the label each platform requires when you post.",
        "zh": "图片标记为 AI 生成：发布时请按各平台要求添加 AI 生成标识。",
        "ja": "画像は AI 生成と指定されています。投稿時に各プラットフォームが求める表示を付けてください。",
        "ko": "이미지가 AI 생성으로 표시되어 있습니다. 게시할 때 각 플랫폼이 요구하는 표시를 추가하세요."},
    "READING_SPEED": {
        "en": "`{field}` is spoken fast ({rate} per second); the caption may be hard to read.",
        "zh": "`{field}` 语速较快（每秒 {rate}），字幕可能来不及读。",
        "ja": "`{field}` は読み上げが速めです（毎秒 {rate}）。字幕が読みにくい可能性があります。",
        "ko": "`{field}` 은(는) 말이 빠릅니다(초당 {rate}). 자막을 읽기 어려울 수 있습니다."},
    "PUBLISH_BY_HAND": {
        "en": "Silent by default; review the video and post it yourself.",
        "zh": "默认静音；请自行检查成片后手动发布。",
        "ja": "既定では無音です。動画を確認してからご自身で投稿してください。",
        "ko": "기본은 무음입니다. 영상을 확인한 뒤 직접 게시하세요."},
}


def message(code: str, lang: str, **fields) -> str:
    table = MESSAGES.get(code) or {}
    template = table.get(lang) or table.get("en") or code
    return template.format(**fields)


def issue(code: str, lang: str, field: str = "", **fields) -> dict:
    return {"code": code, "field": field, "message": message(code, lang, field=field, **fields)}
