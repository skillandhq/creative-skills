"""Built-in wording in four languages: on-screen labels, document headings, guard messages."""

from __future__ import annotations

UI = {
    "en": {"highlights": "{n} highlights", "highlight1": "1 highlight", "pages": "{n} pages", "of": "{i} / {n}",
           "demo": "Demo data"},
    "zh": {"highlights": "{n} 个要点", "highlight1": "1 个要点", "pages": "{n} 张页面", "of": "{i} / {n}", "demo": "演示数据"},
    "ja": {"highlights": "見どころ {n} 点", "highlight1": "見どころ 1 点", "pages": "{n} ページ", "of": "{i} / {n}",
           "demo": "デモデータ"},
    "ko": {"highlights": "핵심 {n}곳", "highlight1": "핵심 1곳", "pages": "페이지 {n}장", "of": "{i} / {n}", "demo": "데모 데이터"},
}

RECIPES = {
    "en": {"rise": "Lie flat, then stand up", "skim": "Low pass over the page", "visit": "Fly to highlight {i}",
           "edge": "Edge-on slide", "punch": "Fast push, hard stop on highlight {i}", "reveal": "Pull back to the bench"},
    "zh": {"rise": "平躺后抬正", "skim": "贴页低飞", "visit": "飞到要点 {i} 并指点", "edge": "侧立滑过",
           "punch": "急推撞停在要点 {i}", "reveal": "拉远收尾"},
    "ja": {"rise": "寝かせてから起こす", "skim": "ページすれすれの低空移動", "visit": "見どころ {i} へ飛んで指す",
           "edge": "横から滑るように通過", "punch": "見どころ {i} へ急接近して停止", "reveal": "引いて締める"},
    "ko": {"rise": "눕혔다가 세우기", "skim": "페이지 위 저공 이동", "visit": "핵심 {i}로 날아가 가리키기", "edge": "옆으로 세워 지나가기",
           "punch": "핵심 {i}로 급전진 후 정지", "reveal": "뒤로 빠지며 마무리"},
}

DOCS = {
    "en": {
        "storyboard": "Storyboard", "shot": "Shot", "time": "Time", "move": "Camera move", "caption": "Caption",
        "audit": "Audit report", "inputs": "What was checked", "legibility": "Text legibility at each stop",
        "glyph": "page text about {px} px tall, lines keep {pct}% of their height, tilt {deg} deg",
        "scenic": "moving shot, tilt up to {deg} deg, side angle {yaw} deg, no reading asked",
        "reminders": "Before you publish", "local": "Measured on this computer", "contrast": "Colour contrast",
        "files": "Files", "project": "Project folder", "none": "none", "warnings": "Notes",
        "remind_rights": "Use screenshots of your own site or work you may show. You confirmed this in the brief.",
        "remind_third": "Photos, logos and fonts inside the page may belong to others; confirm you may show them in a video.",
        "remind_privacy": "Check every screenshot for names, emails, phone numbers, order numbers and avatars. "
                          "{n} area(s) were covered locally before rendering.",
        "remind_regions": "The numbered areas were framed from the brief you confirmed; look at the region check sheet again "
                          "if the page changed.",
        "remind_publish": "This kit makes files only. Uploading and posting stay with you.",
        "readme": "Everything needed to render this tour again is in this folder. Edit brief.json (captions, regions, "
                  "duration, style) and run the same command with a new task id. Changing only the quality "
                  "(--crf) or cutting the MP4 files with FFmpeg needs no new run.",
    },
    "zh": {
        "storyboard": "分镜表", "shot": "镜头", "time": "时间", "move": "运镜", "caption": "字幕",
        "audit": "审计报告", "inputs": "核对了什么", "legibility": "各停靠点的文字可读性",
        "glyph": "页面正文约 {px} px 高，行高保留 {pct}%，倾角 {deg} 度",
        "scenic": "运动镜头，最大俯仰 {deg} 度，侧向 {yaw} 度，不要求阅读",
        "reminders": "发布前请确认", "local": "本机实测", "contrast": "颜色对比度",
        "files": "文件", "project": "项目文件夹", "none": "无", "warnings": "提示",
        "remind_rights": "只使用你自己的网站或有权展示的作品截图；你已在简报中确认。",
        "remind_third": "页面里的照片、标志和字体可能属于第三方，请确认可以在视频中展示。",
        "remind_privacy": "逐张检查截图里的姓名、邮箱、电话、订单号和头像。渲染前已在本机遮盖 {n} 处。",
        "remind_regions": "编号区域按你确认过的简报框选；页面有改动时请重新查看区域确认图。",
        "remind_publish": "本工具只生成文件，上传与发布由你手动完成。",
        "readme": "重新渲染这条巡览片所需的内容都在本文件夹。修改 brief.json（字幕、区域、时长、风格）后，用新的任务号运行同一条命令。"
                  "只改画质（--crf）或用 FFmpeg 剪切 MP4 不需要重新运行。",
    },
    "ja": {
        "storyboard": "絵コンテ", "shot": "ショット", "time": "時間", "move": "カメラの動き", "caption": "字幕",
        "audit": "監査レポート", "inputs": "確認した内容", "legibility": "各停止位置での文字の読みやすさ",
        "glyph": "本文は約 {px} px、行の高さは {pct}% を維持、傾き {deg} 度",
        "scenic": "移動ショット、最大傾き {deg} 度、横向き {yaw} 度、読ませる場面ではありません",
        "reminders": "公開前の確認", "local": "この端末での実測", "contrast": "色のコントラスト",
        "files": "ファイル", "project": "プロジェクトフォルダ", "none": "なし", "warnings": "注意",
        "remind_rights": "自分のサイト、または掲載を許可された作品のスクリーンショットだけを使ってください。ブリーフで確認済みです。",
        "remind_third": "ページ内の写真、ロゴ、フォントは第三者のものかもしれません。動画で見せてよいか確認してください。",
        "remind_privacy": "氏名、メール、電話番号、注文番号、アイコンが写っていないか 1 枚ずつ確認してください。"
                          "レンダリング前に {n} か所をこの端末で隠しました。",
        "remind_regions": "番号付きの範囲は確認済みのブリーフに従っています。ページを変えた場合は範囲確認シートを見直してください。",
        "remind_publish": "このキットはファイルを作るだけです。アップロードと投稿はご自身で行ってください。",
        "readme": "このツアーを再レンダリングするために必要なものはすべてこのフォルダにあります。brief.json（字幕、範囲、長さ、スタイル）を"
                  "編集し、新しいタスク ID で同じコマンドを実行してください。画質（--crf）の変更や FFmpeg での MP4 の切り出しだけなら"
                  "再実行は不要です。",
    },
    "ko": {
        "storyboard": "스토리보드", "shot": "숏", "time": "시간", "move": "카메라 움직임", "caption": "자막",
        "audit": "감사 보고서", "inputs": "확인한 내용", "legibility": "각 정지 지점의 글자 가독성",
        "glyph": "본문 약 {px} px, 줄 높이 {pct}% 유지, 기울기 {deg}도",
        "scenic": "이동 숏, 최대 기울기 {deg}도, 측면 각도 {yaw}도, 읽기를 요구하지 않습니다",
        "reminders": "게시 전 확인", "local": "이 컴퓨터에서 측정", "contrast": "색 대비",
        "files": "파일", "project": "프로젝트 폴더", "none": "없음", "warnings": "참고",
        "remind_rights": "본인 사이트이거나 공개 권한이 있는 작업물의 스크린샷만 사용하세요. 브리프에서 확인하셨습니다.",
        "remind_third": "페이지 안의 사진, 로고, 글꼴은 제3자 소유일 수 있습니다. 영상에 노출해도 되는지 확인하세요.",
        "remind_privacy": "스크린샷마다 이름, 이메일, 전화번호, 주문 번호, 프로필 사진이 있는지 확인하세요. "
                          "렌더링 전에 {n}곳을 이 컴퓨터에서 가렸습니다.",
        "remind_regions": "번호가 붙은 영역은 확인하신 브리프대로 잡았습니다. 페이지가 바뀌면 영역 확인 시트를 다시 살펴보세요.",
        "remind_publish": "이 키트는 파일만 만듭니다. 업로드와 게시는 직접 하셔야 합니다.",
        "readme": "이 투어를 다시 렌더링하는 데 필요한 것은 모두 이 폴더에 있습니다. brief.json(자막, 영역, 길이, 스타일)을 수정한 뒤 "
                  "새 작업 ID로 같은 명령을 실행하세요. 화질(--crf)만 바꾸거나 FFmpeg로 MP4를 자르는 일은 다시 실행하지 않아도 됩니다.",
    },
}

ERRORS = {
    "RIGHTS_NOT_CONFIRMED": {
        "en": "Confirm that the screenshots show your own site or work you may show (rights.ownOrPermitted: true).",
        "zh": "请确认截图来自你自己的网站或有权展示的作品（rights.ownOrPermitted: true）。",
        "ja": "スクリーンショットが自分のサイトまたは掲載許可のある作品であることを確認してください（rights.ownOrPermitted: true）。",
        "ko": "스크린샷이 본인 사이트이거나 공개 권한이 있는 작업물임을 확인하세요(rights.ownOrPermitted: true)."},
    "THIRD_PARTY_NOT_CONFIRMED": {
        "en": "Confirm that third-party images and fonts inside the page may be shown (rights.thirdPartyCleared: true).",
        "zh": "请确认页面内第三方图片和字体可以展示（rights.thirdPartyCleared: true）。",
        "ja": "ページ内の第三者の画像とフォントを見せてよいことを確認してください（rights.thirdPartyCleared: true）。",
        "ko": "페이지 안의 제3자 이미지와 글꼴을 노출해도 되는지 확인하세요(rights.thirdPartyCleared: true)."},
    "PRIVACY_NOT_CHECKED": {
        "en": "Check the screenshots for personal data, cover it with `redact` rectangles, then set privacy.personalDataChecked: true.",
        "zh": "请先检查截图中的个人数据，用 `redact` 矩形遮盖后，再设置 privacy.personalDataChecked: true。",
        "ja": "スクリーンショット内の個人情報を確認し、`redact` の矩形で隠してから privacy.personalDataChecked: true を設定してください。",
        "ko": "스크린샷의 개인 정보를 확인하고 `redact` 사각형으로 가린 뒤 privacy.personalDataChecked: true로 설정하세요."},
    "REGIONS_NOT_CONFIRMED": {
        "en": "Show the region check sheet to the user (run with --preview-only), then set regionsConfirmed: true.",
        "zh": "请先把区域确认图给用户看（用 --preview-only 运行），确认后设置 regionsConfirmed: true。",
        "ja": "範囲確認シートをユーザーに見せ（--preview-only で実行）、確認後に regionsConfirmed: true を設定してください。",
        "ko": "영역 확인 시트를 사용자에게 보여 주고(--preview-only로 실행) 확인 후 regionsConfirmed: true로 설정하세요."},
    "STOP_TILT_TOO_STEEP": {
        "en": "A reading stop tilted {deg} deg squeezes text lines too much; keep stopTiltDeg at {limit} or less.",
        "zh": "停靠点倾斜 {deg} 度会把文字行压得过扁；stopTiltDeg 请不超过 {limit}。",
        "ja": "停止位置を {deg} 度傾けると文字がつぶれます。stopTiltDeg は {limit} 以下にしてください。",
        "ko": "정지 지점을 {deg}도 기울이면 글줄이 지나치게 눌립니다. stopTiltDeg는 {limit} 이하로 두세요."},
    "TEXT_TOO_SMALL_AT_STOP": {
        "en": "At this stop the page text would be about {px} px tall on the {ratio} canvas (floor {floor} px). "
              "Frame a smaller area or raise bodyTextPx if the page text is larger.",
        "zh": "该停靠点在 {ratio} 画幅上页面文字只有约 {px} px 高（下限 {floor} px）。请框选更小的区域，或在页面文字更大时调高 bodyTextPx。",
        "ja": "この停止位置では {ratio} でページの文字が約 {px} px になります（下限 {floor} px）。範囲を小さくするか、"
              "ページの文字が大きい場合は bodyTextPx を上げてください。",
        "ko": "이 정지 지점에서는 {ratio} 화면에서 페이지 글자가 약 {px} px입니다(하한 {floor} px). 영역을 더 작게 잡거나 "
              "페이지 글자가 더 크면 bodyTextPx를 올리세요."},
    "JOB_TOO_LARGE": {
        "en": "This job is too large for one run ({detail}). Use fewer or smaller screenshots, or split it into two tours.",
        "zh": "本次任务超出单次上限（{detail}）。请减少截图数量或尺寸，或拆成两条巡览片。",
        "ja": "この作業は 1 回の上限を超えています（{detail}）。スクリーンショットを減らすか小さくするか、2 本に分けてください。",
        "ko": "이 작업은 한 번에 처리할 수 있는 한도를 넘었습니다({detail}). 스크린샷 수나 크기를 줄이거나 두 편으로 나누세요."},
}


def ui(lang: str, key: str, **values) -> str:
    return UI[lang][key].format(**values)


def highlights(lang: str, count: int) -> str:
    return UI[lang]["highlight1"] if count == 1 else UI[lang]["highlights"].format(n=count)


def recipe(lang: str, key: str, index: int = 0) -> str:
    return RECIPES[lang][key].format(i=index)


def doc(lang: str, key: str, **values) -> str:
    return DOCS[lang][key].format(**values)


def error(lang: str, code: str, fallback: str = "", **values) -> str:
    table = ERRORS.get(code)
    if not table:
        return fallback
    return table[lang].format(**values)
