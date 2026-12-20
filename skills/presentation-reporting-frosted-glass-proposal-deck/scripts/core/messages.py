"""Stop and notice messages in four languages. Every message names what to change."""

from __future__ import annotations

_IX = {"en": 0, "zh": 1, "ja": 2, "ko": 3}

ERRORS = {
    "PAYLOAD_INVALID": ("The request needs a brief object.", "请求里需要一个简报对象。", "リクエストにブリーフのオブジェクトが必要です。",
                        "요청에 브리프 객체가 필요합니다."),
    "LANG_INVALID": ("Language must be en, zh, ja or ko.", "语言只能是 en、zh、ja 或 ko。", "言語は en・zh・ja・ko のいずれかです。",
                     "언어는 en, zh, ja, ko 중 하나여야 합니다."),
    "MOOD_INVALID": ("Mood must be dusk, aurora or ember.", "配色只能是 dusk、aurora 或 ember。",
                     "ムードは dusk・aurora・ember のいずれかです。", "무드는 dusk, aurora, ember 중 하나여야 합니다."),
    "FIELD_REQUIRED": ("This field is required.", "这一项必填。", "この項目は必須です。", "이 항목은 필수입니다."),
    "FIELD_TYPE": ("This field has the wrong type; expected %(want)s.", "这一项的类型不对，应为%(want)s。",
                   "この項目の型が違います。%(want)s が必要です。", "이 항목의 형식이 다릅니다. %(want)s 이어야 합니다."),
    "TEXT_TOO_LONG": ("This text is %(have)s units long; the place on the slide holds %(limit)s (a CJK character counts as 2). "
                      "Shorten it.", "这段文字长度为 %(have)s，版面只能放 %(limit)s（中日韩字符按 2 计），请缩短。",
                      "この文は長さ %(have)s で、枠に入るのは %(limit)s までです（全角は 2 と数えます）。短くしてください。",
                      "이 글의 길이는 %(have)s 이고 자리에 들어가는 길이는 %(limit)s 입니다(한글·한자는 2로 계산). 줄여 주세요."),
    "LIST_SIZE": ("This list needs %(min)s to %(max)s entries; it has %(have)s.", "这个列表需要 %(min)s–%(max)s 条，现在有 %(have)s 条。",
                  "このリストは %(min)s〜%(max)s 件が必要です（現在 %(have)s 件）。", "이 목록은 %(min)s~%(max)s개가 필요합니다(현재 %(have)s개)."),
    "DATE_INVALID": ("Write this date as YYYY-MM-DD.", "日期请写成 YYYY-MM-DD。", "日付は YYYY-MM-DD で書いてください。",
                     "날짜는 YYYY-MM-DD 형식으로 적어 주세요."),
    "DATE_ORDER": ("This date (%(have)s) is earlier than %(other)s (%(than)s). Check the order.",
                   "这个日期（%(have)s）早于 %(other)s（%(than)s），请核对先后顺序。",
                   "この日付（%(have)s）は %(other)s（%(than)s）より前です。順序を確認してください。",
                   "이 날짜(%(have)s)가 %(other)s(%(than)s)보다 앞섭니다. 순서를 확인해 주세요."),
    "CURRENCY_INVALID": ("Currency must be one of: %(allowed)s.", "币种只能是：%(allowed)s。", "通貨は次のいずれかです：%(allowed)s。",
                         "통화는 다음 중 하나여야 합니다: %(allowed)s."),
    "NUMBER_INVALID": ("Write this as a plain number, for example 1200 or 1200.50 (%(why)s).",
                       "请写成普通数字，例如 1200 或 1200.50（%(why)s）。", "1200 や 1200.50 のような数値で書いてください（%(why)s）。",
                       "1200 또는 1200.50 같은 숫자로 적어 주세요(%(why)s)."),
    "PRICE_MISMATCH": ("Stated amount %(stated)s does not equal quantity x unit price = %(computed)s. Correct one of them.",
                       "填写的金额 %(stated)s 不等于 数量 × 单价 = %(computed)s，请改正其中之一。",
                       "記載の金額 %(stated)s が 数量 × 単価 = %(computed)s と一致しません。どちらかを直してください。",
                       "적힌 금액 %(stated)s 이 수량 × 단가 = %(computed)s 와 다릅니다. 둘 중 하나를 고쳐 주세요."),
    "TOTAL_MISMATCH": ("Stated %(what)s %(stated)s does not match the computed %(computed)s.",
                       "填写的%(what)s %(stated)s 与核算结果 %(computed)s 不符。",
                       "記載の%(what)s %(stated)s が計算結果 %(computed)s と一致しません。",
                       "적힌 %(what)s %(stated)s 이 계산 결과 %(computed)s 와 맞지 않습니다."),
    "DISCOUNT_INVALID": ("The discount must be a percent from 0 to 100 or an amount no larger than the subtotal.",
                         "折扣必须是 0–100 的百分比，或不超过小计的金额。", "値引きは 0〜100 の率か、小計以下の金額にしてください。",
                         "할인은 0~100의 비율이거나 소계 이하의 금액이어야 합니다."),
    "TAX_INVALID": ("The tax rate must be a percent from 0 to 100.", "税率必须是 0–100 的百分比。", "税率は 0〜100 の率で指定してください。",
                    "세율은 0~100의 비율이어야 합니다."),
    "PAYMENT_SPLIT": ("The payment percentages add up to %(have)s, not 100.", "各期付款比例之和为 %(have)s，不是 100。",
                      "支払い割合の合計が %(have)s で、100 になっていません。", "결제 비율의 합이 %(have)s 로 100이 아닙니다."),
    "CONFIRM_REQUIRED": ("Set this to true once the person sending the proposal has confirmed the prices and the scope. "
                         "This Skill never sets prices or scope for you.", "请在提案方确认价格与范围后将此项设为 true。本 Skill 不会替你定价或定范围。",
                         "提案者が価格と範囲を確認したら true にしてください。本 Skill が価格や範囲を決めることはありません。",
                         "제안자가 가격과 범위를 확인한 뒤 true 로 설정하세요. 이 Skill 은 가격이나 범위를 대신 정하지 않습니다."),
    "LOGO_NOT_AUTHORIZED": ("A client logo is requested, but confirmations.clientLogoAuthorized is not true. Get the client's "
                            "permission or remove the logo.", "简报要求放客户标志，但 confirmations.clientLogoAuthorized 不是 true。请先取得客户授权，或去掉标志。",
                            "クライアントのロゴが指定されていますが、confirmations.clientLogoAuthorized が true ではありません。許諾を得るかロゴを外してください。",
                            "고객 로고가 지정되었지만 confirmations.clientLogoAuthorized 가 true 가 아닙니다. 사용 허락을 받거나 로고를 빼 주세요."),
    "PROMISE_WORDING": ("This text makes a promise (\"%(term)s\"). Reword it as a goal or estimate, or set "
                        "confirmations.commitmentsApproved to true if the sender really offers it.",
                        "这段文字含有承诺性措辞（「%(term)s」）。请改为目标或预估；如提案方确实作此承诺，请将 confirmations.commitmentsApproved 设为 true。",
                        "この文には確約の表現（「%(term)s」）があります。目標や見込みに言い換えるか、提案者が本当に約束する場合は confirmations.commitmentsApproved を true にしてください。",
                        "이 글에 확약 표현(\"%(term)s\")이 있습니다. 목표나 예상으로 바꾸거나, 제안자가 실제로 약속하는 경우 confirmations.commitmentsApproved 를 true 로 설정하세요."),
    "SOURCE_MISSING": ("This figure needs a source (who measured it and when).", "这个数字需要注明来源（谁在何时统计）。",
                       "この数値には出典（誰がいつ計測したか）が必要です。", "이 수치에는 출처(누가 언제 측정했는지)가 필요합니다."),
    "JOB_TOO_LARGE": ("This proposal is too large for one run (%(have)s, limit %(limit)s). Split the quote or shorten the texts.",
                      "这份提案超出单次处理上限（%(have)s，上限 %(limit)s）。请拆分报价或缩短文字。",
                      "この提案は一回の処理の上限を超えています（%(have)s、上限 %(limit)s）。見積りを分けるか文を短くしてください。",
                      "이 제안서는 한 번에 처리할 수 있는 한도를 넘었습니다(%(have)s, 한도 %(limit)s). 견적을 나누거나 글을 줄여 주세요."),
}

WARNINGS = {
    "COMMITMENT_KEPT": ("Promise wording \"%(term)s\" in %(field)s was kept because commitmentsApproved is true.",
                        "%(field)s 中的承诺性措辞「%(term)s」已保留（commitmentsApproved 为 true）。",
                        "%(field)s の確約表現「%(term)s」は commitmentsApproved が true のため残しました。",
                        "%(field)s 의 확약 표현 \"%(term)s\" 은 commitmentsApproved 가 true 여서 유지했습니다."),
    "DUE_BEFORE_PROPOSAL": ("%(field)s is earlier than the proposal date.", "%(field)s 早于提案日期。", "%(field)s が提案日より前です。",
                            "%(field)s 가 제안 날짜보다 앞섭니다."),
    "MILESTONE_AFTER_VALIDITY": ("The first milestone starts before the proposal's validity ends; confirm the client can sign in time.",
                                 "第一个里程碑早于提案有效期截止日开始，请确认客户能及时签约。",
                                 "最初のマイルストーンが有効期限より前に始まります。期日までに契約できるか確認してください。",
                                 "첫 마일스톤이 유효 기한 전에 시작합니다. 고객이 제때 계약할 수 있는지 확인하세요."),
    "LOGO_TEXT_ONLY": ("No client logo was requested; the client's name is set as text.", "没有要求放客户标志，客户名称以文字呈现。",
                       "クライアントのロゴ指定がないため、社名を文字で表示します。", "고객 로고 지정이 없어 고객명을 글자로 표시합니다."),
    "TAX_NOT_STATED": ("No tax rate was given; the deck says tax is not included.", "未提供税率，演示文稿注明「不含税」。",
                       "税率の指定がないため、税抜きと明記します。", "세율이 없어 세금 미포함으로 표기합니다."),
    "QUOTE_CONTINUED": ("The quote has %(rows)s rows and runs over %(pages)s slides.", "报价共 %(rows)s 行，分 %(pages)s 页呈现。",
                        "見積りは %(rows)s 行で、%(pages)s 枚に分けています。", "견적은 %(rows)s행이며 %(pages)s장에 나누어 실었습니다."),
}


def error(code: str, field: str, lang: str, **values) -> dict:
    template = ERRORS[code][_IX.get(lang, 0)]
    return {"code": code, "field": field, "message": template % values if values else template.replace("%%", "%")}


def warning(code: str, lang: str, **values) -> dict:
    template = WARNINGS[code][_IX.get(lang, 0)]
    out = {"code": code, "message": template % values if values else template}
    if "field" in values:
        out["field"] = values["field"]
    return out
