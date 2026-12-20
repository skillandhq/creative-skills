"""Text tokens, width estimates and the big-type line stack solver (pure, deterministic)."""

from __future__ import annotations

import re
import unicodedata

from .tokens import WIDTHS

_LATIN_RUN = re.compile(r"[A-Za-z0-9][A-Za-z0-9'’.\-+&/%]*")
_NO_START = "、。，．！？：；）」』】》〉’”!?,.:;)]}%…ー々"
_NO_END = "（「『【《〈‘“([{"
_DESCENDERS = frozenset("gjpqy")


def is_wide(ch: str) -> bool:
    return unicodedata.east_asian_width(ch) in ("W", "F")


def char_em(ch: str, table: str, lang: str) -> float:
    if ch in WIDTHS[table]:
        return WIDTHS[table][ch]
    if is_wide(ch):
        return 0.92 if "\uac00" <= ch <= "\ud7af" else 1.0
    return 0.6


def text_em(text: str, table: str, lang: str) -> float:
    return sum(char_em(ch, table, lang) for ch in text)


def strip_marks(text: str) -> str:
    """Plain reading text: emphasis asterisks and break hints removed, spaces tidied."""
    plain = str(text).replace("*", "")
    plain = re.sub(r"\s*\|\s*", " " if re.search(r"[A-Za-z\uac00-\ud7af]\s*\|", plain) else "", plain)
    return re.sub(r"\s+", " ", plain).strip()


def tokenize(text: str, lang: str) -> list:
    """Split a marked line into tokens: {t, em, sp (space before), brk (forced break before)}."""
    tokens: list = []
    em = False
    space = False
    brk = False
    i = 0
    raw = str(text)
    while i < len(raw):
        ch = raw[i]
        if ch == "*":
            em = not em
            i += 1
            continue
        if ch == "|":
            brk = True
            space = False
            i += 1
            continue
        if ch.isspace():
            space = True
            i += 1
            continue
        if lang in ("en", "ko"):
            j = i
            while j < len(raw) and not raw[j].isspace() and raw[j] not in "*|":
                j += 1
            piece = raw[i:j]
        else:
            match = _LATIN_RUN.match(raw, i)
            piece = match.group(0) if match else ch
            j = i + len(piece)
        glue = (lang in ("zh", "ja") and tokens and not brk and not space
                and (piece[0] in _NO_START or tokens[-1]["t"][-1] in _NO_END) and tokens[-1]["em"] == em)
        if glue:
            tokens[-1]["t"] += piece
        else:
            tokens.append({"t": piece, "em": em, "sp": bool(space and tokens), "brk": bool(brk and tokens)})
        space = False
        brk = False
        i = j
    return tokens


def shown(token: dict, lang: str) -> str:
    """Display form: Latin display type is set in capitals, emphasised words keep their case."""
    if lang == "en" and not token["em"]:
        return token["t"].upper()
    return token["t"]


def token_em(token: dict, lang: str, em_scale: float) -> float:
    if lang == "en" and token["em"]:
        return text_em(token["t"], "serif", lang) * em_scale
    return text_em(shown(token, lang), "display", lang)


def line_em(tokens: list, lang: str, em_scale: float) -> float:
    total = 0.0
    for k, token in enumerate(tokens):
        if k and token["sp"]:
            total += 0.2
        total += token_em(token, lang, em_scale)
    return total


def line_runs(tokens: list, lang: str) -> list:
    runs: list = []
    for k, token in enumerate(tokens):
        gap = " " if (k and token["sp"]) else ""
        if runs and runs[-1]["em"] == token["em"]:
            runs[-1]["t"] += gap + shown(token, lang)
        else:
            if gap and runs:
                runs[-1]["t"] += gap
            runs.append({"t": shown(token, lang), "em": token["em"]})
    return runs


def _partitions(tokens: list, n: int, lang: str, em_scale: float) -> list:
    """Best split into n lines: smallest widest line (dynamic programme over break points)."""
    forced = [k for k, token in enumerate(tokens) if token["brk"]]
    if forced:
        cuts = [0] + forced + [len(tokens)]
        return [tokens[cuts[k]:cuts[k + 1]] for k in range(len(cuts) - 1)]
    count = len(tokens)
    if n >= count:
        return [[token] for token in tokens]
    best: dict = {}

    def solve(start: int, parts: int) -> tuple:
        key = (start, parts)
        if key in best:
            return best[key]
        if parts == 1:
            result = (line_em(tokens[start:], lang, em_scale), [count])
        else:
            result = (1e9, [])
            for end in range(start + 1, count - parts + 2):
                head = line_em(tokens[start:end], lang, em_scale)
                tail, cuts = solve(end, parts - 1)
                worst = max(head, tail)
                if worst < result[0] - 1e-9:
                    result = (worst, [end] + cuts)
        best[key] = result
        return result

    _worst, cuts = solve(0, n)
    lines, start = [], 0
    for end in cuts:
        lines.append(tokens[start:end])
        start = end
    return lines


def fit_stack(tokens: list, lang: str, width: float, budget: float, max_lines: int = 4) -> dict:
    """Choose the line count and sizes that fill `width` flush and use the most of `budget` height."""
    latin = lang == "en"
    em_scale = 0.86
    cap = width * (0.44 if latin else 0.25)
    box_k = 0.75 if latin else 1.0
    gap_k = 0.1 if latin else 0.07
    forced = any(token["brk"] for token in tokens)
    options = []
    for n in ([0] if forced else range(1, min(max_lines, len(tokens)) + 1)):
        lines = _partitions(tokens, n, lang, em_scale)
        rows = []
        for line in lines:
            ems = max(0.3, line_em(line, lang, em_scale))
            size = min(cap, width / ems)
            low = latin and any(t["em"] and (_DESCENDERS & set(t["t"])) for t in line)
            rows.append({"tokens": line, "em": ems, "size": size, "flush": size < cap - 1e-6,
                         "box": size * (box_k + (0.12 if low else 0.0))})
        total = sum(r["box"] for r in rows) + sum(rows[k]["size"] * gap_k for k in range(len(rows) - 1))
        sizes = [r["size"] for r in rows]
        options.append({"rows": rows, "total": total, "spread": max(sizes) / max(1.0, min(sizes))})
    feasible = [o for o in options if o["total"] * 0.8 <= budget and o["spread"] <= 2.8]
    if feasible:
        choice = max(feasible, key=lambda o: (round(min(o["total"], budget), 3), -round(o["total"], 3)))
        scale = min(1.0, budget / choice["total"])
    else:
        choice = min(options, key=lambda o: (round(o["total"], 3), len(o["rows"])))
        scale = min(1.0, budget / choice["total"])
    out_rows = []
    for k, row in enumerate(choice["rows"]):
        size = row["size"] * scale
        out_rows.append({
            "runs": line_runs(row["tokens"], lang), "size": round(size, 1), "box": round(row["box"] * scale, 1),
            "width": round(min(width * scale, row["em"] * size) if not row["flush"] else width * scale, 1),
            "gap": round(size * gap_k, 1) if k < len(choice["rows"]) - 1 else 0.0,
            "hasEm": any(t["em"] for t in row["tokens"]), "flush": bool(row["flush"]),
        })
    return {"rows": out_rows, "height": round(sum(r["box"] + r["gap"] for r in out_rows), 1),
            "minSize": min(r["size"] for r in out_rows), "scaled": scale < 0.999}


def wrap_count(text: str, lang: str, size: float, width: float) -> int:
    """Estimated number of lines of running text at `size` px in a box `width` px wide."""
    limit = width / size
    if lang in ("zh", "ja"):
        units = [(char_em(ch, "text", lang), ch) for ch in text]
    else:
        units = [(text_em(word, "text", lang), word) for word in text.split(" ") if word]
    lines, used = 1, 0.0
    for ems, _piece in units:
        add = ems + (0.25 if (used and lang in ("en", "ko")) else 0.0)
        if used and used + add > limit:
            lines += 1
            used = ems
        else:
            used += add
    return lines
