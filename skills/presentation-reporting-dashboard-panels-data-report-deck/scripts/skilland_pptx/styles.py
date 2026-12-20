"""Styles: colours, fonts, type roles and page geometry. Three base styles share one set of
layout rules; a brand profile can change the accent colours and the Latin faces.

Sizes are for 16:9 slides shown on a screen ("present"). "read" is denser, for decks people
read on their own; a Skill can raise minimum sizes (classroom projection) with with_roles().
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace

from .richtext import TypeSpec

HEX = re.compile(r"^#?[0-9A-Fa-f]{6}$")


@dataclass
class Palette:
    background: str
    surface: str  # cards and table bands
    surface_alt: str
    text: str
    muted: str
    line: str
    accent: str
    accent2: str
    accent3: str
    accent4: str
    positive: str
    negative: str
    warning: str
    on_accent: str  # text on accent fills
    title: str
    dark: bool = False


@dataclass
class Geometry:
    margin_x: float
    title_y: float
    title_h: float
    content_y: float
    content_bottom: float
    footer_y: float
    gutter: float = 24.0


@dataclass
class Style:
    key: str
    label: str
    palette: Palette
    heading_family: str
    body_family: str
    roles: dict
    cover: str = "band"  # band, rule, block
    section: str = "numeral"  # numeral, band
    card_radius: float = 0.08  # roundRect adjust as a share of the short side
    title_rule: bool = True
    kicker: bool = True
    notes: dict = field(default_factory=dict)

    def role(self, name: str) -> TypeSpec:
        return self.roles[name]

    def with_roles(self, **changes) -> "Style":
        """Copy with some roles replaced or changed, e.g. with_roles(body={"min_size": 24})."""
        roles = dict(self.roles)
        for name, value in changes.items():
            if isinstance(value, TypeSpec):
                roles[name] = value
            elif isinstance(value, dict):
                roles[name] = replace(roles[name], **value)
            else:
                raise TypeError(f"role {name}: give a TypeSpec or a dict of changes")
        return replace(self, roles=roles)

    def with_brand(self, profile: dict) -> "Style":
        """Apply a brand profile: {"colors": {"accent": "#0F766E", ...}, "fonts": {"heading": ..., "body": ...}}.
        Unknown keys are ignored; colours must be six-digit hex values."""
        palette = self.palette
        colors = profile.get("colors") or {}
        changes = {}
        for key, value in colors.items():
            if key in Palette.__dataclass_fields__ and key != "dark":
                if not isinstance(value, str) or not HEX.match(value):
                    raise ValueError(f"brand colour {key}: use a six-digit hex value such as #0F766E")
                changes[key] = value.lstrip("#").upper()
        if changes:
            palette = replace(palette, **changes)
        fonts = profile.get("fonts") or {}
        heading = fonts.get("heading", self.heading_family)
        body = fonts.get("body", self.body_family)
        roles = {}
        for name, spec in self.roles.items():
            family = heading if spec.family == self.heading_family else body
            color = spec.color
            for field_name, old in self.palette.__dict__.items():
                if old == spec.color and field_name in changes:
                    color = changes[field_name]
                    break
            bullet = spec.bullet_color
            if bullet == self.palette.accent and "accent" in changes:
                bullet = changes["accent"]
            roles[name] = replace(spec, family=family, color=color, bullet_color=bullet)
        return replace(self, palette=palette, heading_family=heading, body_family=body, roles=roles)


def geometry(size: str) -> Geometry:
    if size == "4:3":
        return Geometry(margin_x=40.0, title_y=28.0, title_h=86.0, content_y=128.0, content_bottom=488.0, footer_y=504.0, gutter=20.0)
    return Geometry(margin_x=48.0, title_y=28.0, title_h=84.0, content_y=128.0, content_bottom=488.0, footer_y=504.0, gutter=24.0)


FLOOR_SIZE = 10.0  # no role goes below the checker's default minimum (check.check_file min_size)


def _roles(p: Palette, heading: str, body: str, density: str) -> dict:
    present = density == "present"
    s = 1.0 if present else 0.82

    def spec(size, minimum, factor, *, bold=False, color=None, family=None, **kw) -> TypeSpec:
        return TypeSpec(
            size=max(FLOOR_SIZE, round(size * s * 2) / 2),
            min_size=max(FLOOR_SIZE, round(minimum * (1.0 if present else 0.9) * 2) / 2),
            line_factor=factor,
            bold=bold,
            color=color or p.text,
            family=family or body,
            **kw,
        )

    return {
        "cover_title": spec(48, 28, 1.12, bold=True, color=p.title, family=heading, max_lines=3, balance=True),
        "cover_subtitle": spec(22, 15, 1.3, color=p.muted, orphans=True),
        "cover_meta": spec(15, 11, 1.3, color=p.muted),
        "kicker": spec(13, 10, 1.2, bold=True, color=p.accent),
        "section_number": spec(88, 44, 1.0, bold=True, color=p.accent, family=heading, max_lines=1),
        "section_title": spec(40, 26, 1.15, bold=True, color=p.title, family=heading, max_lines=3, balance=True),
        "section_subtitle": spec(20, 14, 1.35, color=p.muted, orphans=True),
        "title": spec(30, 22, 1.15, bold=True, color=p.title, family=heading, max_lines=2, balance=True),
        "body": spec(22, 16, 1.4, space_before=0.45, bullet_color=p.accent, orphans=True),
        "body_small": spec(18, 13, 1.4, space_before=0.35, bullet_color=p.accent, orphans=True),
        "card_title": spec(19, 13, 1.25, bold=True, color=p.title, balance=True),
        "card_body": spec(16, 12, 1.4, space_before=0.3, bullet_color=p.accent, orphans=True),
        "caption": spec(13, 10, 1.35, color=p.muted, orphans=True),
        "footer": spec(10.5, 10, 1.2, color=p.muted, max_lines=1),
        "big_number": spec(60, 30, 1.05, bold=True, color=p.accent, family=heading, max_lines=1),
        "big_label": spec(16, 11, 1.35, color=p.text, max_lines=3),
        "big_delta": spec(14, 10, 1.25, bold=True, color=p.muted, max_lines=2),
        "table_header": spec(15, 12, 1.25, bold=True, color=p.on_accent),
        "table_body": spec(14, 12, 1.3),
        "chart_label": spec(14, 10, 1.25, max_lines=2),
        "chart_value": spec(14, 10, 1.2, bold=True, max_lines=1),
        "quote": spec(30, 20, 1.35, color=p.title, family=heading, balance=True),
        "attribution": spec(16, 12, 1.3, color=p.muted),
        "agenda_item": spec(22, 15, 1.3, max_lines=2),
        "agenda_number": spec(22, 15, 1.2, bold=True, color=p.accent, max_lines=1),
        "closing_title": spec(44, 26, 1.12, bold=True, color=p.title, family=heading, max_lines=3, balance=True),
        "note_text": spec(12, 10, 1.4),
    }


BASE = {
    "clarity": dict(
        label="Clarity",
        palette=Palette(
            background="FFFFFF", surface="F3F5F9", surface_alt="E7ECF4", text="1F2937", muted="5B6575",
            line="D5DBE5", accent="2459D8", accent2="0EA5A4", accent3="F59E0B", accent4="7C3AED",
            positive="15803D", negative="C2410C", warning="B45309", on_accent="FFFFFF", title="111827",
        ),
        heading="Noto Sans",
        body="Noto Sans",
        cover="band",
        section="numeral",
    ),
    "editorial": dict(
        label="Editorial",
        palette=Palette(
            background="F8F4EE", surface="EFE7DC", surface_alt="E6DACB", text="2D2620", muted="6B5E52",
            line="D8CBBB", accent="B4472A", accent2="2F6F62", accent3="C08A2D", accent4="5B4B8A",
            positive="2F6F62", negative="B4472A", warning="9A6A12", on_accent="FFFFFF", title="1E1914",
        ),
        heading="Noto Serif",
        body="Noto Sans",
        cover="rule",
        section="numeral",
    ),
    "midnight": dict(
        label="Midnight",
        palette=Palette(
            background="0F172A", surface="1B2638", surface_alt="243247", text="E2E8F0", muted="A3B0C2",
            line="334155", accent="2DD4BF", accent2="F59E0B", accent3="60A5FA", accent4="F472B6",
            positive="4ADE80", negative="FB7185", warning="FBBF24", on_accent="0F172A", title="F8FAFC", dark=True,
        ),
        heading="Noto Sans",
        body="Noto Sans",
        cover="block",
        section="band",
    ),
}


def get(key: str = "clarity", density: str = "present") -> Style:
    """One of the base styles: clarity, editorial or midnight."""
    if key not in BASE:
        raise ValueError(f"Unknown style {key!r}; use one of {', '.join(BASE)}")
    if density not in ("present", "read"):
        raise ValueError("density is present or read")
    base = BASE[key]
    palette = base["palette"]
    return Style(
        key=key,
        label=base["label"],
        palette=palette,
        heading_family=base["heading"],
        body_family=base["body"],
        roles=_roles(palette, base["heading"], base["body"], density),
        cover=base["cover"],
        section=base["section"],
    )


def names() -> list:
    return list(BASE)


def contrast_ratio(fg: str, bg: str) -> float:
    """WCAG contrast ratio of two RRGGBB colours."""

    def lum(hex_rgb: str) -> float:
        h = hex_rgb.lstrip("#")
        channels = []
        for i in (0, 2, 4):
            c = int(h[i:i + 2], 16) / 255
            channels.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
        r, g, b = channels
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    a, b = lum(fg), lum(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)
