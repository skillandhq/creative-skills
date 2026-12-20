"""Pure M4-HTML-SVG core assembly module for SOC-170 (Chalkboard Mechanism Explainer Cards).

Pure-function contract:
- Input: plain JSON-compatible dict
- Output: plain JSON-compatible dict (shared_css, cards, audit, sources_md, meta)
- Zero file I/O, zero network, zero Pillow/Chrome/FFmpeg, zero <script>/on*=/external URLs.
- Optional local brand logo uses <img data-asset-id="brand_logo" ...> bound locally by sk_assets.py.
"""

from __future__ import annotations

import html as html_lib
import math
import re
from typing import Any

SCHEMA_VERSION = 1
STEP_NAME = "chalkboard-mechanism-cards"
STEP_VERSION = 1

SUPPORTED_LANGS = ("en", "zh", "ja", "ko")
SUPPORTED_RATIOS = ("16x9", "3x4", "4x5", "1x1")
PART_KINDS = ("input", "process", "control", "output", "store")
LINK_KINDS = ("causal", "feedback")
ICON_NAMES = (
    "repo", "shield", "globe", "folder", "sensor", "gear",
    "valve", "bolt", "cpu", "database", "loop", "spark",
)

THEMES: dict[str, dict[str, Any]] = {
    "classic-slate": {
        "label": {
            "en": "Classic Slate (Deep Forest Blackboard + Warm Chalk)",
            "zh": "经典深墨绿黑板 · 暖白/鹅黄/粉青粉笔",
        },
        "board_center": "#1D342B",
        "board_edge": "#11201A",
        "board_panel": "#172B23",
        "board_panel_alt": "#14261F",
        "frame_outer": "#5A3B22",
        "frame_inner": "#7C5433",
        "frame_shadow": "#0B1611",
        "tray_top": "#855A38",
        "tray_front": "#4E321C",
        "grid_dot": "#355548",
        "ink": "#F6F4EA",
        "ink_secondary": "#DDD9C8",
        "ink_muted": "#B9C7BE",
        "chalk_input": "#FFE07D",
        "chalk_process": "#8EF0D4",
        "chalk_control": "#FFA69E",
        "chalk_output": "#9AD8FF",
        "chalk_store": "#E0C4FF",
        "chalk_feedback": "#FFA69E",
        "badge_ink": "#101E18",
        "dust_tint": "#F6F4EA",
    },
    "charcoal-studio": {
        "label": {
            "en": "Charcoal Studio (Matte Carbon Blackboard + Cyan & Amber Chalk)",
            "zh": "深炭黑板 · 纯白/电光青/琥珀粉笔",
        },
        "board_center": "#22262E",
        "board_edge": "#121419",
        "board_panel": "#1B1E25",
        "board_panel_alt": "#171A20",
        "frame_outer": "#47413B",
        "frame_inner": "#665E55",
        "frame_shadow": "#0A0C0F",
        "tray_top": "#6D645B",
        "tray_front": "#3E3833",
        "grid_dot": "#3B4250",
        "ink": "#F8FAFC",
        "ink_secondary": "#D6DCE6",
        "ink_muted": "#B6C0CE",
        "chalk_input": "#FFD166",
        "chalk_process": "#7EE8FA",
        "chalk_control": "#FF9E8A",
        "chalk_output": "#C7D2FE",
        "chalk_store": "#A7F3D0",
        "chalk_feedback": "#FF9E8A",
        "badge_ink": "#111318",
        "dust_tint": "#F8FAFC",
    },
    "midnight-lecture": {
        "label": {
            "en": "Midnight Lecture (Deep Navy Blackboard + Coral & Mint Chalk)",
            "zh": "深海蓝黑板 · 乳白/珊瑚/薄荷粉笔",
        },
        "board_center": "#1B2E4B",
        "board_edge": "#0E1A2E",
        "board_panel": "#15253E",
        "board_panel_alt": "#122036",
        "frame_outer": "#59402E",
        "frame_inner": "#7A5A42",
        "frame_shadow": "#09111F",
        "tray_top": "#826147",
        "tray_front": "#4A3425",
        "grid_dot": "#314C73",
        "ink": "#F7F6F0",
        "ink_secondary": "#D6DFEE",
        "ink_muted": "#B3C3DC",
        "chalk_input": "#FDE488",
        "chalk_process": "#8CF0C8",
        "chalk_control": "#FFA596",
        "chalk_output": "#9ED4FF",
        "chalk_store": "#DFC2FF",
        "chalk_feedback": "#FFA596",
        "badge_ink": "#0E1A2D",
        "dust_tint": "#F7F6F0",
    },
}

THEME_NAMES = tuple(THEMES.keys())

RATIO_SPECS: dict[str, dict[str, Any]] = {
    "16x9": {"width": 1600, "height": 900, "safe": [32, 32, 40, 32], "label": "16:9 Widescreen"},
    "3x4": {"width": 1080, "height": 1440, "safe": [34, 34, 42, 34], "label": "3:4 Portrait"},
    "4x5": {"width": 1080, "height": 1350, "safe": [34, 34, 42, 34], "label": "4:5 Portrait"},
    "1x1": {"width": 1080, "height": 1080, "safe": [32, 32, 40, 32], "label": "1:1 Square"},
}

UI_STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "eyebrow_default": "CHALKBOARD MECHANISM",
        "issue_fmt": "EP.{n:02d}",
        "parts_unit": "PARTS",
        "links_unit": "LINKS",
        "loops_unit": "FEEDBACK",
        "legend_input": "Input",
        "legend_process": "Process",
        "legend_control": "Control / Check",
        "legend_output": "Output",
        "legend_store": "Store",
        "legend_causal": "Causal Flow",
        "legend_feedback": "Feedback Loop",
        "step_card_kicker": "STEP-BY-STEP MECHANISM",
        "step_range_fmt": "Steps {a:02d}-{b:02d}",
        "step_single_fmt": "Step {a:02d}",
        "step_title_fmt": "Causal Chain · {r}",
        "feedback_tag": "FEEDBACK LOOP",
        "self_loop_tag": "SELF LOOP",
        "condition_prefix": "WHEN",
        "recap_kicker": "KEY TAKEAWAYS & SOURCES",
        "recap_title": "What to Remember & Verified Sources",
        "takeaways_heading": "Core Takeaways",
        "sources_heading": "Cited References",
        "audit_stamp_fmt": "VERIFIED · {p} PARTS · {l} EDGES · DIRECTION CHECKED",
        "kind_input": "INPUT",
        "kind_process": "PROCESS",
        "kind_control": "CHECK",
        "kind_output": "OUTPUT",
        "kind_store": "STORE",
        "manual_post": "Local draft for review and manual posting.",
    },
    "zh": {
        "eyebrow_default": "黑板粉笔 · 原理图解",
        "issue_fmt": "第 {n:02d} 期",
        "parts_unit": "个部件",
        "links_unit": "条因果",
        "loops_unit": "条反馈",
        "legend_input": "输入",
        "legend_process": "处理",
        "legend_control": "校验/控制",
        "legend_output": "输出",
        "legend_store": "存储",
        "legend_causal": "因果流向",
        "legend_feedback": "反馈回路",
        "step_card_kicker": "分步因果链路拆解",
        "step_range_fmt": "步骤 {a:02d}–{b:02d}",
        "step_single_fmt": "步骤 {a:02d}",
        "step_title_fmt": "机制拆解 · {r}",
        "feedback_tag": "反馈回路",
        "self_loop_tag": "自循环",
        "condition_prefix": "条件",
        "recap_kicker": "核心要点与参考出处",
        "recap_title": "原理要点总结与核对出处",
        "takeaways_heading": "核心要点",
        "sources_heading": "参考出处",
        "audit_stamp_fmt": "已核对 · {p} 部件 · {l} 因果边 · 方向一致",
        "kind_input": "输入",
        "kind_process": "处理",
        "kind_control": "控制",
        "kind_output": "输出",
        "kind_store": "存储",
        "manual_post": "本地草稿，请核对后手动发布。",
    },
    "ja": {
        "eyebrow_default": "黒板チョーク図解",
        "issue_fmt": "No.{n:02d}",
        "parts_unit": "要素",
        "links_unit": "因果",
        "loops_unit": "帰還",
        "legend_input": "入力",
        "legend_process": "処理",
        "legend_control": "制御",
        "legend_output": "出力",
        "legend_store": "保存",
        "legend_causal": "因果フロー",
        "legend_feedback": "フィードバック",
        "step_card_kicker": "ステップ別メカニズム解説",
        "step_range_fmt": "手順 {a:02d}-{b:02d}",
        "step_single_fmt": "手順 {a:02d}",
        "step_title_fmt": "因果ステップ · {r}",
        "feedback_tag": "フィードバック",
        "self_loop_tag": "自己ループ",
        "condition_prefix": "条件",
        "recap_kicker": "要点と出典",
        "recap_title": "要点まとめと確認済み出典",
        "takeaways_heading": "重要ポイント",
        "sources_heading": "出典一覧",
        "audit_stamp_fmt": "検証済 · {p} 要素 · {l} 経路 · 方向一致",
        "kind_input": "入力",
        "kind_process": "処理",
        "kind_control": "制御",
        "kind_output": "出力",
        "kind_store": "保存",
        "manual_post": "確認後に手動で投稿してください。",
    },
    "ko": {
        "eyebrow_default": "칠판 분필 원리 도해",
        "issue_fmt": "EP.{n:02d}",
        "parts_unit": "구성",
        "links_unit": "인과",
        "loops_unit": "피드백",
        "legend_input": "입력",
        "legend_process": "처리",
        "legend_control": "제어",
        "legend_output": "출력",
        "legend_store": "저장",
        "legend_causal": "인과 흐름",
        "legend_feedback": "피드백 루프",
        "step_card_kicker": "단계별 인과 분해",
        "step_range_fmt": "단계 {a:02d}-{b:02d}",
        "step_single_fmt": "단계 {a:02d}",
        "step_title_fmt": "메커니즘 단계 · {r}",
        "feedback_tag": "피드백 루프",
        "self_loop_tag": "자기 순환",
        "condition_prefix": "조건",
        "recap_kicker": "핵심 요약 및 출처",
        "recap_title": "핵심 정리와 확인된 출처",
        "takeaways_heading": "핵심 요약",
        "sources_heading": "참고 출처",
        "audit_stamp_fmt": "검증됨 · {p} 구성 · {l} 연결 · 방향 일치",
        "kind_input": "입력",
        "kind_process": "처리",
        "kind_control": "제어",
        "kind_output": "출력",
        "kind_store": "저장",
        "manual_post": "검토 후 직접 게시하세요.",
    },
}

EN_PASSIVE_VERBS = (
    "driven", "triggered", "powered", "cooled", "heated", "fed", "controlled",
    "supplied", "updated", "verified", "checked", "filtered", "installed",
    "generated", "produced", "regulated", "activated", "switched", "charged",
    "pressurized", "pumped", "moved", "caused", "created", "started", "stopped",
)
EN_PASSIVE_RE = re.compile(
    r"\b(?:is|are|was|were|gets?|becomes?)\s+(?:" + "|".join(EN_PASSIVE_VERBS) + r")\s+by\b",
    re.IGNORECASE,
)
ZH_PASSIVE_RE = re.compile(
    r"(?:由|被|受|经由)([^，。；！？、]{1,28}?)(?:驱动|触发|控制|供电|提供|冷却|加热|更新|校验|过滤|推动|产生|调节|开启|关闭|供给)"
)


class MechanismValidationError(ValueError):
    """Structured validation error raised when mechanism integrity fails."""

    def __init__(self, code: str, message: str, detail: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.detail = detail or {}


def _esc(text: str) -> str:
    return html_lib.escape(str(text), quote=True)


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    c = color.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def _luminance(color: str) -> float:
    r, g, b = _hex_to_rgb(color)
    channels = []
    for ch in (r, g, b):
        s = ch / 255.0
        channels.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = _luminance(fg), _luminance(bg)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return round((hi + 0.05) / (lo + 0.05), 2)


def _part_chalk_color(theme: dict[str, Any], kind: str) -> str:
    return theme.get(f"chalk_{kind}", theme["chalk_process"])


def _seed_wobble(seed: int, step: int, amp: float = 1.6) -> float:
    val = math.sin((seed * 19.31 + step * 7.17) * 1.13)
    return round(val * amp, 2)


def _is_cjk(text: str) -> bool:
    for ch in text:
        cp = ord(ch)
        if 0x2E80 <= cp <= 0x9FFF or 0xAC00 <= cp <= 0xD7AF or 0xF900 <= cp <= 0xFAFF:
            return True
    return False


def _visual_units(text: str) -> float:
    units = 0.0
    for ch in text:
        cp = ord(ch)
        if 0x2E80 <= cp <= 0x9FFF or 0xAC00 <= cp <= 0xD7AF or 0xF900 <= cp <= 0xFAFF:
            units += 1.85
        elif ch.isupper():
            units += 1.12
        elif ch == " ":
            units += 0.55
        else:
            units += 0.95
    return units


def _wrap_svg_lines(text: str, max_units: float, max_lines: int = 2) -> list[str]:
    clean = " ".join(str(text).strip().split())
    if not clean:
        return [""]
    if _visual_units(clean) <= max_units:
        return [clean]
    if _is_cjk(clean) and " " not in clean:
        lines: list[str] = []
        cur = ""
        for ch in clean:
            if cur and _visual_units(cur + ch) > max_units:
                lines.append(cur)
                cur = ch
                if len(lines) == max_lines - 1:
                    break
            else:
                cur += ch
        rem_idx = sum(len(l) for l in lines)
        rest = clean[rem_idx:]
        if rest:
            if _visual_units(rest) > max_units:
                trimmed = ""
                for ch in rest:
                    if _visual_units(trimmed + ch + "…") > max_units:
                        break
                    trimmed += ch
                lines.append(trimmed + "…")
            else:
                lines.append(rest)
        return lines[:max_lines]
    words = clean.split(" ")
    lines = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if cur and _visual_units(cand) > max_units:
            lines.append(cur)
            cur = w
            if len(lines) == max_lines - 1:
                # collect remaining into last line
                idx = words.index(w) if False else None
                break
        else:
            cur = cand
    # Rebuild cleanly using index
    lines = []
    cur = ""
    i = 0
    while i < len(words):
        w = words[i]
        cand = f"{cur} {w}".strip()
        if cur and _visual_units(cand) > max_units:
            lines.append(cur)
            if len(lines) == max_lines - 1:
                rest = " ".join(words[i:])
                if _visual_units(rest) > max_units:
                    t = ""
                    for ch in rest:
                        if _visual_units(t + ch + "…") > max_units:
                            break
                        t += ch
                    lines.append(t.rstrip() + "…")
                else:
                    lines.append(rest)
                return lines
            cur = w
        else:
            cur = cand
        i += 1
    if cur:
        if _visual_units(cur) > max_units:
            t = ""
            for ch in cur:
                if _visual_units(t + ch + "…") > max_units:
                    break
                t += ch
            cur = t.rstrip() + "…"
        lines.append(cur)
    return lines[:max_lines]


# ---------------------------------------------------------------- Validation & Causal Audit


def _match_terms(part: dict[str, Any]) -> list[str]:
    terms = [str(part["name"]).strip()]
    for alias in part.get("aka") or []:
        a = str(alias).strip()
        if a and a not in terms:
            terms.append(a)
    return [t for t in terms if t]


def _find_first_pos(haystack: str, terms: list[str]) -> int:
    low = haystack.lower()
    best = -1
    for t in terms:
        pos = low.find(t.lower())
        if pos >= 0 and (best < 0 or pos < best):
            best = pos
    return best


def _check_passive_reversal(
    link: dict[str, Any],
    src_part: dict[str, Any],
    dst_part: dict[str, Any],
    idx: int,
) -> None:
    quote = str(link.get("quote") or "").strip()
    if not quote:
        return
    src_terms = _match_terms(src_part)
    dst_terms = _match_terms(dst_part)
    src_pos = _find_first_pos(quote, src_terms)
    dst_pos = _find_first_pos(quote, dst_terms)
    if src_pos < 0 or dst_pos < 0:
        return
    # English passive check: "<A> is <verb>ed by <B>" means B -> A.
    # If link says from=A -> to=B while quote says "<A> is ... by <B>", direction is reversed!
    for m in EN_PASSIVE_RE.finditer(quote):
        if src_pos < m.start() and dst_pos >= m.end():
            raise MechanismValidationError(
                "reversed_causal_direction",
                f"Link #{idx + 1} ({src_part['name']} -> {dst_part['name']}) contradicts passive quote: "
                f"quote states '{src_part['name']}' is acted upon by '{dst_part['name']}' (reverse arrow to {dst_part['id']} -> {src_part['id']}).",
                {"link_index": idx, "from": src_part["id"], "to": dst_part["id"], "quote": quote},
            )
    # Chinese passive check: "<A> 由/被 <B> 驱动/触发/..." means B -> A.
    for m in ZH_PASSIVE_RE.finditer(quote):
        agent_span = m.group(1)
        if src_pos < m.start() and _find_first_pos(agent_span, dst_terms) >= 0:
            raise MechanismValidationError(
                "reversed_causal_direction",
                f"第 {idx + 1} 条因果边（{src_part['name']} -> {dst_part['name']}）与原句方向相反："
                f"原句写明「{src_part['name']}」由/被「{dst_part['name']}」作用，请把方向改为 {dst_part['id']} -> {src_part['id']}。",
                {"link_index": idx, "from": src_part["id"], "to": dst_part["id"], "quote": quote},
            )


def normalize_and_validate(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise MechanismValidationError("invalid_payload", "Brief payload must be a JSON object.")

    lang = str(payload.get("lang") or "en").strip().lower()
    if lang not in SUPPORTED_LANGS:
        raise MechanismValidationError("unsupported_lang", f"Unsupported lang '{lang}'. Use one of: {', '.join(SUPPORTED_LANGS)}.")

    theme_name = str(payload.get("theme") or "classic-slate").strip().lower()
    if theme_name not in THEMES:
        raise MechanismValidationError("unsupported_theme", f"Unsupported theme '{theme_name}'. Use one of: {', '.join(THEME_NAMES)}.")

    raw_ratios = payload.get("ratios") or list(SUPPORTED_RATIOS)
    ratios: list[str] = []
    for r in raw_ratios:
        key = str(r).strip().lower()
        if key not in SUPPORTED_RATIOS:
            raise MechanismValidationError("unsupported_ratio", f"Unsupported ratio '{key}'. Use: {', '.join(SUPPORTED_RATIOS)}.")
        if key not in ratios:
            ratios.append(key)
    if not ratios:
        ratios = list(SUPPORTED_RATIOS)

    title = str(payload.get("title") or "").strip()
    if not title:
        raise MechanismValidationError("missing_title", "Mechanism title is required.")
    subtitle = str(payload.get("subtitle") or "").strip()
    handle = str(payload.get("handle") or "").strip()
    cta = str(payload.get("cta") or "").strip()
    source_text = str(payload.get("source_text") or "").strip()
    has_logo = bool(payload.get("has_logo"))

    raw_series = payload.get("series") or {}
    series_name = str(raw_series.get("name") or "").strip() if isinstance(raw_series, dict) else ""
    series_issue = int(raw_series.get("issue") or 1) if isinstance(raw_series, dict) and raw_series.get("issue") else 1

    # Sources (mandatory)
    raw_sources = payload.get("sources")
    if not isinstance(raw_sources, list) or not raw_sources:
        raise MechanismValidationError(
            "missing_sources",
            "At least one cited source is required in `sources` (each with `id`, `title`, and `publisher`).",
        )
    sources: list[dict[str, Any]] = []
    source_ids_set: set[int] = set()
    for i, s in enumerate(raw_sources):
        if not isinstance(s, dict):
            raise MechanismValidationError("invalid_source", f"Source entry #{i + 1} must be an object.")
        sid = int(s.get("id") or (i + 1))
        stitle = str(s.get("title") or "").strip()
        spub = str(s.get("publisher") or "").strip()
        sdate = str(s.get("date") or "").strip()
        if not stitle or not spub:
            raise MechanismValidationError("invalid_source", f"Source #{sid} must provide both `title` and `publisher`.")
        source_ids_set.add(sid)
        sources.append({"id": sid, "title": stitle, "publisher": spub, "date": sdate})

    # Parts (3..8)
    raw_parts = payload.get("parts")
    if not isinstance(raw_parts, list) or not (3 <= len(raw_parts) <= 8):
        raise MechanismValidationError("invalid_parts_count", "Provide between 3 and 8 mechanism parts in `parts`.")
    parts: list[dict[str, Any]] = []
    parts_by_id: dict[str, dict[str, Any]] = {}
    for i, p in enumerate(raw_parts):
        if not isinstance(p, dict):
            raise MechanismValidationError("invalid_part", f"Part #{i + 1} must be an object.")
        pid = str(p.get("id") or "").strip()
        pname = str(p.get("name") or "").strip()
        prole = str(p.get("role") or "").strip()
        pkind = str(p.get("kind") or "process").strip().lower()
        picon = str(p.get("icon") or "gear").strip().lower()
        if not pid or not pname or not prole:
            raise MechanismValidationError("invalid_part", f"Part #{i + 1} requires non-empty `id`, `name`, and `role`.")
        if pid in parts_by_id:
            raise MechanismValidationError("duplicate_part_id", f"Duplicate part id '{pid}'.")
        if pkind not in PART_KINDS:
            raise MechanismValidationError("invalid_part_kind", f"Part '{pid}' has invalid kind '{pkind}'. Use: {', '.join(PART_KINDS)}.")
        if picon not in ICON_NAMES:
            picon = "gear"
        aka = [str(a).strip() for a in (p.get("aka") or []) if str(a).strip()]
        p_sids = [int(x) for x in (p.get("source_ids") or []) if int(x) in source_ids_set] or [sources[0]["id"]]
        entry = {
            "id": pid,
            "num": i + 1,
            "code": f"{i + 1:02d}",
            "name": pname,
            "aka": aka,
            "role": prole,
            "kind": pkind,
            "icon": picon,
            "source_ids": p_sids,
            "grounded_in_source_text": True,
        }
        if source_text:
            if _find_first_pos(source_text, _match_terms(entry)) < 0:
                raise MechanismValidationError(
                    "ungrounded_part",
                    f"Component '{pname}' (id={pid}) does not appear in `source_text` (add exact term or alias in `aka`).",
                    {"part_id": pid, "part_name": pname},
                )
        parts.append(entry)
        parts_by_id[pid] = entry

    # Links (2..10)
    raw_links = payload.get("links")
    if not isinstance(raw_links, list) or not (2 <= len(raw_links) <= 10):
        raise MechanismValidationError("invalid_links_count", "Provide between 2 and 10 causal links in `links`.")
    links: list[dict[str, Any]] = []
    for i, lk in enumerate(raw_links):
        if not isinstance(lk, dict):
            raise MechanismValidationError("invalid_link", f"Link #{i + 1} must be an object.")
        src = str(lk.get("from") or "").strip()
        dst = str(lk.get("to") or "").strip()
        label = str(lk.get("label") or lk.get("verb") or "").strip()
        cond = str(lk.get("condition") or "").strip()
        detail = str(lk.get("detail") or "").strip()
        quote = str(lk.get("quote") or "").strip()
        self_loop = bool(lk.get("self_loop"))
        if src not in parts_by_id:
            raise MechanismValidationError(
                "dangling_node",
                f"Link #{i + 1} references unknown `from` part '{src}'. Declared parts: {', '.join(parts_by_id.keys())}.",
                {"link_index": i, "field": "from", "missing_id": src},
            )
        if dst not in parts_by_id:
            raise MechanismValidationError(
                "dangling_node",
                f"Link #{i + 1} references unknown `to` part '{dst}'. Declared parts: {', '.join(parts_by_id.keys())}.",
                {"link_index": i, "field": "to", "missing_id": dst},
            )
        if src == dst and not self_loop:
            raise MechanismValidationError(
                "undeclared_self_loop",
                f"Link #{i + 1} points '{src}' to itself without `self_loop: true`. Fix target part or explicitly declare `self_loop: true`.",
                {"link_index": i, "part_id": src},
            )
        if not label:
            raise MechanismValidationError("missing_link_label", f"Link #{i + 1} ({src} -> {dst}) requires a non-empty `label` or `verb`.")
        lkind = str(lk.get("kind") or "").strip().lower()
        if not lkind:
            lkind = "feedback" if (parts_by_id[dst]["num"] <= parts_by_id[src]["num"]) else "causal"
        if lkind not in LINK_KINDS:
            raise MechanismValidationError("invalid_link_kind", f"Link #{i + 1} has invalid kind '{lkind}'.")
        if self_loop:
            lkind = "feedback"
        _check_passive_reversal(lk, parts_by_id[src], parts_by_id[dst], i)
        l_sids = [int(x) for x in (lk.get("source_ids") or []) if int(x) in source_ids_set] or [sources[0]["id"]]
        links.append({
            "index": i + 1,
            "code": f"{i + 1:02d}",
            "from": src,
            "to": dst,
            "from_name": parts_by_id[src]["name"],
            "to_name": parts_by_id[dst]["name"],
            "from_code": parts_by_id[src]["code"],
            "to_code": parts_by_id[dst]["code"],
            "label": label,
            "condition": cond,
            "detail": detail or f"{parts_by_id[src]['name']} {label} {parts_by_id[dst]['name']}.",
            "kind": lkind,
            "self_loop": self_loop,
            "quote": quote,
            "source_ids": l_sids,
        })

    # Recap (2..4)
    raw_recap = payload.get("recap")
    if isinstance(raw_recap, list) and len(raw_recap) >= 2:
        recap = [str(r).strip() for r in raw_recap if str(r).strip()][:4]
    else:
        recap = [f"{p['name']}: {p['role']}" for p in parts[:3]]
    if len(recap) < 2:
        raise MechanismValidationError("missing_recap", "Provide at least 2 concise takeaways in `recap`.")

    return {
        "lang": lang,
        "theme_name": theme_name,
        "theme": THEMES[theme_name],
        "ratios": ratios,
        "title": title,
        "subtitle": subtitle,
        "series_name": series_name,
        "series_issue": series_issue,
        "handle": handle,
        "cta": cta,
        "has_logo": has_logo,
        "source_text": source_text,
        "sources": sources,
        "parts": parts,
        "parts_by_id": parts_by_id,
        "links": links,
        "recap": recap,
    }


# ---------------------------------------------------------------- Hand-Drawn Chalk SVG Primitives


def _chalk_icon_svg(icon: str, cx: float, cy: float, size: float, color: str) -> str:
    """Return crisp hand-sketched SVG chalk icon centered at (cx, cy)."""
    r = size * 0.44
    x0, y0 = cx - r, cy - r
    w, h = r * 2, r * 2
    st = f'fill="none" stroke="{color}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"'
    if icon == "repo":
        return (
            f'<g {st}>'
            f'<path d="M {cx-r*0.7:.1f} {cy-r*0.85:.1f} L {cx+r*0.7:.1f} {cy-r*0.85:.1f} '
            f'Q {cx+r*0.9:.1f} {cy-r*0.85:.1f} {cx+r*0.9:.1f} {cy-r*0.6:.1f} '
            f'L {cx+r*0.9:.1f} {cy+r*0.8:.1f} L {cx-r*0.7:.1f} {cy+r*0.8:.1f} Z"/>'
            f'<path d="M {cx-r*0.35:.1f} {cy-r*0.85:.1f} L {cx-r*0.35:.1f} {cy+r*0.8:.1f}"/>'
            f'<path d="M {cx-r*0.05:.1f} {cy-r*0.25:.1f} L {cx+r*0.55:.1f} {cy-r*0.25:.1f}"/>'
            f'<path d="M {cx-r*0.05:.1f} {cy+r*0.2:.1f} L {cx+r*0.42:.1f} {cy+r*0.2:.1f}"/>'
            f'</g>'
        )
    if icon == "shield":
        return (
            f'<g {st}>'
            f'<path d="M {cx:.1f} {cy-r:.1f} L {cx+r*0.85:.1f} {cy-r*0.58:.1f} '
            f'L {cx+r*0.78:.1f} {cy+r*0.18:.1f} Q {cx+r*0.5:.1f} {cy+r*0.82:.1f} {cx:.1f} {cy+r:.1f} '
            f'Q {cx-r*0.5:.1f} {cy+r*0.82:.1f} {cx-r*0.78:.1f} {cy+r*0.18:.1f} '
            f'L {cx-r*0.85:.1f} {cy-r*0.58:.1f} Z"/>'
            f'<path d="M {cx-r*0.36:.1f} {cy+r*0.04:.1f} L {cx-r*0.08:.1f} {cy+r*0.34:.1f} L {cx+r*0.44:.1f} {cy-r*0.26:.1f}"/>'
            f'</g>'
        )
    if icon == "globe":
        return (
            f'<g {st}>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r*0.92:.1f}"/>'
            f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{r*0.44:.1f}" ry="{r*0.92:.1f}"/>'
            f'<path d="M {cx-r*0.9:.1f} {cy:.1f} L {cx+r*0.9:.1f} {cy:.1f}"/>'
            f'<path d="M {cx-r*0.74:.1f} {cy-r*0.46:.1f} Q {cx:.1f} {cy-r*0.28:.1f} {cx+r*0.74:.1f} {cy-r*0.46:.1f}"/>'
            f'</g>'
        )
    if icon == "folder":
        return (
            f'<g {st}>'
            f'<path d="M {cx-r*0.92:.1f} {cy-r*0.65:.1f} L {cx-r*0.22:.1f} {cy-r*0.65:.1f} '
            f'L {cx:.1f} {cy-r*0.38:.1f} L {cx+r*0.92:.1f} {cy-r*0.38:.1f} '
            f'L {cx+r*0.92:.1f} {cy+r*0.78:.1f} L {cx-r*0.92:.1f} {cy+r*0.78:.1f} Z"/>'
            f'<path d="M {cx-r*0.4:.1f} {cy+r*0.22:.1f} L {cx+r*0.4:.1f} {cy+r*0.22:.1f}"/>'
            f'<path d="M {cx+r*0.12:.1f} {cy-r*0.02:.1f} L {cx+r*0.42:.1f} {cy+r*0.22:.1f} L {cx+r*0.12:.1f} {cy+r*0.46:.1f}"/>'
            f'</g>'
        )
    if icon == "sensor":
        return (
            f'<g {st}>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r*0.32:.1f}"/>'
            f'<path d="M {cx-r*0.6:.1f} {cy-r*0.5:.1f} A {r*0.75:.1f} {r*0.75:.1f} 0 0 0 {cx-r*0.6:.1f} {cy+r*0.5:.1f}"/>'
            f'<path d="M {cx+r*0.6:.1f} {cy-r*0.5:.1f} A {r*0.75:.1f} {r*0.75:.1f} 0 0 1 {cx+r*0.6:.1f} {cy+r*0.5:.1f}"/>'
            f'<path d="M {cx-r*0.9:.1f} {cy-r*0.75:.1f} A {r*1.1:.1f} {r*1.1:.1f} 0 0 0 {cx-r*0.9:.1f} {cy+r*0.75:.1f}"/>'
            f'<path d="M {cx+r*0.9:.1f} {cy-r*0.75:.1f} A {r*1.1:.1f} {r*1.1:.1f} 0 0 1 {cx+r*0.9:.1f} {cy+r*0.75:.1f}"/>'
            f'</g>'
        )
    if icon == "valve":
        return (
            f'<g {st}>'
            f'<path d="M {cx-r*0.88:.1f} {cy-r*0.52:.1f} L {cx-r*0.88:.1f} {cy+r*0.52:.1f} L {cx:.1f} {cy:.1f} Z"/>'
            f'<path d="M {cx+r*0.88:.1f} {cy-r*0.52:.1f} L {cx+r*0.88:.1f} {cy+r*0.52:.1f} L {cx:.1f} {cy:.1f} Z"/>'
            f'<path d="M {cx:.1f} {cy:.1f} L {cx:.1f} {cy-r*0.8:.1f}"/>'
            f'<path d="M {cx-r*0.5:.1f} {cy-r*0.8:.1f} L {cx+r*0.5:.1f} {cy-r*0.8:.1f}"/>'
            f'</g>'
        )
    if icon == "bolt":
        return (
            f'<g {st}>'
            f'<path d="M {cx+r*0.18:.1f} {cy-r*0.95:.1f} L {cx-r*0.62:.1f} {cy+r*0.08:.1f} '
            f'L {cx+r*0.05:.1f} {cy+r*0.08:.1f} L {cx-r*0.2:.1f} {cy+r*0.95:.1f} '
            f'L {cx+r*0.64:.1f} {cy-r*0.12:.1f} L {cx-r*0.02:.1f} {cy-r*0.12:.1f} Z"/>'
            f'</g>'
        )
    if icon == "cpu":
        return (
            f'<g {st}>'
            f'<rect x="{cx-r*0.56:.1f}" y="{cy-r*0.56:.1f}" width="{r*1.12:.1f}" height="{r*1.12:.1f}" rx="3"/>'
            f'<rect x="{cx-r*0.22:.1f}" y="{cy-r*0.22:.1f}" width="{r*0.44:.1f}" height="{r*0.44:.1f}"/>'
            f'<path d="M {cx-r*0.28:.1f} {cy-r*0.92:.1f} L {cx-r*0.28:.1f} {cy-r*0.58:.1f} '
            f'M {cx+r*0.28:.1f} {cy-r*0.92:.1f} L {cx+r*0.28:.1f} {cy-r*0.58:.1f} '
            f'M {cx-r*0.28:.1f} {cy+r*0.58:.1f} L {cx-r*0.28:.1f} {cy+r*0.92:.1f} '
            f'M {cx+r*0.28:.1f} {cy+r*0.58:.1f} L {cx+r*0.28:.1f} {cy+r*0.92:.1f} '
            f'M {cx-r*0.92:.1f} {cy:.1f} L {cx-r*0.58:.1f} {cy:.1f} '
            f'M {cx+r*0.58:.1f} {cy:.1f} L {cx+r*0.92:.1f} {cy:.1f}"/>'
            f'</g>'
        )
    if icon == "database":
        return (
            f'<g {st}>'
            f'<ellipse cx="{cx:.1f}" cy="{cy-r*0.55:.1f}" rx="{r*0.78:.1f}" ry="{r*0.28:.1f}"/>'
            f'<path d="M {cx-r*0.78:.1f} {cy-r*0.55:.1f} L {cx-r*0.78:.1f} {cy+r*0.55:.1f} '
            f'A {r*0.78:.1f} {r*0.28:.1f} 0 0 0 {cx+r*0.78:.1f} {cy+r*0.55:.1f} L {cx+r*0.78:.1f} {cy-r*0.55:.1f}"/>'
            f'<path d="M {cx-r*0.78:.1f} {cy:.1f} A {r*0.78:.1f} {r*0.28:.1f} 0 0 0 {cx+r*0.78:.1f} {cy:.1f}"/>'
            f'</g>'
        )
    if icon == "loop":
        return (
            f'<g {st}>'
            f'<path d="M {cx-r*0.72:.1f} {cy-r*0.18:.1f} A {r*0.75:.1f} {r*0.75:.1f} 0 0 1 {cx+r*0.66:.1f} {cy-r*0.42:.1f}"/>'
            f'<path d="M {cx+r*0.36:.1f} {cy-r*0.68:.1f} L {cx+r*0.72:.1f} {cy-r*0.38:.1f} L {cx+r*0.34:.1f} {cy-r*0.16:.1f}"/>'
            f'<path d="M {cx+r*0.72:.1f} {cy+r*0.18:.1f} A {r*0.75:.1f} {r*0.75:.1f} 0 0 1 {cx-r*0.66:.1f} {cy+r*0.42:.1f}"/>'
            f'<path d="M {cx-r*0.36:.1f} {cy+r*0.68:.1f} L {cx-r*0.72:.1f} {cy+r*0.38:.1f} L {cx-r*0.34:.1f} {cy+r*0.16:.1f}"/>'
            f'</g>'
        )
    if icon == "spark":
        return (
            f'<g {st}>'
            f'<path d="M {cx:.1f} {cy-r*0.95:.1f} L {cx+r*0.26:.1f} {cy-r*0.26:.1f} L {cx+r*0.95:.1f} {cy:.1f} '
            f'L {cx+r*0.26:.1f} {cy+r*0.26:.1f} L {cx:.1f} {cy+r*0.95:.1f} L {cx-r*0.26:.1f} {cy+r*0.26:.1f} '
            f'L {cx-r*0.95:.1f} {cy:.1f} L {cx-r*0.26:.1f} {cy-r*0.26:.1f} Z"/>'
            f'</g>'
        )
    # default: gear
    return (
        f'<g {st}>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r*0.46:.1f}"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r*0.82:.1f}" stroke-dasharray="5 5"/>'
        f'</g>'
    )


def _chalk_box_svg(x: float, y: float, w: float, h: float, color: str, fill: str, seed: int) -> str:
    """Organic hand-drawn double-stroke chalk box."""
    w1, w2 = _seed_wobble(seed, 1, 1.8), _seed_wobble(seed, 2, 1.8)
    w3, w4 = _seed_wobble(seed, 3, 1.8), _seed_wobble(seed, 4, 1.8)
    r = 14.0
    x1, y1, x2, y2 = x, y, x + w, y + h
    mx, my = x + w * 0.5, y + h * 0.5
    d_main = (
        f"M {x1+r:.1f} {y1+w1:.1f} "
        f"Q {mx:.1f} {y1-w2:.1f} {x2-r:.1f} {y1+w3:.1f} "
        f"Q {x2+w1:.1f} {y1+w2:.1f} {x2+w4:.1f} {y1+r:.1f} "
        f"Q {x2-w1:.1f} {my:.1f} {x2+w2:.1f} {y2-r:.1f} "
        f"Q {x2+w3:.1f} {y2+w1:.1f} {x2-r:.1f} {y2+w4:.1f} "
        f"Q {mx:.1f} {y2-w3:.1f} {x1+r:.1f} {y2+w2:.1f} "
        f"Q {x1-w2:.1f} {y2+w1:.1f} {x1+w1:.1f} {y2-r:.1f} "
        f"Q {x1+w3:.1f} {my:.1f} {x1-w1:.1f} {y1+r:.1f} "
        f"Q {x1+w2:.1f} {y1-w1:.1f} {x1+r:.1f} {y1+w1:.1f} Z"
    )
    d_echo = (
        f"M {x1+r+2:.1f} {y1-1.5+w2:.1f} "
        f"Q {mx:.1f} {y1+1.8+w1:.1f} {x2-r-1:.1f} {y1-1.2+w4:.1f} "
        f"Q {x2+2.2:.1f} {y1+2:.1f} {x2+1.6:.1f} {y1+r+2:.1f} "
        f"Q {x2-1.4:.1f} {my:.1f} {x2+1.8:.1f} {y2-r-1:.1f} "
        f"Q {x2+1.2:.1f} {y2+2.1:.1f} {x2-r-2:.1f} {y2+1.4:.1f} "
        f"Q {mx:.1f} {y2-1.6:.1f} {x1+r+1:.1f} {y2+1.7:.1f} "
        f"Q {x1-2.1:.1f} {y2+1:.1f} {x1-1.5:.1f} {y2-r-2:.1f} "
        f"Q {x1+1.5:.1f} {my:.1f} {x1-1.6:.1f} {y1+r+1:.1f} Z"
    )
    return (
        f'<path d="{d_main}" fill="{fill}" fill-opacity="0.90" stroke="{color}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="{d_echo}" fill="none" stroke="{color}" stroke-opacity="0.34" stroke-width="1.2" stroke-linecap="round"/>'
    )


def _arrowhead_svg(tip_x: float, tip_y: float, from_x: float, from_y: float, color: str, size: float = 13.0) -> str:
    dx, dy = tip_x - from_x, tip_y - from_y
    ang = math.atan2(dy, dx)
    a1 = ang + math.pi * 0.80
    a2 = ang - math.pi * 0.80
    x1, y1 = tip_x + math.cos(a1) * size, tip_y + math.sin(a1) * size
    x2, y2 = tip_x + math.cos(a2) * size, tip_y + math.sin(a2) * size
    return (
        f'<path d="M {x1:.1f} {y1:.1f} L {tip_x:.1f} {tip_y:.1f} L {x2:.1f} {y2:.1f}" '
        f'fill="none" stroke="{color}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def _chalk_tray_svg(theme: dict[str, Any]) -> str:
    """Bottom wooden chalk tray with three theme-colored chalk sticks and a felt eraser."""
    c1, c2, c3 = theme["chalk_input"], theme["chalk_process"], theme["chalk_control"]
    return (
        f'<svg class="chalk-tray-svg" viewBox="0 0 1200 30" preserveAspectRatio="none" aria-hidden="true">'
        f'<rect x="0" y="10" width="1200" height="8" fill="{theme["tray_top"]}" rx="2"/>'
        f'<rect x="0" y="18" width="1200" height="12" fill="{theme["tray_front"]}"/>'
        f'<line x1="0" y1="10" x2="1200" y2="10" stroke="{theme["frame_inner"]}" stroke-width="1.5"/>'
        f'<rect x="890" y="4" width="54" height="8" rx="3" fill="{c1}" stroke="{theme["badge_ink"]}" stroke-width="0.7" transform="rotate(-1.5 917 8)"/>'
        f'<rect x="956" y="4" width="46" height="8" rx="3" fill="{c2}" stroke="{theme["badge_ink"]}" stroke-width="0.7" transform="rotate(1.2 979 8)"/>'
        f'<rect x="1014" y="4" width="42" height="8" rx="3" fill="{c3}" stroke="{theme["badge_ink"]}" stroke-width="0.7"/>'
        f'<rect x="1078" y="1" width="68" height="10" rx="2.5" fill="#7D5A3C" stroke="{theme["frame_shadow"]}" stroke-width="1"/>'
        f'<rect x="1078" y="8" width="68" height="4" rx="1" fill="#2A2D30"/>'
        f'</svg>'
    )


def _chalk_dust_svg(theme: dict[str, Any], vw: int, vh: int) -> str:
    """Lightweight deterministic chalk-dust specks & faint classroom smudge."""
    dots = []
    for i in range(16):
        px = int(((i * 197 + 43) % (vw - 80)) + 40)
        py = int(((i * 131 + 29) % (vh - 60)) + 30)
        rad = 1.1 + (i % 3) * 0.5
        op = 0.09 + (i % 4) * 0.03
        dots.append(f'<circle cx="{px}" cy="{py}" r="{rad:.1f}" fill="{theme["dust_tint"]}" opacity="{op:.2f}"/>')
    smudge = (
        f'<ellipse cx="{vw*0.22:.0f}" cy="{vh*0.26:.0f}" rx="{vw*0.16:.0f}" ry="{vh*0.11:.0f}" fill="{theme["dust_tint"]}" opacity="0.026"/>'
        f'<ellipse cx="{vw*0.76:.0f}" cy="{vh*0.72:.0f}" rx="{vw*0.18:.0f}" ry="{vh*0.12:.0f}" fill="{theme["dust_tint"]}" opacity="0.022"/>'
    )
    return smudge + "".join(dots)


# ---------------------------------------------------------------- Overview Diagram Layout Engine


def _layout_nodes(parts: list[dict[str, Any]], ratio: str) -> tuple[int, int, dict[str, dict[str, float]], str]:
    """Return (svg_w, svg_h, boxes_by_part_id, layout_kind)."""
    n = len(parts)
    boxes: dict[str, dict[str, float]] = {}

    if ratio == "16x9":
        vw, vh = 1460, 500
        if n == 3:
            w, h, gap, y = 340.0, 204.0, 174.0, 92.0
            for idx, p in enumerate(parts):
                x = 46.0 + idx * (w + gap)
                boxes[p["id"]] = {"x": x, "y": y, "w": w, "h": h, "row": 0, "col": idx}
            return vw, vh, boxes, "row-3"
        if n == 4:
            # Spacious 2x2 serpentine: 01(TL) -> 02(TR) -> 03(BR) -> 04(BL) ~> 01(TL)
            w, h = 472.0, 162.0
            coords = [(64.0, 26.0, 0, 0), (924.0, 26.0, 0, 1), (924.0, 306.0, 1, 1), (64.0, 306.0, 1, 0)]
            for idx, p in enumerate(parts):
                x, y, r, c = coords[idx]
                boxes[p["id"]] = {"x": x, "y": y, "w": w, "h": h, "row": r, "col": c}
            return vw, vh, boxes, "serp-2x2"
        if n <= 6:
            # 2x3 serpentine: top L->R (0,1,2), bottom R->L (3,4,5)
            w, h = 368.0, 146.0
            xs = [36.0, 546.0, 1056.0]
            coords = [(xs[0], 50.0, 0, 0), (xs[1], 50.0, 0, 1), (xs[2], 50.0, 0, 2),
                      (xs[2], 324.0, 1, 2), (xs[1], 324.0, 1, 1), (xs[0], 324.0, 1, 0)]
            for idx, p in enumerate(parts):
                x, y, r, c = coords[idx]
                boxes[p["id"]] = {"x": x, "y": y, "w": w, "h": h, "row": r, "col": c}
            return vw, vh, boxes, "serp-2x3"
        # 7..8 nodes: 2x4 serpentine
        w, h = 292.0, 142.0
        xs = [24.0, 396.0, 768.0, 1140.0]
        coords = [(xs[0], 48.0, 0, 0), (xs[1], 48.0, 0, 1), (xs[2], 48.0, 0, 2), (xs[3], 48.0, 0, 3),
                  (xs[3], 324.0, 1, 3), (xs[2], 324.0, 1, 2), (xs[1], 324.0, 1, 1), (xs[0], 324.0, 1, 0)]
        for idx, p in enumerate(parts):
            x, y, r, c = coords[idx]
            boxes[p["id"]] = {"x": x, "y": y, "w": w, "h": h, "row": r, "col": c}
        return vw, vh, boxes, "serp-2x4"

    if ratio in ("3x4", "4x5"):
        vw = 960
        vh = 910 if ratio == "3x4" else 830
        if n <= 5:
            # Clean vertical stack on left-center + dedicated right outer feedback channel (x=724..936)
            w = 668.0
            gap = 86.0 if n <= 4 else 62.0
            top_pad = 24.0
            bot_pad = 24.0
            h = min(158.0, (vh - top_pad - bot_pad - gap * (n - 1)) / n)
            total_h = n * h + (n - 1) * gap
            start_y = (vh - total_h) * 0.5
            for idx, p in enumerate(parts):
                y = start_y + idx * (h + gap)
                boxes[p["id"]] = {"x": 34.0, "y": y, "w": w, "h": h, "row": idx, "col": 0}
            return vw, vh, boxes, "stack-v"
        # 6..8 nodes: 2-column vertical serpentine with bottom/right breathing
        rows = (n + 1) // 2
        w = 398.0
        gap_y = 76.0 if rows == 3 else 56.0
        h = min(156.0, (vh - 48.0 - gap_y * (rows - 1)) / rows)
        total_h = rows * h + (rows - 1) * gap_y
        start_y = (vh - total_h) * 0.5
        xs = [28.0, 534.0]
        for idx, p in enumerate(parts):
            r = idx // 2
            c = (idx % 2) if (r % 2 == 0) else (1 - (idx % 2))
            y = start_y + r * (h + gap_y)
            boxes[p["id"]] = {"x": xs[c], "y": y, "w": w, "h": h, "row": r, "col": c}
        return vw, vh, boxes, "grid-v2"

    # 1x1 square (1080x1080 -> svg 960x620)
    vw, vh = 960, 620
    if n == 3:
        w, h, gap = 650.0, 140.0, 74.0
        start_y = (vh - (3 * h + 2 * gap)) * 0.5
        for idx, p in enumerate(parts):
            boxes[p["id"]] = {"x": 34.0, "y": start_y + idx * (h + gap), "w": w, "h": h, "row": idx, "col": 0}
        return vw, vh, boxes, "stack-v"
    if n == 4:
        w, h = 382.0, 174.0
        coords = [(26.0, 56.0, 0, 0), (552.0, 56.0, 0, 1), (552.0, 384.0, 1, 1), (26.0, 384.0, 1, 0)]
        for idx, p in enumerate(parts):
            x, y, r, c = coords[idx]
            boxes[p["id"]] = {"x": x, "y": y, "w": w, "h": h, "row": r, "col": c}
        return vw, vh, boxes, "serp-2x2"
    # 5..8 nodes: 2-column or 3-column compact grid
    if n <= 6:
        w, h = 286.0, 166.0
        xs = [20.0, 337.0, 654.0]
        coords = [(xs[0], 34.0, 0, 0), (xs[1], 34.0, 0, 1), (xs[2], 34.0, 0, 2),
                  (xs[2], 412.0, 1, 2), (xs[1], 412.0, 1, 1), (xs[0], 412.0, 1, 0)]
        for idx, p in enumerate(parts):
            x, y, r, c = coords[idx]
            boxes[p["id"]] = {"x": x, "y": y, "w": w, "h": h, "row": r, "col": c}
        return vw, vh, boxes, "serp-2x3"
    w, h = 216.0, 160.0
    xs = [16.0, 254.0, 492.0, 730.0]
    coords = [(xs[0], 36.0, 0, 0), (xs[1], 36.0, 0, 1), (xs[2], 36.0, 0, 2), (xs[3], 36.0, 0, 3),
              (xs[3], 416.0, 1, 3), (xs[2], 416.0, 1, 2), (xs[1], 416.0, 1, 1), (xs[0], 416.0, 1, 0)]
    for idx, p in enumerate(parts):
        x, y, r, c = coords[idx]
        boxes[p["id"]] = {"x": x, "y": y, "w": w, "h": h, "row": r, "col": c}
    return vw, vh, boxes, "serp-2x4"


def _route_edge(
    lk: dict[str, Any],
    b_from: dict[str, float],
    b_to: dict[str, float],
    vw: int,
    vh: int,
    layout_kind: str,
    edge_idx: int,
    feedback_rank: int,
) -> dict[str, Any]:
    """Compute non-overlapping SVG path, arrowhead tangent point, and label center."""
    fx, fy, fw, fh = b_from["x"], b_from["y"], b_from["w"], b_from["h"]
    tx, ty, tw, th = b_to["x"], b_to["y"], b_to["w"], b_to["h"]
    fcx, fcy = fx + fw * 0.5, fy + fh * 0.5
    tcx, tcy = tx + tw * 0.5, ty + th * 0.5
    is_fb = lk["kind"] == "feedback"

    # Self-loop: tight chalk loop on right/bottom-right of node with clear pill outside corridor
    if lk.get("self_loop") or lk["from"] == lk["to"]:
        sx, sy = fx + fw + 2.0, fy + fh - 48.0
        ex, ey = fx + fw - 44.0, fy + fh + 2.0
        c1x, c1y = fx + fw + 68.0, fy + fh - 26.0
        c2x, c2y = fx + fw + 34.0, fy + fh + 42.0
        d = f"M {sx:.1f} {sy:.1f} C {c1x:.1f} {c1y:.1f} {c2x:.1f} {c2y:.1f} {ex:.1f} {ey:.1f}"
        return {
            "d": d, "tip": (ex, ey), "prev": (c2x, c2y),
            "label_pos": (min(vw - 105.0, fx + fw + 22.0), min(vh - 18.0, fy + fh + 16.0)),
            "start": (sx, sy), "end": (ex, ey),
        }

    # Vertical stack layout (3:4, 4:5, or 3-node 1:1)
    if layout_kind == "stack-v":
        row_diff = int(b_to["row"]) - int(b_from["row"])
        if row_diff == 1 and not is_fb:
            # Direct downward arrow in the gap between consecutive cards
            sx, sy = fcx, fy + fh + 4.0
            ex, ey = tcx, ty - 6.0
            mx = fcx + _seed_wobble(edge_idx, 1, 5.0)
            my = (sy + ey) * 0.5
            d = f"M {sx:.1f} {sy:.1f} Q {mx:.1f} {my:.1f} {ex:.1f} {ey:.1f}"
            return {
                "d": d, "tip": (ex, ey), "prev": (mx, my),
                "label_pos": (fcx, my),
                "start": (sx, sy), "end": (ex, ey),
            }
        # Feedback or skip-row edge: route cleanly through the dedicated right-side outer channel!
        lane_x = min(vw - 26.0, fx + fw + 150.0 + feedback_rank * 42.0)
        sy = fcy + (16.0 if row_diff < 0 else -14.0)
        ey = tcy + (-14.0 if row_diff < 0 else 14.0)
        sx = fx + fw + 4.0
        ex = tx + tw + 6.0
        d = (
            f"M {sx:.1f} {sy:.1f} "
            f"C {lane_x:.1f} {sy:.1f} {lane_x:.1f} {ey:.1f} {ex:.1f} {ey:.1f}"
        )
        # Midpoint along outer right channel for horizontal label pill
        lx = min(vw - 114.0, fx + fw + 132.0)
        ly = (sy + ey) * 0.5 + (feedback_rank * 42.0 - (21.0 if feedback_rank else 0.0))
        return {
            "d": d, "tip": (ex, ey), "prev": (lane_x, ey),
            "label_pos": (lx, ly),
            "start": (sx, sy), "end": (ex, ey),
        }

    # 3-node horizontal row (16:9)
    if layout_kind == "row-3":
        col_diff = int(b_to["col"]) - int(b_from["col"])
        if col_diff == 1 and not is_fb:
            sx, sy = fx + fw + 4.0, fcy
            ex, ey = tx - 6.0, tcy
            mx, my = (sx + ex) * 0.5, fcy - 12.0
            d = f"M {sx:.1f} {sy:.1f} Q {mx:.1f} {my:.1f} {ex:.1f} {ey:.1f}"
            return {
                "d": d, "tip": (ex, ey), "prev": (mx, my),
                "label_pos": (mx, my - 26.0),
                "start": (sx, sy), "end": (ex, ey),
            }
        # Feedback or jump arc along bottom channel
        lane_y = min(vh - 44.0, fy + fh + 108.0 + feedback_rank * 34.0)
        sx, sy = fcx, fy + fh + 4.0
        ex, ey = tcx, ty + th + 6.0
        d = f"M {sx:.1f} {sy:.1f} C {sx:.1f} {lane_y:.1f} {ex:.1f} {lane_y:.1f} {ex:.1f} {ey:.1f}"
        return {
            "d": d, "tip": (ex, ey), "prev": (ex, lane_y),
            "label_pos": ((sx + ex) * 0.5, lane_y - 16.0),
            "start": (sx, sy), "end": (ex, ey),
        }

    # 2-row serpentine layouts (serp-2x2, serp-2x3, serp-2x4, grid-v2)
    same_row = int(b_from["row"]) == int(b_to["row"])
    same_col = int(b_from["col"]) == int(b_to["col"])
    col_diff = int(b_to["col"]) - int(b_from["col"])
    row_diff = int(b_to["row"]) - int(b_from["row"])

    if same_row and abs(col_diff) == 1:
        if col_diff > 0:
            sx, sy = fx + fw + 4.0, fcy
            ex, ey = tx - 6.0, tcy
        else:
            sx, sy = fx - 4.0, fcy
            ex, ey = tx + tw + 6.0, tcy
        mx = (sx + ex) * 0.5
        curve = -14.0 if int(b_from["row"]) == 0 else 14.0
        if is_fb:
            curve = -curve * 1.8
        my = fcy + curve
        d = f"M {sx:.1f} {sy:.1f} Q {mx:.1f} {my:.1f} {ex:.1f} {ey:.1f}"
        # Place label cleanly in gap or clear outer top/bottom lane without touching box strokes
        gap_w = abs(ex - sx)
        if gap_w >= 148:
            ly = my - (16.0 if int(b_from["row"]) == 0 else -16.0)
        else:
            ly = max(24.0, fy - 28.0) if int(b_from["row"]) == 0 else min(vh - 24.0, fy + fh + 30.0)
        return {
            "d": d, "tip": (ex, ey), "prev": (mx, my),
            "label_pos": (mx, ly),
            "start": (sx, sy), "end": (ex, ey),
        }

    if same_col and abs(row_diff) == 1:
        if row_diff > 0:
            sx, sy = fcx, fy + fh + 4.0
            ex, ey = tcx, ty - 6.0
        else:
            sx, sy = fcx, fy - 4.0
            ex, ey = tcx, ty + th + 6.0
        mx = fcx + (14.0 if is_fb else -8.0)
        my = (sy + ey) * 0.5
        d = f"M {sx:.1f} {sy:.1f} Q {mx:.1f} {my:.1f} {ex:.1f} {ey:.1f}"
        return {
            "d": d, "tip": (ex, ey), "prev": (mx, my),
            "label_pos": (fcx, my),
            "start": (sx, sy), "end": (ex, ey),
        }

    # Diagonal / cross-row / multi-column jump: route cleanly through the central horizontal corridor
    mid_y = vh * 0.5 + (feedback_rank * 26.0 - 13.0 if is_fb else -10.0)
    if row_diff > 0:
        sx, sy = fcx + (34.0 if tcx > fcx else -34.0), fy + fh + 4.0
        ex, ey = tcx + (-34.0 if tcx > fcx else 34.0), ty - 6.0
    elif row_diff < 0:
        sx, sy = fcx + (34.0 if tcx > fcx else -34.0), fy - 4.0
        ex, ey = tcx + (-34.0 if tcx > fcx else 34.0), ty + th + 6.0
    else:
        # Same row, skipping a column -> route via inner corridor
        if int(b_from["row"]) == 0:
            sx, sy = fcx, fy + fh + 4.0
            ex, ey = tcx, ty + th + 6.0
            mid_y = fy + fh + 66.0 + feedback_rank * 24.0
        else:
            sx, sy = fcx, fy - 4.0
            ex, ey = tcx, ty - 6.0
            mid_y = fy - 66.0 - feedback_rank * 24.0
    d = f"M {sx:.1f} {sy:.1f} C {sx:.1f} {mid_y:.1f} {ex:.1f} {mid_y:.1f} {ex:.1f} {ey:.1f}"
    return {
        "d": d, "tip": (ex, ey), "prev": (ex, mid_y),
        "label_pos": ((sx + ex) * 0.5, mid_y),
        "start": (sx, sy), "end": (ex, ey),
    }


def _render_overview_svg(data: dict[str, Any], ratio: str) -> tuple[str, dict[str, Any]]:
    """Build full chalkboard mechanism SVG + verification telemetry for one ratio."""
    theme = data["theme"]
    ui = UI_STRINGS[data["lang"]]
    parts = data["parts"]
    links = data["links"]
    vw, vh, boxes, layout_kind = _layout_nodes(parts, ratio)

    svg_parts: list[str] = []
    svg_edges: list[str] = []
    edge_telemetry: list[dict[str, Any]] = []
    fb_counter = 0

    # 1. Edges first (underneath node borders, labels on top)
    edge_labels_svg: list[str] = []
    for idx, lk in enumerate(links):
        b_from = boxes[lk["from"]]
        b_to = boxes[lk["to"]]
        is_fb = lk["kind"] == "feedback"
        rank = fb_counter if is_fb else 0
        if is_fb:
            fb_counter += 1
        routed = _route_edge(lk, b_from, b_to, vw, vh, layout_kind, idx, rank)
        color = theme["chalk_feedback"] if is_fb else theme["chalk_input"]
        dash = ' stroke-dasharray="11 8"' if is_fb else ""
        d = routed["d"]
        tip_x, tip_y = routed["tip"]
        prev_x, prev_y = routed["prev"]
        lx, ly = routed["label_pos"]

        # Label pill sizing
        tag_text = f"{lk['code']} · {lk['label']}"
        cond_text = lk["condition"]
        compact = len(parts) >= 6 and ratio in ("16x9", "1x1")
        max_u = 18.0 if compact else 25.0
        lbl_lines = _wrap_svg_lines(tag_text, max_u, 1)
        lbl_str = lbl_lines[0]
        pill_w = max(124.0, min(286.0 if not compact else 210.0, _visual_units(lbl_str) * 9.8 + 26.0))
        has_cond = bool(cond_text) and not compact
        if has_cond:
            cond_line = _wrap_svg_lines(cond_text, max_u + 2, 1)[0]
            pill_w = max(pill_w, min(286.0, _visual_units(cond_line) * 8.0 + 26.0))
            pill_h = 44.0
        else:
            cond_line = ""
            pill_h = 28.0
        # Clamp label pill inside SVG viewport
        lx = max(pill_w * 0.5 + 8.0, min(vw - pill_w * 0.5 - 8.0, lx))
        ly = max(pill_h * 0.5 + 6.0, min(vh - pill_h * 0.5 - 6.0, ly))

        svg_edges.append(
            f'<g data-svg-edge="{lk["code"]}" data-edge-from="{_esc(lk["from"])}" '
            f'data-edge-to="{_esc(lk["to"])}" data-edge-kind="{_esc(lk["kind"])}" '
            f'data-edge-label="{_esc(lk["label"])}">'
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="3.2"{dash} stroke-linecap="round"/>'
            f'<path d="{d}" fill="none" stroke="{color}" stroke-opacity="0.28" stroke-width="6.4"{dash} stroke-linecap="round"/>'
            f'{_arrowhead_svg(tip_x, tip_y, prev_x, prev_y, color, 13.0)}'
            f'</g>'
        )
        pill_y = ly - pill_h * 0.5
        pill_x = lx - pill_w * 0.5
        cond_svg = ""
        if has_cond:
            cond_svg = (
                f'<text x="{lx:.1f}" y="{pill_y + 36:.1f}" text-anchor="middle" '
                f'class="svg-edge-cond" fill="{theme["ink_secondary"]}">{_esc(cond_line)}</text>'
            )
        text_y = (pill_y + 19.0) if has_cond else (pill_y + 18.5)
        edge_labels_svg.append(
            f'<g data-svg-edge-label="{lk["code"]}">'
            f'<rect x="{pill_x:.1f}" y="{pill_y:.1f}" width="{pill_w:.1f}" height="{pill_h:.1f}" rx="12" '
            f'fill="{theme["board_edge"]}" fill-opacity="0.96" stroke="{color}" stroke-width="1.6"{dash}/>'
            f'<text x="{lx:.1f}" y="{text_y:.1f}" text-anchor="middle" class="svg-edge-lbl" fill="{color}">{_esc(lbl_str)}</text>'
            f'{cond_svg}'
            f'</g>'
        )
        edge_telemetry.append({
            "code": lk["code"],
            "from": lk["from"],
            "to": lk["to"],
            "kind": lk["kind"],
            "label": lk["label"],
            "start": [round(routed["start"][0], 1), round(routed["start"][1], 1)],
            "end": [round(routed["end"][0], 1), round(routed["end"][1], 1)],
        })

    # 2. Component Nodes
    for p in parts:
        b = boxes[p["id"]]
        x, y, w, h = b["x"], b["y"], b["w"], b["h"]
        col = _part_chalk_color(theme, p["kind"])
        kind_lbl = ui.get(f"kind_{p['kind']}", p["kind"].upper())
        compact = w < 320.0 or h < 135.0
        name_font = 21 if compact else (24 if w < 420 else 26)
        role_font = 14 if compact else (15.5 if w < 420 else 16.5)
        max_name_u = (w - 86.0) / (name_font * 0.56)
        max_role_u = (w - 36.0) / (role_font * 0.54)
        name_lines = _wrap_svg_lines(p["name"], max(10.0, max_name_u), 2 if compact else 1)
        role_lines = _wrap_svg_lines(p["role"], max(14.0, max_role_u), 2)

        # Header band inside node: numbered chalk badge + icon + kind chip
        bx, by = x + 16.0, y + 14.0
        kind_w = max(56.0, _visual_units(kind_lbl) * 7.8 + 18.0)
        badge_svg = (
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="38" height="28" rx="7" fill="{col}"/>'
            f'<text x="{bx + 19:.1f}" y="{by + 19.5:.1f}" text-anchor="middle" class="svg-num" fill="{theme["badge_ink"]}">{p["code"]}</text>'
            f'<rect x="{x + w - kind_w - 14:.1f}" y="{by + 2:.1f}" width="{kind_w:.1f}" height="24" rx="12" '
            f'fill="{theme["board_edge"]}" stroke="{col}" stroke-width="1.3"/>'
            f'<text x="{x + w - kind_w * 0.5 - 14:.1f}" y="{by + 18:.1f}" text-anchor="middle" class="svg-kind" fill="{col}">{_esc(kind_lbl)}</text>'
            f'{_chalk_icon_svg(p["icon"], bx + 58.0, by + 14.0, 26.0, col)}'
        )

        # Name lines
        ny = by + 54.0 if len(name_lines) == 1 else by + 48.0
        name_svg = ""
        for li, line in enumerate(name_lines):
            name_svg += (
                f'<text x="{x + 18:.1f}" y="{ny + li * (name_font + 4):.1f}" '
                f'class="svg-part-name" font-size="{name_font}" fill="{theme["ink"]}">{_esc(line)}</text>'
            )

        # Subtle chalk divider + role lines
        div_y = ny + (len(name_lines) - 1) * (name_font + 4) + 12.0
        div_svg = (
            f'<line x1="{x + 18:.1f}" y1="{div_y:.1f}" x2="{x + w - 18:.1f}" y2="{div_y:.1f}" '
            f'stroke="{col}" stroke-opacity="0.35" stroke-width="1.3" stroke-dasharray="6 5"/>'
        )
        ry = div_y + 22.0
        role_svg = ""
        for li, line in enumerate(role_lines):
            if ry + li * (role_font + 5) < y + h - 8.0:
                role_svg += (
                    f'<text x="{x + 18:.1f}" y="{ry + li * (role_font + 5):.1f}" '
                    f'class="svg-part-role" font-size="{role_font}" fill="{theme["ink_secondary"]}">{_esc(line)}</text>'
                )

        svg_parts.append(
            f'<g data-svg-part="{_esc(p["id"])}" data-part-name="{_esc(p["name"])}" data-part-num="{p["code"]}">'
            f'{_chalk_box_svg(x, y, w, h, col, theme["board_panel"], p["num"] * 7)}'
            f'{badge_svg}{name_svg}{div_svg}{role_svg}'
            f'</g>'
        )

    svg = (
        f'<svg class="mech-svg" viewBox="0 0 {vw} {vh}" role="img" aria-label="{_esc(data["title"])}">'
        f'{_chalk_dust_svg(theme, vw, vh)}'
        f'{"".join(svg_edges)}'
        f'{"".join(svg_parts)}'
        f'{"".join(edge_labels_svg)}'
        f'</svg>'
    )
    telemetry = {
        "ratio": ratio,
        "layout": layout_kind,
        "viewBox": [vw, vh],
        "parts_rendered": [p["id"] for p in parts],
        "part_names_rendered": [p["name"] for p in parts],
        "edges_rendered": edge_telemetry,
    }
    return svg, telemetry


# ---------------------------------------------------------------- Mini Causal Strip SVG (Step Cards)


def _render_mini_causal_svg(data: dict[str, Any], lk: dict[str, Any], width: int = 860) -> str:
    """Compact hand-drawn chalk schematic for a single causal step: [From] ---> [To]."""
    theme = data["theme"]
    ui = UI_STRINGS[data["lang"]]
    src = data["parts_by_id"][lk["from"]]
    dst = data["parts_by_id"][lk["to"]]
    c_src = _part_chalk_color(theme, src["kind"])
    c_dst = _part_chalk_color(theme, dst["kind"])
    is_fb = lk["kind"] == "feedback"
    c_arr = theme["chalk_feedback"] if is_fb else theme["chalk_input"]
    dash = ' stroke-dasharray="10 7"' if is_fb else ""

    vw, vh = width, 128
    bw = 266.0 if width >= 820 else 228.0
    bh = 100.0
    y = 14.0
    x_left = 14.0
    x_right = vw - bw - 14.0

    src_lines = _wrap_svg_lines(src["name"], 15.0 if width < 820 else 18.5, 2)
    dst_lines = _wrap_svg_lines(dst["name"], 15.0 if width < 820 else 18.5, 2)

    def _node(x: float, part: dict[str, Any], col: str, lines: list[str], seed: int) -> str:
        ty = y + 66.0 if len(lines) == 1 else y + 57.0
        txt = "".join(
            f'<text x="{x + 16:.1f}" y="{ty + i * 24:.1f}" class="svg-mini-name" fill="{theme["ink"]}">{_esc(ln)}</text>'
            for i, ln in enumerate(lines)
        )
        return (
            f'{_chalk_box_svg(x, y, bw, bh, col, theme["board_panel_alt"], seed)}'
            f'<rect x="{x + 14:.1f}" y="{y + 12:.1f}" width="32" height="22" rx="6" fill="{col}"/>'
            f'<text x="{x + 30:.1f}" y="{y + 27.5:.1f}" text-anchor="middle" class="svg-mini-num" fill="{theme["badge_ink"]}">{part["code"]}</text>'
            f'{_chalk_icon_svg(part["icon"], x + bw - 26.0, y + 23.0, 22.0, col)}'
            f'{txt}'
        )

    ax1 = x_left + bw + 8.0
    ax2 = x_right - 10.0
    ay = y + bh * 0.5 + 12.0
    mx = (ax1 + ax2) * 0.5
    lbl = _wrap_svg_lines(lk["label"], 22.0, 1)[0]
    pill_w = max(124.0, min(ax2 - ax1 - 14.0, _visual_units(lbl) * 9.2 + 24.0))
    pill_x = mx - pill_w * 0.5
    pill_y = ay - 46.0

    cond_svg = ""
    if lk["condition"]:
        c_txt = _wrap_svg_lines(f"{ui['condition_prefix']}: {lk['condition']}", 26.0, 1)[0]
        cond_svg = (
            f'<text x="{mx:.1f}" y="{ay + 24:.1f}" text-anchor="middle" '
            f'class="svg-edge-cond" fill="{theme["ink_secondary"]}">{_esc(c_txt)}</text>'
        )

    arrow_d = f"M {ax1:.1f} {ay:.1f} Q {mx:.1f} {ay - 8:.1f} {ax2:.1f} {ay:.1f}"
    return (
        f'<svg class="mini-causal-svg" viewBox="0 0 {vw} {vh}" role="img" aria-label="{_esc(src["name"])} -> {_esc(dst["name"])}">'
        f'{_node(x_left, src, c_src, src_lines, lk["index"] * 11 + 1)}'
        f'{_node(x_right, dst, c_dst, dst_lines, lk["index"] * 11 + 2)}'
        f'<path d="{arrow_d}" fill="none" stroke="{c_arr}" stroke-width="3.4"{dash} stroke-linecap="round"/>'
        f'{_arrowhead_svg(ax2, ay, mx, ay - 6.0, c_arr, 12.5)}'
        f'<rect x="{pill_x:.1f}" y="{pill_y:.1f}" width="{pill_w:.1f}" height="28" rx="12" '
        f'fill="{theme["board_edge"]}" stroke="{c_arr}" stroke-width="1.5"{dash}/>'
        f'<text x="{mx:.1f}" y="{pill_y + 18.5:.1f}" text-anchor="middle" class="svg-edge-lbl" fill="{c_arr}">{_esc(lbl)}</text>'
        f'{cond_svg}'
        f'</svg>'
    )


# ---------------------------------------------------------------- Card HTML Builders


def _chunk_links(links: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Chunk 2..10 links cleanly into 2..4 step cards."""
    n = len(links)
    if n <= 3:
        return [[lk] for lk in links]
    if n <= 8:
        size = 2
    else:
        size = 3
    return [links[i:i + size] for i in range(0, n, size)]


def _card_header_html(
    data: dict[str, Any],
    kicker: str,
    title: str,
    subtitle: str,
    page_num: int,
    total_pages: int,
    stats_html: str = "",
) -> str:
    theme = data["theme"]
    ui = UI_STRINGS[data["lang"]]
    issue_tag = ui["issue_fmt"].format(n=data["series_issue"])
    logo_html = (
        '<img class="brand-logo" data-asset-id="brand_logo" alt="Brand logo" />'
        if data["has_logo"]
        else ""
    )
    sub_html = f'<p class="card-sub" data-t="subtitle">{_esc(subtitle)}</p>' if subtitle else ""
    underline = (
        f'<svg class="chalk-underline" viewBox="0 0 360 12" preserveAspectRatio="none" aria-hidden="true">'
        f'<path d="M 2 7 Q 95 2 180 6 T 358 5" fill="none" stroke="{theme["chalk_input"]}" stroke-width="3.2" stroke-linecap="round"/>'
        f'<path d="M 8 10 Q 110 6 210 9 T 346 8" fill="none" stroke="{theme["chalk_input"]}" stroke-opacity="0.38" stroke-width="1.4" stroke-linecap="round"/>'
        f'</svg>'
    )
    return (
        f'<header class="card-head">'
        f'  <div class="head-top">'
        f'    <div class="head-meta">'
        f'      {logo_html}'
        f'      <span class="kicker" data-t="kicker">{_esc(kicker)}</span>'
        f'      <span class="issue-chip" data-t="issue">{_esc(issue_tag)}</span>'
        f'    </div>'
        f'    <div class="head-right">'
        f'      {stats_html}'
        f'      <span class="page-chip" data-t="page">{page_num:02d} / {total_pages:02d}</span>'
        f'    </div>'
        f'  </div>'
        f'  <h1 class="card-title" data-t="title" data-fit="2">{_esc(title)}</h1>'
        f'  {underline}'
        f'  {sub_html}'
        f'</header>'
    )


def _legend_bar_html(data: dict[str, Any]) -> str:
    theme = data["theme"]
    ui = UI_STRINGS[data["lang"]]
    used_kinds = list(dict.fromkeys(p["kind"] for p in data["parts"]))
    items = []
    for k in used_kinds:
        col = _part_chalk_color(theme, k)
        lbl = ui.get(f"legend_{k}", k.title())
        items.append(f'<span class="leg-item"><i class="leg-swatch" style="background:{col}"></i>{_esc(lbl)}</span>')
    items.append(
        f'<span class="leg-item"><i class="leg-line" style="border-color:{theme["chalk_input"]}"></i>{_esc(ui["legend_causal"])}</span>'
    )
    if any(lk["kind"] == "feedback" for lk in data["links"]):
        items.append(
            f'<span class="leg-item"><i class="leg-dash" style="border-color:{theme["chalk_feedback"]}"></i>{_esc(ui["legend_feedback"])}</span>'
        )
    handle_html = f'<span class="board-handle" data-t="handle">{_esc(data["handle"])}</span>' if data["handle"] else ""
    return f'<div class="legend-bar"><div class="legend-items">{"".join(items)}</div>{handle_html}</div>'


def _build_overview_inner(
    data: dict[str, Any], ratio: str, total_pages: int
) -> tuple[dict[str, Any], dict[str, Any]]:
    ui = UI_STRINGS[data["lang"]]
    fb_count = sum(1 for lk in data["links"] if lk["kind"] == "feedback")
    kicker = data["series_name"] or ui["eyebrow_default"]
    stats_bits = [
        f'{len(data["parts"])} {ui["parts_unit"]}',
        f'{len(data["links"])} {ui["links_unit"]}',
    ]
    if fb_count:
        stats_bits.append(f'{fb_count} {ui["loops_unit"]}')
    stats_html = f'<span class="stats-chip" data-t="stats">{_esc(" · ".join(stats_bits))}</span>'

    svg_markup, telemetry = _render_overview_svg(data, ratio)
    inner_html = (
        f'{_card_header_html(data, kicker, data["title"], data["subtitle"], 1, total_pages, stats_html)}'
        f'<div class="diagram-stage">{svg_markup}</div>'
        f'{_legend_bar_html(data)}'
    )
    card = {
        "id": "01-overview",
        "filename": "01-overview.png",
        "kind": "overview",
        "card_class": "card-overview",
        "ratio": ratio,
        "inner_html": inner_html,
    }
    return card, telemetry


def _build_step_inner(
    data: dict[str, Any],
    chunk: list[dict[str, Any]],
    chunk_idx: int,
    page_num: int,
    total_pages: int,
) -> dict[str, Any]:
    ui = UI_STRINGS[data["lang"]]
    a, b = chunk[0]["index"], chunk[-1]["index"]
    rng = ui["step_single_fmt"].format(a=a) if a == b else ui["step_range_fmt"].format(a=a, b=b)
    title = ui["step_title_fmt"].format(r=rng)
    kicker = f'{data["series_name"] or ui["step_card_kicker"]} · {rng}'

    blocks = []
    for li, lk in enumerate(chunk):
        src = data["parts_by_id"][lk["from"]]
        dst = data["parts_by_id"][lk["to"]]
        is_fb = lk["kind"] == "feedback"
        cls_extra = " step-block-feedback" if is_fb else ""
        badge_txt = (
            ui["self_loop_tag"] if lk.get("self_loop")
            else (ui["feedback_tag"] if is_fb else f'{lk["from_code"]} -> {lk["to_code"]}')
        )
        cite_str = " ".join(f"[{sid}]" for sid in lk["source_ids"])
        blocks.append(
            f'<article class="step-block{cls_extra}">'
            f'<div class="step-block-head">'
            f'<span class="step-num-pill" data-t="snum-{li}">STEP {lk["code"]}</span>'
            f'<span class="step-flow-title" data-t="sflow-{li}">{_esc(src["name"])} → {_esc(dst["name"])}</span>'
            f'<span class="step-badge" data-t="sbadge-{li}">{_esc(badge_txt)}</span>'
            f'</div>'
            f'<div class="mini-wrap">{_render_mini_causal_svg(data, lk, 860)}</div>'
            f'<div class="step-detail-row">'
            f'<p class="step-detail" data-t="sdetail-{li}">{_esc(lk["detail"])}</p>'
            f'<span class="step-cite" data-t="scite-{li}">{_esc(cite_str)}</span>'
            f'</div>'
            f'</article>'
        )

    cid = f"{page_num:02d}-steps-{chunk_idx + 1:02d}"
    inner_html = (
        f'{_card_header_html(data, kicker, title, data["title"], page_num, total_pages)}'
        f'<div class="steps-grid">{"".join(blocks)}</div>'
        f'{_legend_bar_html(data)}'
    )
    return {
        "id": cid,
        "filename": f"{cid}.png",
        "kind": "steps",
        "card_class": f"card-steps count-{len(chunk)}",
        "inner_html": inner_html,
    }


def _build_recap_inner(data: dict[str, Any], page_num: int, total_pages: int) -> dict[str, Any]:
    ui = UI_STRINGS[data["lang"]]
    kicker = data["series_name"] or ui["recap_kicker"]
    stamp = ui["audit_stamp_fmt"].format(p=len(data["parts"]), l=len(data["links"]))

    takeaway_items = []
    for i, item in enumerate(data["recap"]):
        takeaway_items.append(
            f'<li class="recap-item">'
            f'<span class="recap-num" data-t="rnum-{i}">{i + 1:02d}</span>'
            f'<span class="recap-text" data-t="rtxt-{i}">{_esc(item)}</span>'
            f'</li>'
        )
    source_items = []
    for i, s in enumerate(data["sources"]):
        meta = f"{s['publisher']} · {s['date']}" if s["date"] else s["publisher"]
        source_items.append(
            f'<li class="source-item">'
            f'<span class="source-id" data-t="srcid-{i}">[{s["id"]}]</span>'
            f'<div class="source-body">'
            f'<div class="source-title" data-t="srct-{i}">{_esc(s["title"])}</div>'
            f'<div class="source-meta" data-t="srcm-{i}">{_esc(meta)}</div>'
            f'</div>'
            f'</li>'
        )
    cta_html = f'<div class="cta-banner" data-t="cta">{_esc(data["cta"])}</div>' if data["cta"] else ""
    cid = f"{page_num:02d}-recap-sources"
    inner_html = (
        f'{_card_header_html(data, kicker, ui["recap_title"], data["title"], page_num, total_pages)}'
        f'<div class="recap-layout">'
        f'<div class="recap-col">'
        f'<h2 class="col-heading" data-t="h-take">{_esc(ui["takeaways_heading"])}</h2>'
        f'<ul class="recap-list">{"".join(takeaway_items)}</ul>'
        f'{cta_html}'
        f'</div>'
        f'<div class="sources-col">'
        f'<h2 class="col-heading" data-t="h-src">{_esc(ui["sources_heading"])}</h2>'
        f'<ul class="sources-list">{"".join(source_items)}</ul>'
        f'<div class="audit-stamp" data-t="stamp">✓ {_esc(stamp)}</div>'
        f'</div>'
        f'</div>'
        f'{_legend_bar_html(data)}'
    )
    return {
        "id": cid,
        "filename": f"{cid}.png",
        "kind": "recap",
        "card_class": "card-recap",
        "inner_html": inner_html,
    }


# ---------------------------------------------------------------- Shared CSS (returned once per run)


def _build_shared_css(data: dict[str, Any]) -> str:
    t = data["theme"]
    lang = data["lang"]
    cjk_fam = {"zh": '"zh-sans",', "ja": '"ja-sans",', "ko": '"ko-sans",', "en": ""}[lang]
    head_font = f'{cjk_fam}"chalk-head","chalk-body",sans-serif' if lang != "en" else '"chalk-head","chalk-body",sans-serif'
    body_font = f'{cjk_fam}"chalk-body",sans-serif' if lang != "en" else '"chalk-body",sans-serif'
    mono_font = f'"chalk-mono",{cjk_fam}monospace'

    return f"""
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:{t["frame_shadow"]};color:{t["ink"]};font-family:{body_font};-webkit-font-smoothing:antialiased}}
.board-card{{position:relative;overflow:hidden;background:{t["frame_outer"]}}}
.ratio-16x9{{width:1600px;height:900px}}
.ratio-3x4{{width:1080px;height:1440px}}
.ratio-4x5{{width:1080px;height:1350px}}
.ratio-1x1{{width:1080px;height:1080px}}
.board-frame{{position:relative;width:100%;height:100%;padding:18px 18px 0 18px;display:flex;flex-direction:column;
  background:linear-gradient(145deg,{t["frame_inner"]} 0%,{t["frame_outer"]} 55%,{t["tray_front"]} 100%)}}
.board-surface{{position:relative;flex:1;min-height:0;border-radius:10px 10px 0 0;padding:24px 32px 14px 32px;
  display:flex;flex-direction:column;gap:12px;overflow:hidden;
  border:2px solid rgba(255,255,255,0.12);box-shadow:inset 0 0 60px rgba(0,0,0,0.42);
  background:radial-gradient(ellipse at 50% 42%,{t["board_center"]} 0%,{t["board_edge"]} 100%)}}
.board-surface::before{{content:"";position:absolute;inset:0;pointer-events:none;opacity:0.26;
  background-image:radial-gradient({t["grid_dot"]} 1.2px,transparent 1.2px);background-size:26px 26px}}
.chalk-tray-svg{{width:calc(100% + 36px);height:30px;margin:0 -18px;display:block;flex:0 0 30px}}
.card-head{{position:relative;z-index:2;display:flex;flex-direction:column;gap:5px;flex:0 0 auto}}
.head-top{{display:flex;align-items:center;justify-content:space-between;gap:14px}}
.head-meta,.head-right{{display:flex;align-items:center;gap:10px}}
.brand-logo{{height:28px;max-width:120px;object-fit:contain;border-radius:4px}}
.kicker{{font-family:{mono_font};font-size:15px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:{t["chalk_process"]}}}
.issue-chip,.page-chip,.stats-chip{{font-family:{mono_font};font-size:14px;font-weight:700;padding:4px 12px;border-radius:999px;white-space:nowrap}}
.issue-chip{{background:rgba(255,255,255,0.08);border:1.5px solid {t["chalk_input"]};color:{t["chalk_input"]}}}
.stats-chip{{background:rgba(255,255,255,0.06);border:1.5px dashed {t["chalk_process"]};color:{t["chalk_process"]}}}
.page-chip{{background:{t["ink"]};color:{t["badge_ink"]}}}
.card-title{{font-family:{head_font};font-size:40px;font-weight:700;line-height:1.25;padding:2px 6px 2px 0;color:{t["ink"]};letter-spacing:0.01em}}
.ratio-3x4 .card-title,.ratio-4x5 .card-title{{font-size:36px}}
.ratio-1x1 .card-title{{font-size:34px}}
.chalk-underline{{width:320px;height:11px;display:block;margin-top:-2px}}
.card-sub{{font-size:19px;line-height:1.35;color:{t["ink_secondary"]};max-width:94%}}
.ratio-1x1 .card-sub{{font-size:17px}}
.diagram-stage{{position:relative;z-index:2;flex:1;min-height:0;display:flex;align-items:center;justify-content:center}}
.mech-svg{{width:100%;height:100%;display:block}}
.svg-num{{font-family:{mono_font};font-size:16px;font-weight:700}}
.svg-kind{{font-family:{mono_font};font-size:12px;font-weight:700;letter-spacing:0.05em}}
.svg-part-name{{font-family:{head_font};font-weight:700}}
.svg-part-role{{font-family:{body_font};font-weight:400}}
.svg-edge-lbl{{font-family:{mono_font};font-size:14px;font-weight:700}}
.svg-edge-cond{{font-family:{body_font};font-size:12.5px;font-weight:600}}
.svg-mini-num{{font-family:{mono_font};font-size:13px;font-weight:700}}
.svg-mini-name{{font-family:{head_font};font-size:19px;font-weight:700}}
.legend-bar{{position:relative;z-index:2;flex:0 0 auto;display:flex;align-items:center;justify-content:space-between;gap:14px;
  padding-top:10px;border-top:1.5px dashed rgba(255,255,255,0.22);font-family:{mono_font};font-size:14px;color:{t["ink_secondary"]}}}
.legend-items{{display:flex;flex-wrap:wrap;align-items:center;gap:16px}}
.leg-item{{display:inline-flex;align-items:center;gap:7px;white-space:nowrap}}
.leg-swatch{{width:13px;height:13px;border-radius:3px;display:inline-block}}
.leg-line{{width:22px;height:0;border-top:3px solid;display:inline-block}}
.leg-dash{{width:22px;height:0;border-top:3px dashed;display:inline-block}}
.board-handle{{font-weight:700;color:{t["chalk_input"]};white-space:nowrap}}
.steps-grid{{position:relative;z-index:2;flex:1;min-height:0;display:flex;flex-direction:column;justify-content:center;gap:18px}}
.ratio-3x4 .steps-grid,.ratio-4x5 .steps-grid{{gap:26px}}
.step-block{{background:{t["board_panel"]};border:2px solid rgba(255,255,255,0.20);border-radius:14px;
  padding:16px 22px;display:flex;flex-direction:column;gap:10px}}
.step-block-feedback{{border:2px dashed {t["chalk_feedback"]};background:{t["board_panel_alt"]}}}
.step-block-head{{display:flex;align-items:center;gap:12px;flex-wrap:wrap}}
.step-num-pill{{font-family:{mono_font};font-size:14px;font-weight:700;padding:4px 11px;border-radius:7px;background:{t["chalk_input"]};color:{t["badge_ink"]}}}
.step-block-feedback .step-num-pill{{background:{t["chalk_feedback"]}}}
.step-flow-title{{font-family:{head_font};font-size:24px;font-weight:700;color:{t["ink"]};flex:1}}
.ratio-1x1 .step-flow-title{{font-size:21px}}
.step-badge{{font-family:{mono_font};font-size:14px;font-weight:700;padding:4px 11px;border-radius:999px;
  border:1.5px solid {t["chalk_process"]};color:{t["chalk_process"]}}}
.step-block-feedback .step-badge{{border-color:{t["chalk_feedback"]};color:{t["chalk_feedback"]}}}
.mini-wrap{{width:100%;display:flex;justify-content:center}}
.mini-causal-svg{{width:100%;max-height:126px;display:block}}
.ratio-1x1 .mini-causal-svg{{max-height:106px}}
.step-detail-row{{display:flex;align-items:baseline;justify-content:space-between;gap:14px}}
.step-detail{{font-size:19px;line-height:1.42;color:{t["ink_secondary"]};flex:1}}
.ratio-1x1 .step-detail{{font-size:17px}}
.step-cite{{font-family:{mono_font};font-size:15px;font-weight:700;color:{t["chalk_output"]};white-space:nowrap}}
.recap-layout{{position:relative;z-index:2;flex:1;min-height:0;display:grid;grid-template-columns:1.15fr 0.85fr;gap:24px;align-items:stretch}}
.ratio-3x4 .recap-layout,.ratio-4x5 .recap-layout{{grid-template-columns:1fr;grid-template-rows:auto auto;gap:22px;align-content:center}}
.ratio-1x1 .recap-layout{{grid-template-columns:1fr;gap:16px;align-content:center}}
.recap-col,.sources-col{{background:{t["board_panel"]};border:2px solid rgba(255,255,255,0.18);border-radius:14px;
  padding:22px 24px;display:flex;flex-direction:column;gap:14px}}
.col-heading{{font-family:{head_font};font-size:26px;font-weight:700;color:{t["chalk_input"]};
  padding-bottom:8px;border-bottom:1.5px dashed rgba(255,255,255,0.22)}}
.sources-col .col-heading{{color:{t["chalk_process"]}}}
.recap-list,.sources-list{{list-style:none;display:flex;flex-direction:column;gap:14px;flex:1}}
.recap-item{{display:flex;align-items:flex-start;gap:14px}}
.recap-num{{font-family:{mono_font};font-size:16px;font-weight:700;min-width:34px;height:30px;border-radius:7px;
  background:{t["chalk_input"]};color:{t["badge_ink"]};display:inline-flex;align-items:center;justify-content:center;flex:0 0 auto}}
.recap-text{{font-size:20px;line-height:1.42;color:{t["ink"]}}}
.ratio-1x1 .recap-text{{font-size:17px}}
.source-item{{display:flex;align-items:flex-start;gap:12px}}
.source-id{{font-family:{mono_font};font-size:15px;font-weight:700;color:{t["chalk_output"]};flex:0 0 auto;padding-top:2px}}
.source-title{{font-size:18px;font-weight:600;line-height:1.35;color:{t["ink"]}}}
.source-meta{{font-family:{mono_font};font-size:14px;color:{t["ink_muted"]};margin-top:2px}}
.ratio-1x1 .source-title{{font-size:16px}}
.cta-banner{{margin-top:auto;padding:12px 16px;border-radius:10px;border:1.8px solid {t["chalk_process"]};
  background:rgba(142,240,212,0.08);font-size:18px;font-weight:600;color:{t["chalk_process"]}}}
.audit-stamp{{margin-top:auto;padding:10px 14px;border-radius:10px;border:1.8px dashed {t["chalk_input"]};
  font-family:{mono_font};font-size:14px;font-weight:700;color:{t["chalk_input"]};text-align:center}}
""".strip()


# ---------------------------------------------------------------- Sources & Audit Builders


def _build_sources_md(data: dict[str, Any], card_count: int) -> str:
    ui = UI_STRINGS[data["lang"]]
    lines = [
        f"# {data['title']}",
        "",
        f"- **Theme:** `{data['theme_name']}` ({data['theme']['label'].get(data['lang'], data['theme']['label']['en'])})",
        f"- **Ratios:** {', '.join(data['ratios'])} ({card_count} cards per ratio)",
        f"- **Components:** {len(data['parts'])} | **Causal & Feedback Links:** {len(data['links'])}",
        "",
        "## Cited Sources",
        "",
    ]
    for s in data["sources"]:
        date_part = f" ({s['date']})" if s["date"] else ""
        lines.append(f"- **[{s['id']}]** {s['title']} — {s['publisher']}{date_part}")

    lines += ["", "## Verified Causal Chain", ""]
    for lk in data["links"]:
        arrow = "~>" if lk["kind"] == "feedback" else "->"
        cond = f" [when: {lk['condition']}]" if lk["condition"] else ""
        cites = " ".join(f"[{sid}]" for sid in lk["source_ids"])
        lines.append(
            f"- **{lk['code']}** `{lk['from_code']} {lk['from_name']}` {arrow} `{lk['to_code']} {lk['to_name']}` "
            f"— *{lk['label']}*{cond}: {lk['detail']} {cites}"
        )

    lines += ["", "## Suggested Captions & Alt Text", ""]
    part_names = ", ".join(f"{p['code']} {p['name']}" for p in data["parts"])
    lines.append(
        f"- **Overview card alt text:** Chalkboard mechanism diagram titled \"{data['title']}\" "
        f"showing {len(data['parts'])} hand-drawn components ({part_names}) connected by "
        f"{len(data['links'])} numbered causal and feedback chalk arrows."
    )
    for idx, lk in enumerate(data["links"]):
        lines.append(
            f"- **Step {lk['code']} alt text:** Hand-drawn chalkboard step diagram illustrating "
            f"{lk['from_name']} -> {lk['to_name']} ({lk['label']}): {lk['detail']}"
        )
    lines += [
        "",
        "## Manual Posting Note",
        "",
        f"- {ui['manual_post']}",
        "",
    ]
    return "\n".join(lines)


def _compute_contrast_audit(theme: dict[str, Any]) -> dict[str, Any]:
    bg = theme["board_center"]
    checks = {
        "ink_on_board": contrast_ratio(theme["ink"], bg),
        "ink_secondary_on_board": contrast_ratio(theme["ink_secondary"], bg),
        "chalk_input_on_board": contrast_ratio(theme["chalk_input"], bg),
        "chalk_process_on_board": contrast_ratio(theme["chalk_process"], bg),
        "chalk_control_on_board": contrast_ratio(theme["chalk_control"], bg),
        "chalk_output_on_board": contrast_ratio(theme["chalk_output"], bg),
        "chalk_store_on_board": contrast_ratio(theme["chalk_store"], bg),
        "chalk_feedback_on_board": contrast_ratio(theme["chalk_feedback"], bg),
        "badge_ink_on_input": contrast_ratio(theme["badge_ink"], theme["chalk_input"]),
        "badge_ink_on_process": contrast_ratio(theme["badge_ink"], theme["chalk_process"]),
        "badge_ink_on_control": contrast_ratio(theme["badge_ink"], theme["chalk_control"]),
    }
    min_ratio = min(checks.values())
    return {
        "ground": bg,
        "ratios": checks,
        "min_ratio": min_ratio,
        "meets_aaa_7_to_1": min_ratio >= 7.0,
    }


def assemble_chalkboard_mechanism(payload: dict[str, Any]) -> dict[str, Any]:
    """Pure M4-HTML-SVG assembly entry: JSON dict in -> JSON dict out."""
    data = normalize_and_validate(payload)
    chunks = _chunk_links(data["links"])
    total_pages = 1 + len(chunks) + 1

    overview_by_ratio: dict[str, dict[str, Any]] = {}
    svg_verification: dict[str, Any] = {}

    for ratio in data["ratios"]:
        ov_card, telemetry = _build_overview_inner(data, ratio, total_pages)
        overview_by_ratio[ratio] = ov_card
        svg_verification[ratio] = telemetry

    step_cards = [
        _build_step_inner(data, ch, ci, 2 + ci, total_pages)
        for ci, ch in enumerate(chunks)
    ]
    recap_card = _build_recap_inner(data, total_pages, total_pages)

    # Verify component & edge presence in every generated overview SVG
    expected_part_ids = [p["id"] for p in data["parts"]]
    expected_part_names = [p["name"] for p in data["parts"]]
    expected_edges = [(lk["from"], lk["to"], lk["label"], lk["kind"]) for lk in data["links"]]

    integrity_checks: list[dict[str, Any]] = []
    all_verified = True
    for ratio, tel in svg_verification.items():
        ov_html = overview_by_ratio[ratio]["inner_html"]
        missing_names = [nm for nm in expected_part_names if _esc(nm) not in ov_html]
        got_edges = [(e["from"], e["to"], e["label"], e["kind"]) for e in tel["edges_rendered"]]
        direction_ok = got_edges == expected_edges
        parts_ok = tel["parts_rendered"] == expected_part_ids and not missing_names
        ok = parts_ok and direction_ok
        all_verified &= ok
        integrity_checks.append({
            "ratio": ratio,
            "layout": tel["layout"],
            "parts_complete": parts_ok,
            "missing_part_names": missing_names,
            "edges_complete_and_directional": direction_ok,
            "edge_count": len(got_edges),
        })

    contrast = _compute_contrast_audit(data["theme"])
    if not contrast["meets_aaa_7_to_1"]:
        raise MechanismValidationError("contrast_too_low", f"Theme contrast {contrast['min_ratio']} < 7.0.")

    audit = {
        "schemaVersion": SCHEMA_VERSION,
        "step": STEP_NAME,
        "lang": data["lang"],
        "theme": data["theme_name"],
        "ratios": data["ratios"],
        "cards_per_ratio": total_pages,
        "all_verified": all_verified,
        "components": [
            {"id": p["id"], "code": p["code"], "name": p["name"], "kind": p["kind"], "source_ids": p["source_ids"]}
            for p in data["parts"]
        ],
        "edges": [
            {
                "code": lk["code"],
                "from": lk["from"],
                "to": lk["to"],
                "from_name": lk["from_name"],
                "to_name": lk["to_name"],
                "label": lk["label"],
                "condition": lk["condition"],
                "kind": lk["kind"],
                "self_loop": lk["self_loop"],
                "source_ids": lk["source_ids"],
            }
            for lk in data["links"]
        ],
        "svg_integrity": integrity_checks,
        "contrast": contrast,
        "sources_count": len(data["sources"]),
    }

    return {
        "schemaVersion": SCHEMA_VERSION,
        "step": STEP_NAME,
        "stepVersion": STEP_VERSION,
        "lang": data["lang"],
        "theme": data["theme_name"],
        "ratios": data["ratios"],
        "ratio_specs": {r: RATIO_SPECS[r] for r in data["ratios"]},
        "cards_per_ratio": total_pages,
        "shared_css": _build_shared_css(data),
        "chalk_tray_svg": _chalk_tray_svg(data["theme"]),
        "overview_by_ratio": overview_by_ratio,
        "step_cards": step_cards,
        "recap_card": recap_card,
        "audit": audit,
        "sources_md": _build_sources_md(data, total_pages),
    }


# ---------------------------------------------------------------- Deterministic Golden Snapshots


def build_golden_snapshots() -> dict[str, Any]:
    """Return 3 deterministic representative & boundary test cases for contract verification."""
    case_en_skilland = {
        "lang": "en",
        "theme": "classic-slate",
        "ratios": ["16x9", "3x4", "4x5", "1x1"],
        "title": "How Skilland Checks & Delivers Open-Source Agent Skills",
        "subtitle": "From a public GitHub repository to your local agent workspace in four verifiable stages",
        "series": {"name": "Skilland Mechanism Chalkboard", "issue": 1},
        "handle": "skilland.app",
        "source_text": (
            "Open-source authors publish skill folders in a GitHub Repo under permissive licences. "
            "The GitHub Repo submits skill files to the License & Safety Scan. "
            "The License & Safety Scan lists verified skills in the Four-Language Portal. "
            "The Four-Language Portal installs skills into a Local Agent Folder. "
            "The Local Agent Folder tracks upstream updates back to the GitHub Repo."
        ),
        "sources": [
            {"id": 1, "title": "Skilland Portal Overview", "publisher": "Skilland (skilland.app)", "date": "2026-12"},
            {"id": 2, "title": "Open-Source Skill Verification Workflow", "publisher": "Skilland Documentation", "date": "2026-12"},
        ],
        "parts": [
            {"id": "github_repo", "name": "GitHub Repo", "role": "Public open-source skill repository under a permissive licence", "kind": "input", "icon": "repo", "source_ids": [1, 2]},
            {"id": "safety_scan", "name": "License & Safety Scan", "role": "Automated checker validating SKILL.md, licence, and safety rules", "kind": "control", "icon": "shield", "source_ids": [2]},
            {"id": "portal", "name": "Four-Language Portal", "role": "Searchable skilland.app catalog in EN, ZH, JA, and KO", "kind": "process", "icon": "globe", "source_ids": [1]},
            {"id": "agent_folder", "name": "Local Agent Folder", "role": "Installed inside your agent workspace for everyday work", "kind": "output", "icon": "folder", "source_ids": [1]},
        ],
        "links": [
            {"from": "github_repo", "to": "safety_scan", "label": "submits skill", "condition": "permissive licence", "detail": "Repositories carrying SKILL.md and a permissive licence enter automated intake.", "kind": "causal", "quote": "The GitHub Repo submits skill files to the License & Safety Scan.", "source_ids": [2]},
            {"from": "safety_scan", "to": "portal", "label": "lists verified skill", "condition": "checks pass", "detail": "Entries passing metadata, licence, and safety rules appear on skilland.app.", "kind": "causal", "quote": "The License & Safety Scan lists verified skills in the Four-Language Portal.", "source_ids": [1, 2]},
            {"from": "portal", "to": "agent_folder", "label": "installs by scenario", "condition": "EN / ZH / JA / KO", "detail": "Users find skills by everyday scenario and install them into their agent.", "kind": "causal", "quote": "The Four-Language Portal installs skills into a Local Agent Folder.", "source_ids": [1]},
            {"from": "agent_folder", "to": "github_repo", "label": "tracks upstream updates", "condition": "new release", "detail": "Upstream repository changes re-enter the automated scan for refreshed releases.", "kind": "feedback", "quote": "The Local Agent Folder tracks upstream updates back to the GitHub Repo.", "source_ids": [2]},
        ],
        "recap": [
            "Every open-source entry begins in a public GitHub Repo with a permissive licence.",
            "Automated License & Safety Scan filters entries before listing on skilland.app.",
            "Four-language scenario search brings verified skills straight to your Local Agent Folder.",
        ],
        "cta": "Find skills for everyday work at skilland.app.",
    }

    case_zh_engineering = {
        "lang": "zh",
        "theme": "charcoal-studio",
        "ratios": ["16x9", "3x4", "4x5", "1x1"],
        "title": "闭环热泵如何高效搬运室内外热量",
        "subtitle": "四个核心部件与一条制冷剂循环回路，把室外低温热能搬进室内",
        "series": {"name": "工程黑板小课堂", "issue": 3},
        "handle": "@engineering-board",
        "source_text": (
            "室外蒸发器吸收室外空气中的低温热量，使液态制冷剂蒸发为低温气体。"
            "室外蒸发器把低温低压气体送入变频压缩机。"
            "变频压缩机对气体做功升压升温后，将高温高压气体输送至室内冷凝器。"
            "室内冷凝器向室内空气释放热量并使制冷剂冷凝为高压液体，再流向电子膨胀阀。"
            "电子膨胀阀节流降压后，把低温低压液态制冷剂回流至室外蒸发器，完成连续闭环循环。"
        ),
        "sources": [
            {"id": 1, "title": "暖通空调热泵循环基础手册", "publisher": "工程教学参考汇编", "date": "2026-09"},
        ],
        "parts": [
            {"id": "evap", "name": "室外蒸发器", "role": "吸收室外空气低温热量，令制冷剂气化", "kind": "input", "icon": "sensor", "source_ids": [1]},
            {"id": "comp", "name": "变频压缩机", "role": "压缩低温气体，大幅提高压力与温度", "kind": "process", "icon": "bolt", "source_ids": [1]},
            {"id": "cond", "name": "室内冷凝器", "role": "向室内释放热量，令高温气体液化", "kind": "output", "icon": "gear", "source_ids": [1]},
            {"id": "valve", "name": "电子膨胀阀", "role": "节流降压降温，控制回流流量", "kind": "control", "icon": "valve", "source_ids": [1]},
        ],
        "links": [
            {"from": "evap", "to": "comp", "label": "送入低温气体", "condition": "吸热气化", "detail": "液态制冷剂在室外吸热沸腾为低温低压气体，进入压缩机吸气口。", "kind": "causal", "quote": "室外蒸发器把低温低压气体送入变频压缩机。", "source_ids": [1]},
            {"from": "comp", "to": "cond", "label": "压缩升温输送", "condition": "变频做功", "detail": "压缩机提高气体压力与温度，使冷凝温度远高于室内空气温度。", "kind": "causal", "quote": "变频压缩机对气体做功升压升温后，将高温高压气体输送至室内冷凝器。", "source_ids": [1]},
            {"from": "cond", "to": "valve", "label": "放热冷凝流向", "condition": "室内供暖", "detail": "热量散入室内后，高压制冷剂液化并进入电子膨胀阀。", "kind": "causal", "quote": "室内冷凝器向室内空气释放热量并使制冷剂冷凝为高压液体，再流向电子膨胀阀。", "source_ids": [1]},
            {"from": "valve", "to": "evap", "label": "节流降压回流", "condition": "闭环循环", "detail": "节流后制冷剂回到低温低压液态，再次回流室外蒸发器吸热。", "kind": "feedback", "quote": "电子膨胀阀节流降压后，把低温低压液态制冷剂回流至室外蒸发器，完成连续闭环循环。", "source_ids": [1]},
        ],
        "recap": [
            "热泵不是直接电热生热，而是通过相变搬运室外空气中的低品位热能。",
            "变频压缩机与电子膨胀阀一升一降，维持两侧稳定的压力与温差。",
            "制冷剂在闭环内反复气化与液化，形成持续稳定的室内供热。",
        ],
        "cta": "收藏这套热泵循环黑板图解，随时对照理解逆卡诺原理。",
    }

    case_branch_feedback = {
        "lang": "en",
        "theme": "midnight-lecture",
        "ratios": ["16x9", "3x4", "4x5", "1x1"],
        "has_logo": True,
        "title": "How an API Rate Limiter Protects Backend Services",
        "subtitle": "Six components with branching rejection paths, token refill, and a declared self-check loop",
        "series": {"name": "Systems Lecture Notes", "issue": 7},
        "handle": "@systemsboard",
        "sources": [
            {"id": 1, "title": "Token Bucket & Backpressure Patterns", "publisher": "Distributed Systems Notes", "date": "2026-11"},
        ],
        "parts": [
            {"id": "client", "name": "Client Request", "role": "Incoming HTTP call carrying an API key", "kind": "input", "icon": "globe", "source_ids": [1]},
            {"id": "gateway", "name": "Edge Gateway", "role": "Extracts key and routes request to limiter", "kind": "process", "icon": "cpu", "source_ids": [1]},
            {"id": "bucket", "name": "Token Bucket", "role": "Tracks remaining burst tokens per key", "kind": "store", "icon": "database", "source_ids": [1]},
            {"id": "worker", "name": "Backend Worker", "role": "Executes business logic when token granted", "kind": "output", "icon": "gear", "source_ids": [1]},
            {"id": "reject", "name": "429 Retry Guard", "role": "Returns Retry-After header when empty", "kind": "control", "icon": "shield", "source_ids": [1]},
            {"id": "clock", "name": "Refill Ticker", "role": "Replenishes tokens at steady rate", "kind": "control", "icon": "loop", "source_ids": [1]},
        ],
        "links": [
            {"from": "client", "to": "gateway", "label": "sends request", "detail": "Client traffic reaches the edge entry point.", "kind": "causal", "source_ids": [1]},
            {"from": "gateway", "to": "bucket", "label": "checks quota", "detail": "Gateway atomically queries the key's token balance.", "kind": "causal", "source_ids": [1]},
            {"from": "bucket", "to": "worker", "label": "allows call", "condition": "tokens >= 1", "detail": "Consumes one token and forwards to the backend worker.", "kind": "causal", "source_ids": [1]},
            {"from": "bucket", "to": "reject", "label": "sheds burst", "condition": "tokens == 0", "detail": "When depleted, routes immediately to 429 response without loading workers.", "kind": "causal", "source_ids": [1]},
            {"from": "clock", "to": "bucket", "label": "refills tokens", "condition": "steady interval", "detail": "Steady token refill restores capacity up to the bucket ceiling.", "kind": "feedback", "source_ids": [1]},
            {"from": "reject", "to": "client", "label": "signals backoff", "condition": "Retry-After", "detail": "Backoff hints smooth retry storms before traffic hits the edge again.", "kind": "feedback", "source_ids": [1]},
            {"from": "clock", "to": "clock", "label": "resets tick", "condition": "every 1s", "detail": "Declared self-loop keeps the refill window synchronized.", "kind": "feedback", "self_loop": True, "source_ids": [1]},
        ],
        "recap": [
            "Checking quota at the edge keeps burst storms away from backend workers.",
            "Returning Retry-After closes a polite client backoff feedback loop.",
            "Steady token refill enforces average throughput while permitting brief bursts.",
        ],
    }

    cases = []
    for name, inp in (
        ("en-skilland-4-ratios", case_en_skilland),
        ("zh-engineering-charcoal-4-ratios", case_zh_engineering),
        ("en-branching-feedback-selfloop-midnight", case_branch_feedback),
    ):
        cases.append({
            "name": name,
            "input": inp,
            "output": assemble_chalkboard_mechanism(inp),
        })

    return {
        "mode": "M4-HTML-SVG",
        "step": STEP_NAME,
        "stepVersion": STEP_VERSION,
        "cases": cases,
    }
