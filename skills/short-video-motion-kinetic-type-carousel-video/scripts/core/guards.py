"""Input guards: options, text limits, image rights, portrait consent and voice timestamps."""

from __future__ import annotations

import re

from .messages import issue
from .textfit import strip_marks
from .tokens import (
    DEFAULT_BPM, MAX_BPM, MAX_CARDS, MAX_POINTS, MIN_BPM, MIN_CARDS, MIN_CUE_GAP,
    VALID_FPS, VALID_LANGS, VALID_MOODS, VALID_RATIOS,
)

_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f<>\u200b-\u200f\u2028-\u202e\ufeff]")
_LIMITS = {
    "en": {"headline": 64, "point": 84, "kicker": 26, "brand": 22, "url": 40, "note": 90, "voice": 220},
    "ko": {"headline": 34, "point": 46, "kicker": 16, "brand": 22, "url": 40, "note": 52, "voice": 130},
    "zh": {"headline": 26, "point": 36, "kicker": 12, "brand": 22, "url": 40, "note": 44, "voice": 110},
    "ja": {"headline": 28, "point": 40, "kicker": 14, "brand": 22, "url": 40, "note": 48, "voice": 120},
}


def _num(value) -> bool:
    return type(value) in (int, float) and value == value and abs(value) < 1e9


class _Check:
    def __init__(self, lang: str) -> None:
        self.lang = lang
        self.errors: list = []
        self.warnings: list = []

    def fail(self, code: str, field: str = "", **fields) -> None:
        self.errors.append(issue(code, self.lang, field, **fields))

    def warn(self, code: str, field: str = "", **fields) -> None:
        self.warnings.append(issue(code, self.lang, field, **fields))

    def text(self, value, field: str, kind: str, required: bool = False) -> str:
        if value is None or value == "":
            if required:
                self.fail("MISSING_FIELD", field)
            return ""
        if not isinstance(value, str):
            self.fail("MISSING_FIELD", field)
            return ""
        clean = re.sub(r"[ \t\r\n]+", " ", value).strip()
        if _CONTROL.search(clean):
            self.fail("UNSAFE_TEXT", field)
            return ""
        size = len(strip_marks(clean))
        limit = _LIMITS[self.lang][kind]
        if size > limit:
            self.fail("TEXT_TOO_LONG", field, n=size, limit=limit)
        if required and not strip_marks(clean):
            self.fail("MISSING_FIELD", field)
        return clean


def _voice(check: _Check, raw, field: str):
    if raw is None:
        return None
    if not isinstance(raw, list) or not raw:
        check.fail("MISSING_FIELD", field)
        return None
    cues = []
    for k, item in enumerate(raw[:12]):
        name = "%s[%d]" % (field, k)
        if not isinstance(item, dict) or not _num(item.get("start")) or not _num(item.get("end")):
            check.fail("MISSING_FIELD", name + ".start/end")
            continue
        start, end = float(item["start"]), float(item["end"])
        if start < 0 or end <= start:
            check.fail("VOICE_ORDER", name)
            continue
        cues.append({"start": round(start, 3), "end": round(end, 3), "field": name,
                     "text": check.text(item.get("text"), name + ".text", "voice", required=True)})
    return cues


def normalize(payload: dict) -> tuple:
    """Return (normalized job, errors, warnings). The job is used only when errors is empty."""
    brief = payload.get("brief") if isinstance(payload.get("brief"), dict) else {}
    lang = payload.get("lang") or brief.get("lang") or "en"
    if lang not in VALID_LANGS:
        return {}, [issue("INVALID_OPTION", "en", "lang", allowed=", ".join(VALID_LANGS))], []
    check = _Check(lang)
    mood = payload.get("mood") or brief.get("mood") or "press"
    if mood not in VALID_MOODS:
        check.fail("INVALID_OPTION", "mood", allowed=", ".join(VALID_MOODS))
    ratios = payload.get("ratios") or brief.get("ratios") or list(VALID_RATIOS)
    if not isinstance(ratios, list) or not ratios or any(r not in VALID_RATIOS for r in ratios):
        check.fail("INVALID_OPTION", "ratios", allowed=", ".join(VALID_RATIOS))
        ratios = []
    ratios = [r for r in VALID_RATIOS if r in ratios]
    fps = payload.get("fps") or brief.get("fps") or 30
    if fps not in VALID_FPS:
        check.fail("INVALID_OPTION", "fps", allowed="30, 24")
        fps = 30
    bpm = payload.get("bpm") if payload.get("bpm") is not None else brief.get("bpm")
    if bpm is None:
        bpm = DEFAULT_BPM
    if not _num(bpm) or not MIN_BPM <= float(bpm) <= MAX_BPM:
        check.fail("TEMPO_OUT_OF_RANGE", "bpm", n=bpm if _num(bpm) else "?")
        bpm = DEFAULT_BPM
    if "music" in brief and brief.get("music") not in (None, "", False):
        check.fail("MUSIC_NOT_INCLUDED", "music")

    slots = (payload.get("assets") or {}).get("cards") if isinstance(payload.get("assets"), dict) else None
    slots = slots if isinstance(slots, list) else []
    cards = brief.get("cards") if isinstance(brief.get("cards"), list) else []
    if not MIN_CARDS <= len(cards) <= MAX_CARDS:
        check.fail("CARD_COUNT", "cards", n=len(cards))
        cards = cards[:MAX_CARDS]
    scenes = []
    for i, card in enumerate(cards):
        field = "cards[%d]" % i
        card = card if isinstance(card, dict) else {}
        points_raw = card.get("points") if isinstance(card.get("points"), list) else []
        if len(points_raw) > MAX_POINTS:
            check.fail("POINT_COUNT", field + ".points", n=len(points_raw))
        points = [check.text(p, "%s.points[%d]" % (field, k), "point", required=True)
                  for k, p in enumerate(points_raw[:MAX_POINTS])]
        slot = slots[i] if i < len(slots) and isinstance(slots[i], dict) else {}
        image = None
        if slot.get("present"):
            width, height = int(slot.get("width") or 0), int(slot.get("height") or 0)
            if width < 640 or height < 400:
                check.fail("IMAGE_TOO_SMALL", field + ".image", w=width, h=height)
            image = {"slot": "card-%d" % (i + 1), "w": max(1, width), "h": max(1, height),
                     "alt": check.text(card.get("image_alt"), field + ".image_alt", "note")}
        scenes.append({
            "kind": "card", "field": field, "id": "card-%02d" % (i + 1),
            "kicker": check.text(card.get("kicker"), field + ".kicker", "kicker"),
            "headline": check.text(card.get("headline"), field + ".headline", "headline", required=True),
            "points": [p for p in points if p], "url": "", "note": "", "image": image,
            "voice": _voice(check, card.get("voice"), field + ".voice"),
        })
    closing = brief.get("closing")
    if isinstance(closing, dict) and closing:
        scenes.append({
            "kind": "closing", "field": "closing", "id": "closing", "kicker": "",
            "headline": check.text(closing.get("headline"), "closing.headline", "headline", required=True),
            "points": [], "url": check.text(closing.get("url"), "closing.url", "url"),
            "note": check.text(closing.get("note"), "closing.note", "note"), "image": None,
            "voice": _voice(check, closing.get("voice"), "closing.voice"),
        })

    rights = brief.get("rights") if isinstance(brief.get("rights"), dict) else {}
    if any(s["image"] for s in scenes):
        if rights.get("images_cleared") is not True:
            check.fail("IMAGE_RIGHTS_UNCONFIRMED", "rights.images_cleared")
        if type(rights.get("people_in_images")) is not bool:
            check.fail("MISSING_FIELD", "rights.people_in_images")
        elif rights["people_in_images"] and rights.get("people_consent") is not True:
            check.fail("PORTRAIT_CONSENT_REQUIRED", "rights.people_consent")
        if rights.get("contains_ai_imagery") is True:
            check.warn("AI_LABEL_REMINDER", "rights.contains_ai_imagery")

    voiced = [s for s in scenes if s["voice"]]
    if voiced and len(voiced) != len(scenes):
        check.fail("VOICE_PARTIAL", "cards[].voice")
    if payload.get("hasVoiceover") and not voiced:
        check.fail("VOICEOVER_NEEDS_TIMESTAMPS", "cards[].voice")
    if voiced:
        last_end, last_start = 0.0, None
        for scene in voiced:
            for cue in scene["voice"]:
                if cue["start"] < last_end - 1e-6:
                    check.fail("VOICE_ORDER", cue["field"])
                elif last_start is not None and cue["start"] - last_start < MIN_CUE_GAP:
                    check.fail("CUE_TOO_DENSE", cue["field"], gap=round(cue["start"] - last_start, 2))
                span = max(0.05, cue["end"] - cue["start"])
                plain = strip_marks(cue["text"])
                wide = lang in ("zh", "ja")
                rate = (len(plain) if wide else len(plain.split())) / span
                if rate > (9.0 if wide else 4.6):
                    check.warn("READING_SPEED", cue["field"], rate=round(rate, 1))
                last_end, last_start = cue["end"], cue["start"]
    check.warn("PUBLISH_BY_HAND")

    job = {
        "lang": lang, "mood": mood if mood in VALID_MOODS else "press", "ratios": ratios, "fps": int(fps),
        "bpm": float(bpm), "title": check.text(brief.get("title"), "title", "note") or "Kinetic type carousel",
        "brand": check.text(brief.get("brand"), "brand", "brand"), "scenes": scenes,
        "voiced": bool(voiced) and len(voiced) == len(scenes),
        "rights": {"imagesCleared": rights.get("images_cleared") is True,
                   "peopleInImages": rights.get("people_in_images") is True,
                   "peopleConsent": rights.get("people_consent") is True,
                   "containsAiImagery": rights.get("contains_ai_imagery") is True},
    }
    return job, check.errors, check.warnings
