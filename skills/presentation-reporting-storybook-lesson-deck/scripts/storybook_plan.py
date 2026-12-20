"""Read and validate a Storybook Lesson Deck brief: classroom projection size rule,
age band, warm watercolor palettes, 100% original storybook character & prop validation,
copyrighted picture-book/cartoon IP guardrail, child age-appropriateness guardrail,
sk_numbers arithmetic verification, mandatory reference answers, fact-check metadata,
and textbook/image copyright audit.

Used by render.py during local rendering.
"""

from __future__ import annotations

import ast
import json
import math
import re
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

import sk_numbers as SN

LANGS = ("en", "zh", "ja", "ko")
PALETTES = ("warm-cream", "forest-tale", "sunny-picnic")
TYPES = ("choice", "truefalse", "fill", "short", "calc", "match", "open")

# 12 original watercolor storybook characters ("Woodland & Sky Friends") + 12 storybook props = 24
CHARACTERS = (
    "little-fox", "paper-plane", "book-sprite", "cloud-floater",
    "hedge-pal", "acorn-owl", "snail-post", "sprout-deer",
    "lantern-firefly", "kite-bird", "turtle-boat", "moon-bear",
)
PROPS = (
    "compass-star", "watering-can", "feather-quill", "magic-seed",
    "rainbow-arch", "magnifying-leaf", "sun-clock", "campfire-glow",
    "telescope-sky", "picnic-basket", "story-ribbon", "maple-bookmark",
)
ALL_ART = CHARACTERS + PROPS

MAX_IMAGE_BYTES = 8 * 1024 * 1024
DEFAULT_RATIO = 6.0
MAX_S_MIN = 32

# Age-banded projection typography and generous A4 handwriting spacing
BANDS = {
    "k2": {"body": 32, "min": 32, "bullets": 3, "words": 10, "chars": 15, "doc_pt": 14.5, "line_mm": 13.0},
    "g35": {"body": 28, "min": 28, "bullets": 4, "words": 14, "chars": 22, "doc_pt": 13.0, "line_mm": 11.0},
    "g68": {"body": 28, "min": 24, "bullets": 5, "words": 17, "chars": 26, "doc_pt": 11.5, "line_mm": 9.5},
    "g9": {"body": 26, "min": 24, "bullets": 5, "words": 18, "chars": 28, "doc_pt": 11.0, "line_mm": 8.5},
}

TBC_PATTERN = re.compile(r"\[TBC[^\]]*\]|【待(?:核实|确认)[^】]*】|【要確認[^】]*】|\[확인 필요[^\]]*\]")

# Strict child age-appropriateness blocklist (blocked by default for K-8 unless allow_sensitive_terms=true)
CHILD_UNSAFE = re.compile(
    r"\b(?:alcohol|gambling|tobacco|violence|violent|weapon|gun|knife|murder|kill|suicide|drug|drugs|"
    r"casino|beer|wine|vodka|cigarette|horror|bloody|gore|torture|curse|terror)\b"
    r"|暴力|赌博|酒精|香烟|自杀|凶杀|杀人|毒品|武器|血腥|恐吓|恐怖片|赌场|啤酒|白酒"
    r"|ギャンブル|酒|たばこ|自殺|殺人|麻薬|武器|血みどろ"
    r"|폭력|도박|술|담배|자살|살인|마약|무기|피투성이",
    re.IGNORECASE,
)

# Copyrighted picture-book, cartoon & film character IP guardrail:
# Storybook Lesson Deck draws 100% original procedural illustrations only.
COPYRIGHTED_IP = re.compile(
    r"\b(?:peter\s*rabbit|gruffalo|hungry\s*caterpillar|eric\s*carle|paddington|winnie\s*the\s*pooh|"
    r"miffy|moomin|little\s*prince|peppa\s*pig|bluey|paw\s*patrol|els[a]\s*frozen|disney|pixar|"
    r"mickey\s*mouse|minnie\s*mouse|totoro|ghibli|doraemon|pikachu|pokemon|pokémon|"
    r"hello\s*kitty|sanrio|cinnamoroll|kuromi|chiikawa|spongebob|pororo|dr\.?\s*seuss|cat\s*in\s*the\s*hat)\b"
    r"|彼得兔|咕噜牛|好饿的毛毛虫|帕丁顿熊|维尼熊|米菲兔|姆明|小王子|小猪佩奇|布鲁伊|汪汪队|"
    r"冰雪奇缘|迪士尼|皮克斯|米老鼠|龙猫|宫崎骏|吉卜力|哆啦A梦|皮卡丘|宝可梦|凯蒂猫|三丽鸥|海绵宝宝|吉伊卡哇"
    r"|ピーターラビット|はらぺこあおむし|ミッフィー|ムーミン|ペッパピッグ|トトロ|ジブリ|ドラえもん|ピカチュウ|ポケモン|ハローキティ|ちいかわ"
    r"|피터\s*래빗|미피|무민|페파피그|뽀로로|토토로|도라에몽|피카츄|포켓몬|헬로키티|디즈니",
    re.IGNORECASE,
)

# Unsupported / exaggerated educational claims flagged for teacher verification
EXAGGERATED_CLAIM = re.compile(
    r"\b(?:100%\s+guarantee[d]?|guaranteed\s+(?:genius|a\+|results|success|top\s+score)|"
    r"miracle\s+cure|proven\s+to\s+double\s+iq|never\s+fail)\b"
    r"|保证提分|包过|绝对第一|100%有效|包教包会|立竿见影|神奇疗效"
    r"|絶対合格|100%保証|必ず天才"
    r"|100%\s*보장|무조건\s*합격|기적의\s*효과",
    re.IGNORECASE,
)

T = {
    "tbc": {"en": "[TBC]", "zh": "【待核实】", "ja": "【要確認】", "ko": "[확인 필요]"},
    "true": {"en": "True", "zh": "对", "ja": "正しい", "ko": "참"},
    "false": {"en": "False", "zh": "错", "ja": "まちがい", "ko": "거짓"},
    "open": {
        "en": "Open reflection — teacher guides and celebrates creative responses.",
        "zh": "开放动手思考题，由老师结合课堂观察与创意标准点评鼓励。",
        "ja": "自由記述・表現問題：授業の観点に沿って先生が温かく確認します。",
        "ko": "열린 생각·활동 문제: 수업 기준에 따라 교사가 격려하며 확인합니다.",
    },
}
TRUE_WORDS = {"true", "t", "yes", "对", "正确", "正しい", "○", "참", "맞음", "o"}
FALSE_WORDS = {"false", "f", "no", "错", "错误", "まちがい", "誤り", "×", "거짓", "틀림", "x"}


class BriefError(ValueError):
    """A brief or safety error the user or Agent must resolve before delivery."""


def tr(key: str, lang: str, **kw) -> str:
    return T[key][lang].format(**kw)


def letter(i: int) -> str:
    return "ABCDEFGH"[i]


def _text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    if not isinstance(value, str):
        raise BriefError(f"Expected text, got {type(value).__name__}: {str(value)[:60]}")
    return value.strip()


def _list(value, where: str) -> list:
    if value is None:
        return []
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if not isinstance(value, list):
        raise BriefError(f"{where} should be a list.")
    out = []
    for item in value:
        text = _text(item)
        if text:
            out.append(text)
    return out


def load_brief(path: Path) -> dict:
    try:
        with path.open(encoding="utf-8-sig") as handle:
            brief = json.load(handle)
    except json.JSONDecodeError as exc:
        raise BriefError(f"The brief is not valid JSON (line {exc.lineno}, column {exc.colno}): {exc.msg}.") from None
    except UnicodeDecodeError:
        raise BriefError("Save the brief as UTF-8 JSON.") from None
    if not isinstance(brief, dict):
        raise BriefError("The brief must be a JSON object with fields such as title, grade, concepts and exercises.")
    return brief


# --------------------------------------------------------------------------- projection & age rules


def size_rule(room) -> dict:
    """S_min = max(24, ceil(3.8 * D / H)) pt; without room data D / H = 6."""
    ratio, given = DEFAULT_RATIO, False
    height = distance = None
    if room not in (None, {}):
        if not isinstance(room, dict):
            raise BriefError('room should be an object: {"screen_height_m": 1.6, "last_row_m": 9.5}.')
        try:
            height = float(room.get("screen_height_m"))
            distance = float(room.get("last_row_m"))
        except (TypeError, ValueError):
            raise BriefError("room needs screen_height_m and last_row_m in metres, for example 1.6 and 9.5.") from None
        if not (0.3 <= height <= 20 and 1 <= distance <= 100):
            raise BriefError("room values look wrong: screen_height_m 0.3-20 m, last_row_m 1-100 m.")
        ratio, given = distance / height, True
    s_min = max(24, math.ceil(round(3.8 * ratio, 6)))
    if s_min > MAX_S_MIN:
        raise BriefError(
            f"This room needs text of at least {s_min} pt (last row {distance:g} m from a {height:g} m screen). "
            f"The Storybook layouts support up to {MAX_S_MIN} pt (distance ratio up to {MAX_S_MIN / 3.8:.1f}): "
            "use a larger projected image or set last_row_m to the farthest row reading the slides."
        )
    return {
        "ratio": round(ratio, 3),
        "s_min": s_min,
        "given": given,
        "screen_height_m": height,
        "last_row_m": distance,
        "back_row_px": math.ceil(2268 / ratio),
    }


def age_band(brief: dict) -> tuple:
    grade = brief.get("grade")
    age = brief.get("age")
    if grade not in (None, ""):
        g = str(grade).strip().lower()
        if any(w in g for w in ("adult", "成人", "大人", "성인", "staff", "training", "培训", "研修", "university", "大学", "대학")):
            return "g9", str(grade), False
        if g in ("k", "kg", "pre-k", "prek", "reception", "kindergarten", "幼儿园", "学前", "幼稚園", "保育園", "유치원", "大班", "中班", "小班"):
            return "k2", str(grade), False
        digits = re.findall(r"\d+", g)
        if not digits:
            cjk = re.search(r"[一二三四五六七八九]|十[一二]?", g)
            if cjk:
                t = cjk.group(0)
                digits = [str(10 + "一二".index(t[1]) + 1 if len(t) == 2 else 10 if t == "十" else "一二三四五六七八九".index(t) + 1)]
        if digits:
            n = int(digits[0])
            if any(w in g for w in ("高", "high", "고등")) and n <= 3:
                return "g9", str(grade), False
            if any(w in g for w in ("初", "中学", "middle", "중학")) and n <= 3:
                return "g68" if n <= 2 else "g9", str(grade), False
            if n <= 2:
                return "k2", str(grade), False
            if n <= 5:
                return "g35", str(grade), False
            if n <= 8:
                return "g68", str(grade), False
            return "g9", str(grade), False
        raise BriefError(f'grade {grade!r} is not clear. Use a number such as "Grade 3", "K" or "Adult", or give age instead.')
    if age not in (None, ""):
        digits = re.findall(r"\d+", str(age))
        if not digits:
            raise BriefError(f'age {age!r} is not clear. Use years such as 8, or "adult".')
        n = int(digits[0])
        if n <= 7:
            return "k2", str(age), False
        if n <= 10:
            return "g35", str(age), False
        if n <= 13:
            return "g68", str(age), False
        return "g9", str(age), False
    return "g35", "", True


# --------------------------------------------------------------------------- arithmetic check (sk_numbers Ledger)

_NUM = re.compile(r"(?<![\d.])(-?\d+)\s+(\d+)/(\d+)|(?<![\d./])(-?\d+)/(\d+)(?![\d/])|(?<![\d.])(-?\d+(?:\.\d+)?)")


def compute(expr: str) -> Fraction:
    if len(expr) > 200:
        raise BriefError("check.expr is too long.")
    try:
        tree = ast.parse(expr.replace("×", "*").replace("÷", "/").replace("−", "-"), mode="eval")
    except SyntaxError:
        raise BriefError(f"check.expr {expr!r} is not a plain calculation such as 3/4 + 1/8 or 6 * 4.") from None

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            val = SN.read_value(node.value, "check.expr")
            return Fraction(val.dec)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            v = ev(node.operand)
            return -v if isinstance(node.op, ast.USub) else v
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            a, b = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Mult):
                return a * b
            if b == 0:
                raise BriefError(f"check.expr {expr!r} divides by zero.")
            return a / b
        raise BriefError(f"check.expr {expr!r} may only use numbers, + - * / and brackets.")

    return ev(tree)


def numbers_in(text: str) -> list:
    out = []
    for m in _NUM.finditer(text.replace(",", "")):
        try:
            if m.group(1) is not None:
                whole, num, den = int(m.group(1)), int(m.group(2)), int(m.group(3))
                if den:
                    out.append(whole + (Fraction(num, den) if whole >= 0 else -Fraction(num, den)))
            elif m.group(4) is not None:
                if int(m.group(5)):
                    out.append(Fraction(int(m.group(4)), int(m.group(5))))
            else:
                out.append(Fraction(Decimal(m.group(6))))
        except (InvalidOperation, ValueError, ZeroDivisionError):
            continue
    return out


def show_value(value: Fraction, style: str) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    if style == "decimal":
        d = Decimal(value.numerator) / Decimal(value.denominator)
        return format(d.normalize(), "f")
    if style == "mixed" and abs(value) > 1:
        whole = int(value)
        rest = abs(value - whole)
        return f"{whole} {rest.numerator}/{rest.denominator}"
    return f"{value.numerator}/{value.denominator}"


def _record_ledger(ledger: SN.Ledger, subject: str, expr: str, value: Fraction, shown: str) -> None:
    if value.denominator == 1:
        dec = Decimal(value.numerator)
    else:
        try:
            d = Decimal(value.numerator) / Decimal(value.denominator)
            dec = d.quantize(Decimal("0.0001"))
        except InvalidOperation:
            dec = Decimal(0)
    ledger.add(shown, dec, f"{expr} = {show_value(value, 'fraction')}", subject=subject)


# --------------------------------------------------------------------------- exercises & tables


def _exercise(
    raw,
    n: int,
    lang: str,
    allow_generated: bool,
    allow_tbc_answers: bool,
    problems: list,
    tbc: list,
    missing_answers: list,
    ledger: SN.Ledger,
) -> dict:
    if not isinstance(raw, dict):
        raise BriefError(f"exercises[{n - 1}] should be an object with question and answer.")
    question = _text(raw.get("question"))
    if not question:
        raise BriefError(f"Exercise {n} has no question.")
    kind = _text(raw.get("type")).lower() or ("choice" if raw.get("choices") else "short")
    aliases = {
        "multiple": "choice", "mcq": "choice", "tf": "truefalse", "true_false": "truefalse", "judge": "truefalse",
        "blank": "fill", "calculation": "calc", "compute": "calc", "matching": "match",
        "draw": "open", "essay": "open", "hands_on": "open", "think": "open",
    }
    kind = aliases.get(kind, kind)
    if kind not in TYPES:
        raise BriefError(f"Exercise {n}: type {kind!r} is not one of {', '.join(TYPES)}.")
    generated = bool(raw.get("generated"))
    if generated and not allow_generated:
        raise BriefError(
            f"Exercise {n} is marked generated, but allow_generated_exercises is false. "
            "Ask the teacher before adding generated exercises, or keep only questions from the lesson plan."
        )
    choices = _list(raw.get("choices"), f"exercises[{n - 1}].choices")
    if kind == "choice" and not 2 <= len(choices) <= 4:
        raise BriefError(f"Exercise {n} is multiple choice and needs 2 to 4 choices.")
    pairs = []
    if kind == "match":
        for p in raw.get("pairs") or []:
            if isinstance(p, list) and len(p) == 2:
                pairs.append([_text(p[0]), _text(p[1])])
        if len(pairs) < 2:
            raise BriefError(f'Exercise {n} is a matching question and needs pairs: [["left", "right"], ...].')
    answer = _text(raw.get("answer"))
    status = "given"
    correct = None
    if kind == "choice" and answer:
        a = answer.strip().rstrip(".").upper()
        if len(a) == 1 and a in "ABCD"[: len(choices)]:
            correct = "ABCD".index(a)
        else:
            hits = [i for i, c in enumerate(choices) if c.strip().lower() == answer.strip().lower()]
            if len(hits) != 1:
                raise BriefError(
                    f"Exercise {n}: the answer {answer!r} is not one of the choices. "
                    "Use the letter (A-D) or the exact choice text."
                )
            correct = hits[0]
        answer = f"{letter(correct)}. {choices[correct]}"
    elif kind == "truefalse" and answer:
        a = answer.strip().rstrip(".").lower()
        if a in TRUE_WORDS:
            correct, answer = True, tr("true", lang)
        elif a in FALSE_WORDS:
            correct, answer = False, tr("false", lang)
        else:
            raise BriefError(f"Exercise {n}: a true-or-false answer must be true or false, not {answer!r}.")
    elif kind == "match":
        count = len(pairs)
        if count > 6:
            raise BriefError(f"Exercise {n}: a matching question takes at most 6 pairs.")
        if answer:
            problems.append(f"Exercise {n}: the matching answer is derived from pairs; given answer text was ignored")
        answer = "; ".join(f"{i + 1}-{letter((i - 1) % count)}" for i in range(count))
        status = "pairs"

    check = raw.get("check")
    computed = None
    if check is not None:
        if not isinstance(check, dict) or not _text(check.get("expr")):
            raise BriefError(f'Exercise {n}: check needs expr, for example {{"expr": "4 * 3", "unit": "seeds"}}.')
        expr = _text(check["expr"])
        value = compute(expr)
        style = _text(check.get("show")) or "fraction"
        shown_num = show_value(value, style)
        computed = {"expr": expr, "value": shown_num}
        if answer:
            if value not in numbers_in(answer):
                raise BriefError(
                    f"Exercise {n}: the answer {answer!r} does not match {expr} = "
                    f"{show_value(value, 'fraction')}. Correct the answer or the calculation in the lesson plan."
                )
            computed["matches"] = True
            _record_ledger(ledger, f"Exercise {n}", expr, value, answer)
        else:
            unit = _text(check.get("unit"))
            answer = shown_num + (f" {unit}" if unit else "")
            status = "computed"
            _record_ledger(ledger, f"Exercise {n}", expr, value, answer)

    if not answer:
        if kind == "open":
            answer, status = tr("open", lang), "open"
        elif allow_tbc_answers:
            answer, status = tr("tbc", lang), "tbc"
            tbc.append(f"Exercise {n}: reference answer is missing (marked {answer})")
        else:
            missing_answers.append(n)
            answer, status = "", "missing"
    if kind in ("calc", "fill", "short") and check is None and status == "given" and (numbers_in(answer) or SN.numbers_in(answer)):
        problems.append(f"Exercise {n}: numeric answer not recomputed (add check.expr to verify it via sk_numbers)")
    lines = raw.get("lines")
    if not isinstance(lines, int) or isinstance(lines, bool) or not 0 <= lines <= 12:
        lines = {"choice": 0, "truefalse": 0, "match": 0, "fill": 1, "short": 2, "calc": 3, "open": 4}[kind]
    return {
        "n": n, "type": kind, "question": question, "choices": choices, "pairs": pairs,
        "answer": answer, "correct": correct, "status": status,
        "explanation": _text(raw.get("explanation")), "hint": _text(raw.get("hint")),
        "lines": lines, "generated": generated, "computed": computed,
    }


def _table(raw, where: str) -> dict | None:
    if raw in (None, {}):
        return None
    if not isinstance(raw, dict):
        raise BriefError(f"{where}: table must be an object with columns and rows.")
    cols = _list(raw.get("columns"), f"{where}.columns")
    if not 2 <= len(cols) <= 5:
        raise BriefError(f"{where}: table needs 2 to 5 columns.")
    raw_rows = raw.get("rows") or []
    if not isinstance(raw_rows, list) or not raw_rows:
        raise BriefError(f"{where}: table needs at least 1 row.")
    rows = []
    for r_idx, row in enumerate(raw_rows):
        if not isinstance(row, list) or len(row) != len(cols):
            raise BriefError(f"{where}.rows[{r_idx}]: row must have {len(cols)} cells matching columns.")
        rows.append([_text(cell) for cell in row])
    return {"columns": cols, "rows": rows, "caption": _text(raw.get("caption"))}


# --------------------------------------------------------------------------- images


def _image(raw, base: Path, where: str, problems: list, images: list, logo: bool = False):
    if raw in (None, {}, ""):
        return None
    if not isinstance(raw, dict) or not _text(raw.get("file")):
        raise BriefError(f"{where}: image needs file, alt, credit and license.")
    path = (base / _text(raw["file"])).resolve()
    if not path.is_file():
        raise BriefError(f"{where}: image file not found: {_text(raw['file'])}. Put it next to the brief or fix the path.")
    if path.suffix.lower() not in (".png", ".jpg", ".jpeg"):
        raise BriefError(f"{where}: use a PNG or JPEG image ({path.name}).")
    alt = _text(raw.get("alt"))
    credit = _text(raw.get("credit"))
    licence = _text(raw.get("license"))
    record = {"where": where, "file": path.name, "alt": alt, "credit": credit, "license": licence, "used": False}
    images.append(record)
    if logo:
        if raw.get("permission") is not True or not alt:
            record["reason"] = "logo omitted: needs alt and permission: true"
            problems.append(f'{where}: logo omitted (needs alt and "permission": true)')
            return None
    elif not (alt and credit and licence):
        record["reason"] = "omitted: needs alt, credit and license to avoid textbook/copyright issues"
        problems.append(f"{where}: image omitted until alt text, credit and license are provided")
        return None
    size = path.stat().st_size
    if size > MAX_IMAGE_BYTES:
        problems.append(f"{where}: image is {size // (1024 * 1024)} MB; compress below 8 MB for smooth playback")
    record["used"] = True
    return {"path": path, "alt": alt, "credit": credit, "license": licence, "record": record}


# --------------------------------------------------------------------------- plan


def _count_words(text: str, lang: str) -> int:
    clean = re.sub(r"\*\*", "", text)
    if lang in ("zh", "ja"):
        return len(re.findall(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaffA-Za-z0-9]", clean))
    return len(clean.split())


def build_plan(brief: dict, lang: str, base: Path, palette_override: str | None = None) -> dict:
    problems: list = []
    tbc: list = []
    images: list = []
    ledger = SN.Ledger()

    out_lang = _text(brief.get("output_language")) or lang
    if out_lang not in LANGS:
        raise BriefError(f"output_language {out_lang!r} is not supported; use en, zh, ja or ko.")
    if out_lang != lang:
        raise BriefError("The brief's output_language and --language differ. Rerun with the matching --language and the same task ID.")
    title = _text(brief.get("title"))
    if not title:
        raise BriefError("The brief needs a title (the lesson topic).")
    palette = _text(palette_override) or _text(brief.get("palette") or brief.get("theme")) or "warm-cream"
    if palette not in PALETTES:
        raise BriefError(f"palette {palette!r} is not one of {', '.join(PALETTES)}.")
    seed = brief.get("seed")
    if seed is not None and (not isinstance(seed, int) or isinstance(seed, bool) or seed < 0):
        raise BriefError("seed should be a whole number such as 1.")
    seed = 1 if seed is None else seed

    cover_character = _text(brief.get("character") or brief.get("mascot")).lower() or "little-fox"
    if cover_character not in ALL_ART:
        problems.append(
            f"character {cover_character!r} unknown, defaulted to 'little-fox' (known characters: {', '.join(CHARACTERS)})"
        )
        cover_character = "little-fox"

    band, band_label, band_assumed = age_band(brief)
    if band_assumed:
        problems.append("grade or age missing: assumed grades 3-5 (elementary); confirm audience age to verify readability and child appropriateness")
    room = size_rule(brief.get("room"))
    rules = dict(BANDS[band])
    body = max(rules["body"], room["s_min"])
    body_min = max(rules["min"], room["s_min"])

    # Guardrails: copyrighted picture-book/cartoon IP, child safety, exaggerated claims
    brief_dump = json.dumps(brief, ensure_ascii=False)
    allow_sensitive = bool(brief.get("allow_sensitive_terms"))
    allow_ip_mentions = bool(brief.get("allow_character_mentions"))
    child_flags: list = []
    ip_flags: list = []

    ip_hits = sorted(set(m.group(0) for m in COPYRIGHTED_IP.finditer(brief_dump)))
    if ip_hits:
        if not allow_ip_mentions:
            raise BriefError(
                f"Original storybook IP guardrail blocked third-party picture-book/cartoon character(s): {', '.join(ip_hits)}. "
                "Storybook Lesson Deck draws 100% original procedural characters only and never imitates copyrighted characters. "
                f"Pick one of our 12 original characters ({', '.join(CHARACTERS[:6])}, ...) or remove third-party character names "
                '(for plain text-only literature discussion without images, set "allow_character_mentions": true).'
            )
        ip_flags.append(
            f"Text-only literature mention override active: verify educational fair use for {', '.join(ip_hits)}; all illustrations remain 100% original."
        )

    unsafe_hits = sorted(set(m.group(0) for m in CHILD_UNSAFE.finditer(brief_dump)))
    if unsafe_hits:
        if band in ("k2", "g35", "g68") and not allow_sensitive:
            raise BriefError(
                f"Child age-appropriateness guardrail blocked unsafe/unsuitable term(s) for age band {band}: "
                f"{', '.join(unsafe_hits)}. Remove violent, frightening or adult-only terms for kids' slides "
                '(or set "allow_sensitive_terms": true only for an approved safety-education lesson).'
            )
        child_flags.append(
            f"Safety-education override active ({band}): review sensitive term(s) {', '.join(unsafe_hits)} with parents/school."
        )

    claim_hits = sorted(set(m.group(0) for m in EXAGGERATED_CLAIM.finditer(brief_dump)))
    if claim_hits:
        msg = f"Unsupported/exaggerated claim phrase(s) detected: {', '.join(claim_hits)} — verify or soften wording before class"
        child_flags.append(msg)
        tbc.append(msg)

    concepts = []
    for i, c in enumerate(brief.get("concepts") or []):
        if not isinstance(c, dict):
            raise BriefError(f"concepts[{i}] should be an object with title and points.")
        ct = _text(c.get("title"))
        if not ct:
            raise BriefError(f"concepts[{i}] has no title.")
        art = _text(c.get("character") or c.get("prop") or c.get("mascot") or c.get("icon")).lower() or None
        if art and art not in ALL_ART:
            problems.append(f"concepts[{i}]: character/prop {art!r} unknown, omitted (known: {', '.join(CHARACTERS)} / {', '.join(PROPS)})")
            art = None
        steps = []
        diagram = c.get("diagram")
        if isinstance(diagram, dict):
            for s in diagram.get("steps") or []:
                if isinstance(s, dict) and _text(s.get("label")):
                    si = _text(s.get("character") or s.get("prop") or s.get("mascot") or s.get("icon")).lower() or None
                    steps.append({"label": _text(s["label"]), "art": si if si in ALL_ART else None})
            if steps and not 2 <= len(steps) <= 6:
                raise BriefError(f"concepts[{i}].diagram needs 2 to 6 steps.")
        myth, fact = _text(c.get("myth")), _text(c.get("fact"))
        if bool(myth) != bool(fact):
            problems.append(f"concepts[{i}]: myth and fact belong together; omitted the unpaired line")
        table = _table(c.get("table"), f"concepts[{i}].table")
        concepts.append({
            "title": ct,
            "points": _list(c.get("points"), f"concepts[{i}].points"),
            "takeaway": _text(c.get("takeaway") or c.get("story_note")),
            "story_scene": _text(c.get("story_scene")),
            "art": art,
            "image": _image(c.get("image"), base, f"concepts[{i}].image", problems, images),
            "myth": myth if myth and fact else "",
            "fact": fact if myth and fact else "",
            "notes": _text(c.get("notes")),
            "steps": steps,
            "table": table,
        })

    examples = []
    for i, e in enumerate(brief.get("examples") or []):
        if not isinstance(e, dict) or not _text(e.get("question")):
            raise BriefError(f"examples[{i}] needs a question.")
        ans = _text(e.get("answer"))
        if e.get("check") is not None:
            chk = e["check"]
            if not isinstance(chk, dict) or not _text(chk.get("expr")):
                raise BriefError(f"examples[{i}].check needs expr.")
            expr = _text(chk["expr"])
            value = compute(expr)
            if ans and value not in numbers_in(ans):
                raise BriefError(
                    f"Worked example {i + 1}: the answer {ans!r} does not match {expr} = "
                    f"{show_value(value, 'fraction')}. Correct the lesson plan."
                )
            if not ans:
                unit = _text(chk.get("unit"))
                ans = show_value(value, _text(chk.get("show")) or "fraction") + (f" {unit}" if unit else "")
            _record_ledger(ledger, f"Worked example {i + 1}", expr, value, ans)
        if not ans:
            if brief.get("allow_tbc_answers"):
                ans = tr("tbc", lang)
                tbc.append(f"Worked example {i + 1}: answer missing")
            else:
                raise BriefError(
                    f"Worked example {i + 1} has no answer. Supply the reference answer in the brief "
                    '(or set "allow_tbc_answers": true for an unfinished draft).'
                )
        examples.append({
            "question": _text(e["question"]),
            "steps": _list(e.get("steps"), f"examples[{i}].steps"),
            "answer": ans,
            "notes": _text(e.get("notes")),
        })

    activities = []
    for i, a in enumerate(brief.get("activities") or []):
        if not isinstance(a, dict) or not _text(a.get("name")):
            raise BriefError(f"activities[{i}] needs a name.")
        kind = _text(a.get("type")).lower() or "solo"
        if kind not in ("solo", "pair", "group"):
            raise BriefError(f"activities[{i}].type must be solo, pair or group.")
        minutes = a.get("minutes")
        if minutes is not None and (not isinstance(minutes, (int, float)) or isinstance(minutes, bool) or not 0 < minutes <= 240):
            raise BriefError(f"activities[{i}].minutes should be a number of minutes.")
        if minutes is None:
            tbc.append(f"activities[{i}]: activity duration (minutes) missing")
        activities.append({
            "name": _text(a["name"]),
            "type": kind,
            "minutes": minutes,
            "steps": _list(a.get("steps"), f"activities[{i}].steps"),
            "materials": _list(a.get("materials"), f"activities[{i}].materials"),
            "notes": _text(a.get("notes")),
        })

    allow_gen = bool(brief.get("allow_generated_exercises"))
    allow_tbc = bool(brief.get("allow_tbc_answers"))
    raw_ex = brief.get("exercises") or []
    if not isinstance(raw_ex, list):
        raise BriefError("exercises should be a list.")
    missing_answers: list = []
    exercises = [_exercise(x, n, lang, allow_gen, allow_tbc, problems, tbc, missing_answers, ledger) for n, x in enumerate(raw_ex, 1)]
    if missing_answers:
        nums = ", ".join(str(n) for n in missing_answers)
        raise BriefError(
            f"Practice exercise(s) missing reference answer: {nums}. "
            "Every non-open practice exercise must have a matching reference answer before delivery "
            '(add each "answer" in the brief, or set "allow_tbc_answers": true for a draft).'
        )

    seen = {}
    for ex in exercises:
        key = re.sub(r"\s+", " ", ex["question"]).strip().lower()
        if key in seen:
            problems.append(f"Exercise {ex['n']} repeats exercise {seen[key]}; remove duplicate unless intended")
        else:
            seen[key] = ex["n"]

    if not concepts and not exercises:
        raise BriefError("The brief needs at least one concept or one practice exercise.")
    if not concepts:
        tbc.append("concepts: no key points provided")
    if not exercises:
        tbc.append("exercises: no practice exercises provided")

    brand = brief.get("brand") or {}
    if not isinstance(brand, dict):
        raise BriefError('brand should be an object: {"accent": "#B6422A", "logo": {...}}.')
    accent = _text(brand.get("accent"))
    if accent and not re.fullmatch(r"#?[0-9A-Fa-f]{6}", accent):
        raise BriefError("brand.accent should be a six-digit hex colour such as #B6422A.")
    logo = _image(brand.get("logo"), base, "brand.logo", problems, images, logo=True)

    duration = brief.get("duration")
    if duration is not None and (not isinstance(duration, (int, float)) or isinstance(duration, bool) or not 0 < duration <= 600):
        raise BriefError("duration is the lesson length in minutes, for example 35.")

    sources = _list(brief.get("sources"), "sources")
    if not sources:
        tbc.append("sources: no curriculum or science source listed — verify every lesson fact, date and definition before teaching")

    plan = {
        "lang": lang,
        "title": title,
        "subtitle": _text(brief.get("subtitle")),
        "subject": _text(brief.get("subject")),
        "grade": band_label,
        "band": band,
        "band_assumed": band_assumed,
        "rules": rules,
        "body": body,
        "body_min": body_min,
        "room": room,
        "palette": palette,
        "character": cover_character,
        "seed": seed,
        "teacher": _text(brief.get("teacher")),
        "school": _text(brief.get("school")),
        "duration": duration,
        "date": _text(brief.get("date")),
        "objectives": _list(brief.get("objectives"), "objectives"),
        "warmup": _text(brief.get("warmup")),
        "warmup_minutes": brief.get("warmup_minutes"),
        "concepts": concepts,
        "examples": examples,
        "activities": activities,
        "exercises": exercises,
        "summary": _list(brief.get("summary"), "summary"),
        "homework": _list(brief.get("homework"), "homework"),
        "family_tip": _text(brief.get("family_tip")),
        "answers_in_deck": brief.get("answers_in_deck", True) is not False,
        "allow_generated": allow_gen,
        "allow_tbc_answers": allow_tbc,
        "allow_sensitive_terms": allow_sensitive,
        "allow_character_mentions": allow_ip_mentions,
        "accent": ("#" + accent.lstrip("#").upper()) if accent else None,
        "logo": logo,
        "images": images,
        "problems": problems,
        "tbc": tbc,
        "sources": sources,
        "child_flags": child_flags,
        "ip_flags": ip_flags,
        "ledger": ledger,
        "source_numbers": SN.values_from(brief),
    }
    if not plan["objectives"]:
        tbc.append("objectives: no learning objectives given")
    plan["age_limits"] = age_limit_report(plan)
    plan["tbc_marks"] = sorted(set(m for m in TBC_PATTERN.findall(brief_dump)))
    return plan


def age_limit_report(plan: dict) -> list:
    lang = plan["lang"]
    limit = plan["rules"]["chars" if lang in ("zh", "ja") else "words"]
    unit = "characters" if lang in ("zh", "ja") else "words"
    out = []
    lists = [("objectives", plan["objectives"]), ("summary", plan["summary"]), ("homework", plan["homework"])]
    lists += [(f"concepts[{i}].points", c["points"]) for i, c in enumerate(plan["concepts"])]
    lists += [(f"activities[{i}].steps", a["steps"]) for i, a in enumerate(plan["activities"])]
    for where, items in lists:
        for k, text in enumerate(items):
            n = _count_words(text, lang)
            if n > limit:
                out.append(f"{where}[{k}]: {n} {unit} (age band {plan['band']} suggests <= {limit})")
    return out
