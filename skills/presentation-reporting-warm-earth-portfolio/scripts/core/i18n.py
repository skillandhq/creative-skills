"""Fixed wording of the portfolio in English, Chinese, Japanese and Korean."""

from __future__ import annotations

VALID_LANGS = ("en", "zh", "ja", "ko")

LABELS = {
    "portfolio": {"en": "Portfolio", "zh": "作品集", "ja": "ポートフォリオ", "ko": "포트폴리오"},
    "about": {"en": "About", "zh": "关于", "ja": "プロフィール", "ko": "소개"},
    "works": {"en": "Selected works", "zh": "作品选", "ja": "作品一覧", "ko": "주요 작업"},
    "details": {"en": "Details", "zh": "细节", "ja": "ディテール", "ko": "디테일"},
    "process": {"en": "Process", "zh": "工作方法", "ja": "制作プロセス", "ko": "작업 과정"},
    "record": {"en": "Record", "zh": "经历与记录", "ja": "活動歴", "ko": "이력"},
    "exhibitions": {"en": "Exhibitions", "zh": "展览", "ja": "展示", "ko": "전시"},
    "clients": {"en": "Clients", "zh": "合作客户", "ja": "クライアント", "ko": "클라이언트"},
    "recognition": {"en": "Recognition", "zh": "奖项与收录", "ja": "受賞・掲載", "ko": "수상 및 게재"},
    "contact": {"en": "Contact", "zh": "联系", "ja": "連絡先", "ko": "연락처"},
    "year": {"en": "Year", "zh": "年份", "ja": "制作年", "ko": "연도"},
    "role": {"en": "Role", "zh": "角色", "ja": "担当", "ko": "역할"},
    "materials": {"en": "Materials", "zh": "材料", "ja": "素材", "ko": "재료"},
    "dimensions": {"en": "Dimensions", "zh": "尺寸", "ja": "サイズ", "ko": "크기"},
    "location": {"en": "Location", "zh": "地点", "ja": "場所", "ko": "장소"},
    "client": {"en": "Client", "zh": "委托方", "ja": "依頼主", "ko": "의뢰처"},
    "email": {"en": "Email", "zh": "邮箱", "ja": "メール", "ko": "이메일"},
    "website": {"en": "Website", "zh": "网站", "ja": "ウェブサイト", "ko": "웹사이트"},
    "social": {"en": "Social", "zh": "社交账号", "ja": "SNS", "ko": "SNS"},
    "phone": {"en": "Phone", "zh": "电话", "ja": "電話", "ko": "전화"},
    "availability": {"en": "Availability", "zh": "档期", "ja": "受付状況", "ko": "작업 가능 시기"},
    "photo": {"en": "Image", "zh": "图片", "ja": "画像", "ko": "이미지"},
    "ai_image": {"en": "AI-generated image", "zh": "AI 生成图片", "ja": "AI 生成画像", "ko": "AI 생성 이미지"},
    "own_work": {"en": "Own work", "zh": "本人作品", "ja": "自主制作", "ko": "본인 작업"},
    "client_work": {
        "en": "Client work, shown with permission", "zh": "委托作品，经许可展示",
        "ja": "受託制作・許可を得て掲載", "ko": "의뢰 작업, 허락을 받아 게재",
    },
    "under_nda": {
        "en": "Shown within cleared confidentiality terms", "zh": "在保密协议许可范围内展示",
        "ja": "秘密保持契約の許可範囲内で掲載", "ko": "비밀유지계약의 허용 범위 안에서 게재",
    },
    "image_missing": {"en": "Image to be added", "zh": "待补图片", "ja": "画像は後日追加", "ko": "이미지 추가 예정"},
    "closing_rights": {
        "en": "All works \u00a9 {name}. Client work is shown with permission.",
        "zh": "全部作品 \u00a9 {name}。委托作品均经许可展示。",
        "ja": "掲載作品 \u00a9 {name}。受託制作は許可を得て掲載しています。",
        "ko": "모든 작업 \u00a9 {name}. 의뢰 작업은 허락을 받아 실었습니다.",
    },
    "closing_default": {
        "en": "Thank you for looking.", "zh": "感谢观看。", "ja": "ご覧いただきありがとうございます。",
        "ko": "봐 주셔서 감사합니다.",
    },
}

NOTES = {
    "cover": {
        "en": "Opening: introduce yourself in one sentence, then say what this selection covers ({n} works).",
        "zh": "开场：用一句话介绍自己，再说明这份作品选的范围（共 {n} 件）。",
        "ja": "導入：ひとことで自己紹介し、この選集の範囲（全 {n} 点）を伝えます。",
        "ko": "도입: 한 문장으로 자신을 소개하고 이 선집의 범위(총 {n}점)를 말합니다.",
    },
    "about": {
        "en": "Keep this under a minute. Every fact here comes from your brief; say only what you can back up.",
        "zh": "这一页控制在一分钟内。页面事实全部来自你的简报，只讲能拿出依据的内容。",
        "ja": "このページは 1 分以内で。記載内容はすべてブリーフ由来です。裏付けのあることだけを話します。",
        "ko": "이 페이지는 1분 안에 마칩니다. 내용은 모두 브리프에서 왔으니 근거가 있는 것만 말합니다.",
    },
    "works": {
        "en": "Use the list as a map; ask which work the listener wants to hear about first.",
        "zh": "把目录当作地图，可以先问对方最想听哪一件。",
        "ja": "一覧を地図として使い、どの作品から聞きたいかを尋ねます。",
        "ko": "목록을 지도처럼 쓰고, 어떤 작업부터 듣고 싶은지 물어봅니다.",
    },
    "project": {
        "en": "{title}: say the brief, your role ({role}) and one decision you made. Rights: {rights}.",
        "zh": "{title}：讲清委托或起因、你的角色（{role}）和你做的一个决定。授权：{rights}。",
        "ja": "{title}：依頼内容、担当（{role}）、自分で下した判断をひとつ話します。権利：{rights}。",
        "ko": "{title}: 의뢰 내용, 역할({role}), 직접 내린 결정 하나를 말합니다. 권리: {rights}.",
    },
    "details": {
        "en": "{title}, details: point at the making, the joints, the surface. Let the pictures carry it.",
        "zh": "{title} 细节：指给对方看做法、接合与表面，让图片自己说话。",
        "ja": "{title} のディテール：作り方、接合、表面を指し示し、写真に語らせます。",
        "ko": "{title} 디테일: 만드는 방식, 이음새, 표면을 짚어 주고 사진이 말하게 둡니다.",
    },
    "process": {
        "en": "Walk through the steps in order; one sentence each is enough.",
        "zh": "按顺序讲每一步，每步一句话就够。",
        "ja": "手順を順番に、各ステップひとことで十分です。",
        "ko": "단계를 순서대로, 단계마다 한 문장이면 충분합니다.",
    },
    "record": {
        "en": "Entries are listed as given in the brief. Be ready to show a source for each one.",
        "zh": "条目按简报原样列出。请准备好每一条的出处。",
        "ja": "項目はブリーフのまま掲載しています。それぞれの出典を示せるようにしておきます。",
        "ko": "항목은 브리프 그대로 실었습니다. 각각의 출처를 보여 줄 수 있게 준비합니다.",
    },
    "contact": {
        "en": "Close with how to reach you and when you are available.",
        "zh": "收尾：说明联系方式和可合作的时间。",
        "ja": "締めくくり：連絡方法と対応可能な時期を伝えます。",
        "ko": "마무리: 연락 방법과 작업 가능한 시기를 알립니다.",
    },
}

BLOCK_HINT = {
    "en": "Nothing was produced. Correct the items above in the brief and run again.",
    "zh": "未生成任何文件。请按上面的条目修改简报后重新运行。",
    "ja": "ファイルは生成していません。上記の項目をブリーフで修正してから再実行してください。",
    "ko": "파일을 만들지 않았습니다. 위 항목을 브리프에서 고친 뒤 다시 실행해 주세요.",
}


def label(lang: str, key: str) -> str:
    table = LABELS[key]
    return table.get(lang) or table["en"]


def note(lang: str, key: str, **kw) -> str:
    table = NOTES[key]
    return (table.get(lang) or table["en"]).format(**kw)
