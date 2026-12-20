"""Messages of the guards, one sentence per code and language. {f} is the brief field, {d} a detail."""

from __future__ import annotations

MESSAGES = {
    "BRIEF_INVALID": {
        "en": "{f} is missing or has the wrong shape ({d}).",
        "zh": "{f} 缺失或格式不对（{d}）。",
        "ja": "{f} がないか、形式が正しくありません（{d}）。",
        "ko": "{f} 항목이 없거나 형식이 맞지 않습니다({d}).",
    },
    "TEXT_TOO_LONG": {
        "en": "{f} is too long for its place on the page ({d}). Shorten it.",
        "zh": "{f} 太长，放不进页面上的位置（{d}）。请精简。",
        "ja": "{f} が長すぎてページに収まりません（{d}）。短くしてください。",
        "ko": "{f} 내용이 길어 페이지에 들어가지 않습니다({d}). 줄여 주세요.",
    },
    "DECLARATION_REQUIRED": {
        "en": "{f} must be true: confirm that {d} before a portfolio is produced.",
        "zh": "{f} 必须为 true：生成作品集前请确认{d}。",
        "ja": "{f} は true が必要です。作成前に{d}を確認してください。",
        "ko": "{f} 값이 true여야 합니다. 만들기 전에 {d} 확인해 주세요.",
    },
    "RIGHTS_REQUIRED": {
        "en": "{f} must be own_work, client_work or under_nda so that the right to show this work is on record.",
        "zh": "{f} 必须是 own_work、client_work 或 under_nda，用来记录这件作品的展示权。",
        "ja": "{f} は own_work、client_work、under_nda のいずれかにして、掲載の権利を記録してください。",
        "ko": "{f} 값은 own_work, client_work, under_nda 중 하나여야 하며, 게재 권리를 기록합니다.",
    },
    "PERMISSION_NOTE_REQUIRED": {
        "en": "{f} is required for client work: write who allowed you to show it and when.",
        "zh": "委托作品需要填写 {f}：写明谁在什么时候同意你展示。",
        "ja": "受託制作には {f} が必要です。誰がいつ掲載を許可したかを書いてください。",
        "ko": "의뢰 작업에는 {f} 항목이 필요합니다. 누가 언제 게재를 허락했는지 적어 주세요.",
    },
    "NDA_NOT_CLEARED": {
        "en": "{f}: this work is under a confidentiality agreement and is not cleared for a portfolio. "
              "Get written clearance and set nda_cleared to true with a permission_note, or remove the work.",
        "zh": "{f}：这件作品受保密协议约束，尚未获准放进作品集。请取得书面许可后把 nda_cleared 设为 true 并填写 "
              "permission_note，或者移除这件作品。",
        "ja": "{f}：この作品は秘密保持契約の対象で、掲載の許可が確認できません。書面の許可を得て nda_cleared を true にし "
              "permission_note を記入するか、作品を外してください。",
        "ko": "{f}: 이 작업은 비밀유지계약 대상이며 포트폴리오 게재 허가가 확인되지 않았습니다. 서면 허가를 받아 nda_cleared를 "
              "true로 하고 permission_note를 적거나 작업을 빼 주세요.",
    },
    "CONFIDENTIAL_MARKER": {
        "en": "{f} contains a confidentiality marker (\"{d}\"). Remove the confidential content or the marker.",
        "zh": "{f} 含有保密标记（「{d}」）。请删除保密内容或该标记。",
        "ja": "{f} に機密を示す語（「{d}」）があります。機密の内容またはその語を削除してください。",
        "ko": "{f} 항목에 기밀 표시(\"{d}\")가 있습니다. 기밀 내용이나 해당 표시를 지워 주세요.",
    },
    "IMAGE_SOURCE_REQUIRED": {
        "en": "{f} must be own, client_supplied or licensed; licensed and client_supplied images also need a credit.",
        "zh": "{f} 必须是 own、client_supplied 或 licensed；后两种还需要填写 credit。",
        "ja": "{f} は own、client_supplied、licensed のいずれかです。後の二つは credit も必要です。",
        "ko": "{f} 값은 own, client_supplied, licensed 중 하나여야 하며, 뒤의 두 경우 credit도 필요합니다.",
    },
    "LIKENESS_CONSENT_REQUIRED": {
        "en": "{f}: a recognisable person is shown, so consent must be confirmed (set the consent field to true).",
        "zh": "{f}：画面里有可辨认的人物，需要确认已取得肖像授权（把授权字段设为 true）。",
        "ja": "{f}：人物が識別できるため、肖像の同意確認が必要です（同意の項目を true にしてください）。",
        "ko": "{f}: 알아볼 수 있는 인물이 있어 초상 사용 동의 확인이 필요합니다(동의 항목을 true로 해 주세요).",
    },
    "ALT_REQUIRED": {
        "en": "{f} is required: describe the picture in a few words.",
        "zh": "需要填写 {f}：用几个词描述这张图。",
        "ja": "{f} が必要です。画像を短く説明してください。",
        "ko": "{f} 항목이 필요합니다. 이미지를 짧게 설명해 주세요.",
    },
    "SLOT_INVALID": {
        "en": "{f} has no usable picture size ({d}).",
        "zh": "{f} 没有可用的图片尺寸（{d}）。",
        "ja": "{f} の画像サイズが使えません（{d}）。",
        "ko": "{f} 이미지 크기를 사용할 수 없습니다({d}).",
    },
    "ABSOLUTE_CLAIM": {
        "en": "{f} makes a claim that cannot be checked (\"{d}\"). Describe the work instead.",
        "zh": "{f} 含有无法核实的说法（「{d}」）。请改为描述作品本身。",
        "ja": "{f} に検証できない表現（「{d}」）があります。作品そのものを説明してください。",
        "ko": "{f} 항목에 확인할 수 없는 표현(\"{d}\")이 있습니다. 작업 자체를 설명해 주세요.",
    },
    "UNSUPPORTED_AWARD_CLAIM": {
        "en": "{f} mentions an award (\"{d}\") but record.recognition has no entry. Add the award with year "
              "and issuer, or remove the wording.",
        "zh": "{f} 提到了奖项（「{d}」），但 record.recognition 里没有对应条目。请补上年份和颁发方，或删去这句话。",
        "ja": "{f} が受賞に触れています（「{d}」）が、record.recognition に項目がありません。年と主催者を追加するか、"
              "表現を削除してください。",
        "ko": "{f} 항목이 수상을 언급하지만(\"{d}\") record.recognition에 항목이 없습니다. 연도와 주최를 추가하거나 "
              "표현을 지워 주세요.",
    },
    "RECORD_INCOMPLETE": {
        "en": "{f} needs {d} so that the entry can be checked.",
        "zh": "{f} 需要填写{d}，这样条目才可核对。",
        "ja": "{f} には{d}が必要です。確認できる項目にしてください。",
        "ko": "{f} 항목에는 {d} 필요합니다. 확인할 수 있게 적어 주세요.",
    },
    "CLIENT_NOT_CLEARED": {
        "en": "{f}: name a client only with permission (set named_with_permission to true) or remove the name.",
        "zh": "{f}：只有获得许可才能写出客户名称（把 named_with_permission 设为 true），否则请删除。",
        "ja": "{f}：クライアント名は許可がある場合のみ記載できます（named_with_permission を true に）。なければ削除してください。",
        "ko": "{f}: 클라이언트 이름은 허락이 있을 때만 적을 수 있습니다(named_with_permission을 true로). 없으면 지워 주세요.",
    },
    "YEAR_INVALID": {
        "en": "{f} is not a usable year ({d}).",
        "zh": "{f} 不是可用的年份（{d}）。",
        "ja": "{f} は使用できる年ではありません（{d}）。",
        "ko": "{f} 값은 사용할 수 없는 연도입니다({d}).",
    },
    "DATE_ORDER": {
        "en": "{f}: the years are out of order ({d}).",
        "zh": "{f}：年份先后不对（{d}）。",
        "ja": "{f}：年の順序が正しくありません（{d}）。",
        "ko": "{f}: 연도 순서가 맞지 않습니다({d}).",
    },
    "CONTACT_INVALID": {
        "en": "{f} does not look right ({d}).",
        "zh": "{f} 格式不对（{d}）。",
        "ja": "{f} の形式が正しくありません（{d}）。",
        "ko": "{f} 형식이 맞지 않습니다({d}).",
    },
    "JOB_TOO_LARGE": {
        "en": "{f}: the portfolio is too large for one run ({d}). Split it into two decks.",
        "zh": "{f}：这份作品集超出单次生成的上限（{d}）。请拆成两份。",
        "ja": "{f}：1 回の実行で扱える量を超えています（{d}）。2 つに分けてください。",
        "ko": "{f}: 한 번에 만들 수 있는 분량을 넘었습니다({d}). 두 개로 나눠 주세요.",
    },
}


def message(lang: str, code: str, field: str, detail: str = "") -> str:
    table = MESSAGES[code]
    return (table.get(lang) or table["en"]).format(f=field, d=detail)


def error(lang: str, code: str, field: str, detail: str = "") -> dict:
    return {"code": code, "field": field, "message": message(lang, code, field, detail)}
