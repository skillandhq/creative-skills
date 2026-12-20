"""Swiss Grid visual tokens, 3 single-accent talk palettes, strict single-accent guard,
stage safe-zone geometry, font checks and four-language phrases for PPT-136.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path

from skilland_pptx.fonts import FontLibrary, download_page
from skilland_pptx.i18n import key_for
from skilland_pptx.styles import Palette, Style, _roles, contrast_ratio

SKILL_DIR = Path(__file__).resolve().parents[1]
STYLE_FILE = SKILL_DIR / "assets" / "styles" / "presentation-reporting-swiss-grid-talk-deck.json"
TOKENS = json.loads(STYLE_FILE.read_text(encoding="utf-8"))

PALETTES = ("signal-red", "cobalt-dark", "warm-orange")
VARIANTS = ("A", "B", "C")
STAGE_SAFE_MODES = ("none", "subtitles", "ultrawide-21x9", "ultrawide-32x9")
PALETTE_LABELS = {k: v["label"] for k, v in TOKENS["palettes"].items()}
CJK_SANS_BY_LANG = dict(TOKENS["fonts"]["cjk_by_lang"])
LATIN_HEADING = TOKENS["fonts"]["latin_heading"]
LATIN_BODY = TOKENS["fonts"]["latin_body"]
STAGE_FLOORS = dict(TOKENS["stage_legibility_floors"])

NOTE_PHRASES = {
    "cover": {
        "en": "Opening slide: greet the room, introduce {speaker} and frame \"{title}\" cleanly.",
        "zh": "开场主标题页：向观众致意，介绍讲者 {speaker}，清晰点出本次主题「{title}」。",
        "ja": "表紙：聴衆へあいさつし、登壇者 {speaker} と本日のテーマ「{title}」を端的に紹介します。",
        "ko": "표지: 청중에게 인사하고 발표자 {speaker}와 오늘의 주제 '{title}'를 분명히 제시합니다.",
    },
    "agenda": {
        "en": "Agenda: preview the {n} sections ({items}) so the audience tracks the arc.",
        "zh": "议程索引：简要带过本次演讲的 {n} 个章节（{items}），建立清晰预期。",
        "ja": "アジェンダ：全{n}セクション（{items}）の流れを簡潔に案内します。",
        "ko": "발표 순서: 전체 {n}개 섹션({items})의 흐름을 간결히 안내합니다.",
    },
    "divider": {
        "en": "Section {i} of {t}: {title}. Pause two seconds so the back row reads the numeral and headline.",
        "zh": "第 {i} 部分（共 {t} 部分）：{title}。停顿两秒，让后排观众看清编号与大标题。",
        "ja": "セクション{i}/{t}：{title}。後列まで見出しが届くよう2秒間を置きます。",
        "ko": "섹션 {i}/{t}: {title}. 뒷좌석까지 제목이 읽히도록 2초간 호흡을 둡니다.",
    },
    "prompt": {
        "en": "Guiding question: {prompt}",
        "zh": "引导问题：{prompt}",
        "ja": "問いかけ：{prompt}",
        "ko": "핵심 질문: {prompt}",
    },
    "transition": {
        "en": "Progress beat: close section {prev} and step into section {i}: {title}.",
        "zh": "章节过渡：收束第 {prev} 部分，切入第 {i} 部分「{title}」。",
        "ja": "セクション移行：第{prev}部を終え、第{i}部「{title}」へ進みます。",
        "ko": "전환: 제{prev}부를 마무리하고 제{i}부 '{title}'로 이어 갑니다.",
    },
    "thesis": {
        "en": "Core thesis ({title}): deliver this single claim slowly; let the bold type carry the room.",
        "zh": "单一核心论点页（{title}）：放慢语速讲透这一句核心主张，让大字主导视觉焦点。",
        "ja": "コアメッセージ（{title}）：この一文をゆっくり言い切り、余韻を残します。",
        "ko": "핵심 논지({title}): 이 한 문장을 또박또박 전달하고 여백이 힘을 발휘하게 합니다.",
    },
    "speaker": {
        "en": "Speaker profile ({name}): establish credibility briefly and tie your background to this talk.",
        "zh": "讲者/嘉宾简介（{name}）：简短交代相关经历，自然引出下文观点。",
        "ja": "登壇者紹介（{name}）：今回のテーマにつながる経歴を簡潔に伝えます。",
        "ko": "연사 소개({name}): 발표 주제와 맞닿은 핵심 이력만 간결하게 전달합니다.",
    },
    "quote": {
        "en": "Key quote ({attribution}): read the quote verbatim, then pause three seconds.",
        "zh": "嘉宾金句页（{attribution}）：完整朗读引文，停顿三秒再展开点评。",
        "ja": "キー引用（{attribution}）：引用をそのまま読み上げ、3秒間を置きます。",
        "ko": "핵심 인용({attribution}): 인용문을 그대로 읽고 3초간 여운을 남깁니다.",
    },
    "compare": {
        "en": "Asymmetric comparison ({title}): contrast the left baseline with the highlighted focus column.",
        "zh": "不对称双栏对比（{title}）：先点出左侧现状，再聚焦右侧强调色标出的新方向。",
        "ja": "非対称2カラム比較（{title}）：左の従来像と右の強調された方向性を対比します。",
        "ko": "비대칭 2단 비교({title}): 왼쪽 기존 방식과 오른쪽 강조 방향을 선명히 대비합니다.",
    },
    "timeline": {
        "en": "Timeline ({title}): walk left to right across the {n} numbered milestones.",
        "zh": "时间轴（{title}）：从左到右依次串讲 {n} 个编号里程碑。",
        "ja": "タイムライン（{title}）：左から右へ{n}つの節目を順にたどります。",
        "ko": "타임라인({title}): 왼쪽에서 오른쪽으로 {n}개 마일스톤을 순서대로 짚습니다.",
    },
    "architecture": {
        "en": "Architecture ({title}): trace each numbered block in order to show how the pieces connect.",
        "zh": "系统架构页（{title}）：按编号顺序逐块讲清模块衔接关系。",
        "ja": "アーキテクチャ（{title}）：番号順にブロックのつながりを説明します。",
        "ko": "아키텍처({title}): 번호가 붙은 블록 순서대로 연결 구조를 설명합니다.",
    },
    "metrics": {
        "en": "Key milestones ({title}): anchor the talk with these verified numbers before moving on.",
        "zh": "关键数字页（{title}）：先念出核心大数字，再用一句说明讲清背后意义。",
        "ja": "主要マイルストーン（{title}）：大きな数字を先に示し、意味を一言で補足します。",
        "ko": "핵심 지표({title}): 큰 숫자를 먼저 짚고 한 문장으로 의미를 정리합니다.",
    },
    "closing": {
        "en": "Closing CTA: give the audience one concrete next step, point to the link/QR, and open Q&A.",
        "zh": "结尾号召行动：给出明确下一步，提示链接或二维码位置，感谢观众并进入问答。",
        "ja": "クロージング：具体的な次のアクションとURL/QRを示し、質疑応答へ移ります。",
        "ko": "마무리: 구체적인 다음 행동과 링크/QR을 안내하고 감사 인사와 함께 Q&A를 엽니다.",
    },
}


@dataclass(frozen=True)
class GridSpec:
    width: float
    height: float
    wide: bool
    cols: int
    gutter: float
    margin_x: float
    safe_mode: str
    pad_top: float
    pad_bottom: float
    pad_x: float
    show_guides: bool

    @property
    def left(self) -> float:
        return self.margin_x + self.pad_x

    @property
    def right(self) -> float:
        return self.width - self.margin_x - self.pad_x

    @property
    def content_w(self) -> float:
        return self.right - self.left

    @property
    def col_unit(self) -> float:
        return (self.content_w - (self.cols - 1) * self.gutter) / self.cols

    @property
    def header_y(self) -> float:
        return TOKENS["grid"]["header_y"] + self.pad_top

    @property
    def header_rule_y(self) -> float:
        return TOKENS["grid"]["header_rule_y"] + self.pad_top

    @property
    def footer_rule_y(self) -> float:
        return TOKENS["grid"]["footer_rule_y"] - self.pad_bottom

    @property
    def footer_y(self) -> float:
        return TOKENS["grid"]["footer_y"] - self.pad_bottom

    @property
    def body_top(self) -> float:
        return self.header_rule_y + 18.0

    @property
    def body_bottom(self) -> float:
        return self.footer_rule_y - 16.0

    @property
    def body_h(self) -> float:
        return self.body_bottom - self.body_top

    def col_x(self, start_col: int) -> float:
        """1-indexed column left edge (1..12)."""
        return self.left + (start_col - 1) * (self.col_unit + self.gutter)

    def col_w(self, span: int) -> float:
        """Width spanning `span` columns including internal gutters."""
        return span * self.col_unit + (span - 1) * self.gutter


def make_grid(width: float, height: float, wide: bool, safe_mode: str = "none") -> GridSpec:
    g = TOKENS["grid"]
    sm = TOKENS["stage_safe_modes"][safe_mode]
    return GridSpec(
        width=width,
        height=height,
        wide=wide,
        cols=int(g["columns"]),
        gutter=float(g["gutter_wide"] if wide else g["gutter_narrow"]),
        margin_x=float(g["margin_x_wide"] if wide else g["margin_x_narrow"]),
        safe_mode=safe_mode,
        pad_top=float(sm["pad_top"]),
        pad_bottom=float(sm["pad_bottom"]),
        pad_x=float(sm["pad_x"]),
        show_guides=bool(sm["show_guides"]),
    )


def lang_code(lang: str) -> str:
    return key_for(lang).split("-")[0]


def label(key: str, lang: str, **values) -> str:
    table = TOKENS["labels"][key]
    raw = table.get(lang_code(lang), table["en"])
    return raw.format(**values) if values else raw


def note_text(key: str, lang: str, **values) -> str:
    table = NOTE_PHRASES[key]
    raw = table.get(lang_code(lang), table["en"])
    return raw.format(**values) if values else raw


def mix_hex(a: str, b: str, t: float) -> str:
    pa = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    pb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(pa, pb))


def shade_for_text(accent: str, bg: str, dark: bool) -> str:
    """Keep single accent hue family while reaching >= 4.5:1 for small labels on bg."""
    if contrast_ratio(accent, bg) >= 4.5:
        return accent
    target = "FFFFFF" if dark else "0B0B0B"
    for step in range(1, 18):
        cand = mix_hex(accent, target, step / 20.0)
        if contrast_ratio(cand, bg) >= 4.5:
            return cand
    return target


def choose_layout(seed: int, palette_name: str, variant: str | None = None) -> dict:
    rng = random.Random(f"swiss-grid-talk:{palette_name}:{seed}")
    var = variant or VARIANTS[(seed - 1) % 3]
    return {
        "palette": palette_name,
        "variant": var,
        "seed": seed,
        "accent_block_divider": (var == "C"),
        "cover_split": {"A": "asymmetric-4-8", "B": "top-band-5-7", "C": "signal-rail-4-8"}[var],
        "grid_tick": rng.choice(["crosshair", "hairline"]),
    }


def validate_single_accent(brand_raw: dict) -> None:
    """Enforce the Swiss Grid rule: strictly one high-saturation accent color."""
    if not isinstance(brand_raw, dict):
        return
    forbidden_keys = ("secondary_accent", "accent2", "accent_2", "extra_accents", "secondary_color", "extra_colors")
    found = [k for k in forbidden_keys if brand_raw.get(k)]
    if found:
        raise ValueError(
            "Swiss Grid Talk Deck enforces strictly one accent color; remove multi-accent field(s): "
            + ", ".join(found)
            + "."
        )
    accents_list = brand_raw.get("accents")
    if isinstance(accents_list, list):
        uniq = {str(c).strip().lstrip("#").upper() for c in accents_list if str(c).strip()}
        if len(uniq) > 1:
            raise ValueError(
                f"Swiss Grid Talk Deck allows strictly 1 accent color, but brand.accents supplied {len(uniq)} distinct colors."
            )


def resolve_palette(palette_name: str, brand_accent: str | None = None) -> tuple[dict, str | None]:
    pal = dict(TOKENS["palettes"][palette_name])
    note = None
    if brand_accent:
        ratio = contrast_ratio(brand_accent, pal["paper"])
        if ratio < 3.0:
            direction = "lighter" if pal["dark"] else "darker"
            raise ValueError(
                f"brand.accent #{brand_accent} has contrast {ratio:.1f}:1 on {palette_name} canvas #{pal['paper']}; "
                f"stage legibility requires at least 3.0:1. Choose a {direction} single accent, switch palette, or omit brand.accent."
            )
        pal["accent"] = brand_accent
        pal["accent_text"] = shade_for_text(brand_accent, pal["paper"], bool(pal["dark"]))
        light_r = contrast_ratio("FFFFFF", brand_accent)
        dark_r = contrast_ratio("111111", brand_accent)
        if light_r >= 4.5 or dark_r >= 4.5:
            pal["accent_fill"] = brand_accent
            pal["on_accent"] = "FFFFFF" if light_r >= dark_r else "111111"
        else:
            pal["accent_fill"] = shade_for_text(brand_accent, "FFFFFF", False)
            pal["on_accent"] = "FFFFFF"
        note = (
            f"single accent #{brand_accent} ({ratio:.1f}:1 on #{pal['paper']}; "
            f"small-label tone #{pal['accent_text']}, contrast {contrast_ratio(pal['accent_text'], pal['paper']):.1f}:1)"
        )
    return pal, note


def cjk_sans_for(lang: str) -> str:
    if lang in CJK_SANS_BY_LANG:
        return CJK_SANS_BY_LANG[lang]
    prefix = lang_code(lang)
    for tag, fam in CJK_SANS_BY_LANG.items():
        if tag.split("-")[0] == prefix:
            return fam
    return ""


def build_theme_style(palette_name: str, pal: dict) -> Style:
    palette = Palette(
        background=pal["paper"],
        surface=pal["surface"],
        surface_alt=pal["surface"],
        text=pal["ink"],
        muted=pal["muted"],
        line=pal["hair"],
        accent=pal["accent"],
        accent2=pal["accent_text"],
        accent3=pal["ink"],
        accent4=pal["muted"],
        positive=pal["accent"],
        negative=pal["accent"],
        warning=pal["accent"],
        on_accent=pal["on_accent"],
        title=pal["ink"],
        dark=bool(pal["dark"]),
    )
    return Style(
        key=f"swiss-grid-{palette_name}",
        label=f"Swiss Grid Talk ({PALETTE_LABELS[palette_name]})",
        palette=palette,
        heading_family=LATIN_HEADING,
        body_family=LATIN_BODY,
        roles=_roles(palette, LATIN_HEADING, LATIN_BODY, "present"),
    )


def apply_swiss_cjk_fonts(deck, lang: str) -> None:
    """Keep East Asian typography strictly sans-serif (Noto Sans SC/JP/KR)."""
    deck.ctx.ea_fonts.update(CJK_SANS_BY_LANG)
    deck.ctx.default_ea = cjk_sans_for(lang) or "Noto Sans SC"


def required_fonts(lang: str) -> list[tuple[str, bool]]:
    pairs = [(LATIN_HEADING, False), (LATIN_HEADING, True)]
    cjk = cjk_sans_for(lang)
    if cjk:
        pairs += [(cjk, False), (cjk, True)]
    return pairs


def missing_swiss_fonts(lang: str, font_dirs=()) -> list[tuple[str, str]]:
    """Return (name, purpose) tuples for any missing sans-serif fonts in the target language."""
    lib = FontLibrary(tuple(font_dirs))
    seen: set[str] = set()
    missing: list[tuple[str, str]] = []
    for family, bold in required_fonts(lang):
        if family in seen:
            continue
        if lib.find(family, bold, render=True) is None:
            seen.add(family)
            page = download_page(family) or ""
            label_str = f"{family} font" + (f" ({page})" if page else "")
            missing.append(
                (
                    label_str,
                    "renders Swiss Grid sans-serif typography in PNG and PDF previews / 用于瑞士网格无衬线排版的 PNG/PDF 预览",
                )
            )
    return missing
