"""Paper Layout academic brief parser, sk_numbers exact metric verifier,
sequential Fig./Table numbering validator, GB/T 7714-2015 & APA 7th citation
formatter, and strict evidence-traceability / anti-fabrication guard for PPT-110.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
import re

import paper_text as PT
from sk_numbers import (
    Ledger,
    NumberError,
    Value,
    percent,
    plain,
    ratio,
    read_value,
    signed,
)

PLACEHOLDER_RE = re.compile(
    r"(?:\b(?:TBD|TODO|FIXME|PLACEHOLDER|LOREM\s+IPSUM|FAKE\s+REF|DUMMY\s+DATA|XXX)\b"
    r"|p\s*[<=>]\s*(?:tbd|todo|xxx|\?+)"
    r"|待补文献|编造数据|占位文献|假数据)",
    re.IGNORECASE,
)
IN_TEXT_CITE_RE = re.compile(r"\[(\d{1,3}(?:\s*,\s*\d{1,3})*)\]")
FIG_REF_RE = re.compile(
    r"(?:Fig(?:ure)?\.?\s*(S?)(\d+)|附图\s*(\d+)|图\s*(\d+)|補足図\s*(\d+)|図\s*(\d+)|보충\s*그림\s*(\d+)|그림\s*(\d+))",
    re.IGNORECASE,
)
TBL_REF_RE = re.compile(
    r"(?:Table\s*(S?)(\d+)|附表\s*(\d+)|表\s*(\d+)|補足表\s*(\d+)|보충\s*표\s*(\d+)|표\s*(\d+))",
    re.IGNORECASE,
)
SEC_REF_RE = re.compile(
    r"(?:Sec(?:tion)?\.?\s*\d+(?:\.\d+)*|§\s*\d+(?:\.\d+)*|Ch(?:apter)?\.?\s*\d+|Appendix\s+[A-Z0-9]+"
    r"|第\s*[0-9一二三四五六七八九十]+(?:\.\d+)*\s*[章节]|附录\s*[A-Z0-9]+|第\s*\d+\s*章|\d+\.\d+\s*節|\d+장|\d+\.\d+절)",
    re.IGNORECASE,
)


class BriefError(ValueError):
    """Actionable brief validation, arithmetic mismatch, numbering, or evidence-link error."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _clean_str(val, field_name: str, *, required: bool = False) -> str:
    if val is None:
        if required:
            raise BriefError("missing_field", f"{field_name}: required text is missing.")
        return ""
    if isinstance(val, bool) or not isinstance(val, (str, int, float)):
        raise BriefError("invalid_type", f"{field_name}: expected text.")
    text = str(val).strip()
    if required and not text:
        raise BriefError("missing_field", f"{field_name}: required text cannot be blank.")
    return text


def _clean_list(val, field_name: str, *, required: bool = False) -> list[str]:
    if val is None:
        if required:
            raise BriefError("missing_field", f"{field_name}: supply at least one item.")
        return []
    if isinstance(val, str):
        items = [val.strip()] if val.strip() else []
    elif isinstance(val, list):
        items = []
        for idx, item in enumerate(val, 1):
            txt = _clean_str(item, f"{field_name}[{idx}]")
            if txt:
                items.append(txt)
    else:
        raise BriefError("invalid_type", f"{field_name}: expected a list of short strings.")
    if required and not items:
        raise BriefError("missing_field", f"{field_name}: supply at least one non-empty item.")
    return items


def _check_no_fabrication(text: str, where: str) -> None:
    if text and PLACEHOLDER_RE.search(text):
        raise BriefError(
            "unverified_content",
            f"{where}: contains unverified placeholder or fabricated marker ({text[:80]!r}). "
            "Supply verified data from your research material or remove the unverified claim.",
        )


def _short_running_title(title: str, explicit: str, lang: str) -> str:
    if explicit:
        return explicit
    limit = 22 if lang in ("zh", "ja", "ko") else 46
    if len(title) <= limit:
        return title
    cut = title[:limit].rstrip(" ,.;:·-")
    return cut + "…"


@dataclass
class PaperInfo:
    title: str
    subtitle: str
    running_title: str
    venue: str
    degree: str
    author: str
    student_id: str
    advisor: str
    department: str
    major: str
    institution: str
    lab: str
    date: str
    committee: str
    contact: str
    abstract: str
    keywords: list[str]
    chinese_degree_cover: bool
    citation_style: str
    target_duration_min: int
    logo_path: str
    logo_authorized: bool
    tbc: list[str] = field(default_factory=list)


@dataclass
class OutlineItem:
    title: str
    minutes: int | None
    section: str = ""


@dataclass
class ResearchQuestion:
    id: str
    question: str
    section: str = ""


@dataclass
class MethodPillar:
    heading: str
    items: list[str]
    section: str = ""


@dataclass
class MetricResult:
    index: int
    name: str
    value: Value
    baseline: Value
    unit: str
    prefix: str
    higher_is_better: bool
    rate: bool
    decimals: int
    p_value: str
    evidence_ref: str
    delta: Decimal | None
    rel_pct: Decimal | None
    tone: str
    value_shown: str
    baseline_shown: str
    delta_shown: str
    rel_shown: str


@dataclass
class TableData:
    key: str  # canonical key e.g. "T1" or "TS1"
    number: int
    supplementary: bool
    title: str
    columns: list[str]
    rows: list[list[str]]
    highlight_rows: list[int]
    section: str
    footnote: str
    notes: str = ""


@dataclass
class FigureData:
    key: str  # canonical key e.g. "F1" or "FS1"
    number: int
    supplementary: bool
    kind: str  # "bar_chart" | "image"
    title: str
    caption: str
    section: str
    unit: str = ""
    series: list[str] = field(default_factory=list)
    items: list[dict] = field(default_factory=list)
    highlight: int | None = None
    image_path: str = ""
    image_alt: str = ""
    takeaways: list[str] = field(default_factory=list)
    notes: str = ""


@dataclass
class FindingItem:
    id: str
    claim: str
    evidence_refs: list[str]
    resolved_keys: list[str]
    metric_summary: str = ""
    section: str = ""


@dataclass
class ReferenceItem:
    id: int
    authors: list[str]
    year: str
    title: str
    venue: str
    doc_type: str
    volume: str
    issue: str
    pages: str
    doi: str
    formatted: str


@dataclass
class BackupItem:
    code: str  # B1, B2, ...
    kind: str  # qa | table | figure | bullets
    title: str
    question: str = ""
    answer: list[str] = field(default_factory=list)
    evidence_refs: list[str] = field(default_factory=list)
    table: TableData | None = None
    figure: FigureData | None = None
    items: list[str] = field(default_factory=list)
    notes: str = ""


@dataclass
class PaperModel:
    info: PaperInfo
    outline: list[OutlineItem]
    motivation: list[str]
    research_questions: list[ResearchQuestion]
    background_margin_note: str
    background_notes: str
    method_pillars: list[MethodPillar]
    method_margin_note: str
    setup_table: TableData | None
    method_notes: str
    metrics: list[MetricResult]
    results_margin_note: str
    results_notes: str
    tables: list[TableData]
    figures: list[FigureData]
    findings: list[FindingItem]
    findings_notes: str
    limitations: list[str]
    future_work: list[str]
    discussion_notes: str
    references: list[ReferenceItem]
    backups: list[BackupItem]
    ledger: Ledger
    verified_statements: list[dict]
    cited_ref_ids: set[int]
    tbc: list[str]


def format_reference(ref: dict, ref_id: int, style: str) -> ReferenceItem:
    authors_raw = ref.get("authors")
    if isinstance(authors_raw, str):
        authors = [a.strip() for a in re.split(r"[;；]", authors_raw) if a.strip()]
    elif isinstance(authors_raw, list):
        authors = [_clean_str(a, f"references[{ref_id}].authors") for a in authors_raw if str(a).strip()]
    else:
        authors = []
    if not authors:
        raise BriefError("incomplete_reference", f"references[{ref_id}]: authors is required; do not invent incomplete citations.")
    year = _clean_str(ref.get("year"), f"references[{ref_id}].year", required=True)
    if not re.match(r"^(19|20)\d{2}[a-z]?$", year):
        raise BriefError("incomplete_reference", f"references[{ref_id}]: year must be a valid 4-digit year (got {year!r}).")
    title = _clean_str(ref.get("title"), f"references[{ref_id}].title", required=True)
    venue = _clean_str(ref.get("venue"), f"references[{ref_id}].venue", required=True)
    doc_type = _clean_str(ref.get("doc_type") or "J", f"references[{ref_id}].doc_type").upper()
    if doc_type not in {"J", "C", "M", "D", "R", "S", "P", "EB"}:
        doc_type = "J"
    volume = _clean_str(ref.get("volume"), f"references[{ref_id}].volume")
    issue = _clean_str(ref.get("issue"), f"references[{ref_id}].issue")
    pages = _clean_str(ref.get("pages"), f"references[{ref_id}].pages")
    doi = _clean_str(ref.get("doi"), f"references[{ref_id}].doi")

    for piece, pname in ((", ".join(authors), "authors"), (title, "title"), (venue, "venue")):
        _check_no_fabrication(piece, f"references[{ref_id}].{pname}")

    if style == "gbt7714":
        auth_str = ", ".join(authors[:3]) + (", et al." if len(authors) > 3 else "")
        vol_issue = f"{volume}({issue})" if volume and issue else (volume or (f"({issue})" if issue else ""))
        tail = f"{venue}, {year}"
        if vol_issue:
            tail += f", {vol_issue}"
        if pages:
            tail += f": {pages}"
        if doi:
            tail += f". DOI: {doi}"
        formatted = f"[{ref_id}] {auth_str}. {title}[{doc_type}]. {tail}."
    else:
        if len(authors) == 1:
            auth_str = authors[0]
        elif len(authors) == 2:
            auth_str = f"{authors[0]} & {authors[1]}"
        elif len(authors) <= 3:
            auth_str = ", ".join(authors[:-1]) + f", & {authors[-1]}"
        else:
            auth_str = f"{authors[0]} et al."
        vol_issue = f"{volume}({issue})" if volume and issue else volume
        tail = venue
        if vol_issue:
            tail += f", {vol_issue}"
        if pages:
            tail += f", {pages}"
        if doi:
            tail += f". DOI: {doi}"
        formatted = f"[{ref_id}] {auth_str} ({year}). {title}. {tail}."

    return ReferenceItem(
        id=ref_id,
        authors=authors,
        year=year,
        title=title,
        venue=venue,
        doc_type=doc_type,
        volume=volume,
        issue=issue,
        pages=pages,
        doi=doi,
        formatted=formatted,
    )


def _extract_ref_tokens(ref_text: str) -> tuple[list[str], list[int]]:
    keys: list[str] = []
    cites: list[int] = []

    for m in FIG_REF_RE.finditer(ref_text):
        if m.group(2):
            sup = bool(m.group(1))
            num = int(m.group(2))
        elif m.group(3) or m.group(5) or m.group(7):
            sup = True
            num = int(m.group(3) or m.group(5) or m.group(7))
        else:
            sup = False
            num = int(m.group(4) or m.group(6) or m.group(8))
        keys.append(f"FS{num}" if sup else f"F{num}")

    for m in TBL_REF_RE.finditer(ref_text):
        if m.group(2):
            sup = bool(m.group(1))
            num = int(m.group(2))
        elif m.group(3) or m.group(5) or m.group(6):
            sup = True
            num = int(m.group(3) or m.group(5) or m.group(6))
        else:
            sup = False
            num = int(m.group(4) or m.group(7))
        keys.append(f"TS{num}" if sup else f"T{num}")

    for m in IN_TEXT_CITE_RE.finditer(ref_text):
        for part in m.group(1).split(","):
            cid = int(part.strip())
            cites.append(cid)
            keys.append(f"R{cid}")

    if SEC_REF_RE.search(ref_text):
        keys.append("SEC")

    return keys, cites


def _validate_sequence(items: list, kind_label: str, *, supplementary: bool) -> None:
    if not items:
        return
    nums = [it.number for it in items]
    seen = set()
    for n in nums:
        if n < 1:
            raise BriefError("numbering_invalid", f"{kind_label}: number must be >= 1 (got {n}).")
        if n in seen:
            prefix = "S" if supplementary else ""
            raise BriefError(
                "numbering_duplicate",
                f"{kind_label}: duplicate number {prefix}{n}. Each figure/table must have a unique sequential number.",
            )
        seen.add(n)
    expected = list(range(1, len(nums) + 1))
    if sorted(nums) != expected:
        prefix = "S" if supplementary else ""
        missing = sorted(set(expected) - seen)
        raise BriefError(
            "numbering_gap",
            f"{kind_label}: numbering is not sequential ({[prefix + str(x) for x in nums]}). "
            f"Missing {prefix}{missing[0] if missing else '?'}; fix numbering in the brief.",
        )


def _parse_table(raw: dict, idx: int, *, supplementary: bool, ledger: Ledger, verified: list[dict],
                 auto_num: int) -> TableData:
    where = f"backup_table[{idx}]" if supplementary else f"tables[{idx}]"
    if not isinstance(raw, dict):
        raise BriefError("invalid_type", f"{where}: expected a JSON object.")
    num_raw = raw.get("number")
    if num_raw is None:
        num = auto_num
    elif isinstance(num_raw, bool) or not isinstance(num_raw, int):
        raise BriefError("invalid_type", f"{where}.number: expected a positive integer.")
    else:
        num = num_raw
    title = _clean_str(raw.get("title") or raw.get("caption"), f"{where}.title", required=True)
    _check_no_fabrication(title, f"{where}.title")
    columns = _clean_list(raw.get("columns"), f"{where}.columns", required=True)
    if len(columns) < 2:
        raise BriefError("invalid_table", f"{where}: table needs at least 2 columns.")
    rows_raw = raw.get("rows")
    if not isinstance(rows_raw, list) or not rows_raw:
        raise BriefError("invalid_table", f"{where}.rows: supply at least one data row.")
    rows: list[list[str]] = []
    for ri, row in enumerate(rows_raw, 1):
        if not isinstance(row, list) or len(row) != len(columns):
            raise BriefError("invalid_table", f"{where}.rows[{ri}]: expected {len(columns)} cells to match columns.")
        clean_row = []
        for ci, cell in enumerate(row, 1):
            txt = "" if cell is None else str(cell).strip()
            _check_no_fabrication(txt, f"{where}.rows[{ri}][{ci}]")
            clean_row.append(txt)
        rows.append(clean_row)
    hi_raw = raw.get("highlight_rows") or []
    highlight_rows = [int(r) for r in hi_raw if isinstance(r, int) and 0 <= r < len(rows)]
    section = _clean_str(raw.get("section"), f"{where}.section")
    footnote = _clean_str(raw.get("footnote"), f"{where}.footnote")
    _check_no_fabrication(footnote, f"{where}.footnote")
    notes = _clean_str(raw.get("notes"), f"{where}.notes")

    for ci_idx, check_item in enumerate(raw.get("stated_totals") or [], 1):
        if not isinstance(check_item, dict):
            raise BriefError("invalid_type", f"{where}.stated_totals[{ci_idx}]: expected an object.")
        col_i = check_item.get("column")
        if not isinstance(col_i, int) or not 0 <= col_i < len(columns):
            raise BriefError("invalid_type", f"{where}.stated_totals[{ci_idx}].column: out of range.")
        row_indices = check_item.get("rows")
        if row_indices is None:
            row_indices = list(range(len(rows)))
        vals = []
        places = int(check_item.get("decimals", 0))
        for r_i in row_indices:
            if not isinstance(r_i, int) or not 0 <= r_i < len(rows):
                raise BriefError("invalid_type", f"{where}.stated_totals[{ci_idx}].rows: index {r_i} out of range.")
            cell_v = read_value(rows[r_i][col_i], f"{where}.rows[{r_i + 1}][{col_i + 1}]")
            if not cell_v.is_number:
                raise BriefError("not_a_number", f"{where}.rows[{r_i + 1}][{col_i + 1}]: cannot sum non-numeric cell {rows[r_i][col_i]!r}.")
            vals.append(cell_v.dec)
            places = max(places, cell_v.places)
        stated_v = read_value(check_item.get("stated"), f"{where}.stated_totals[{ci_idx}].stated")
        if not stated_v.is_number:
            raise BriefError("not_a_number", f"{where}.stated_totals[{ci_idx}].stated: must be numeric.")
        computed = sum(vals, Decimal(0))
        unit = _clean_str(check_item.get("unit"), f"{where}.stated_totals[{ci_idx}].unit")
        label = check_item.get("label") or f"{where} ({columns[col_i]}) total"
        try:
            ledger.check(label, computed, stated_v.dec, places, unit)
        except NumberError as exc:
            raise BriefError("number_mismatch", str(exc)) from None
        verified.append({"where": label, "computed": str(computed), "stated": str(stated_v.dec), "status": "matched"})

    key = f"TS{num}" if supplementary else f"T{num}"
    return TableData(
        key=key,
        number=num,
        supplementary=supplementary,
        title=title,
        columns=columns,
        rows=rows,
        highlight_rows=highlight_rows,
        section=section,
        footnote=footnote,
        notes=notes,
    )


def _parse_figure(raw: dict, idx: int, *, supplementary: bool, auto_num: int, brief_dir: Path | None) -> FigureData:
    where = f"backup_figure[{idx}]" if supplementary else f"figures[{idx}]"
    if not isinstance(raw, dict):
        raise BriefError("invalid_type", f"{where}: expected a JSON object.")
    num_raw = raw.get("number")
    if num_raw is None:
        num = auto_num
    elif isinstance(num_raw, bool) or not isinstance(num_raw, int):
        raise BriefError("invalid_type", f"{where}.number: expected a positive integer.")
    else:
        num = num_raw
    kind = _clean_str(raw.get("kind") or ("image" if raw.get("image_path") else "bar_chart"), f"{where}.kind")
    if kind not in ("bar_chart", "image"):
        raise BriefError("invalid_figure", f"{where}.kind: use 'bar_chart' or 'image'.")
    title = _clean_str(raw.get("title"), f"{where}.title", required=True)
    caption = _clean_str(raw.get("caption") or title, f"{where}.caption")
    section = _clean_str(raw.get("section"), f"{where}.section")
    notes = _clean_str(raw.get("notes"), f"{where}.notes")
    _check_no_fabrication(title, f"{where}.title")
    _check_no_fabrication(caption, f"{where}.caption")

    unit = _clean_str(raw.get("unit"), f"{where}.unit")
    series = _clean_list(raw.get("series"), f"{where}.series")
    items: list[dict] = []
    highlight = raw.get("highlight")
    image_path = ""
    image_alt = ""
    takeaways = _clean_list(raw.get("takeaways"), f"{where}.takeaways")
    for ti, tk in enumerate(takeaways, 1):
        _check_no_fabrication(tk, f"{where}.takeaways[{ti}]")

    if kind == "bar_chart":
        raw_items = raw.get("items")
        if not isinstance(raw_items, list) or not raw_items:
            raise BriefError("invalid_figure", f"{where}.items: bar_chart requires 1-10 data items.")
        if len(raw_items) > 10:
            raise BriefError("invalid_figure", f"{where}.items: at most 10 bars fit on one slide; split or use a table.")
        for bi, it in enumerate(raw_items, 1):
            if not isinstance(it, dict):
                raise BriefError("invalid_figure", f"{where}.items[{bi}]: expected an object.")
            lbl = _clean_str(it.get("label"), f"{where}.items[{bi}].label", required=True)
            _check_no_fabrication(lbl, f"{where}.items[{bi}].label")
            if series and len(series) == 2:
                vals = it.get("values")
                if not isinstance(vals, list) or len(vals) != 2:
                    raise BriefError("invalid_figure", f"{where}.items[{bi}].values: two series require two numbers.")
                parsed_vals = []
                for vi, v in enumerate(vals, 1):
                    rv = read_value(v, f"{where}.items[{bi}].values[{vi}]")
                    if not rv.is_number:
                        raise BriefError("not_a_number", f"{where}.items[{bi}].values[{vi}]: must be numeric.")
                    parsed_vals.append(float(rv.dec))
                disp = it.get("display")
                items.append({"label": lbl, "values": parsed_vals, "display": disp})
            else:
                rv = read_value(it.get("value"), f"{where}.items[{bi}].value")
                if not rv.is_number:
                    raise BriefError("not_a_number", f"{where}.items[{bi}].value: must be numeric.")
                disp = it.get("display")
                items.append({"label": lbl, "value": float(rv.dec), "display": disp})
    else:
        raw_path = _clean_str(raw.get("image_path"), f"{where}.image_path", required=True)
        cand = Path(raw_path)
        if not cand.is_absolute() and brief_dir is not None:
            cand = (brief_dir / cand).resolve()
        if not cand.is_file():
            raise BriefError("missing_image", f"{where}.image_path: image file not found ({raw_path}).")
        if cand.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            raise BriefError("invalid_image", f"{where}.image_path: only PNG and JPEG images are supported.")
        image_path = str(cand)
        image_alt = _clean_str(raw.get("alt") or caption, f"{where}.alt")

    key = f"FS{num}" if supplementary else f"F{num}"
    return FigureData(
        key=key,
        number=num,
        supplementary=supplementary,
        kind=kind,
        title=title,
        caption=caption,
        section=section,
        unit=unit,
        series=series,
        items=items,
        highlight=highlight if isinstance(highlight, int) else None,
        image_path=image_path,
        image_alt=image_alt,
        takeaways=takeaways,
        notes=notes,
    )


def parse_paper_brief(brief: dict, profile: dict, lang: str, citation_style: str,
                      *, brief_dir: Path | None = None) -> PaperModel:
    if not isinstance(brief, dict):
        raise BriefError("invalid_brief", "The brief must be a JSON object.")

    ledger = Ledger()
    verified: list[dict] = []
    tbc: list[str] = []

    def field_str(name: str, fallback_profile_key: str | None = None) -> str:
        val = brief.get(name)
        if val is None and fallback_profile_key:
            val = profile.get(fallback_profile_key)
        return _clean_str(val, name)

    title = _clean_str(brief.get("title"), "title", required=True)
    _check_no_fabrication(title, "title")
    subtitle = field_str("subtitle")
    _check_no_fabrication(subtitle, "subtitle")
    running_title = _short_running_title(title, field_str("running_title"), lang)
    venue = field_str("venue", "venue")
    degree = field_str("degree", "degree")
    author = field_str("author", "author") or field_str("candidate", "author")
    student_id = field_str("student_id")
    advisor = field_str("advisor", "advisor")
    department = field_str("department", "department")
    major = field_str("major", "major")
    institution = field_str("institution", "institution")
    lab = field_str("lab", "lab")
    date = field_str("date")
    committee = field_str("committee")
    contact = field_str("contact", "contact")

    abstract_raw = brief.get("abstract")
    if isinstance(abstract_raw, list):
        abstract = " ".join(_clean_list(abstract_raw, "abstract"))
    else:
        abstract = _clean_str(abstract_raw, "abstract")
    _check_no_fabrication(abstract, "abstract")

    keywords = _clean_list(brief.get("keywords"), "keywords")
    for ki, kw in enumerate(keywords, 1):
        _check_no_fabrication(kw, f"keywords[{ki}]")

    if not author:
        author = PT.tbc(lang, "author")
        tbc.append("author / presenter name missing")
    if not institution:
        institution = PT.tbc(lang, "institution")
        tbc.append("institution / affiliation missing")
    if not date:
        date = PT.tbc(lang, "date")
        tbc.append("report date missing")

    chinese_degree_cover = brief.get("chinese_degree_cover")
    if chinese_degree_cover is None:
        chinese_degree_cover = (lang == "zh")
    elif not isinstance(chinese_degree_cover, bool):
        raise BriefError("invalid_type", "chinese_degree_cover: use true or false.")

    if chinese_degree_cover:
        if not advisor:
            advisor = PT.tbc(lang, "advisor")
            tbc.append("advisor name missing (recommended for Chinese academic/degree cover)")
        if not (department or major):
            department = PT.tbc(lang, "department")
            tbc.append("department / major missing (recommended for Chinese academic/degree cover)")

    dur_raw = brief.get("target_duration_min", 15)
    if isinstance(dur_raw, bool) or not isinstance(dur_raw, int) or not 3 <= dur_raw <= 120:
        raise BriefError("invalid_type", "target_duration_min: use a whole number from 3 to 120.")

    logo_path = ""
    logo_auth = bool(brief.get("logo_authorized", profile.get("logo_authorized", False)))
    raw_logo = brief.get("logo_file") or brief.get("logo") or profile.get("logo_path")
    if raw_logo:
        cand_logo = Path(str(raw_logo))
        if not cand_logo.is_absolute() and brief_dir is not None:
            cand_logo = (brief_dir / cand_logo).resolve()
        if not logo_auth:
            tbc.append("institution logo omitted because logo_authorized is not true")
        elif cand_logo.is_file() and cand_logo.suffix.lower() in {".png", ".jpg", ".jpeg"}:
            logo_path = str(cand_logo)
        else:
            tbc.append(f"institution logo file not found or unsupported format ({raw_logo})")

    info = PaperInfo(
        title=title,
        subtitle=subtitle,
        running_title=running_title,
        venue=venue,
        degree=degree,
        author=author,
        student_id=student_id,
        advisor=advisor,
        department=department,
        major=major,
        institution=institution,
        lab=lab,
        date=date,
        committee=committee,
        contact=contact,
        abstract=abstract,
        keywords=keywords,
        chinese_degree_cover=chinese_degree_cover,
        citation_style=citation_style,
        target_duration_min=dur_raw,
        logo_path=logo_path,
        logo_authorized=logo_auth,
        tbc=list(tbc),
    )

    # Outline
    outline: list[OutlineItem] = []
    for oi, oitem in enumerate(brief.get("outline") or [], 1):
        if isinstance(oitem, str):
            outline.append(OutlineItem(title=oitem.strip(), minutes=None))
        elif isinstance(oitem, dict):
            otitle = _clean_str(oitem.get("title"), f"outline[{oi}].title", required=True)
            mins = oitem.get("minutes")
            if mins is not None and (isinstance(mins, bool) or not isinstance(mins, int) or mins < 1):
                raise BriefError("invalid_type", f"outline[{oi}].minutes: use a positive whole number.")
            osec = _clean_str(oitem.get("section"), f"outline[{oi}].section")
            outline.append(OutlineItem(title=otitle, minutes=mins, section=osec))
        else:
            raise BriefError("invalid_type", f"outline[{oi}]: expected text or object.")

    # Background / Introduction & Research Questions
    bg = brief.get("background") or brief.get("introduction")
    if not isinstance(bg, dict):
        raise BriefError("missing_field", "background: supply a JSON object with motivation and research_questions.")
    motivation = _clean_list(bg.get("motivation") or bg.get("abstract_points"), "background.motivation", required=True)
    for mi, mtxt in enumerate(motivation, 1):
        _check_no_fabrication(mtxt, f"background.motivation[{mi}]")
    rqs: list[ResearchQuestion] = []
    for ri, rq in enumerate(bg.get("research_questions") or [], 1):
        if isinstance(rq, str) and rq.strip():
            _check_no_fabrication(rq, f"background.research_questions[{ri}]")
            rqs.append(ResearchQuestion(id=f"RQ{ri}", question=rq.strip()))
        elif isinstance(rq, dict):
            rq_id = _clean_str(rq.get("id") or f"RQ{ri}", f"background.research_questions[{ri}].id")
            rq_q = _clean_str(rq.get("question") or rq.get("text"), f"background.research_questions[{ri}].question", required=True)
            rq_sec = _clean_str(rq.get("section"), f"background.research_questions[{ri}].section")
            _check_no_fabrication(rq_q, f"background.research_questions[{ri}].question")
            rqs.append(ResearchQuestion(id=rq_id, question=rq_q, section=rq_sec))
        else:
            raise BriefError("invalid_type", f"background.research_questions[{ri}]: expected text or object.")
    if not rqs:
        raise BriefError("missing_field", "background.research_questions: supply at least one research question or objective.")
    background_margin_note = _clean_str(bg.get("margin_note"), "background.margin_note")
    _check_no_fabrication(background_margin_note, "background.margin_note")
    background_notes = _clean_str(bg.get("notes"), "background.notes")

    # Methodology
    meth = brief.get("methodology")
    if not isinstance(meth, dict):
        raise BriefError("missing_field", "methodology: supply a JSON object with pillars or steps.")
    pillars: list[MethodPillar] = []
    raw_pillars = meth.get("pillars") or meth.get("steps") or []
    if not isinstance(raw_pillars, list) or not 1 <= len(raw_pillars) <= 3:
        raise BriefError("invalid_methodology", "methodology.pillars: supply 1 to 3 methodology pillars.")
    for pi, pil in enumerate(raw_pillars, 1):
        if not isinstance(pil, dict):
            raise BriefError("invalid_type", f"methodology.pillars[{pi}]: expected an object with heading and items.")
        ph = _clean_str(pil.get("heading"), f"methodology.pillars[{pi}].heading", required=True)
        pitems = _clean_list(pil.get("items"), f"methodology.pillars[{pi}].items", required=True)
        psec = _clean_str(pil.get("section"), f"methodology.pillars[{pi}].section")
        _check_no_fabrication(ph, f"methodology.pillars[{pi}].heading")
        for ii, itxt in enumerate(pitems, 1):
            _check_no_fabrication(itxt, f"methodology.pillars[{pi}].items[{ii}]")
        pillars.append(MethodPillar(heading=ph, items=pitems, section=psec))
    method_margin_note = _clean_str(meth.get("margin_note"), "methodology.margin_note")
    _check_no_fabrication(method_margin_note, "methodology.margin_note")
    method_notes = _clean_str(meth.get("notes"), "methodology.notes")

    # Tables (optional setup table + main tables)
    tables: list[TableData] = []
    setup_table: TableData | None = None
    setup_rows = meth.get("setup_rows")
    if setup_rows:
        setup_raw = {
            "number": meth.get("setup_table_number"),
            "title": meth.get("setup_table_title") or PT.t("setup_heading", lang),
            "columns": [PT.t("col_setup_item", lang), PT.t("col_setup_detail", lang)],
            "rows": setup_rows,
            "section": _clean_str(meth.get("setup_section"), "methodology.setup_section"),
            "footnote": _clean_str(meth.get("setup_footnote"), "methodology.setup_footnote"),
        }
        setup_table = _parse_table(setup_raw, 0, supplementary=False, ledger=ledger, verified=verified, auto_num=1)
        tables.append(setup_table)

    for ti, traw in enumerate(brief.get("tables") or [], 1):
        auto_n = len(tables) + 1
        tables.append(_parse_table(traw, ti, supplementary=False, ledger=ledger, verified=verified, auto_num=auto_n))
    _validate_sequence(tables, "Main tables", supplementary=False)

    # Figures (main)
    figures: list[FigureData] = []
    for fi, fraw in enumerate(brief.get("figures") or [], 1):
        figures.append(_parse_figure(fraw, fi, supplementary=False, auto_num=fi, brief_dir=brief_dir))
    _validate_sequence(figures, "Main figures", supplementary=False)

    # Quantitative Results Metrics
    results_block = brief.get("results") or {}
    if not isinstance(results_block, dict):
        raise BriefError("invalid_type", "results: expected a JSON object.")
    raw_metrics = results_block.get("metrics") or brief.get("metrics") or []
    metrics: list[MetricResult] = []
    for mi, mraw in enumerate(raw_metrics, 1):
        if not isinstance(mraw, dict):
            raise BriefError("invalid_type", f"results.metrics[{mi}]: expected an object.")
        mname = _clean_str(mraw.get("name"), f"results.metrics[{mi}].name", required=True)
        _check_no_fabrication(mname, f"results.metrics[{mi}].name")
        ev_ref = _clean_str(mraw.get("evidence_ref"), f"results.metrics[{mi}].evidence_ref", required=True)
        _check_no_fabrication(ev_ref, f"results.metrics[{mi}].evidence_ref")
        val = read_value(mraw.get("value"), f"results.metrics[{mi}].value")
        if not val.is_number:
            raise BriefError("not_a_number", f"results.metrics[{mi}].value: supply a verified number from the paper.")
        base = read_value(mraw.get("baseline"), f"results.metrics[{mi}].baseline")
        if mraw.get("baseline") is not None and not base.is_number:
            raise BriefError("not_a_number", f"results.metrics[{mi}].baseline: must be numeric.")
        unit = _clean_str(mraw.get("unit"), f"results.metrics[{mi}].unit")
        prefix = _clean_str(mraw.get("prefix"), f"results.metrics[{mi}].prefix")
        higher = bool(mraw.get("higher_is_better", True))
        is_rate = bool(mraw.get("rate", unit == "%"))
        dec_raw = mraw.get("decimals")
        if dec_raw is None:
            decimals = max(val.places, base.places if base.is_number else 0)
        elif isinstance(dec_raw, bool) or not isinstance(dec_raw, int) or not 0 <= dec_raw <= 4:
            raise BriefError("invalid_type", f"results.metrics[{mi}].decimals: use 0 to 4.")
        else:
            decimals = dec_raw
        p_val = _clean_str(mraw.get("p_value"), f"results.metrics[{mi}].p_value")
        _check_no_fabrication(p_val, f"results.metrics[{mi}].p_value")

        val_shown = plain(val.dec, decimals, prefix=prefix, suffix=unit, grouping=(not is_rate and unit != "%"))
        base_shown = ""
        delta = None
        rel_pct = None
        delta_shown = ""
        rel_shown = ""
        tone = "neutral"

        if base.is_number:
            base_shown = plain(base.dec, decimals, prefix=prefix, suffix=unit, grouping=(not is_rate and unit != "%"))
            delta = val.dec - base.dec
            if mraw.get("stated_delta") is not None:
                st_d = read_value(mraw.get("stated_delta"), f"results.metrics[{mi}].stated_delta")
                if not st_d.is_number:
                    raise BriefError("not_a_number", f"results.metrics[{mi}].stated_delta: must be numeric.")
                try:
                    ledger.check(f"{mname} delta", delta, st_d.dec, decimals, unit)
                except NumberError as exc:
                    raise BriefError("number_mismatch", str(exc)) from None
                verified.append({"where": f"{mname} delta", "computed": str(delta), "stated": str(st_d.dec), "status": "matched"})
            if is_rate:
                delta_unit = " " + PT.t("delta_pp", lang)
            elif not unit:
                delta_unit = ""
            elif unit.startswith(("°", "%")):
                delta_unit = unit
            else:
                delta_unit = f" {unit}"
            delta_shown = signed(delta, decimals, prefix=prefix, suffix=delta_unit)
            ledger.add(delta_shown, delta, f"{val.dec} - {base.dec}", subject=f"{mname} delta")

            if not is_rate and base.dec != 0:
                rel_r = ratio(delta, abs(base.dec))
                if rel_r is not None:
                    rel_pct = rel_r * Decimal(100)
                    if mraw.get("stated_rel_pct") is not None:
                        st_r = read_value(mraw.get("stated_rel_pct"), f"results.metrics[{mi}].stated_rel_pct")
                        if not st_r.is_number:
                            raise BriefError("not_a_number", f"results.metrics[{mi}].stated_rel_pct: must be numeric.")
                        try:
                            ledger.check(f"{mname} relative %", rel_pct, st_r.dec, 1, "%")
                        except NumberError as exc:
                            raise BriefError("number_mismatch", str(exc)) from None
                        verified.append({"where": f"{mname} relative %", "computed": str(rel_pct), "stated": str(st_r.dec), "status": "matched"})
                    rel_shown = percent(rel_r, 1, sign=True)
                    ledger.add(rel_shown, rel_pct, f"({val.dec} - {base.dec}) / |{base.dec}| * 100", subject=f"{mname} rel%")

            if delta > 0:
                tone = "positive" if higher else "negative"
            elif delta < 0:
                tone = "negative" if higher else "positive"

        metrics.append(MetricResult(
            index=mi,
            name=mname,
            value=val,
            baseline=base,
            unit=unit,
            prefix=prefix,
            higher_is_better=higher,
            rate=is_rate,
            decimals=decimals,
            p_value=p_val,
            evidence_ref=ev_ref,
            delta=delta,
            rel_pct=rel_pct,
            tone=tone,
            value_shown=val_shown,
            baseline_shown=base_shown,
            delta_shown=delta_shown,
            rel_shown=rel_shown,
        ))
    results_margin_note = _clean_str(results_block.get("margin_note"), "results.margin_note")
    _check_no_fabrication(results_margin_note, "results.margin_note")
    results_notes = _clean_str(results_block.get("notes"), "results.notes")

    # References
    raw_refs = brief.get("references") or []
    if not isinstance(raw_refs, list):
        raise BriefError("invalid_type", "references: expected a list of citation objects.")
    references: list[ReferenceItem] = []
    ref_ids: set[int] = set()
    for ri, rraw in enumerate(raw_refs, 1):
        if not isinstance(rraw, dict):
            raise BriefError("invalid_type", f"references[{ri}]: expected an object with authors, year, title and venue.")
        rid = rraw.get("id", ri)
        if isinstance(rid, bool) or not isinstance(rid, int) or rid < 1:
            raise BriefError("invalid_type", f"references[{ri}].id: expected a positive integer.")
        if rid in ref_ids:
            raise BriefError("duplicate_reference", f"references: duplicate id [{rid}].")
        ref_ids.add(rid)
        references.append(format_reference(rraw, rid, citation_style))
    references.sort(key=lambda r: r.id)
    if references and [r.id for r in references] != list(range(1, len(references) + 1)):
        raise BriefError("numbering_gap", "references: reference IDs must be sequential starting at 1.")

    # Backup Slides (parsed before findings validation so TS*/FS* keys are registered)
    backups: list[BackupItem] = []
    supp_tables: list[TableData] = []
    supp_figures: list[FigureData] = []
    for bi, braw in enumerate(brief.get("backup_slides") or [], 1):
        if not isinstance(braw, dict):
            raise BriefError("invalid_type", f"backup_slides[{bi}]: expected an object.")
        bkind = _clean_str(braw.get("kind") or "qa", f"backup_slides[{bi}].kind")
        if bkind not in ("qa", "table", "figure", "bullets"):
            raise BriefError("invalid_backup", f"backup_slides[{bi}].kind: use qa, table, figure or bullets.")
        bcode = _clean_str(braw.get("code") or f"B{bi}", f"backup_slides[{bi}].code")
        btitle = _clean_str(braw.get("title"), f"backup_slides[{bi}].title", required=True)
        _check_no_fabrication(btitle, f"backup_slides[{bi}].title")
        bnotes = _clean_str(braw.get("notes"), f"backup_slides[{bi}].notes")
        bev = _clean_list(braw.get("evidence_refs"), f"backup_slides[{bi}].evidence_refs")
        if bkind == "qa":
            bq = _clean_str(braw.get("question"), f"backup_slides[{bi}].question", required=True)
            ba = _clean_list(braw.get("answer"), f"backup_slides[{bi}].answer", required=True)
            _check_no_fabrication(bq, f"backup_slides[{bi}].question")
            for ai, atxt in enumerate(ba, 1):
                _check_no_fabrication(atxt, f"backup_slides[{bi}].answer[{ai}]")
            if not bev:
                raise BriefError("missing_evidence", f"backup_slides[{bi}] ({bcode}): Q&A backup slide requires evidence_refs linking to paper data/sections.")
            backups.append(BackupItem(code=bcode, kind=bkind, title=btitle, question=bq, answer=ba, evidence_refs=bev, notes=bnotes))
        elif bkind == "table":
            st = _parse_table(braw.get("table") or braw, bi, supplementary=True, ledger=ledger, verified=verified,
                              auto_num=len(supp_tables) + 1)
            supp_tables.append(st)
            backups.append(BackupItem(code=bcode, kind=bkind, title=btitle, table=st, evidence_refs=bev, notes=bnotes))
        elif bkind == "figure":
            sf = _parse_figure(braw.get("figure") or braw, bi, supplementary=True, auto_num=len(supp_figures) + 1,
                               brief_dir=brief_dir)
            supp_figures.append(sf)
            backups.append(BackupItem(code=bcode, kind=bkind, title=btitle, figure=sf, evidence_refs=bev, notes=bnotes))
        else:
            bitems = _clean_list(braw.get("items"), f"backup_slides[{bi}].items", required=True)
            for ii, itxt in enumerate(bitems, 1):
                _check_no_fabrication(itxt, f"backup_slides[{bi}].items[{ii}]")
            backups.append(BackupItem(code=bcode, kind=bkind, title=btitle, items=bitems, evidence_refs=bev, notes=bnotes))

    _validate_sequence(supp_tables, "Supplementary tables", supplementary=True)
    _validate_sequence(supp_figures, "Supplementary figures", supplementary=True)
    if not backups:
        tbc.append("no supplementary backup slides supplied (recommend 1-4 backup slides for Q&A)")

    # Declared evidence keys pool
    declared_keys: set[str] = (
        {tb.key for tb in tables}
        | {tb.key for tb in supp_tables}
        | {fg.key for fg in figures}
        | {fg.key for fg in supp_figures}
        | {f"R{r.id}" for r in references}
    )

    def verify_evidence_list(refs_list: list[str], where: str) -> tuple[list[str], set[int]]:
        resolved: list[str] = []
        cites_found: set[int] = set()
        for rtxt in refs_list:
            _check_no_fabrication(rtxt, where)
            tokens, cites = _extract_ref_tokens(rtxt)
            cites_found.update(cites)
            if not tokens:
                raise BriefError(
                    "ungrounded_evidence",
                    f"{where}: evidence reference {rtxt!r} must cite a specific Figure (Fig. N / 图 N), "
                    "Table (Table N / 表 N), Reference ([N]), or Paper Section (Sec. X.Y / §X.Y / 第 X 节).",
                )
            for tok in tokens:
                if tok == "SEC":
                    resolved.append(tok)
                    continue
                if tok not in declared_keys:
                    raise BriefError(
                        "dangling_evidence_ref",
                        f"{where}: cites {rtxt!r} ({tok}), which is not defined in this brief's figures, tables, or references. "
                        "Add the missing evidence item or fix the reference number.",
                    )
                resolved.append(tok)
        return resolved, cites_found

    cited_ref_ids: set[int] = set()
    for m in metrics:
        _, mcites = verify_evidence_list([m.evidence_ref], f"results.metrics[{m.index}] ({m.name})")
        cited_ref_ids.update(mcites)

    for bi, bk in enumerate(backups, 1):
        if bk.evidence_refs:
            _, bcites = verify_evidence_list(bk.evidence_refs, f"backup_slides[{bi}] ({bk.code})")
            cited_ref_ids.update(bcites)

    # Conclusions / Key Findings (STRICT: every item MUST map to verified evidence)
    raw_findings = brief.get("conclusions") if brief.get("conclusions") is not None else brief.get("findings")
    if isinstance(raw_findings, dict):
        findings_notes = _clean_str(raw_findings.get("notes"), "conclusions.notes")
        conc_list = raw_findings.get("items") or []
    elif isinstance(raw_findings, list):
        findings_notes = ""
        conc_list = raw_findings
    else:
        raise BriefError("missing_field", "conclusions: supply at least one finding/conclusion linked to paper evidence.")
    if not isinstance(conc_list, list) or not conc_list:
        raise BriefError("missing_field", "conclusions: supply at least one finding/conclusion linked to paper evidence.")

    findings: list[FindingItem] = []
    for ci, craw in enumerate(conc_list, 1):
        if not isinstance(craw, dict):
            raise BriefError("invalid_type", f"conclusions[{ci}]: expected an object with claim and evidence_refs.")
        cid = _clean_str(craw.get("id") or f"C{ci}", f"conclusions[{ci}].id")
        claim = _clean_str(craw.get("claim") or craw.get("text"), f"conclusions[{ci}].claim", required=True)
        _check_no_fabrication(claim, f"conclusions[{ci}].claim")
        ev_refs = _clean_list(craw.get("evidence_refs") or craw.get("evidence"), f"conclusions[{ci}].evidence_refs")
        if not ev_refs:
            raise BriefError(
                "missing_evidence",
                f"Finding {cid} ({claim[:50]!r}) has no supporting evidence_refs. "
                "Every finding must map to a Figure, Table, Reference, or Paper Section.",
            )
        resolved, ccites = verify_evidence_list(ev_refs, f"Finding {cid}")
        cited_ref_ids.update(ccites)
        msum = _clean_str(craw.get("metric_summary"), f"conclusions[{ci}].metric_summary")
        _check_no_fabrication(msum, f"conclusions[{ci}].metric_summary")
        csec = _clean_str(craw.get("section"), f"conclusions[{ci}].section")
        findings.append(FindingItem(
            id=cid,
            claim=claim,
            evidence_refs=ev_refs,
            resolved_keys=resolved,
            metric_summary=msum,
            section=csec,
        ))

    # Limitations & Future Work (graceful TBC if missing, never fabricated)
    lim_block = brief.get("limitations_future") or brief.get("discussion") or {}
    if isinstance(lim_block, dict):
        limitations = _clean_list(lim_block.get("limitations") or brief.get("limitations"), "limitations")
        future_work = _clean_list(lim_block.get("future_work") or brief.get("future_work"), "future_work")
        discussion_notes = _clean_str(lim_block.get("notes"), "limitations_future.notes")
    else:
        limitations = _clean_list(brief.get("limitations"), "limitations")
        future_work = _clean_list(brief.get("future_work"), "future_work")
        discussion_notes = ""
    for li, ltxt in enumerate(limitations, 1):
        _check_no_fabrication(ltxt, f"limitations[{li}]")
    for fi, ftxt in enumerate(future_work, 1):
        _check_no_fabrication(ftxt, f"future_work[{fi}]")
    if not limitations:
        tbc.append("limitations not supplied (academic readers expect explicit threats to validity)")
    if not future_work:
        tbc.append("future work directions not supplied")

    # Scan all narrative strings (including abstract, margin notes, table cells) for dangling [N] citations
    table_cells = [cell for tb in tables + supp_tables for row in tb.rows for cell in row]
    all_narrative = (
        ([abstract] if abstract else [])
        + motivation
        + ([background_margin_note] if background_margin_note else [])
        + [rq.question for rq in rqs]
        + [it for p in pillars for it in p.items]
        + ([method_margin_note] if method_margin_note else [])
        + ([results_margin_note] if results_margin_note else [])
        + table_cells
        + [tb.footnote for tb in tables + supp_tables]
        + [fg.caption for fg in figures + supp_figures]
        + [tk for fg in figures + supp_figures for tk in fg.takeaways]
        + [f.claim for f in findings]
        + limitations
        + future_work
        + [bk.question for bk in backups]
        + [a for bk in backups for a in bk.answer]
        + [it for bk in backups for it in bk.items]
    )
    for txt in all_narrative:
        for m in IN_TEXT_CITE_RE.finditer(txt):
            for part in m.group(1).split(","):
                cid = int(part.strip())
                cited_ref_ids.add(cid)
                if cid not in ref_ids:
                    raise BriefError(
                        "dangling_citation",
                        f"In-text citation [{cid}] in {txt[:60]!r} is not listed in references. "
                        "Add the verified reference entry or remove the citation.",
                    )

    if not references:
        tbc.append("references list is empty (add key cited works for academic completeness)")

    # Record summary counts in ledger so trace() recognizes them
    ledger.add(str(len(findings)), len(findings), "count of verified findings", subject="findings_count")
    ledger.add(str(len(backups)), len(backups), "count of backup slides", subject="backups_count")
    ledger.add(str(len(references)), len(references), "count of references", subject="references_count")
    ledger.add(str(len(tables)), len(tables), "count of main tables", subject="main_tables_count")
    ledger.add(str(len(figures)), len(figures), "count of main figures", subject="main_figures_count")
    ledger.add(str(info.target_duration_min), info.target_duration_min, "target presentation duration (min)", subject="target_duration")
    for oi in outline:
        if oi.minutes is not None:
            ledger.add(str(oi.minutes), oi.minutes, "outline section allocation", subject=oi.title)

    return PaperModel(
        info=info,
        outline=outline,
        motivation=motivation,
        research_questions=rqs,
        background_margin_note=background_margin_note,
        background_notes=background_notes,
        method_pillars=pillars,
        method_margin_note=method_margin_note,
        setup_table=setup_table,
        method_notes=method_notes,
        metrics=metrics,
        results_margin_note=results_margin_note,
        results_notes=results_notes,
        tables=tables,
        figures=figures,
        findings=findings,
        findings_notes=findings_notes,
        limitations=limitations,
        future_work=future_work,
        discussion_notes=discussion_notes,
        references=references,
        backups=backups,
        ledger=ledger,
        verified_statements=verified,
        cited_ref_ids=cited_ref_ids,
        tbc=tbc,
    )
