"""Input normalisation and hard guards: ad-claim wording, claim basis, price maths, photo and audio rules."""

from __future__ import annotations

import datetime
import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from .textfit import chunk_beats, clean, display_text, unsafe, width_em
from .tokens import (
    CURRENCY_SYMBOL,
    DEFAULT_MOOD,
    DEFAULT_RATIOS,
    FPS_CHOICES,
    LANGS,
    MAX_POINTS,
    MOODS,
    RATIOS,
)

# Absolute or superlative advertising wording that is refused outright.
ABSOLUTE_TERMS: dict[str, tuple[str, ...]] = {
    "zh": ("第一", "首个", "首选", "唯一", "独家", "顶级", "顶尖", "极致", "国家级", "世界级", "全球首", "全网最",
           "销量冠军", "永久", "万能", "零风险", "绝对", "史上", "无敌", "王牌", "遥遥领先", "天花板"),
    "en": ("best", "#1", "no. 1", "no.1", "number one", "world's first", "worlds first", "the only", "perfect",
           "guaranteed", "ultimate", "unbeatable", "lowest price", "cheapest", "zero risk", "risk-free",
           "forever", "miracle", "flawless", "unrivalled", "unrivaled", "second to none"),
    "ja": ("最高", "最強", "最安", "最上級", "日本一", "世界一", "ナンバーワン", "No.1", "業界初", "唯一", "完璧",
           "絶対", "永久", "究極"),
    "ko": ("최고", "최강", "최저가", "최초", "유일", "완벽", "절대", "1위", "영구", "궁극"),
}
ZH_SUPERLATIVE = re.compile(r"最[佳好强高大低优新先快轻薄小全多省便爱受美棒牛值]")
# Medical or efficacy wording that an ordinary product film must not carry.
EFFICACY_TERMS = (
    "治疗", "治愈", "根治", "疗效", "药效", "防癌", "抗癌", "降血压", "降血糖", "消炎", "杀菌率",
    "cure", "cures", "heals", "treats", "anti-cancer", "clinically proven", "medical grade",
    "治る", "治療", "完治", "効能", "치료", "완치", "항암", "효능",
)
# Comparative or quantified-total wording that is allowed only with a written basis.
BASIS_TERMS = (
    "100%", "better than", "beats", " vs ", " vs. ", "than any", "compared to", "compared with", "outperforms",
    "比", "优于", "超过", "远超", "秒杀", "吊打", "碾压", "领先",
    "より", "他社", "比べ", "보다", "타사", "대비",
)
AMOUNT_RE = re.compile(r"^\d{1,8}(?:\.\d{1,2})?$")
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
ID_RE = re.compile(r"^[a-z][a-z0-9-]{0,23}$")
STAT_RE = re.compile(r"^[0-9A-Za-z+\-\u2212.,:/%×x<>≤≥~ ]{1,8}$")


class Issues:
    def __init__(self) -> None:
        self.errors: list[dict[str, str]] = []
        self.warnings: list[dict[str, str]] = []
        self.checks: list[dict[str, Any]] = []

    def error(self, code: str, field: str, message: str) -> None:
        self.errors.append({"code": code, "field": field, "message": message})

    def warn(self, code: str, field: str, message: str) -> None:
        self.warnings.append({"code": code, "field": field, "message": message})

    def check(self, name: str, ok: bool, detail: str) -> None:
        self.checks.append({"name": name, "pass": bool(ok), "detail": detail})


def _text(issues: Issues, raw: Any, field: str, *, required: bool = False, max_em: float = 40.0,
          face: str = "label") -> str:
    if raw is None or raw == "":
        if required:
            issues.error("FIELD_REQUIRED", field, "`%s` is required." % field)
        return ""
    if not isinstance(raw, (str, int, float)) or isinstance(raw, bool):
        issues.error("FIELD_TYPE", field, "`%s` must be text." % field)
        return ""
    text = clean(raw)
    if unsafe(text):
        issues.error("TEXT_UNSAFE_PATTERN", field,
                     "`%s` contains markup-like characters or patterns that cannot be typeset; use plain words." % field)
        return ""
    if width_em(text, face) > max_em:
        issues.error("TEXT_TOO_LONG", field, "`%s` is too long for the screen; shorten it." % field)
    return text


def scan_claims(issues: Issues, text: str, field: str, lang: str, has_basis: bool) -> None:
    low = text.lower()
    hits = []
    for code in (lang,) + tuple(c for c in LANGS if c != lang):
        for term in ABSOLUTE_TERMS[code]:
            if term.isascii():
                if re.search(r"(?<![a-z0-9])" + re.escape(term.lower()) + r"(?![a-z0-9])", low):
                    hits.append(term)
            elif term in text:
                hits.append(term)
    match = ZH_SUPERLATIVE.search(text)
    if match:
        hits.append(match.group(0))
    for term in sorted(set(hits)):
        issues.error("ABSOLUTE_CLAIM", field,
                     "`%s` uses the absolute wording \"%s\". Replace it with a specific, provable statement." % (field, term))
    for term in EFFICACY_TERMS:
        found = (re.search(r"(?<![a-z])" + re.escape(term) + r"(?![a-z])", low) if term.isascii() else term in text)
        if found:
            issues.error("EFFICACY_CLAIM", field,
                         "`%s` makes a medical or efficacy claim (\"%s\"), which this film does not carry." % (field, term))
    if not has_basis:
        for term in BASIS_TERMS:
            if (term in low) if term.isascii() else (term in text):
                issues.error("CLAIM_BASIS_REQUIRED", field,
                             "`%s` compares or quantifies (\"%s\") without a `basis` line naming the test or source."
                             % (field, term.strip()))
                break


def _decimal(issues: Issues, raw: Any, field: str) -> Decimal | None:
    text = clean(raw)
    if not AMOUNT_RE.fullmatch(text):
        issues.error("PRICE_FORMAT", field, "`%s` must be a plain amount such as 149 or 149.90 (as a string)." % field)
        return None
    try:
        return Decimal(text)
    except InvalidOperation:
        issues.error("PRICE_FORMAT", field, "`%s` is not a number." % field)
        return None


def _date(issues: Issues, raw: Any, field: str) -> datetime.date | None:
    text = clean(raw)
    if not text:
        return None
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        issues.error("DATE_INVALID", field, "`%s` must be a real calendar date written as YYYY-MM-DD." % field)
        return None


def _plain(value: Decimal) -> str:
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def normalise_price(issues: Issues, raw: Any, lang: str) -> dict[str, Any] | None:
    if raw in (None, "", {}):
        return None
    if not isinstance(raw, dict):
        issues.error("FIELD_TYPE", "price", "`price` must be an object.")
        return None
    currency = clean(raw.get("currency") or "USD").upper()
    if currency not in CURRENCY_SYMBOL:
        issues.error("CURRENCY_UNSUPPORTED", "price.currency",
                     "Use one of %s." % ", ".join(sorted(CURRENCY_SYMBOL)))
        return None
    symbol = CURRENCY_SYMBOL[currency]
    amount = _decimal(issues, raw.get("amount"), "price.amount")
    out: dict[str, Any] = {"currency": currency, "symbol": symbol, "amountText": clean(raw.get("amount"))}
    out["label"] = _text(issues, raw.get("label"), "price.label", max_em=9.0)
    out["note"] = _text(issues, raw.get("note"), "price.note", max_em=30.0)
    if out["note"]:
        scan_claims(issues, out["note"], "price.note", lang, True)
    start = _date(issues, raw.get("validFrom"), "price.validFrom")
    until = _date(issues, raw.get("validUntil"), "price.validUntil")
    if start and until and until < start:
        issues.error("DATE_ORDER", "price.validUntil", "`price.validUntil` is earlier than `price.validFrom`.")
    out["validFrom"] = start.isoformat() if start else ""
    out["validUntil"] = until.isoformat() if until else ""
    original_raw = raw.get("original")
    out["originalText"] = ""
    out["saveText"] = ""
    out["percentOff"] = None
    out["basis"] = _text(issues, raw.get("originalBasis"), "price.originalBasis", max_em=34.0)
    if amount is None:
        return out
    if amount <= 0:
        issues.error("PRICE_FORMAT", "price.amount", "`price.amount` must be greater than zero.")
    if original_raw not in (None, ""):
        original = _decimal(issues, original_raw, "price.original")
        if original is not None:
            out["originalText"] = clean(original_raw)
            if original <= amount:
                issues.error("ORIGINAL_NOT_HIGHER", "price.original",
                             "The struck-through price (%s) must be higher than the selling price (%s)."
                             % (_plain(original), _plain(amount)))
            else:
                saving = original - amount
                percent = (saving * Decimal(100) / original).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
                out["saveText"] = _plain(saving)
                out["percentOff"] = int(percent)
                stated = raw.get("save")
                if stated not in (None, ""):
                    stated_dec = _decimal(issues, stated, "price.save")
                    if stated_dec is not None and stated_dec != saving:
                        issues.error("PRICE_MISMATCH", "price.save",
                                     "`price.save` says %s but %s - %s is %s." % (
                                         _plain(stated_dec), _plain(original), _plain(amount), _plain(saving)))
                stated_pct = raw.get("percentOff")
                if stated_pct not in (None, ""):
                    try:
                        pct_dec = Decimal(str(stated_pct))
                    except InvalidOperation:
                        pct_dec = Decimal(-1)
                    if pct_dec != percent:
                        issues.error("PRICE_MISMATCH", "price.percentOff",
                                     "`price.percentOff` says %s but the saving is %s%% of %s."
                                     % (clean(stated_pct), percent, _plain(original)))
            if not out["basis"]:
                issues.error("STRIKE_PRICE_BASIS_REQUIRED", "price.originalBasis",
                             "A struck-through price needs `price.originalBasis`: where and when that price applied.")
    elif raw.get("save") not in (None, "") or raw.get("percentOff") not in (None, ""):
        issues.error("PRICE_MISMATCH", "price.original", "A saving is stated but `price.original` is missing.")
    issues.check("price-maths", not any(e["field"].startswith("price") for e in issues.errors),
                 "amount %s%s, original %s, saving %s, percent %s" % (
                     symbol, out["amountText"], out["originalText"] or "none", out["saveText"] or "none",
                     out["percentOff"] if out["percentOff"] is not None else "none"))
    return out


def normalise(payload: Any) -> tuple[dict[str, Any], Issues]:
    """Validate the whole request and return a typed model plus the collected issues."""
    issues = Issues()
    model: dict[str, Any] = {}
    if not isinstance(payload, dict):
        issues.error("PAYLOAD_TYPE", "payload", "The request must be a JSON object.")
        return model, issues
    brief = payload.get("brief")
    options = payload.get("options") or {}
    assets = payload.get("assets") or {}
    if not isinstance(brief, dict) or not isinstance(options, dict) or not isinstance(assets, dict):
        issues.error("PAYLOAD_TYPE", "brief", "`brief`, `options` and `assets` must be JSON objects.")
        return model, issues

    lang = clean(options.get("lang") or brief.get("lang") or "en").lower()
    if lang not in LANGS:
        issues.error("LANG_UNSUPPORTED", "lang", "Use one of en, zh, ja, ko.")
        lang = "en"
    model["lang"] = lang

    mood = clean(options.get("mood") or brief.get("mood") or DEFAULT_MOOD).lower()
    if mood not in MOODS:
        issues.error("MOOD_UNSUPPORTED", "mood", "Use one of %s." % ", ".join(MOODS))
        mood = DEFAULT_MOOD
    model["mood"] = mood
    accent = clean(options.get("accent") or brief.get("accent") or "")
    if accent and not HEX_RE.fullmatch(accent):
        issues.error("ACCENT_FORMAT", "accent", "`accent` must look like #RRGGBB.")
        accent = ""
    model["accent"] = accent.upper()

    ratios_raw = options.get("ratios") or brief.get("ratios") or list(DEFAULT_RATIOS)
    if isinstance(ratios_raw, str):
        ratios_raw = list(RATIOS) if ratios_raw.strip().lower() == "all" else [p for p in re.split(r"[,\s]+", ratios_raw) if p]
    ratios: list[str] = []
    for item in ratios_raw if isinstance(ratios_raw, list) else []:
        key = clean(item).replace("x", ":").replace("X", ":").replace("：", ":")
        if key not in RATIOS:
            issues.error("RATIO_UNSUPPORTED", "ratios", "Ratio `%s` is not offered. Use 9:16, 1:1, 3:4 or 16:9." % clean(item))
        elif key not in ratios:
            ratios.append(key)
    if not ratios and not issues.errors:
        issues.error("RATIO_UNSUPPORTED", "ratios", "Pick at least one ratio.")
    model["ratios"] = ratios

    fps = options.get("fps") or brief.get("fps") or 30
    if fps not in FPS_CHOICES:
        issues.error("FPS_UNSUPPORTED", "fps", "Use 30 or 24 frames per second.")
        fps = 30
    model["fps"] = int(fps)

    model["brand"] = _text(issues, brief.get("brand"), "brand", required=True, max_em=7.5, face="display")
    product = brief.get("product") if isinstance(brief.get("product"), dict) else {}
    name = _text(issues, product.get("name") or brief.get("brand"), "product.name", required=True, max_em=9.0, face="display")
    model["productName"] = name
    model["nameChunks"] = [display_text(c, lang) for c in chunk_beats(name, lang, 2)]
    model["tagline"] = _text(issues, product.get("tagline"), "product.tagline", max_em=24.0)
    hook = _text(issues, brief.get("hook"), "hook", required=True, max_em=30.0, face="display")
    model["hookChunks"] = [display_text(c, lang) for c in chunk_beats(hook, lang, 4)]
    for index, chunk in enumerate(model["hookChunks"]):
        if width_em(chunk) > 8.6:
            issues.error("TEXT_TOO_LONG", "hook", "Hook part %d is too long for one giant line; split it with `|`." % (index + 1))
    model["hookVoice"] = _text(issues, brief.get("hookVoice"), "hookVoice", max_em=60.0)
    for field, value in (("hook", hook), ("product.tagline", model["tagline"]), ("product.name", name)):
        if value:
            scan_claims(issues, value, field, lang, False)

    # Photos: slots only (id, pixel size, kind, focus). Media stays on the buyer's machine.
    photos: list[dict[str, Any]] = []
    raw_photos = assets.get("photos")
    for index, item in enumerate(raw_photos if isinstance(raw_photos, list) else []):
        field = "photos[%d]" % index
        if not isinstance(item, dict):
            issues.error("FIELD_TYPE", field, "Each photo slot must be an object.")
            continue
        pid = clean(item.get("id") or "")
        if not ID_RE.fullmatch(pid) or any(p["id"] == pid for p in photos):
            issues.error("PHOTO_ID", field + ".id", "Photo ids must be unique, lowercase, letters, digits or hyphens.")
            continue
        width, height = item.get("width"), item.get("height")
        if type(width) is not int or type(height) is not int or width < 600 or height < 600:
            issues.error("PHOTO_TOO_SMALL", field, "Photo `%s` must be at least 600 px on each side." % pid)
            continue
        kind = clean(item.get("kind") or "photo").lower()
        if kind not in ("photo", "render"):
            issues.error("PHOTO_KIND", field + ".kind", "`kind` is `photo` (real shot) or `render` (drawn or generated image).")
            kind = "photo"
        focus = item.get("focus") if isinstance(item.get("focus"), list) and len(item.get("focus")) == 2 else [0.5, 0.5]
        try:
            fx = min(1.0, max(0.0, float(focus[0])))
            fy = min(1.0, max(0.0, float(focus[1])))
        except (TypeError, ValueError):
            fx, fy = 0.5, 0.5
        photos.append({"id": pid, "width": width, "height": height, "kind": kind, "fx": fx, "fy": fy})
    if not photos:
        issues.error("PRODUCT_PHOTO_REQUIRED", "photos",
                     "At least one real product photo is required; this film never invents the product.")
    if len(photos) > 6:
        issues.error("PHOTO_COUNT", "photos", "Use at most 6 photos.")
    if photos and brief.get("photosShowActualProduct") is not True:
        issues.error("PHOTO_AUTHENTICITY_UNCONFIRMED", "photosShowActualProduct",
                     "Set `photosShowActualProduct` to true to confirm every image shows the item being sold "
                     "(mark drawn or generated images with kind `render`; they get an on-screen label).")
    model["photos"] = photos
    issues.check("photo-matches-product", bool(photos) and brief.get("photosShowActualProduct") is True,
                 "%d photo slot(s), %d labelled as rendered image" % (len(photos), sum(1 for p in photos if p["kind"] == "render")))

    # Audio: silent by default; a user track needs an explicit licence confirmation.
    has_audio = assets.get("hasAudio") is True
    confirmed = assets.get("audioLicenceConfirmed") is True
    if has_audio and not confirmed:
        issues.error("AUDIO_LICENCE_UNCONFIRMED", "audio.licenceConfirmed",
                     "An audio file was supplied without confirming you own it or hold a commercial licence.")
    model["hasAudio"] = has_audio and confirmed
    issues.check("audio-licence", not has_audio or confirmed, "user audio with licence confirmed" if has_audio else "silent film, no audio track")

    # Selling points.
    points: list[dict[str, Any]] = []
    raw_points = brief.get("points")
    if not isinstance(raw_points, list) or not raw_points:
        issues.error("POINTS_REQUIRED", "points", "Give 1 to %d selling points." % MAX_POINTS)
        raw_points = []
    if len(raw_points) > MAX_POINTS:
        issues.error("POINTS_TOO_MANY", "points", "Use at most %d selling points; a fast film cannot carry more." % MAX_POINTS)
        raw_points = raw_points[:MAX_POINTS]
    photo_ids = [p["id"] for p in photos]
    for index, item in enumerate(raw_points):
        field = "points[%d]" % index
        if not isinstance(item, dict):
            issues.error("FIELD_TYPE", field, "Each selling point must be an object.")
            continue
        headline = _text(issues, item.get("headline"), field + ".headline", required=True, max_em=26.0, face="display")
        chunks = [display_text(c, lang) for c in chunk_beats(headline, lang, 3)]
        for chunk in chunks:
            if width_em(chunk) > 9.2:
                issues.error("TEXT_TOO_LONG", field + ".headline",
                             "A headline part is too long for one giant line; split it with `|` or shorten it.")
                break
        basis = _text(issues, item.get("basis"), field + ".basis", max_em=34.0)
        point: dict[str, Any] = {
            "headline": headline, "chunks": chunks, "basis": basis,
            "kicker": _text(issues, item.get("kicker"), field + ".kicker", max_em=16.0),
            "sub": _text(issues, item.get("sub"), field + ".sub", max_em=24.0),
            "voice": _text(issues, item.get("voice"), field + ".voice", max_em=70.0),
            "statValue": "", "statUnit": "", "hitTimes": None,
        }
        stat = item.get("stat")
        if isinstance(stat, dict) and clean(stat.get("value") or ""):
            value = clean(stat.get("value"))
            unit = _text(issues, stat.get("unit"), field + ".stat.unit", max_em=3.4, face="display")
            if not STAT_RE.fullmatch(value):
                issues.error("STAT_FORMAT", field + ".stat.value", "A stat is a short figure such as 40, -42 or 4.8 (max 8 characters).")
            else:
                point["statValue"], point["statUnit"] = value, unit
                if not basis:
                    issues.error("CLAIM_BASIS_REQUIRED", field + ".basis",
                                 "The figure %s%s needs a `basis` line naming the test condition or source." % (value, unit))
        elif stat not in (None, "", {}):
            issues.error("FIELD_TYPE", field + ".stat", "`stat` must be an object with `value` and optional `unit`.")
        for sub_field in ("headline", "kicker", "sub", "voice"):
            if point[sub_field]:
                scan_claims(issues, point[sub_field], "%s.%s" % (field, sub_field), lang, bool(basis))
        photo = clean(item.get("photo") or "")
        if photo and photo_ids and photo not in photo_ids:
            issues.error("PHOTO_UNKNOWN", field + ".photo", "Point photo `%s` is not among the supplied photo ids." % photo)
            photo = ""
        if not photo and photo_ids:
            photo = photo_ids[(index + 1) % len(photo_ids)] if len(photo_ids) > 1 else photo_ids[0]
        point["photo"] = photo
        hits = item.get("hitTimes")
        if hits not in (None, []):
            ok = isinstance(hits, list) and len(hits) == len(chunks) and all(
                type(h) in (int, float) and not isinstance(h, bool) and 0 <= h <= 60 for h in hits)
            if not ok or any(hits[i] >= hits[i + 1] for i in range(len(hits) - 1)):
                issues.error("HIT_TIMES_INVALID", field + ".hitTimes",
                             "`hitTimes` needs one rising time in seconds per headline part (%d here)." % len(chunks))
            else:
                point["hitTimes"] = [float(h) for h in hits]
        points.append(point)
    model["points"] = points
    claims = [p for p in points if p["statValue"] or p["basis"]]
    issues.check("claim-basis", not any(e["code"] == "CLAIM_BASIS_REQUIRED" for e in issues.errors),
                 "%d quantified or comparative claim(s), each with a basis line" % len(claims))

    model["price"] = normalise_price(issues, brief.get("price"), lang)

    cta = brief.get("cta") if isinstance(brief.get("cta"), dict) else {}
    model["ctaLabel"] = _text(issues, cta.get("label"), "cta.label", max_em=8.5, face="display")
    model["ctaDetail"] = _text(issues, cta.get("detail"), "cta.detail", max_em=20.0)
    model["endVoice"] = _text(issues, cta.get("voice"), "cta.voice", max_em=60.0)
    model["disclaimer"] = _text(issues, brief.get("disclaimer"), "disclaimer", max_em=34.0)
    for field, value in (("cta.label", model["ctaLabel"]), ("cta.detail", model["ctaDetail"])):
        if value:
            scan_claims(issues, value, field, lang, False)
    issues.check("ad-wording", not any(e["code"] in ("ABSOLUTE_CLAIM", "EFFICACY_CLAIM") for e in issues.errors),
                 "absolute and efficacy wording lists for en, zh, ja, ko applied to every on-screen and voice line")

    rhythm = options.get("rhythm") or brief.get("rhythm") or {}
    model["rhythm"] = rhythm if isinstance(rhythm, dict) else {}
    if not isinstance(rhythm, dict):
        issues.error("FIELD_TYPE", "rhythm", "`rhythm` must be an object.")
    probe = payload.get("fontProbe") if isinstance(payload.get("fontProbe"), dict) else {}
    model["fontProbe"] = {k: float(v) for k, v in probe.items()
                          if k in ("display", "label") and type(v) in (int, float) and 2.0 < v < 40.0}
    return model, issues
