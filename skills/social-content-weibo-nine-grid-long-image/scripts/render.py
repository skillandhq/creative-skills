"""Weibo Nine-Grid & Long Image (SOC-109): 9x 1080x1080 Weibo grid + 1080px HD long image.

Execution order:
    --check-env              offline tool & font check, no brief read, runs 100% locally offline, exit 2 on gaps
    <brief> --out DIR 
                             tool check, output folder check, read brief or photos,
                             local photo/avatar/logo workspace-boundary validation via sk_assets.py,
                             pure-function M4-HTML-SVG assembly, safe data-asset-id binding,
                             headless PNG render (9x 1080x1080 + 3x3 feed preview + exact-height 1080px long image),
                             DOM/readability/verbatim-number parity audit inside an atomic staging folder.

Exit codes: 0 done, 1 layout/DOM/parity audit failed (nothing written), 2 input/tool/ad-check/asset problem.
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import shutil
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _core_assembly import (  # noqa: E402
    GRID_LAYOUTS,
    RENDER_MODES,
    SUPPORTED_LANGS,
    THEME_NAMES,
    WeiboValidationError,
    assemble_weibo_kit,
)
from _skill_environment import check_environment as framework_check  # noqa: E402
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
import sk_layout  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "social-content-weibo-nine-grid-long-image"
SKILL_VERSION = "0.9.0"
ASSETS = Path(__file__).resolve().parents[1] / "assets"
REQUIREMENTS = ("pillow",)

FIXED_AUDIT_JS = r"""
(() => {
  const noStart = /[、。，．・：；？！）」』】〕〉》’”\u3001\u3002\uFF0C\uFF0E\uFF1A\uFF1B\uFF1F\uFF01]/;
  const punct = /[\s、。，．・：；？！）」』】〕〉》’”!,.:;?)\]}…]/;
  const cjk = /[\u2E80-\u9FFF\uAC00-\uD7AF\uF900-\uFAFF]/;
  const textRects = el => {
    const out = [], walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walk.nextNode())) {
      if (!node.textContent.trim()) continue;
      const r = document.createRange(); r.selectNodeContents(node);
      for (const b of r.getClientRects()) if (b.width > 0.5 && b.height > 0.5) out.push(b);
    }
    return out;
  };
  const inspectRows = el => {
    const rows = new Map(), walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walk.nextNode())) {
      for (let i = 0; i < node.length; i++) {
        const ch = node.textContent[i];
        if (/^\s$/.test(ch)) continue;
        const r = document.createRange(); r.setStart(node, i); r.setEnd(node, i + 1);
        const b = r.getBoundingClientRect();
        if (b.height < 0.5) continue;
        const key = [...rows.keys()].find(k => Math.abs(k - b.top) < b.height * 0.5);
        if (key === undefined) rows.set(b.top, [ch]); else rows.get(key).push(ch);
      }
    }
    const keys = [...rows.keys()].sort((a, b) => a - b);
    const ordered = keys.map(k => rows.get(k));
    let kinsoku = false;
    for (let i = 1; i < ordered.length; i++) {
      if (ordered[i].length && noStart.test(ordered[i][0])) kinsoku = true;
    }
    let orphan = false;
    if (ordered.length >= 2) {
      const last = ordered[ordered.length - 1].filter(ch => !punct.test(ch));
      if (last.length === 1 && cjk.test(last[0])) orphan = true;
    }
    return {orphan, kinsoku};
  };
  const hit = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1.5
    && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1.5;
  const audit = async () => {
    const cards = [];
    for (const card of document.querySelectorAll("[data-card]")) {
      const W = +card.dataset.w, H = +card.dataset.h;
      const area = card.getBoundingClientRect();
      const safe = card.dataset.safe.split(" ").map(Number);
      const minpx = +(card.dataset.minpx || 0);
      const issues = [];
      const rel = b => ({
        left: b.left - area.left, top: b.top - area.top,
        right: b.right - area.left, bottom: b.bottom - area.top
      });
      const texts = [...card.querySelectorAll("[data-t]")].map(el => ({
        el, id: el.dataset.t, rects: textRects(el).map(rel)
      }));
      for (const x of texts) {
        if (!x.rects.length) continue;
        const u = x.rects.reduce((a, b) => ({
          left: Math.min(a.left, b.left), top: Math.min(a.top, b.top),
          right: Math.max(a.right, b.right), bottom: Math.max(a.bottom, b.bottom)
        }));
        if (u.left < -1 || u.top < -1 || u.right > W + 1 || u.bottom > H + 1)
          issues.push({kind: "outside-canvas", id: x.id});
        else if (u.left < safe[3] - 6 || u.top < safe[0] - 6 || u.right > W - safe[1] + 6 || u.bottom > H - safe[2] + 6)
          issues.push({kind: "outside-safe-area", id: x.id, box: [Math.round(u.left), Math.round(u.top), Math.round(u.right), Math.round(u.bottom)]});
        if (x.el.scrollHeight > x.el.clientHeight + 4) {
          if (getComputedStyle(x.el).overflow !== "visible" || x.el.hasAttribute("data-fit"))
            issues.push({kind: "clipped-y", id: x.id});
        }
        if (minpx) {
          const walk = document.createTreeWalker(x.el, NodeFilter.SHOW_TEXT);
          let node, small = false;
          while ((node = walk.nextNode())) {
            if (node.textContent.trim() && parseFloat(getComputedStyle(node.parentElement).fontSize) < minpx - 0.5)
              small = true;
          }
          if (small) issues.push({kind: "text-below-minimum", id: x.id});
        }
        if (x.el.hasAttribute("data-fit") && cjk.test(x.el.textContent)) {
          const rowInfo = inspectRows(x.el);
          if (rowInfo.orphan) issues.push({kind: "orphan-last-line", id: x.id});
          if (rowInfo.kinsoku) issues.push({kind: "kinsoku-line-start", id: x.id});
        }
      }
      for (let i = 0; i < texts.length; i++) {
        for (let j = i + 1; j < texts.length; j++) {
          const a = texts[i], b = texts[j];
          if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
          if (a.rects.some(r => b.rects.some(q => hit(r, q))))
            issues.push({kind: "text-overlap", id: a.id, other: b.id});
        }
      }
      let imgTotal = 0, imgLoaded = 0;
      for (const img of card.querySelectorAll("img")) {
        imgTotal += 1;
        if (img.complete && img.naturalWidth > 0) imgLoaded += 1;
        else issues.push({kind: "broken-image", alt: img.alt || ""});
      }
      cards.push({
        card: card.dataset.card,
        issues,
        imgTotal,
        imgLoaded,
        textContent: (card.textContent || "").replace(/\s+/g, " ").trim()
      });
    }
    return cards;
  };
  audit.skName = "cards";
  window.skSteps.push(audit);
})();
"""

LONG_AUDIT_JS = r"""
(() => {
  const hit = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1.5
    && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1.5;
  const textRects = el => {
    const out = [], walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walk.nextNode())) {
      if (!node.textContent.trim()) continue;
      const r = document.createRange(); r.selectNodeContents(node);
      for (const b of r.getClientRects()) if (b.width > 0.5 && b.height > 0.5) out.push(b);
    }
    return out;
  };
  const inspectLong = async () => {
    const card = document.querySelector("[data-card='long-image']");
    if (!card) return {error: "missing long-image card"};
    const rect = card.getBoundingClientRect();
    const W = +card.dataset.w;
    const minBody = +(card.dataset.minbody || 28);
    const issues = [];
    if (card.scrollWidth > W + 2) issues.push({kind: "overflow-x", scrollWidth: card.scrollWidth, width: W});
    let minMeasuredBody = 999;
    for (const el of card.querySelectorAll(".long-lead, .takeaway-item, .long-sec-summary, .long-sec-detail, .long-sec-tip, .long-cta")) {
      const px = parseFloat(getComputedStyle(el).fontSize);
      if (px < minMeasuredBody) minMeasuredBody = px;
      if (px < minBody - 0.5) issues.push({kind: "body-font-below-28px", px, className: el.className});
    }
    const texts = [...card.querySelectorAll("[data-t]")].map(el => ({
      el, id: el.dataset.t, rects: textRects(el)
    }));
    for (let i = 0; i < texts.length; i++) {
      for (let j = i + 1; j < texts.length; j++) {
        const a = texts[i], b = texts[j];
        if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
        if (a.rects.some(r => b.rects.some(q => hit(r, q))))
          issues.push({kind: "text-overlap", id: a.id, other: b.id});
      }
    }
    let imgTotal = 0, imgLoaded = 0;
    for (const img of card.querySelectorAll("img")) {
      imgTotal += 1;
      if (img.complete && img.naturalWidth > 0) imgLoaded += 1;
      else issues.push({kind: "broken-image", alt: img.alt || ""});
    }
    return {
      width: Math.round(rect.width),
      height: Math.ceil(rect.height),
      minMeasuredBody: minMeasuredBody === 999 ? minBody : minMeasuredBody,
      imgTotal,
      imgLoaded,
      issues,
      textContent: (card.textContent || "").replace(/\s+/g, " ").trim()
    };
  };
  inspectLong.skName = "long";
  window.skSteps.push(inspectLong);
})();
"""


class UserError(Exception):
    """Input, compliance, asset-boundary, or tool error the user can fix (exit 2)."""


class CheckFailed(Exception):
    """Layout, DOM, readability, image-load, or verbatim-number parity audit failed (exit 1)."""


def load_style_config() -> dict[str, Any]:
    return json.loads((ASSETS / "styles" / "weibo-themes.json").read_text(encoding="utf-8"))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate Weibo Nine-Grid (9x 1080x1080 + 3x3 feed preview), 1080px Weibo Long Image, weibo-post.md, and weibo-audit.json."
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools and fonts offline (offline local check)")
    parser.add_argument("--check-brief", action="store_true", help="validate brief, 9-grid count, and compliance without rendering PNGs")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with font files (repeatable)")
    parser.add_argument("brief", nargs="?", help="brief JSON file (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument("--language", "--lang", dest="language", default="zh",
                        help="comma list of languages whose fonts are checked (zh, en; default zh)")
    parser.add_argument("--theme", choices=THEME_NAMES, default=None,
                        help="style theme override (weibo-editorial, tech-brief, warm-lifestyle)")
    parser.add_argument("--mode", choices=RENDER_MODES, default=None,
                        help="output mode override (both, nine-grid, long-image)")
    parser.add_argument("--grid-layout", choices=GRID_LAYOUTS, default=None,
                        help="nine-grid layout override (center-hero or sequential)")
    parser.add_argument("--center-hero", action="store_true",
                        help="shorthand for --grid-layout center-hero (slot 5 center C-position hero)")
    parser.add_argument("--sequential", action="store_true",
                        help="shorthand for --grid-layout sequential (01-09 sequential grid)")
    parser.add_argument("--brand-profile", help="optional brand/account profile JSON file (colors, account name, local avatar/logo)")
    parser.add_argument("--strict-ad-check", action="store_true",
                        help="block rendering on Advertising Law superlatives or Weibo repost/lottery bait wording")
    parser.add_argument("--no-overview", action="store_true", help="skip 16:9 dual-format overview card")
    return parser


def language_list(text: str) -> list[str]:
    langs = [x.strip().lower() for x in str(text or "").split(",") if x.strip()]
    bad = [x for x in langs if x not in SUPPORTED_LANGS]
    if bad or not langs:
        raise UserError(f"--language takes {', '.join(SUPPORTED_LANGS)} (comma list); got {text!r}.")
    return list(dict.fromkeys(langs))


def font_needs(languages: list[str]) -> list[sk_fonts.FontNeed]:
    fonts = load_style_config()["fonts"]
    keys = ["latin-sans", "mono"]
    if "zh" in languages:
        keys = ["zh-sans", "zh-serif", "latin-sans", "mono"]
    needs = []
    for key in dict.fromkeys(keys):
        spec = fonts[key]
        needs.append(
            sk_fonts.FontNeed(
                key,
                spec["family"],
                tuple(spec["weights"]),
                spec["purpose"],
                spec["download"],
                tuple(spec.get("alternates", ())),
                tuple(spec.get("hints", ())),
                bool(spec.get("italic")),
            )
        )
    return needs


def check_environment(args) -> tuple[int, dict[str, Any]]:
    """Offline tool and font check: reads no brief and contacts no server."""
    tools: dict[str, Any] = {}
    gaps: list = []
    best, candidates, _ = sk_env.find_working_browser(args.browser)
    tools["browser"] = best
    tools["browsers"] = candidates
    gaps += sk_env.browser_gap(best, "renders Weibo nine-grid 1:1 PNGs and 1080px long images")
    try:
        languages = language_list(args.language)
    except UserError as error:
        console(str(error), err=True)
        return 2, tools
    plan = sk_fonts.resolve(font_needs(languages), args.fonts_dir)
    tools["fonts"] = plan
    tools["languages"] = languages
    gaps += plan.missing
    code = framework_check(list(REQUIREMENTS), extra_missing=gaps)
    return code, tools


def _wrap_fixed_card(card: dict[str, Any]) -> str:
    safe = " ".join(str(v) for v in card["safe"])
    return (
        f'<section class="{card["card_class"]}" data-card="{card["id"]}" '
        f'data-w="{card["width"]}" data-h="{card["height"]}" data-safe="{safe}" data-minpx="{card.get("minpx", 16)}">'
        f'{card["inner_html"]}'
        "</section>"
    )


def _wrap_long_card(card: dict[str, Any]) -> str:
    safe = " ".join(str(v) for v in card["safe"])
    return (
        f'<section class="{card["card_class"]}" data-card="{card["id"]}" '
        f'data-w="{card["width"]}" data-safe="{safe}" data-minbody="{card.get("min_body_px", 28)}">'
        f'{card["inner_html"]}'
        "</section>"
    )


def _bind_assets(html_fragment: str, asset_uris: dict[str, str]) -> str:
    slots = sk_assets.extract_asset_slots(html_fragment)
    if not slots:
        return html_fragment
    return sk_assets.bind_asset_slots(html_fragment, asset_uris, strict=True)


def _resolve_local_photo(
    raw_path: Any,
    base_dir: Path,
    roots: list[Path],
    slot_id: str,
    label: str,
    asset_uris: dict[str, str],
    asset_files: dict[str, str],
    *,
    max_dim: int = 1200,
) -> str | None:
    if raw_path is None or str(raw_path).strip() == "":
        return None
    candidate = Path(str(raw_path).strip())
    if not candidate.is_absolute():
        candidate = base_dir / candidate
    try:
        asset_uris[slot_id] = sk_assets.encode_image_data_uri(
            candidate, roots, max_width=max_dim, max_height=max_dim, jpeg_quality=90
        )
    except sk_assets.AssetBindingError as exc:
        raise UserError(f"Local asset `{label}` rejected: {exc}") from None
    asset_files[slot_id] = candidate.name
    return slot_id


def _make_long_crops(long_png: Path, fold_out: Path, mobile_check_out: Path) -> dict[str, Any]:
    from PIL import Image  # noqa: PLC0415

    fold_out.parent.mkdir(parents=True, exist_ok=True)
    mobile_check_out.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(long_png) as opened:
        img = opened.convert("RGB")
        w, h = img.size
        crop_h = min(h, 1180)
        top_fold = img.crop((0, 0, w, crop_h))
        top_fold.save(fold_out, format="PNG", optimize=True)
        mob_h = max(1, round(crop_h * (360 / float(w))))
        top_fold.resize((360, mob_h), Image.Resampling.LANCZOS).save(mobile_check_out, format="PNG", optimize=True)
    return {"file": "checks/long-top-360.png", "width": 360, "height": mob_h, "source_height": h}


def _build_review_html(assembled: dict[str, Any], rendered_files: list[str]) -> str:
    audit = assembled["weibo_audit"]
    title = html_lib.escape(str(audit["title"]), quote=True)
    tiles = [f for f in rendered_files if f.startswith("nine-grid/")]
    others = [f for f in rendered_files if not f.startswith("nine-grid/")]

    grid_html = ""
    if tiles:
        cells = "".join(
            f'<figure><img src="{html_lib.escape(t, quote=True)}" alt="{html_lib.escape(t, quote=True)}" />'
            f'<figcaption>{html_lib.escape(t, quote=True)}</figcaption></figure>'
            for t in tiles
        )
        grid_html = f"<h2>微博九宫格（9 × 1080×1080）</h2><div class='grid-3x3'>{cells}</div>"

    other_html = ""
    if others:
        figs = "".join(
            f'<figure><img src="{html_lib.escape(o, quote=True)}" alt="{html_lib.escape(o, quote=True)}" />'
            f'<figcaption>{html_lib.escape(o, quote=True)}</figcaption></figure>'
            for o in others
        )
        other_html = f"<h2>信息流预检 · 长图 · 总览</h2><div class='other-grid'>{figs}</div>"

    return (
        "<!doctype html><html lang='zh'><head><meta charset='utf-8'>"
        f"<title>Weibo Nine-Grid & Long Image Review — {title}</title>"
        "<style>"
        "body{font-family:system-ui,sans-serif;background:#161514;color:#f5f2eb;margin:0;padding:28px;max-width:1280px;margin:0 auto}"
        "h1{font-size:24px;margin:0 0 8px}h2{font-size:18px;margin:28px 0 14px;color:#e5ded2}"
        "p.meta{color:#c9c2b8;margin:0 0 18px;font-size:14px}"
        ".grid-3x3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;max-width:920px}"
        ".other-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:18px;align-items:start}"
        "figure{margin:0;background:#23201d;border:1px solid #3c3630;border-radius:10px;padding:10px}"
        "figure img{width:100%;height:auto;display:block;border-radius:6px}"
        "figcaption{font-family:monospace;font-size:12px;color:#d8d2c8;margin-top:8px}"
        "</style></head><body>"
        f"<h1>{title} — 本地审阅页</h1>"
        f"<p class='meta'>主题：{html_lib.escape(assembled['theme'])} · 模式：{html_lib.escape(assembled['mode'])} · "
        f"布局：{html_lib.escape(assembled['grid_layout'])} · 话题：{html_lib.escape(' '.join(audit['hashtags_weibo']))} · "
        f"合规检查：{'通过' if audit['compliance']['passed'] else '有告警'}</p>"
        f"{grid_html}{other_html}</body></html>"
    )


def run_generation(args, tools: dict[str, Any]) -> int:
    if args.center_hero and args.sequential:
        raise UserError("Pass either --center-hero or --sequential, not both.")

    brief_path = Path(args.brief)
    if not brief_path.is_file():
        raise UserError(f"Brief file not found: {brief_path}")
    try:
        raw_brief = json.loads(brief_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise UserError(f"Could not read brief JSON ({brief_path.name}): {exc}") from None
    if not isinstance(raw_brief, dict):
        raise UserError("Brief JSON root must be an object.")

    payload = json.loads(json.dumps(raw_brief))

    # Optional external --brand-profile JSON
    brand_base_dir = brief_path.resolve().parent
    roots = [Path.cwd().resolve(), brief_path.resolve().parent]
    if args.brand_profile:
        bp_path = Path(args.brand_profile)
        if not bp_path.is_file():
            raise UserError(f"Brand profile file not found: {bp_path}")
        try:
            bp_data = json.loads(bp_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise UserError(f"Could not read brand profile JSON ({bp_path.name}): {exc}") from None
        if not isinstance(bp_data, dict):
            raise UserError("Brand profile JSON root must be an object.")
        merged_bp = dict(payload.get("brand_profile") or {})
        merged_bp.update(bp_data)
        payload["brand_profile"] = merged_bp
        brand_base_dir = bp_path.resolve().parent
        roots.append(brand_base_dir)

    # CLI overrides
    if args.theme:
        payload["theme"] = args.theme
    if args.mode:
        payload["mode"] = args.mode
    if args.center_hero:
        payload["grid_layout"] = "center-hero"
    elif args.sequential:
        payload["grid_layout"] = "sequential"
    elif args.grid_layout:
        payload["grid_layout"] = args.grid_layout
    if args.strict_ad_check:
        payload["strict_ad_check"] = True
    if args.no_overview:
        payload["include_overview_16x9"] = False

    # Validate & encode local photos, hero photo, avatar, and logo strictly inside workspace roots
    asset_uris: dict[str, str] = {}
    asset_files: dict[str, str] = {}

    # Strip any unvalidated pre-populated asset IDs before binding real local files
    payload.pop("hero_asset_id", None)
    payload.pop("avatar_asset_id", None)
    payload.pop("logo_asset_id", None)

    hero_photo = payload.pop("hero_photo", None)
    if hero_photo is not None and str(hero_photo).strip() != "":
        payload["hero_asset_id"] = _resolve_local_photo(
            hero_photo, brief_path.resolve().parent, roots, "hero_photo", "hero_photo", asset_uris, asset_files
        )

    bp_obj = payload.get("brand_profile")
    if isinstance(bp_obj, dict):
        bp_obj.pop("avatar_asset_id", None)
        bp_obj.pop("logo_asset_id", None)
        av = bp_obj.pop("avatar", None)
        if av is not None and str(av).strip() != "":
            bp_obj["avatar_asset_id"] = _resolve_local_photo(
                av, brand_base_dir, roots, "brand_avatar", "brand_profile.avatar", asset_uris, asset_files, max_dim=400
            )
        lg = bp_obj.pop("logo", None)
        if lg is not None and str(lg).strip() != "":
            bp_obj["logo_asset_id"] = _resolve_local_photo(
                lg, brand_base_dir, roots, "brand_logo", "brand_profile.logo", asset_uris, asset_files, max_dim=600
            )
    else:
        av = payload.pop("avatar", None)
        if av is not None and str(av).strip() != "":
            payload["avatar_asset_id"] = _resolve_local_photo(
                av, brief_path.resolve().parent, roots, "brand_avatar", "avatar", asset_uris, asset_files, max_dim=400
            )
        lg = payload.pop("logo", None)
        if lg is not None and str(lg).strip() != "":
            payload["logo_asset_id"] = _resolve_local_photo(
                lg, brief_path.resolve().parent, roots, "brand_logo", "logo", asset_uris, asset_files, max_dim=600
            )

    raw_tiles = payload.get("tiles") if payload.get("tiles") is not None else payload.get("items")
    if isinstance(raw_tiles, list):
        for idx, tile in enumerate(raw_tiles, start=1):
            if not isinstance(tile, dict):
                continue
            tile.pop("asset_id", None)
            photo_val = tile.pop("photo", None)
            if photo_val is not None and str(photo_val).strip() != "":
                slot_id = f"tile_photo_{idx:02d}"
                tile["asset_id"] = _resolve_local_photo(
                    photo_val, brief_path.resolve().parent, roots, slot_id, f"tiles[{idx}].photo", asset_uris, asset_files
                )

    # Ensure required language fonts exist if brief lang differs from --language
    brief_lang = str(payload.get("lang") or "zh").strip().lower()
    if brief_lang in SUPPORTED_LANGS and brief_lang not in tools["languages"]:
        merged_langs = list(dict.fromkeys(tools["languages"] + [brief_lang]))
        plan = sk_fonts.resolve(font_needs(merged_langs), args.fonts_dir)
        if plan.missing:
            return framework_check(list(REQUIREMENTS), extra_missing=plan.missing)
        tools["fonts"] = plan
        tools["languages"] = merged_langs

    # Pure M4-HTML-SVG assembly step (Local deterministic assembly)
    try:
        assembled = assemble_weibo_kit(payload)
    except WeiboValidationError as exc:
        if exc.details.get("hits"):
            detail_lines = "\n".join(
                f"  - {h['field']} [{h['category']}] `{h['term']}` -> {h['suggestion']}"
                for h in exc.details["hits"]
            )
            raise UserError(f"[{exc.code}] {exc}\n{detail_lines}") from None
        raise UserError(f"[{exc.code}] {exc}") from None

    if args.check_brief:
        audit = assembled["weibo_audit"]
        summary = {
            "ok": True,
            "theme": assembled["theme"],
            "mode": assembled["mode"],
            "grid_layout": assembled["grid_layout"],
            "lang": assembled["lang"],
            "grid_count": audit["grid"]["actual_count"],
            "center_slot_is_hero": audit["grid"]["center_slot_is_hero"],
            "hashtags_weibo": audit["hashtags_weibo"],
            "short_chars": audit["copy_metrics"]["short_chars"],
            "compliance": audit["compliance"],
            "min_contrast": audit["contrast"]["min_ratio"],
            "bound_assets": sorted(asset_files.keys()),
        }
        console(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    out_dir = Path(args.out)
    font_plan: sk_fonts.FontPlan = tools["fonts"]
    shared_css = font_plan.css() + "\n" + assembled["shared_css"]

    rendered_files: list[str] = []
    dom_audits: list[dict[str, Any]] = []
    all_issues: list[dict[str, Any]] = []
    rendered_texts: list[str] = []
    long_metrics: dict[str, Any] | None = None
    long_mobile_check: dict[str, Any] | None = None

    with Staging(out_dir) as stage:
        stage_dir = stage.path
        assert stage_dir is not None
        render_tmp = stage_dir / "_render_tmp"
        chrome_dir = render_tmp / "chrome"
        chrome_dir.mkdir(parents=True, exist_ok=True)
        browser = sk_browser.Browser(
            tools["browsers"] or tools["browser"],
            work_dir=chrome_dir,
            parallel=1,
        )

        tile_uris: dict[str, str] = dict(asset_uris)

        # 1. Render 9x 1080x1080 nine-grid tiles
        tile_cards = assembled.get("tile_cards") or []
        if tile_cards:
            bound_tiles: list[tuple[dict[str, Any], str]] = []
            for card in tile_cards:
                section_html = _wrap_fixed_card(card)
                try:
                    bound_html = _bind_assets(section_html, asset_uris)
                except sk_assets.AssetBindingError as exc:
                    raise UserError(f"Asset slot binding failed for {card['id']}: {exc}") from None
                page = sk_browser.page_html(
                    bound_html,
                    css=shared_css,
                    lang=assembled["lang"],
                    fonts=sk_browser.font_specs(font_plan),
                    scripts=sk_layout.FIT_JS,
                )
                html_path = render_tmp / f"{card['id']}.html"
                html_path.write_text(page, encoding="utf-8")
                png_path = stage_dir / card["filename"]
                try:
                    browser.screenshot(html_path, png_path, card["width"], card["height"])
                except sk_browser.BrowserError as exc:
                    raise UserError(f"Headless browser render failed for {card['filename']}: {exc}") from None
                rendered_files.append(card["filename"])
                bound_tiles.append((card, bound_html))
                tile_uris[f"tile_{card['slot']:02d}"] = sk_assets.encode_image_data_uri(
                    png_path, [stage_dir], max_width=440, max_height=440, jpeg_quality=90
                )

            # Batch DOM audit all 9 tiles
            audit_page = sk_browser.page_html(
                "\n".join(bh for _, bh in bound_tiles),
                css=shared_css,
                lang=assembled["lang"],
                fonts=sk_browser.font_specs(font_plan),
                scripts=sk_layout.FIT_JS + "\n" + FIXED_AUDIT_JS,
            )
            audit_path = render_tmp / "audit-tiles.html"
            audit_path.write_text(audit_page, encoding="utf-8")
            report = browser.report(audit_path, 1080, 1080)
            card_reports = (report.get("steps") or {}).get("cards") or []
            if len(card_reports) != len(bound_tiles):
                raise CheckFailed(f"Incomplete tile DOM audit: expected {len(bound_tiles)}, got {len(card_reports)}.")
            for (card, _), cr in zip(bound_tiles, card_reports):
                issues = cr.get("issues") or []
                rendered_texts.append(cr.get("textContent") or "")
                dom_audits.append({
                    "card": card["id"],
                    "file": card["filename"],
                    "size": [1080, 1080],
                    "images_loaded": cr.get("imgLoaded", 0),
                    "images_total": cr.get("imgTotal", 0),
                    "issues": issues,
                })
                if issues:
                    all_issues.append({"card": card["filename"], "issues": issues})

            # Render 3x3 Weibo mobile feed preview
            feed_card = assembled.get("feed_preview_card")
            if feed_card:
                feed_bound = _bind_assets(_wrap_fixed_card(feed_card), tile_uris)
                feed_page = sk_browser.page_html(
                    feed_bound,
                    css=shared_css,
                    lang=assembled["lang"],
                    fonts=sk_browser.font_specs(font_plan),
                    scripts=sk_layout.FIT_JS + "\n" + FIXED_AUDIT_JS,
                )
                feed_html = render_tmp / "feed-preview.html"
                feed_html.write_text(feed_page, encoding="utf-8")
                feed_png = stage_dir / feed_card["filename"]
                browser.screenshot(feed_html, feed_png, feed_card["width"], feed_card["height"])
                feed_rep = browser.report(feed_html, feed_card["width"], feed_card["height"])
                f_cards = (feed_rep.get("steps") or {}).get("cards") or []
                f_issues = (f_cards[0].get("issues") or []) if f_cards else [{"kind": "missing-audit"}]
                dom_audits.append({
                    "card": feed_card["id"],
                    "file": feed_card["filename"],
                    "size": [feed_card["width"], feed_card["height"]],
                    "images_loaded": f_cards[0].get("imgLoaded", 0) if f_cards else 0,
                    "images_total": f_cards[0].get("imgTotal", 0) if f_cards else 0,
                    "issues": f_issues,
                })
                if f_issues:
                    all_issues.append({"card": feed_card["filename"], "issues": f_issues})
                rendered_files.append(feed_card["filename"])

        # 2. Render exact-height 1080px Weibo Long Image
        long_card = assembled.get("long_image_card")
        long_png_path: Path | None = None
        if long_card:
            try:
                long_bound = _bind_assets(_wrap_long_card(long_card), asset_uris)
            except sk_assets.AssetBindingError as exc:
                raise UserError(f"Asset slot binding failed for long-image: {exc}") from None
            long_page = sk_browser.page_html(
                long_bound,
                css=shared_css,
                lang=assembled["lang"],
                fonts=sk_browser.font_specs(font_plan),
                scripts=LONG_AUDIT_JS,
            )
            long_html = render_tmp / "long-image.html"
            long_html.write_text(long_page, encoding="utf-8")
            long_rep = browser.report(long_html, long_card["width"], 2400)
            linfo = (long_rep.get("steps") or {}).get("long") or {}
            measured_h = int(linfo.get("height") or 0)
            l_issues = list(linfo.get("issues") or [])
            if measured_h < long_card["min_height"] or measured_h > long_card["max_height"]:
                l_issues.append({
                    "kind": "height-out-of-range",
                    "measured": measured_h,
                    "range": [long_card["min_height"], long_card["max_height"]],
                })
            rendered_texts.append(linfo.get("textContent") or "")
            dom_audits.append({
                "card": "long-image",
                "file": long_card["filename"],
                "size": [long_card["width"], measured_h],
                "min_measured_body_px": linfo.get("minMeasuredBody"),
                "images_loaded": linfo.get("imgLoaded", 0),
                "images_total": linfo.get("imgTotal", 0),
                "issues": l_issues,
            })
            if l_issues:
                all_issues.append({"card": long_card["filename"], "issues": l_issues})
            else:
                long_png_path = stage_dir / long_card["filename"]
                browser.screenshot(long_html, long_png_path, long_card["width"], measured_h)
                rendered_files.append(long_card["filename"])
                long_metrics = {
                    "width": long_card["width"],
                    "height": measured_h,
                    "min_measured_body_px": linfo.get("minMeasuredBody"),
                    "aspect_ratio": round(measured_h / float(long_card["width"]), 2),
                }
                long_mobile_check = _make_long_crops(
                    long_png_path,
                    render_tmp / "long_fold.png",
                    stage_dir / "checks" / "long-top-360.png",
                )

        # 3. Render 16:9 dual-format overview card (when mode == both and not skipped)
        ov_card = assembled.get("overview_card")
        if ov_card and tile_cards and long_png_path and (render_tmp / "long_fold.png").is_file() and not all_issues:
            ov_uris = dict(tile_uris)
            ov_uris["long_fold"] = sk_assets.encode_image_data_uri(
                render_tmp / "long_fold.png", [render_tmp], max_width=900, max_height=1000, jpeg_quality=90
            )
            ov_bound = _bind_assets(_wrap_fixed_card(ov_card), ov_uris)
            ov_page = sk_browser.page_html(
                ov_bound,
                css=shared_css,
                lang=assembled["lang"],
                fonts=sk_browser.font_specs(font_plan),
                scripts=sk_layout.FIT_JS + "\n" + FIXED_AUDIT_JS,
            )
            ov_html = render_tmp / "overview-16x9.html"
            ov_html.write_text(ov_page, encoding="utf-8")
            ov_png = stage_dir / ov_card["filename"]
            browser.screenshot(ov_html, ov_png, ov_card["width"], ov_card["height"])
            ov_rep = browser.report(ov_html, ov_card["width"], ov_card["height"])
            o_cards = (ov_rep.get("steps") or {}).get("cards") or []
            o_issues = (o_cards[0].get("issues") or []) if o_cards else [{"kind": "missing-audit"}]
            dom_audits.append({
                "card": ov_card["id"],
                "file": ov_card["filename"],
                "size": [ov_card["width"], ov_card["height"]],
                "images_loaded": o_cards[0].get("imgLoaded", 0) if o_cards else 0,
                "images_total": o_cards[0].get("imgTotal", 0) if o_cards else 0,
                "issues": o_issues,
            })
            if o_issues:
                all_issues.append({"card": ov_card["filename"], "issues": o_issues})
            rendered_files.append(ov_card["filename"])

        # 4. Post-render verbatim number & tile-title parity check
        combined_text = "\n".join(rendered_texts)
        missing_numbers = [
            num for num in assembled["weibo_audit"]["numbers"]["expected"]
            if num not in combined_text
        ]
        if missing_numbers:
            all_issues.append({"card": "number-parity", "missing_numbers": missing_numbers})

        missing_titles = [
            t["title"] for t in assembled["weibo_audit"]["grid"]["tiles"]
            if (assembled["mode"] != "long-image" or t["kind"] != "hero") and t["title"] not in combined_text
        ]
        if missing_titles:
            all_issues.append({"card": "title-parity", "missing_titles": missing_titles})

        if all_issues:
            raise CheckFailed("Layout/DOM/readability/parity audit failed:\n" + json.dumps(all_issues, ensure_ascii=False, indent=2))

        shutil.rmtree(render_tmp, ignore_errors=True)

        full_audit = json.loads(json.dumps(assembled["weibo_audit"]))
        full_audit["asset_bindings"] = asset_files
        full_audit["fonts"] = {"families": font_plan.families, "notes": font_plan.notes}
        full_audit["dom_audit"] = dom_audits
        full_audit["dom_all_passed"] = True
        full_audit["numbers"]["parity_passed"] = True
        full_audit["rendered_files"] = rendered_files
        if long_metrics:
            full_audit["long_image"].update(long_metrics)
        if long_mobile_check:
            full_audit["long_image"]["mobile_check"] = long_mobile_check

        (stage_dir / "weibo-audit.json").write_text(
            json.dumps(full_audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (stage_dir / "weibo-post.md").write_text(assembled["weibo_post_md"], encoding="utf-8")
        (stage_dir / "review.html").write_text(_build_review_html(assembled, rendered_files), encoding="utf-8")

    console(
        f"Done: {len(rendered_files)} PNGs, weibo-post.md, weibo-audit.json, and review.html -> {out_dir}"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.check_env:
        code, _ = check_environment(args)
        return code

    if not args.brief:
        return fail("Provide a brief JSON file, or run --check-env.", code=2)

    if not args.check_brief:
        if not args.out:
            return fail("Provide --out <new-or-empty-folder>.", code=2)
        prob = output_problem(Path(args.out))
        if prob:
            return fail(prob, code=2)

    code, tools = check_environment(args)
    if code != 0:
        return code

    # Validate and render locally
    try:
        return run_generation(args, tools)
    except UserError as error:
        return fail(str(error), code=2)
    except CheckFailed as error:
        return fail(str(error), code=1)
    except sk_browser.BrowserError as error:
        return fail(f"Browser error: {error}", code=2)


if __name__ == "__main__":
    raise SystemExit(main())
