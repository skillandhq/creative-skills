"""Input checks: turn the payload into a normalised job or a list of plain-language errors."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from . import texts
from .layout import MAX_ASPECT
from .tokens import LANGS, RATIO_ORDER, STYLES

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\d[\s().-]?){9,}")
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:/+")
CONTROL_RE = re.compile(r"[\u0000-\u001f\u007f\u200b-\u200f\u2028-\u202f\u2060\ufeff]")
SKIPPABLE = ("skim", "edge")
TITLE_BUDGET, NOTE_BUDGET, NAME_BUDGET = 48, 120, 40
SOURCE_PIXEL_BUDGET = 160_000_000
MIN_SOURCE_WIDTH = 320


def clean(value: Any) -> str:
    text = CONTROL_RE.sub(" ", str(value if value is not None else ""))
    return " ".join(text.split())


def weight(text: str) -> int:
    """Display weight: wide (CJK) characters count twice."""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def reading_seconds(text: str) -> float:
    wide = sum(1 for ch in text if unicodedata.east_asian_width(ch) in ("W", "F"))
    words = len(re.findall(r"[A-Za-z0-9]+", text))
    return wide / 12.0 + words / 6.0


class Report:
    def __init__(self, lang: str) -> None:
        self.lang = lang
        self.errors: list = []
        self.warnings: list = []

    def error(self, code: str, field: str, message: str = "", **values: Any) -> None:
        self.errors.append({"code": code, "field": field, "message": texts.error(self.lang, code, message, **values) or message})

    def warn(self, code: str, field: str, message: str) -> None:
        self.warnings.append({"code": code, "field": field, "message": message})


def _num(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if abs(float(value)) < 1e7 else None


def _rect(value: Any) -> list | None:
    if not isinstance(value, (list, tuple)) or len(value) != 4:
        return None
    nums = [_num(v) for v in value]
    if any(n is None for n in nums) or nums[2] <= 0 or nums[3] <= 0 or nums[0] < 0 or nums[1] < 0:
        return None
    return nums


def _pick(options: dict, brief: dict, key: str, default: Any) -> Any:
    if options.get(key) is not None:
        return options[key]
    return brief[key] if brief.get(key) is not None else default


def normalise(payload: Any) -> tuple:
    """Returns (job, report). `job` is None when the report holds errors."""
    payload = payload if isinstance(payload, dict) else {}
    brief = payload.get("brief") if isinstance(payload.get("brief"), dict) else {}
    options = payload.get("options") if isinstance(payload.get("options"), dict) else {}
    assets = payload.get("assets") if isinstance(payload.get("assets"), dict) else {}
    lang = str(_pick(options, brief, "lang", "en")).lower()
    rep = Report(lang if lang in LANGS else "en")
    if lang not in LANGS:
        rep.error("LANG_UNKNOWN", "lang", "Language `%s` is not offered; use en, zh, ja or ko." % clean(lang)[:12])
    style = str(_pick(options, brief, "style", "studio")).lower()
    if style not in STYLES:
        rep.error("STYLE_UNKNOWN", "style", "Style `%s` is not offered; use studio, drafting or graphite." % clean(style)[:20])
    mode = "preview" if options.get("mode") == "preview" else "full"

    fps = _pick(options, brief, "fps", 30)
    if fps not in (24, 30):
        rep.error("FPS_UNSUPPORTED", "fps", "Use 30 or 24 frames per second.")
    duration = _num(_pick(options, brief, "durationSec", 24))
    if duration is None or not 15 <= duration <= 40:
        rep.error("DURATION_OUT_OF_RANGE", "durationSec", "The tour runs 15 to 40 seconds; got `%s`." % clean(duration)[:12])
    raw_ratios = _pick(options, brief, "ratios", "all")
    if isinstance(raw_ratios, str):
        raw_ratios = list(RATIO_ORDER) if raw_ratios.strip().lower() == "all" else [p.strip() for p in raw_ratios.split(",")]
    ratios = [x for x in RATIO_ORDER if isinstance(raw_ratios, list) and x in raw_ratios]
    if not ratios or (isinstance(raw_ratios, list) and any(x not in RATIO_ORDER for x in raw_ratios)):
        rep.error("RATIO_UNKNOWN", "ratios", "Canvases on offer: 16:9 and 9:16.")
    skip = _pick(options, brief, "skipShots", [])
    if isinstance(skip, str):
        skip = [p.strip() for p in skip.split(",") if p.strip()]
    if not isinstance(skip, list) or any(x not in SKIPPABLE for x in skip):
        rep.error("SHOT_UNKNOWN", "skipShots", "Only `skim` and `edge` can be left out.")
        skip = []
    tilt = _num(_pick(options, brief, "stopTiltDeg", 0))
    if tilt is None or tilt < 0:
        rep.error("STOP_TILT_INVALID", "stopTiltDeg", "stopTiltDeg is a number from 0 to 30.")
        tilt = 0.0

    rights = brief.get("rights") if isinstance(brief.get("rights"), dict) else {}
    if rights.get("ownOrPermitted") is not True:
        rep.error("RIGHTS_NOT_CONFIRMED", "rights.ownOrPermitted")
    if rights.get("thirdPartyCleared") is not True:
        rep.error("THIRD_PARTY_NOT_CONFIRMED", "rights.thirdPartyCleared")
    privacy = brief.get("privacy") if isinstance(brief.get("privacy"), dict) else {}
    if privacy.get("personalDataChecked") is not True:
        rep.error("PRIVACY_NOT_CHECKED", "privacy.personalDataChecked")
    if brief.get("regionsConfirmed") is not True:
        if mode == "full":
            rep.error("REGIONS_NOT_CONFIRMED", "regionsConfirmed")
        else:
            rep.warn("REGIONS_PENDING", "regionsConfirmed", texts.error(rep.lang, "REGIONS_NOT_CONFIRMED"))

    site_in = brief.get("site") if isinstance(brief.get("site"), dict) else {}
    site = {key: clean(site_in.get(key)) for key in ("name", "url", "tagline", "closing")}
    site["url"] = SCHEME_RE.sub("", site["url"]).rstrip("/")
    if not site["name"]:
        rep.error("SITE_NAME_MISSING", "site.name", "Give the site or project name (site.name).")
    for key, budget in (("name", NAME_BUDGET), ("url", 60), ("tagline", NOTE_BUDGET), ("closing", NOTE_BUDGET)):
        if weight(site[key]) > budget:
            rep.error("TEXT_TOO_LONG", "site." + key, "site.%s is too long for the caption bar (limit %d, CJK counts double)."
                      % (key, budget))

    page_briefs = brief.get("pages") if isinstance(brief.get("pages"), list) else []
    page_facts = assets.get("pages") if isinstance(assets.get("pages"), list) else []
    if not 1 <= len(page_facts) <= 4 or len(page_briefs) != len(page_facts):
        rep.error("PAGE_COUNT", "pages", "Supply 1 to 4 full-page screenshots (pages[].file).")
    pages: list = []
    for index, fact in enumerate(page_facts[:4], 1):
        info = page_briefs[index - 1] if index <= len(page_briefs) and isinstance(page_briefs[index - 1], dict) else {}
        fact = fact if isinstance(fact, dict) else {}
        width, height = fact.get("width"), fact.get("height")
        field = "pages[%d]" % index
        if fact.get("present") is not True or not isinstance(width, int) or not isinstance(height, int) or isinstance(width, bool):
            rep.error("PAGE_MISSING", field, "Screenshot %d could not be read as an image." % index)
            continue
        if width < MIN_SOURCE_WIDTH or height < width * 0.5:
            rep.error("PAGE_TOO_SMALL", field, "Screenshot %d is %dx%d; a full-page capture at least %d px wide is needed."
                      % (index, width, height, MIN_SOURCE_WIDTH))
            continue
        if height > width * MAX_ASPECT:
            rep.error("PAGE_TOO_TALL", field, "Screenshot %d is more than %d times taller than wide; crop it into two pages."
                      % (index, int(MAX_ASPECT)))
            continue
        frame = str(info.get("frame") or "auto").lower()
        if frame not in ("auto", "browser", "phone"):
            rep.error("FRAME_UNKNOWN", field + ".frame", "frame is auto, browser or phone.")
            frame = "auto"
        body = _num(info.get("bodyTextPx"))
        if info.get("bodyTextPx") is not None and (body is None or not 8 <= body <= 80):
            rep.error("BODY_TEXT_INVALID", field + ".bodyTextPx", "bodyTextPx is the page's body text size in screenshot pixels (8-80).")
            body = None
        label = clean(info.get("label"))
        address = SCHEME_RE.sub("", clean(info.get("url"))).rstrip("/") or site["url"]
        if weight(label) > NAME_BUDGET or weight(address) > 60:
            rep.error("TEXT_TOO_LONG", field, "Page label or address is too long.")
        pages.append({"index": index, "width": width, "height": height, "frame": frame, "bodyTextPx": body,
                      "label": label, "url": address})
    if sum(p["width"] * p["height"] for p in pages) > SOURCE_PIXEL_BUDGET:
        rep.error("JOB_TOO_LARGE", "pages", detail="%d megapixels of screenshots, limit %d"
                  % (sum(p["width"] * p["height"] for p in pages) // 1_000_000, SOURCE_PIXEL_BUDGET // 1_000_000))
    by_index = {p["index"]: p for p in pages}

    regions: list = []
    raw_regions = brief.get("regions") if isinstance(brief.get("regions"), list) else []
    if not 3 <= len(raw_regions) <= 4:
        rep.error("REGION_COUNT", "regions", "Mark 3 or 4 regions to visit (regions[]); got %d." % len(raw_regions))
    for index, raw in enumerate(raw_regions[:4], 1):
        raw = raw if isinstance(raw, dict) else {}
        field = "regions[%d]" % index
        page_no = raw.get("page", 1)
        rect = _rect(raw.get("rect"))
        title, note = clean(raw.get("title")), clean(raw.get("note"))
        if not title or not note:
            rep.error("CAPTION_MISSING", field, "Region %d needs a short title and a one-sentence note." % index)
        if weight(title) > TITLE_BUDGET or weight(note) > NOTE_BUDGET:
            rep.error("TEXT_TOO_LONG", field, "Region %d: title up to %d and note up to %d characters (CJK counts double)."
                      % (index, TITLE_BUDGET, NOTE_BUDGET))
        if EMAIL_RE.search(title + " " + note) or PHONE_RE.search(title + " " + note):
            rep.warn("PERSONAL_DATA_IN_CAPTION", field, "Caption %d looks like it holds an email address or phone number." % index)
        page = by_index.get(page_no) if isinstance(page_no, int) and not isinstance(page_no, bool) else None
        if page is None:
            if len(pages) == len(page_facts):
                rep.error("REGION_PAGE_UNKNOWN", field + ".page", "Region %d points to a page that was not supplied." % index)
            continue
        if rect is None:
            rep.error("REGION_RECT_INVALID", field + ".rect", "rect is [x, y, width, height] in screenshot pixels.")
            continue
        if rect[0] + rect[2] > page["width"] + 1 or rect[1] + rect[3] > page["height"] + 1:
            rep.error("REGION_OUTSIDE_PAGE", field + ".rect", "Region %d leaves its %dx%d screenshot."
                      % (index, page["width"], page["height"]))
            continue
        if rect[2] < page["width"] * 0.12 or rect[3] < page["width"] * 0.06:
            rep.error("REGION_TOO_SMALL", field + ".rect", "Region %d is too small to frame; make it at least 12%% of the page width."
                      % index)
            continue
        regions.append({"index": index, "page": page_no, "rect": rect, "title": title, "note": note})

    redact: list = []
    raw_redact = brief.get("redact") if isinstance(brief.get("redact"), list) else []
    if len(raw_redact) > 40:
        rep.error("REDACT_TOO_MANY", "redact", "At most 40 redaction rectangles per job.")
    for index, raw in enumerate(raw_redact[:40], 1):
        raw = raw if isinstance(raw, dict) else {}
        rect, page = _rect(raw.get("rect")), by_index.get(raw.get("page", 1))
        if rect is None or page is None or rect[0] + rect[2] > page["width"] + 1 or rect[1] + rect[3] > page["height"] + 1:
            rep.error("REDACT_RECT_INVALID", "redact[%d]" % index, "Redaction %d must be a rectangle inside its screenshot." % index)
        else:
            redact.append({"page": page["index"], "rect": rect})

    recipes = ["rise"] + [x for x in ("skim",) if x not in skip] + ["visit"] * max(0, len(raw_regions[:4]) - 1) \
        + [x for x in ("edge",) if x not in skip] + ["punch", "reveal"]
    if 3 <= len(raw_regions) <= 4 and not 6 <= len(recipes) <= 8:
        rep.error("SHOT_COUNT", "skipShots", "The tour needs 6 to 8 shots; with %d regions keep at least one of skim and edge."
                  % len(raw_regions))
    if rep.errors:
        return None, rep
    job = {"lang": lang, "style": style, "mode": mode, "fps": fps, "duration": float(duration), "ratios": ratios,
           "recipes": recipes, "stopTilt": float(tilt), "site": site, "pages": pages, "regions": regions,
           "redact": redact, "demo": brief.get("demo") is True}
    return job, rep
