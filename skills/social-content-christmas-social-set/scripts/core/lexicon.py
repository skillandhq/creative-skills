"""Four-language wording for the Christmas Social Set: labels, greetings, dates and guard messages.

Greeting lines are common standard expressions for each language. They are a starting point:
the person who posts should review them against local custom before publishing.
"""

from __future__ import annotations

LABELS = {
    "en": {
        "type.preorder": "Holiday pre-order", "type.hours": "Holiday hours", "type.offer": "Holiday offer",
        "order_by": "Order by", "pickup": "Pickup", "valid": "Valid", "through": "Through", "code": "Code",
        "closed": "Closed", "list.preorder": "On the pre-order list", "list.hours": "When we are open",
        "list.offer": "Included in the offer", "hours.range": "Open", "off": "{pct}% off",
        "demo": "", "from_us": "From all of us at {brand}", "tz": "All times {tz}",
        "open": "Pre-orders open", "was": "was",
    },
    "zh": {
        "type.preorder": "节日预订", "type.hours": "节日营业时间", "type.offer": "节日优惠",
        "order_by": "预订截止", "pickup": "取货", "valid": "有效期", "through": "截至", "code": "优惠码",
        "closed": "休息", "list.preorder": "可预订清单", "list.hours": "营业安排",
        "list.offer": "优惠包含", "hours.range": "营业", "off": "{fold}折",
        "demo": "", "from_us": "{brand} 全体伙伴敬上", "tz": "时间均为 {tz}",
        "open": "预订开始", "was": "原价",
    },
    "ja": {
        "type.preorder": "ホリデー予約", "type.hours": "年末の営業時間", "type.offer": "ホリデー特典",
        "order_by": "ご予約締切", "pickup": "お受け取り", "valid": "有効期間", "through": "期限", "code": "コード",
        "closed": "休業", "list.preorder": "ご予約メニュー", "list.hours": "営業のご案内",
        "list.offer": "対象商品", "hours.range": "営業", "off": "{pct}%OFF",
        "demo": "", "from_us": "{brand} スタッフ一同", "tz": "時刻はすべて{tz}",
        "open": "ご予約開始", "was": "通常",
    },
    "ko": {
        "type.preorder": "홀리데이 사전 예약", "type.hours": "연말 영업 안내", "type.offer": "홀리데이 혜택",
        "order_by": "예약 마감", "pickup": "픽업", "valid": "적용 기간", "through": "마감", "code": "코드",
        "closed": "휴무", "list.preorder": "예약 가능 메뉴", "list.hours": "영업 일정",
        "list.offer": "혜택 대상", "hours.range": "영업", "off": "{pct}% 할인",
        "demo": "", "from_us": "{brand} 임직원 일동", "tz": "모든 시간은 {tz} 기준",
        "open": "예약 시작", "was": "정가",
    },
}

GREETINGS = {
    "christmas": {
        "en": ("Merry Christmas", "Wishing you a warm and joyful season."),
        "zh": ("圣诞快乐", "愿这个冬天温暖明亮，心想事成。"),
        "ja": ("メリークリスマス", "あたたかく、すてきな冬をお過ごしください。"),
        "ko": ("메리 크리스마스", "따뜻하고 행복한 연말 보내세요."),
    },
    "neutral": {
        "en": ("Happy Holidays", "Wishing you a warm and joyful season."),
        "zh": ("节日快乐", "愿这个冬天温暖明亮，心想事成。"),
        "ja": ("ハッピーホリデー", "あたたかく、すてきな冬をお過ごしください。"),
        "ko": ("해피 홀리데이", "따뜻하고 행복한 연말 보내세요."),
    },
}

DEFAULT_TAGS = {
    "christmas": {"en": ["Christmas", "MerryChristmas"], "zh": ["圣诞节", "圣诞快乐"],
                  "ja": ["クリスマス", "メリークリスマス"], "ko": ["크리스마스", "메리크리스마스"]},
    "neutral": {"en": ["HappyHolidays", "HolidaySeason"], "zh": ["节日快乐", "冬日限定"],
                "ja": ["ホリデーシーズン", "冬のごあいさつ"], "ko": ["해피홀리데이", "연말"]},
}

WEEKDAYS = {
    "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
    "zh": ("周一", "周二", "周三", "周四", "周五", "周六", "周日"),
    "ja": ("月", "火", "水", "木", "金", "土", "日"),
    "ko": ("월", "화", "수", "목", "금", "토", "일"),
}
WEEKDAY_ALIASES = (
    ("mon", "monday", "周一", "星期一", "月", "月曜", "月曜日", "월", "월요일"),
    ("tue", "tues", "tuesday", "周二", "星期二", "火", "火曜", "火曜日", "화", "화요일"),
    ("wed", "wednesday", "周三", "星期三", "水", "水曜", "水曜日", "수", "수요일"),
    ("thu", "thur", "thurs", "thursday", "周四", "星期四", "木", "木曜", "木曜日", "목", "목요일"),
    ("fri", "friday", "周五", "星期五", "金", "金曜", "金曜日", "금", "금요일"),
    ("sat", "saturday", "周六", "星期六", "土", "土曜", "土曜日", "토", "토요일"),
    ("sun", "sunday", "周日", "周天", "星期日", "星期天", "日", "日曜", "日曜日", "일", "일요일"),
)
MONTHS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

# Third-party characters, titles and brands that must not appear in a holiday post without a licence.
THIRD_PARTY_TERMS = (
    "grinch", "rudolph", "frosty the snowman", "elf on the shelf", "mickey", "minnie mouse", "disney",
    "elsa", "olaf", "snoopy", "charlie brown", "peanuts gang", "hello kitty", "sanrio", "pokemon",
    "pikachu", "minions", "home alone", "polar express", "nightmare before christmas", "jack skellington",
    "coca-cola", "coca cola", "starbucks", "mariah carey", "all i want for christmas is you",
    "格林奇", "鲁道夫", "米奇", "迪士尼", "冰雪奇缘", "艾莎", "雪宝", "史努比", "凯蒂猫", "三丽鸥",
    "宝可梦", "皮卡丘", "小黄人", "小鬼当家", "可口可乐", "星巴克",
    "グリンチ", "ルドルフ", "ミッキー", "ディズニー", "アナと雪の女王", "エルサ", "オラフ", "スヌーピー",
    "ハローキティ", "サンリオ", "ポケモン", "ピカチュウ", "ミニオン", "ホーム・アローン", "コカ・コーラ",
    "スターバックス",
    "그린치", "루돌프", "미키", "디즈니", "겨울왕국", "엘사", "올라프", "스누피", "헬로키티", "산리오",
    "포켓몬", "피카츄", "미니언즈", "나 홀로 집에", "코카콜라", "스타벅스",
)

NATIONAL_SYMBOL_TERMS = (
    "national flag", "national emblem", "coat of arms", "state seal", "stars and stripes", "union jack",
    "国旗", "国徽", "国章", "五星红旗", "星条旗", "国歌", "日の丸", "日章旗", "国旗掲揚",
    "태극기", "국기", "국장", "애국가",
)

ABSOLUTE_CLAIMS = (
    "全网最低", "史上最低", "最低价", "销量第一", "全国第一", "世界第一", "国家级", "顶级", "绝无仅有", "第一品牌",
    "lowest price guaranteed", "best in the world", "world's best", "no. 1 in", "#1 in", "guaranteed best",
    "日本一", "業界no.1", "業界ナンバーワン", "最安値", "世界一",
    "최저가", "업계 1위", "세계 최고", "국내 최고", "국내 1위",
)

# In the neutral greeting style these explicitly devotional words are blocked ...
DEVOTIONAL_TERMS = (
    "jesus", "christ ", "christ.", "christ,", "christ!", "nativity", "savior", "saviour", "messiah", "holy night",
    "god bless", "our lord",
    "耶稣", "基督", "弥撒", "上帝保佑", "主的恩典", "神的祝福", "救世主",
    "イエス", "キリスト", "降誕", "聖夜", "ミサ", "神のご加護",
    "예수", "그리스도", "주님", "미사", "구세주", "하나님",
)
# ... and these holiday names only raise a notice, because many brands keep them on purpose.
HOLIDAY_NAME_TERMS = ("christmas", "xmas", "圣诞", "聖誕", "平安夜", "クリスマス", "聖誕", "크리스마스", "성탄")

AUTOMATION_TERMS = (
    "auto-post", "autopost", "auto post", "auto-publish", "auto publish", "bulk dm", "mass dm", "mass message",
    "bulk message", "schedule and post for me",
    "自动发布", "自动发帖", "自动群发", "一键群发", "批量私信", "群发私信", "代发布",
    "自動投稿", "一斉送信", "一斉dm", "自動送信",
    "자동 게시", "자동게시", "자동 발송", "대량 발송", "대량 dm", "단체 dm",
)

MESSAGES = {
    "REQUEST_TYPE": {
        "en": "The request must be a JSON object with a brief.",
        "zh": "请求必须是包含简报的 JSON 对象。",
        "ja": "リクエストはブリーフを含む JSON オブジェクトにしてください。",
        "ko": "요청은 브리프가 담긴 JSON 객체여야 합니다.",
    },
    "REQUEST_LIMIT": {
        "en": "The brief is larger than 128 KiB. Shorten it.",
        "zh": "简报超过 128 KiB，请精简。",
        "ja": "ブリーフが 128 KiB を超えています。短くしてください。",
        "ko": "브리프가 128 KiB를 넘습니다. 줄여 주세요.",
    },
    "INVALID_OPTION": {
        "en": "Unknown value \"{value}\". Use one of: {allowed}.",
        "zh": "无法识别的取值「{value}」。可用：{allowed}。",
        "ja": "「{value}」は使えません。選べる値：{allowed}。",
        "ko": "\"{value}\"은(는) 쓸 수 없습니다. 가능한 값: {allowed}.",
    },
    "FIELD_REQUIRED": {
        "en": "This field is required for the requested images. Add it to the brief.",
        "zh": "所选图片需要这个字段，请在简报里补上。",
        "ja": "指定の画像にはこの項目が必要です。ブリーフに追加してください。",
        "ko": "요청한 이미지에 필요한 항목입니다. 브리프에 추가해 주세요.",
    },
    "FIELD_TYPE": {
        "en": "This field has the wrong type. Expected {expected}.",
        "zh": "字段类型不对，应为{expected}。",
        "ja": "項目の型が違います。{expected}で指定してください。",
        "ko": "항목 형식이 맞지 않습니다. {expected} 형식으로 적어 주세요.",
    },
    "TEXT_TOO_LONG": {
        "en": "Too long for the layout ({have} of {limit} units; CJK characters count as 2). Shorten it.",
        "zh": "文字超出版面容量（{have}/{limit}，中日韩字符按 2 计）。请缩短。",
        "ja": "レイアウトに収まりません（{have}/{limit}、全角は 2 として計算）。短くしてください。",
        "ko": "레이아웃에 들어가지 않습니다({have}/{limit}, 한글·한자는 2로 계산). 줄여 주세요.",
    },
    "TOO_MANY": {
        "en": "Too many entries ({have}); the layout holds {limit}. Remove some or split into two posts.",
        "zh": "条目太多（{have} 条），版面最多放 {limit} 条。请删减或拆成两条帖子。",
        "ja": "件数が多すぎます（{have} 件）。レイアウトは {limit} 件までです。減らすか投稿を分けてください。",
        "ko": "항목이 너무 많습니다({have}개). 레이아웃은 {limit}개까지입니다. 줄이거나 게시물을 나눠 주세요.",
    },
    "YEAR_REQUIRED": {
        "en": "Give the campaign year as a four-digit number (for example 2027). The skill never assumes the year.",
        "zh": "请填写四位数的活动年份（如 2027）。本款不会替你假定年份。",
        "ja": "キャンペーンの年を 4 桁で指定してください（例：2027）。年は自動で仮定しません。",
        "ko": "캠페인 연도를 네 자리로 적어 주세요(예: 2027). 연도는 임의로 가정하지 않습니다.",
    },
    "DATE_INVALID": {
        "en": "\"{value}\" is not a real calendar date. Use YYYY-MM-DD.",
        "zh": "「{value}」不是有效日期，请用 YYYY-MM-DD。",
        "ja": "「{value}」は実在する日付ではありません。YYYY-MM-DD で指定してください。",
        "ko": "\"{value}\"은(는) 실제 날짜가 아닙니다. YYYY-MM-DD로 적어 주세요.",
    },
    "YEAR_MISMATCH": {
        "en": "{value} is outside the {year} season (November {year} to January {next}). Check the year.",
        "zh": "{value} 不在 {year} 年节日季内（{year} 年 11 月至 {next} 年 1 月）。请核对年份。",
        "ja": "{value} は {year} 年シーズン（{year} 年 11 月〜{next} 年 1 月）の外です。年を確認してください。",
        "ko": "{value}은(는) {year}년 시즌({year}년 11월~{next}년 1월) 밖입니다. 연도를 확인해 주세요.",
    },
    "DATE_ORDER": {
        "en": "{later} ({later_value}) must not come before {earlier} ({earlier_value}).",
        "zh": "{later}（{later_value}）不能早于{earlier}（{earlier_value}）。",
        "ja": "{later}（{later_value}）は{earlier}（{earlier_value}）より前にできません。",
        "ko": "{later}({later_value})은(는) {earlier}({earlier_value})보다 앞설 수 없습니다.",
    },
    "WEEKDAY_MISMATCH": {
        "en": "{value} is a {actual}, not a {stated}. Fix the date or the weekday.",
        "zh": "{value} 是{actual}，不是{stated}。请改日期或星期。",
        "ja": "{value} は{actual}曜日で、{stated}ではありません。日付か曜日を直してください。",
        "ko": "{value}은(는) {actual}요일이며 {stated}이(가) 아닙니다. 날짜나 요일을 고쳐 주세요.",
    },
    "HOURS_INVALID": {
        "en": "Opening hours need 24-hour HH:MM times with open earlier than close, or \"closed\": true.",
        "zh": "营业时间需用 24 小时制 HH:MM 且开门早于关门，或写 \"closed\": true。",
        "ja": "営業時間は 24 時間表記の HH:MM で、開店が閉店より前になるようにするか、\"closed\": true としてください。",
        "ko": "영업 시간은 24시간제 HH:MM으로 적고 여는 시간이 닫는 시간보다 빨라야 합니다. 휴무는 \"closed\": true로 적어 주세요.",
    },
    "PRICE_INVALID": {
        "en": "\"{value}\" is not a usable price. Give a positive number such as 38 or 38.50.",
        "zh": "「{value}」不是可用的价格，请写正数，如 38 或 38.50。",
        "ja": "「{value}」は価格として使えません。38 や 38.50 のような正の数にしてください。",
        "ko": "\"{value}\"은(는) 가격으로 쓸 수 없습니다. 38 또는 38.50처럼 양수로 적어 주세요.",
    },
    "PRICE_ORDER": {
        "en": "The earlier price ({was}) must be higher than the current price ({price}).",
        "zh": "原价（{was}）必须高于现价（{price}）。",
        "ja": "通常価格（{was}）は現在の価格（{price}）より高くしてください。",
        "ko": "정가({was})는 현재 가격({price})보다 높아야 합니다.",
    },
    "PRICE_MISMATCH": {
        "en": "{pct}% off {was} is {expected}, but the brief says {price}. Correct one of them.",
        "zh": "{was} 减 {pct}% 应为 {expected}，简报写的是 {price}。请改正其中一项。",
        "ja": "{was} の {pct}% 引きは {expected} ですが、ブリーフは {price} です。どちらかを直してください。",
        "ko": "{was}에서 {pct}% 할인은 {expected}인데 브리프에는 {price}로 적혀 있습니다. 한쪽을 고쳐 주세요.",
    },
    "PERCENT_INVALID": {
        "en": "The discount must be a number between 1 and 90 percent.",
        "zh": "折扣百分比须在 1 到 90 之间。",
        "ja": "割引率は 1〜90 パーセントの数値にしてください。",
        "ko": "할인율은 1~90퍼센트 사이의 숫자여야 합니다.",
    },
    "CURRENCY_UNSUPPORTED": {
        "en": "Currency \"{value}\" is not supported. Use one of: {allowed}.",
        "zh": "暂不支持货币「{value}」。可用：{allowed}。",
        "ja": "通貨「{value}」には対応していません。選べる通貨：{allowed}。",
        "ko": "통화 \"{value}\"은(는) 지원하지 않습니다. 가능한 통화: {allowed}.",
    },
    "THIRD_PARTY_IP": {
        "en": "\"{term}\" is someone else's character, title or brand. Remove it, or list it under rights.licensed_terms if you hold a licence.",
        "zh": "「{term}」是他人的角色、作品或商标。请删除；若你已获授权，请写入 rights.licensed_terms。",
        "ja": "「{term}」は他者のキャラクター・作品・商標です。削除するか、許諾がある場合は rights.licensed_terms に記載してください。",
        "ko": "\"{term}\"은(는) 타인의 캐릭터·작품·상표입니다. 삭제하거나, 사용 허락이 있으면 rights.licensed_terms에 적어 주세요.",
    },
    "NATIONAL_SYMBOL": {
        "en": "National flags, emblems and anthems are not used in this set (\"{term}\"). Remove the reference.",
        "zh": "本款不使用国旗、国徽、国歌等标志（「{term}」）。请删除相关内容。",
        "ja": "このセットでは国旗・国章・国歌を使いません（「{term}」）。該当の表現を削除してください。",
        "ko": "이 세트에서는 국기·국장·국가를 쓰지 않습니다(\"{term}\"). 해당 표현을 삭제해 주세요.",
    },
    "ABSOLUTE_CLAIM": {
        "en": "\"{term}\" is an absolute claim that advertising rules often prohibit. Reword it, or pass --claims warn to keep it at your own risk.",
        "zh": "「{term}」属于广告常见禁用的绝对化用语。请改写；如确需保留并自担风险，可加 --claims warn。",
        "ja": "「{term}」は広告で禁止されやすい断定表現です。言い換えるか、自己責任で残す場合は --claims warn を指定してください。",
        "ko": "\"{term}\"은(는) 광고에서 금지되기 쉬운 절대적 표현입니다. 바꿔 쓰거나, 본인 책임으로 유지하려면 --claims warn을 지정해 주세요.",
    },
    "NEUTRAL_DEVOTIONAL_TERM": {
        "en": "The neutral greeting style is on, but the text contains the devotional wording \"{term}\". Remove it or switch to --greeting-style christmas.",
        "zh": "已选择中性祝福，但文字里有宗教性表达「{term}」。请删除，或改用 --greeting-style christmas。",
        "ja": "中立のあいさつを選んでいますが、宗教的な表現「{term}」が含まれています。削除するか --greeting-style christmas に切り替えてください。",
        "ko": "중립 인사 스타일인데 종교적 표현 \"{term}\"이(가) 들어 있습니다. 삭제하거나 --greeting-style christmas로 바꿔 주세요.",
    },
    "NEUTRAL_HOLIDAY_NAME": {
        "en": "Neutral greeting style: your own text still names the holiday (\"{term}\"). Keep it only if that is intended.",
        "zh": "中性祝福模式：你自己的文字里仍出现节日名称（「{term}」）。如是有意为之可保留。",
        "ja": "中立スタイル：ご自身の文に祝日名（「{term}」）が残っています。意図どおりならそのままで構いません。",
        "ko": "중립 스타일: 직접 쓴 문구에 명절 이름(\"{term}\")이 남아 있습니다. 의도한 것이라면 그대로 두셔도 됩니다.",
    },
    "AUTO_PUBLISH": {
        "en": "This skill only prepares images and captions for you to post by hand. Remove the automatic posting or bulk messaging request.",
        "zh": "本款只生成图片和文案，由你手动发布。请去掉自动发布或群发的要求。",
        "ja": "このスキルは画像と文面を用意するだけで、投稿はご自身の手で行います。自動投稿や一斉送信の指定を外してください。",
        "ko": "이 스킬은 이미지와 문구만 준비하며 게시는 직접 하셔야 합니다. 자동 게시나 대량 발송 요청을 빼 주세요.",
    },
    "FACTS_NOT_CONFIRMED": {
        "en": "Check every date, time and price against your own records, then set confirm.facts_checked to true.",
        "zh": "请先对照自己的记录核对每个日期、时间和价格，再把 confirm.facts_checked 设为 true。",
        "ja": "すべての日付・時刻・価格をお手元の記録と照合してから、confirm.facts_checked を true にしてください。",
        "ko": "모든 날짜·시간·가격을 직접 기록과 대조한 뒤 confirm.facts_checked를 true로 설정해 주세요.",
    },
    "LAYOUT_LIMIT": {
        "en": "The set is too large to assemble in one request. Ask for fewer formats at once.",
        "zh": "这一套内容过大，无法一次组装。请减少一次生成的尺寸。",
        "ja": "セットが大きすぎて一度に組めません。サイズの数を減らしてください。",
        "ko": "세트가 너무 커서 한 번에 조립할 수 없습니다. 크기 수를 줄여 주세요.",
    },
    "INCONSISTENT_FIELDS": {
        "en": "The brief could not be read. Check the required fields and their types.",
        "zh": "无法读取简报，请检查必填字段及其类型。",
        "ja": "ブリーフを読み取れませんでした。必須項目と型を確認してください。",
        "ko": "브리프를 읽을 수 없습니다. 필수 항목과 형식을 확인해 주세요.",
    },
    "X_CAPTION_LONG": {
        "en": "The X caption is about {have} weighted characters (limit 280). Trim it before posting.",
        "zh": "X 文案约 {have} 个加权字符（上限 280），发布前请删减。",
        "ja": "X の文面は約 {have} 加重文字です（上限 280）。投稿前に短くしてください。",
        "ko": "X 문구가 약 {have} 가중 글자입니다(한도 280). 게시 전에 줄여 주세요.",
    },
    "ITEMS_TRIMMED": {
        "en": "{file} shows the first {shown} of {total} rows because of its size; the full list is in captions.md.",
        "zh": "{file} 因尺寸限制只显示 {total} 条中的前 {shown} 条；完整清单见 captions.md。",
        "ja": "{file} はサイズの都合で {total} 件中 {shown} 件を表示しています。全件は captions.md にあります。",
        "ko": "{file}은(는) 크기 때문에 {total}개 중 {shown}개만 표시합니다. 전체 목록은 captions.md에 있습니다.",
    },
    "LICENSED_TERM_NOTICE": {
        "en": "\"{term}\" is listed as licensed. Keep the licence on file; the art in this set stays original.",
        "zh": "「{term}」已声明获得授权，请留存授权文件；本套图形仍为原创元素。",
        "ja": "「{term}」は許諾済みとして申告されています。許諾書を保管してください。本セットの図柄はオリジナルのままです。",
        "ko": "\"{term}\"은(는) 사용 허락이 있는 것으로 신고되었습니다. 허락 문서를 보관해 주세요. 이 세트의 그래픽은 원본 그대로입니다.",
    },
}

FIELD_WORDS = {
    "order_open": {"en": "the opening date", "zh": "预订开始日", "ja": "予約開始日", "ko": "예약 시작일"},
    "order_by": {"en": "the order deadline", "zh": "预订截止日", "ja": "予約締切日", "ko": "예약 마감일"},
    "pickup_from": {"en": "the first pickup day", "zh": "取货开始日", "ja": "受取開始日", "ko": "픽업 시작일"},
    "pickup_to": {"en": "the last pickup day", "zh": "取货结束日", "ja": "受取終了日", "ko": "픽업 종료일"},
    "valid_from": {"en": "the offer start", "zh": "优惠开始日", "ja": "特典開始日", "ko": "혜택 시작일"},
    "valid_to": {"en": "the offer end", "zh": "优惠结束日", "ja": "特典終了日", "ko": "혜택 종료일"},
}

EXPECTED_WORDS = {
    "object": {"en": "an object", "zh": "对象", "ja": "オブジェクト", "ko": "객체"},
    "list": {"en": "a list", "zh": "列表", "ja": "リスト", "ko": "목록"},
    "text": {"en": "text", "zh": "文本", "ja": "テキスト", "ko": "텍스트"},
    "boolean": {"en": "true or false", "zh": "true 或 false", "ja": "true か false", "ko": "true 또는 false"},
}


def message(code: str, lang: str, **values) -> str:
    table = MESSAGES.get(code) or MESSAGES["INCONSISTENT_FIELDS"]
    text = table.get(lang) or table["en"]
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return text


def label(lang: str, key: str) -> str:
    return LABELS.get(lang, LABELS["en"]).get(key) or LABELS["en"].get(key, key)
