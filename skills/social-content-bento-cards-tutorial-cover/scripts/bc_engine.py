"""Rendering engine for Bento Cards Tutorial Video Cover.

Reads brief and screenshots only after licence authorization, verifies glyphs and crops,
renders 16:9 / 9:16 / 3:4 Bento Grid covers via headless Chromium, checks platform keepouts
and mobile thumbnail readability, exports PNG + JPG, and writes preview-check.png +
readability-check.md + cover-run.json + channel-profile.json.
"""
from __future__ import annotations

import json
import re
import shutil
import tempfile
from pathlib import Path

import bc_brief
import bc_check
import bc_color
import bc_crop
import bc_layouts
import sk_browser
import sk_fonts
import sk_layout

SKILL = Path(__file__).resolve().parents[1]
JPG_LIMIT = 2 * 1024 * 1024
REFLOW_HINTS = ("does not fit", "orphan character", "is clipped")
KEEP_BREAKS = ("zh",)


class RunError(Exception):
    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__("; ".join(self.problems))


class MissingFonts(Exception):
    def __init__(self, missing):
        self.missing = list(missing)
        super().__init__(", ".join(name for name, _ in self.missing))


def assets() -> dict:
    root = SKILL / "assets"
    return {
        "style": json.loads((root / "styles" / "bento-cards-tutorial-cover.json").read_text(encoding="utf-8")),
        "platforms": json.loads((root / "platforms.json").read_text(encoding="utf-8")),
        "claims": json.loads((root / "claim-words.json").read_text(encoding="utf-8")),
        "fonts": json.loads((root / "fonts.json").read_text(encoding="utf-8"))["pages"],
    }


def font_group(lang: str) -> str:
    return "latin" if lang == "en" else lang


def font_needs(lang: str, data: dict) -> list:
    group = font_group(lang)
    cfg = data["style"]["fonts"][group]
    pages = data["fonts"]
    needs = []
    role_purposes = {
        "title": "bento tutorial cover headlines (%s)" % lang,
        "body": "outcome cards, highlight chips and readability check sheet (%s)" % lang,
        "mono": "step count badges, durations and window labels (%s)" % lang,
    }
    for role in ("title", "body", "mono"):
        spec = cfg[role]
        family = spec["family"]
        weights = tuple(int(w) for w in spec["weights"])
        alternates = tuple(spec.get("alternates") or ())
        needs.append(
            sk_fonts.FontNeed(
                key="bc-%s" % role,
                family=family,
                weights=weights,
                purpose=role_purposes[role],
                download=pages.get(family, ""),
                alternates=alternates,
            )
        )
    return needs


def fonts_dirs(args) -> list[str]:
    dirs = list(getattr(args, "fonts_dir", None) or [])
    local = Path.cwd() / "fonts"
    if local.is_dir():
        dirs.append(str(local))
    return dirs


def slugify(topic: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")
    slug = "-".join(slug.split("-")[:6])[:40].strip("-")
    return slug or "bento-tutorial-cover"


def save_jpg(png: Path, jpg: Path) -> int:
    from PIL import Image

    with Image.open(png) as image:
        rgb = image.convert("RGB")
    quality = 92
    for quality in (92, 88, 84, 80, 76):
        rgb.save(jpg, "JPEG", quality=quality, optimize=True, progressive=True)
        if jpg.stat().st_size <= JPG_LIMIT:
            return quality
    return quality


def check_glyphs(info: dict, plan) -> list[str]:
    problems = []
    for key, label, text in (
        ("bc-title", "text.main", info["main"]),
        ("bc-body", "text.outcome", info["outcome"]),
        ("bc-body", "brand.channel", info["channel"]),
    ):
        missing = plan.uncovered(key, text) if text else []
        if missing:
            problems.append("%s uses characters the font cannot draw: %s" % (label, " ".join(missing)))
    for label, text in (("text.badge", info["badge"]), ("text.duration", info["duration"])):
        if text:
            miss_mono = set(plan.uncovered("bc-mono", text))
            miss_body = set(plan.uncovered("bc-body", text))
            missing = sorted(miss_mono & miss_body)
            if missing:
                problems.append("%s uses characters the font cannot draw: %s" % (label, " ".join(missing)))
    for field in ("steps", "highlights", "tools_badges"):
        joined_items = " ".join(info.get(field) or [])
        if joined_items:
            missing = plan.uncovered("bc-body", joined_items)
            if missing:
                problems.append("%s uses characters the font cannot draw: %s" % (field, " ".join(missing)))
    return list(dict.fromkeys(problems))


def load(args, data: dict) -> tuple[dict, object]:
    brief_path = Path(args.brief)
    raw = bc_brief.load_json(brief_path)
    profile = bc_brief.load_json(Path(args.profile)) if getattr(args, "profile", None) else None
    cli = {
        "lang": getattr(args, "lang", None),
        "theme": getattr(args, "theme", None),
        "variant": getattr(args, "variant", None),
        "formats": getattr(args, "formats", None),
        "profile_dir": str(Path(args.profile).resolve().parent) if getattr(args, "profile", None) else None,
    }
    style = data["style"]
    info = bc_brief.normalise(
        raw,
        brief_path.resolve().parent,
        profile,
        cli,
        data["claims"],
        list(style["themes"].keys()),
        style["default_theme"],
    )
    plan = sk_fonts.resolve(font_needs(info["lang"], data), fonts_dirs(args))
    if plan.missing:
        raise MissingFonts(plan.missing)
    glyphs = check_glyphs(info, plan)
    if glyphs:
        raise bc_brief.BriefError(glyphs)
    return info, plan


def check_brief(args) -> list[str]:
    data = assets()
    info, plan = load(args, data)
    for shot in info["shots"]:
        bc_crop.open_image(shot["path"])
    if info.get("cutout"):
        bc_crop.cutout(bc_crop.open_image(info["cutout"]["path"], min_side=200, keep_alpha=True))
    lines = [
        "The brief passes every check. Formats: %s. Theme: %s. Language: %s. Title: %s"
        % (", ".join(info["formats"]), info["theme"], info["lang"], " / ".join(info["lines"]))
    ]
    for n in plan.notes:
        lines.append("Note: " + n)
    return lines


class CoverJob:
    def __init__(self, args, info: dict, data: dict, plan, browser_path: str, stage: Path):
        self.args = args
        self.info = info
        self.data = data
        self.plan = plan
        self.stage = stage
        self.scale = int(getattr(args, "scale", 1) or 1)
        self.work = Path(tempfile.mkdtemp(prefix="bc-cover-"))
        self.browser = sk_browser.Browser(browser_path, work_dir=str(self.work), timeout=90)
        self.notes: list[str] = []
        self.cjk = bc_brief.is_cjk(info["lang"])
        self.theme, theme_notes = bc_color.resolve_theme(data["style"], info["theme"], info["colors"])
        self.notes.extend(theme_notes)
        self.notes.extend(plan.notes)
        self.shots: list[dict] = []
        self.cutout_uri: str | None = None
        self.logo_uri: str | None = None

    def close(self) -> None:
        shutil.rmtree(self.work, ignore_errors=True)

    def prepare_images(self) -> None:
        for n, shot in enumerate(self.info["shots"], 1):
            img = bc_crop.open_image(shot["path"])
            if shot["redact"]:
                img = bc_crop.redact(img, shot["redact"])
            self.shots.append({"image": img, "shot": shot, "n": n})
        if self.info.get("cutout"):
            cut = bc_crop.cutout(bc_crop.open_image(self.info["cutout"]["path"], min_side=200, keep_alpha=True))
            self.cutout_uri = bc_crop.save_png(cut, self.work / "cutout.png").resolve().as_uri()
        if self.info.get("logo"):
            self.logo_uri = Path(self.info["logo"]).resolve().as_uri()

    def pick_shot(self, fmt: str) -> dict | None:
        if not self.shots:
            return None
        if len(self.shots) == 1:
            return self.shots[0]
        return self.shots[0] if fmt == "16x9" else self.shots[1]

    def build_context(self, fmt: str, variant: str) -> tuple[dict, list[str], dict]:
        fmt_cfg = self.data["platforms"]["formats"][fmt]
        typo = self.data["style"]["typography"][fmt]
        min_px = bc_check.min_main_px(fmt_cfg, self.cjk)
        start_px = max(min_px, typo["title_start_cjk" if self.cjk else "title_start_latin"])
        max_lines = typo["title_lines_cjk" if self.cjk else "title_lines_latin"]
        lh = typo["line_height_cjk" if self.cjk else "line_height_latin"]

        shot_entry = self.pick_shot(fmt)
        problems = []
        record: dict = {}
        shot_ctx = None
        if shot_entry is not None:
            slot = bc_layouts.slot_size(fmt, variant)
            crop = bc_crop.crop_for_slot(shot_entry["image"], shot_entry["shot"]["focus"], slot, self.scale)
            if crop["upscale_1x"] > bc_crop.MAX_UPSCALE:
                problems.append(
                    "the screenshot area is enlarged %.1f times for %s layout %s; give a larger screenshot or wider focus box"
                    % (crop["upscale_1x"], fmt, variant)
                )
            uri = bc_crop.save_png(crop["image"], self.work / ("%s-%s-shot.png" % (fmt, variant))).resolve().as_uri()
            shot_ctx = {
                "uri": uri,
                "fit": crop["fit"],
                "label": shot_entry["shot"]["label"],
                "window_chrome": shot_entry["shot"]["window_chrome"],
            }
            record = {
                "shot_n": shot_entry["n"],
                "crop_box": crop["box"],
                "fit": crop["fit"],
                "upscale": crop["upscale"],
                "upscale_1x": crop["upscale_1x"],
            }

        ctx = {
            "lang": self.info["lang"],
            "lines": self.info["lines"],
            "accent": self.info["accent"],
            "badge": self.info["badge"],
            "duration": self.info["duration"],
            "outcome": self.info["outcome"],
            "steps": self.info["steps"],
            "highlights": self.info["highlights"],
            "tools_badges": self.info["tools_badges"],
            "channel": self.info["channel"],
            "logo": self.logo_uri,
            "cutout": self.cutout_uri,
            "theme": self.theme,
            "grid": self.data["style"]["grid"],
            "zones": fmt_cfg["keepouts"],
            "safe": " ".join(str(v) for v in fmt_cfg["safe"]),
            "min_px": min_px,
            "start_px": start_px,
            "max_lines": max_lines,
            "line_height": lh,
            "badge_px": typo["badge_px"],
            "outcome_px": typo["outcome_px"],
            "channel_px": typo["channel_px"],
            "chip_px": typo["chip_px"],
            "fonts": {
                "title": "bc-title",
                "title_weight": 800,
                "body": "bc-body",
                "mono": "bc-mono",
            },
            "shot": shot_ctx,
        }
        return ctx, problems, record

    def attempt(self, fmt: str, variant: str, breaks: bool, slug: str) -> dict:
        fmt_cfg = self.data["platforms"]["formats"][fmt]
        cw, ch = fmt_cfg["canvas"]
        ctx, problems, record = self.build_context(fmt, variant)
        ctx["breaks"] = breaks
        result = {"format": fmt, "variant": variant, "breaks": "given" if breaks else "free", "problems": problems, **record}
        if problems:
            return result
        body, css = bc_layouts.LAYOUTS[fmt](ctx, variant)
        page_html = sk_browser.page_html(
            body,
            css=self.plan.css() + sk_layout.CJK_CSS + css,
            lang=self.info["lang"],
            fonts=sk_browser.font_specs(self.plan),
            scripts=sk_layout.FIT_JS + sk_layout.AUDIT_JS,
            title="bento-cover-%s" % fmt,
        )
        page = self.work / ("%s-%s-%s.html" % (fmt, variant, "g" if breaks else "f"))
        page.write_text(page_html, encoding="utf-8")
        report = self.browser.report(page, cw, ch)
        result["problems"] = bc_check.problems(report, fmt_cfg["keepouts"])
        if result["problems"]:
            return result

        png = self.stage / ("%s_%s_%s.png" % (slug, fmt, self.info["lang"]))
        self.browser.screenshot(page, png, cw, ch, scale=self.scale)
        box = bc_check.main_box(report)
        measured = bc_check.small_contrast(png, box, fmt_cfg) if box else 0.0
        result["small_contrast"] = measured
        min_c = fmt_cfg["min_small_contrast"]
        if measured < min_c:
            result["problems"] = [
                "main title contrast at smallest list size is %.1f:1 (needs %.1f:1)" % (measured, min_c)
            ]
            png.unlink(missing_ok=True)
            return result

        px = bc_check.main_px(report)
        verdicts = bc_check.list_verdicts(px, fmt_cfg, self.cjk)
        if not all(v["pass"] for v in verdicts):
            result["problems"] = ["main title is too small at phone list sizes (%.1f px on canvas)" % px]
            png.unlink(missing_ok=True)
            return result

        jpg = png.with_suffix(".jpg")
        q = save_jpg(png, jpg)
        result.update(
            png=png,
            jpg=jpg,
            jpg_quality=q,
            main_px=px,
            main_box=box,
            verdicts=verdicts,
            pixel_size=[cw * self.scale, ch * self.scale],
        )
        return result

    def render_format(self, fmt: str, slug: str) -> dict:
        order = [self.info["variant"]] + [v for v in bc_brief.VARIANTS if v != self.info["variant"]]
        attempts = []
        for variant in order:
            for breaks in (True, False):
                if not breaks and (
                    len(self.info["lines"]) < 2
                    or self.info["lang"] in KEEP_BREAKS
                    or not any(h in p for p in attempts[-1]["problems"] for h in REFLOW_HINTS)
                ):
                    break
                res = self.attempt(fmt, variant, breaks, slug)
                attempts.append({k: v for k, v in res.items() if k not in ("png", "jpg", "verdicts", "main_box")})
                if res["problems"]:
                    continue
                if not breaks:
                    self.notes.append(
                        "%s: given line breaks did not fit layout %s, so lines were balanced automatically." % (fmt, variant)
                    )
                if res.get("upscale", 0) > bc_crop.SOFT_UPSCALE:
                    self.notes.append(
                        "%s: screenshot enlarged %.1fx at this resolution; a larger source will look sharper."
                        % (fmt, res["upscale"])
                    )
                res["attempts"] = attempts
                return res
        return {"format": fmt, "failed": True, "attempts": attempts}


def run(args, browser_path: str, stage: Path) -> list[str]:
    data = assets()
    info, plan = load(args, data)
    slug = slugify(info["topic"])
    job = CoverJob(args, info, data, plan, browser_path, stage)
    try:
        job.prepare_images()
        results = [job.render_format(fmt, slug) for fmt in info["formats"]]
        failed = [r for r in results if r.get("failed")]
        if failed:
            lines = []
            for r in failed:
                tried = "; ".join(
                    "layout %s (%s breaks): %s" % (a["variant"], a["breaks"], ", ".join(a["problems"]))
                    for a in r["attempts"]
                )
                lines.append("Format %s has no passing layout: %s." % (r["format"], tried))
            lines.append("Shorten text.main, adjust line breaks with |, or supply a larger screenshot, then rerun.")
            raise RunError(lines)

        check_png = stage / ("%s_preview-check.png" % slug)
        bc_check.preview_sheet(
            results,
            info,
            data["platforms"],
            job.work,
            check_png,
            job.browser,
            plan.css(),
            "bc-body",
            sk_browser.font_specs(plan),
        )

        record = build_summary(info, results, plan, job, data, check_png)
        (stage / "cover-run.json").write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
        (stage / "readability-check.md").write_text(render_report(record), encoding="utf-8")
        profile_next = {
            "theme": info["theme"],
            "lang": info["lang"],
            "brand": {
                "channel": info["channel"],
                "colors": info["colors"],
            },
        }
        (stage / "channel-profile.json").write_text(json.dumps(profile_next, ensure_ascii=False, indent=2), encoding="utf-8")
    finally:
        job.close()

    lines = [
        "Made %d bento-cards tutorial cover(s) (%s, theme %s) for: %s"
        % (len(results), ", ".join(info["formats"]), info["theme"], info["topic"])
    ]
    for r in results:
        smallest = r["verdicts"][-1]
        lines.append(
            "  %s  %dx%d (layout %s): title %d px, %.1f px at %dx%d (%s), contrast %.1f:1 -> %s, %s"
            % (
                r["format"],
                r["pixel_size"][0],
                r["pixel_size"][1],
                r["variant"],
                round(r["main_px"]),
                smallest["shown_px"],
                smallest["size"][0],
                smallest["size"][1],
                "readable" if smallest["pass"] else "too small",
                r["small_contrast"],
                r["png"].name,
                r["jpg"].name,
            )
        )
    lines.append("Preview & readability check: %s, readability-check.md" % check_png.name)
    for note in record["notes"]:
        lines.append("Note: " + note)
    return lines


def build_summary(info, results, plan, job, data, check_png: Path) -> dict:
    fonts_used = {}
    for key, table in plan.faces.items():
        for weight, face in table.items():
            fonts_used["%s %d" % (key, weight)] = "%s (%s)" % (face.full, Path(face.path).name)

    notes_list = list(dict.fromkeys(job.notes))
    notes_list.append(
        "YouTube 16:9 follows YouTube Help 72431 (pass --scale 2 for 3840x2160 4K). "
        "9:16 keeps core cards inside the center 3:4 crop; 3:4 edges and bottom bar are Skilland defaults."
    )
    notes_list.append(
        "Rights reminder: use only screenshots you own or have permission to show, confirm consent for any identifiable person, "
        "avoid film/TV stills and third-party trademarks as hooks, and upload these drafts manually."
    )
    return {
        "topic": info["topic"],
        "lang": info["lang"],
        "theme": info["theme"],
        "variant": info["variant"],
        "formats": info["formats"],
        "scale": job.scale,
        "lines": info["lines"],
        "accent": info["accent"],
        "badge": info["badge"],
        "duration": info["duration"],
        "outcome": info["outcome"],
        "steps": info["steps"],
        "highlights": info["highlights"],
        "tools_badges": info["tools_badges"],
        "channel": info["channel"],
        "facts": info["facts"],
        "no_screenshot": info["no_screenshot"],
        "screenshots": [
            {
                "n": s["n"],
                "file": Path(s["shot"]["path"]).name,
                "source": s["shot"]["source"],
                "size": list(s["image"].size),
                "blurred_areas": len(s["shot"]["redact"]),
            }
            for s in job.shots
        ],
        "cutout": bool(job.cutout_uri),
        "preview_check": check_png.name,
        "outputs": [
            {k: (v.name if isinstance(v, Path) else v) for k, v in r.items() if k != "main_box"}
            for r in results
        ],
        "fonts": fonts_used,
        "notes": notes_list,
        "browser_runs": [{k: v for k, v in entry.items() if k != "args"} for entry in job.browser.log],
    }


def render_report(record: dict) -> str:
    out = [
        "# Bento Cards Tutorial Cover — Readability Check: %s" % record["topic"],
        "",
        "Language: `%s` | Theme: `%s` | Scale: `%dx` | Formats: `%s`"
        % (record["lang"], record["theme"], record["scale"], ", ".join(record["formats"])),
        "",
        "## Bento Card Content",
        "",
        "- Main title: %s" % " / ".join(record["lines"]),
    ]
    if record["accent"]:
        out.append("- Accent highlight: %s" % record["accent"])
    if record["badge"]:
        out.append("- Step / metric tile: %s" % record["badge"])
    if record["duration"]:
        out.append("- Duration badge: %s" % record["duration"])
    if record["outcome"]:
        out.append("- Outcome card: %s" % record["outcome"])
    if record["channel"]:
        out.append("- Channel: %s" % record["channel"])
    if record["highlights"]:
        out.append("- Highlight chips: %s" % ", ".join(record["highlights"]))
    if record["tools_badges"]:
        out.append("- Tool badges: %s" % ", ".join(record["tools_badges"]))
    if record["steps"]:
        out.append("- Steps: %s" % " -> ".join(record["steps"]))
    if record["facts"]:
        out.append("- Supporting facts for numbers: %s" % "; ".join(record["facts"]))

    out += [
        "",
        "## Formats, Safe Zones & Mobile Thumbnail Readability",
        "",
        "| Format | Pixels | Layout | Title px | Smallest list size | Contrast | Files |",
        "|---|---|---|---|---|---|---|",
    ]
    for item in record["outputs"]:
        smallest = item["verdicts"][-1]
        sm_txt = "%dx%d: %.1f px (%s)" % (
            smallest["size"][0],
            smallest["size"][1],
            smallest["shown_px"],
            "readable" if smallest["pass"] else "too small",
        )
        out.append(
            "| %s | %dx%d | %s | %d px | %s | %.1f:1 | %s, %s |"
            % (
                item["format"],
                item["pixel_size"][0],
                item["pixel_size"][1],
                item["variant"],
                round(item["main_px"]),
                sm_txt,
                item["small_contrast"],
                item["png"],
                item["jpg"],
            )
        )

    out += ["", "## Screenshots & Redactions", ""]
    if record["screenshots"]:
        for s in record["screenshots"]:
            out.append(
                "- %d. `%s` (source: %s, %dx%d, %d area(s) blurred)"
                % (s["n"], s["file"], s["source"], s["size"][0], s["size"][1], s["blurred_areas"])
            )
    else:
        out.append("- Modular Bento step-grid mode (`no_screenshot: true`).")

    out += ["", "## Pre-publish Checklist", ""]
    out += [
        "- Inspect `%s` to verify every card clears red/orange keepout zones and reads clearly in phone lists."
        % record["preview_check"],
        "- Confirm you own or have permission for every screenshot and consent from every identifiable person.",
        "- Confirm no film/TV stills, unapproved third-party trademarks, or exaggerated clickbait phrasing appear.",
        "- Upload these drafts manually in YouTube Studio, Shorts, Reels, Douyin, WeChat Channels or RedNote.",
        "",
        "## Notes",
        "",
    ] + ["- " + n for n in record["notes"]] + [""]
    return "\n".join(out)
