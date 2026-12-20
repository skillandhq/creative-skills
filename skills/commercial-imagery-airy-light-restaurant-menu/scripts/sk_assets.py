"""Skilland scaffold: safe local asset binding for M4-HTML-SVG pure-function templates.

Copy into <skill>/scripts/ unchanged when binding local images/logos/screenshots into
HTML/SVG fragments produced by a pure core module (pure local assembly).

Security guarantees:
- Validates every local file path stays strictly inside allowed workspace root(s) via
  Path.resolve().is_relative_to(...) (no traversal or out-of-workspace symlink escape).
- Uses stdlib HTMLParser (never regex string splicing) to fill `data-asset-id` slots.
- Rejects active markup (<script>, <iframe>, <object>, <embed>, <base>, <link>),
  inline `on*=` event handlers, `javascript:` URIs, and external http(s):// URLs
  (SVG xmlns namespaces allowed).
- Standard library + optional Pillow for image resizing/redaction; zero network imports.
"""

from __future__ import annotations

import base64
import html as html_lib
from html.parser import HTMLParser
import io
import mimetypes
from pathlib import Path
import re

FORBIDDEN_TAGS = frozenset({"script", "iframe", "object", "embed", "base", "link"})
FORBIDDEN_ATTRS = frozenset({"srcset", "action", "formaction", "poster", "http-equiv", "xml:base", "ping"})
_SVG_NS_SCHEME = "http"
SVG_XMLNS = {
    "xmlns": _SVG_NS_SCHEME + "://www.w3.org/2000/svg",
    "xmlns:xlink": _SVG_NS_SCHEME + "://www.w3.org/1999/xlink",
}
MEDIA_TAG_ALLOW = frozenset({"img", "image"})
VOID_TAGS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
})
IMAGE_MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".svg": "image/svg+xml",
}
ASSET_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$")
SAFE_FRAGMENT_RE = re.compile(r"^#[A-Za-z0-9_.:-]+$")
URL_FUNC_RE = re.compile(r"url\(\s*(?:\"([^\"]*)\"|'([^']*)'|([^)]*))\s*\)", re.IGNORECASE)


class AssetBindingError(ValueError):
    """Raised when an asset path escapes workspace bounds or markup fails safety checks."""


def validate_workspace_path(path: str | Path, roots: list[Path] | tuple[Path, ...] | Path) -> Path:
    """Resolve `path` and enforce `is_relative_to` against at least one workspace root."""
    root_list = [roots] if isinstance(roots, (str, Path)) else list(roots)
    resolved_roots = [Path(r).resolve() for r in root_list if r]
    if not resolved_roots:
        raise AssetBindingError("At least one allowed workspace root must be provided.")
    target = Path(path).resolve()
    if not any(target.is_relative_to(root) for root in resolved_roots):
        raise AssetBindingError(f"Asset path escapes workspace boundary: {Path(path).name}")
    if not target.is_file():
        raise AssetBindingError(f"Asset file not found: {Path(path).name}")
    return target


def encode_image_data_uri(
    path: str | Path,
    roots: list[Path] | tuple[Path, ...] | Path,
    *,
    max_width: int = 1920,
    max_height: int = 1920,
    jpeg_quality: int = 90,
) -> str:
    """Validate path inside workspace roots and encode image as a base64 data URI."""
    target = validate_workspace_path(path, roots)
    suffix = target.suffix.lower()
    if suffix not in IMAGE_MIME:
        raise AssetBindingError(f"Unsupported image format: {target.name}")
    if suffix == ".svg":
        raw = target.read_bytes()
        lower = raw.decode("utf-8", errors="replace").lower()
        if "<script" in lower or "javascript:" in lower:
            raise AssetBindingError(f"Unsafe SVG asset rejected: {target.name}")
        return "data:image/svg+xml;base64," + base64.b64encode(raw).decode("ascii")
    try:
        from PIL import Image, ImageOps  # noqa: PLC0415
    except ImportError:
        raw = target.read_bytes()
        mime = IMAGE_MIME.get(suffix) or mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        return f"data:{mime};base64," + base64.b64encode(raw).decode("ascii")

    with Image.open(target) as opened:
        img = ImageOps.exif_transpose(opened)
        img.load()
        if img.width > max_width or img.height > max_height:
            ratio = min(max_width / float(img.width), max_height / float(img.height))
            nw = max(1, int(round(img.width * ratio)))
            nh = max(1, int(round(img.height * ratio)))
            img = img.resize((nw, nh), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
        if has_alpha:
            img.convert("RGBA").save(buf, format="PNG")
            mime = "image/png"
        else:
            img.convert("RGB").save(buf, format="JPEG", quality=jpeg_quality, optimize=True)
            mime = "image/jpeg"
        return f"data:{mime};base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _check_safe_attr(tag: str, name: str, value: str | None) -> None:
    low = name.lower()
    val = (value or "").strip()
    if low.startswith("on") or low in FORBIDDEN_ATTRS:
        raise AssetBindingError(f"Forbidden attribute `{name}` on <{tag}>.")
    if "javascript:" in val.lower():
        raise AssetBindingError(f"Forbidden javascript: URI in `{name}` on <{tag}>.")
    if low in SVG_XMLNS:
        if val != SVG_XMLNS[low]:
            raise AssetBindingError(f"Unexpected namespace `{val}` in `{name}`.")
        return
    if low in ("src", "href", "xlink:href"):
        if val and not SAFE_FRAGMENT_RE.fullmatch(val):
            raise AssetBindingError(f"Pre-populated external/media `{name}` on <{tag}> is not allowed; use data-asset-id.")
    if low == "style":
        if "@import" in val.lower() or "image-set" in val.lower():
            raise AssetBindingError(f"Forbidden CSS directive in style attribute on <{tag}>.")
        for match in URL_FUNC_RE.finditer(val):
            target = next((g.strip() for g in match.groups() if g is not None), "")
            if not SAFE_FRAGMENT_RE.fullmatch(target):
                raise AssetBindingError(f"External/non-fragment url() in style on <{tag}>.")


def _serialize_attr(name: str, value: str | None) -> str:
    if value is None:
        return name
    return f'{name}="{html_lib.escape(value, quote=True)}"'


class _SlotBinder(HTMLParser):
    def __init__(self, asset_uris: dict[str, str], *, strict: bool = True) -> None:
        super().__init__(convert_charrefs=False)
        self.asset_uris = asset_uris
        self.strict = strict
        self.out: list[str] = []
        self.bound_ids: set[str] = set()
        self.missing_ids: list[str] = []

    def _emit_tag(self, tag: str, attrs: list[tuple[str, str | None]], self_closing: bool) -> None:
        low_tag = tag.lower()
        if low_tag in FORBIDDEN_TAGS:
            raise AssetBindingError(f"Forbidden tag <{tag}> in assembled HTML/SVG.")
        clean_attrs: list[tuple[str, str | None]] = []
        asset_id: str | None = None
        asset_bg_id: str | None = None
        style_index: int | None = None

        for name, value in attrs:
            _check_safe_attr(tag, name, value)
            low_name = name.lower()
            if low_name == "data-asset-id":
                asset_id = (value or "").strip()
                if not ASSET_ID_RE.fullmatch(asset_id):
                    raise AssetBindingError(f"Invalid data-asset-id `{asset_id}`.")
            elif low_name == "data-asset-bg":
                asset_bg_id = (value or "").strip()
                if not ASSET_ID_RE.fullmatch(asset_bg_id):
                    raise AssetBindingError(f"Invalid data-asset-bg `{asset_bg_id}`.")
            if low_name == "style":
                style_index = len(clean_attrs)
            clean_attrs.append((name, value))

        if asset_id is not None:
            if low_tag not in MEDIA_TAG_ALLOW:
                raise AssetBindingError(f"data-asset-id is only allowed on <img> or <image>, got <{tag}>.")
            uri = self.asset_uris.get(asset_id)
            if uri is None:
                if self.strict:
                    raise AssetBindingError(f"Missing local asset for slot `{asset_id}`.")
                self.missing_ids.append(asset_id)
            else:
                self.bound_ids.add(asset_id)
                attr_name = "href" if low_tag == "image" else "src"
                clean_attrs = [(n, v) for n, v in clean_attrs if n.lower() not in ("src", "href", "xlink:href")]
                clean_attrs.append((attr_name, uri))

        if asset_bg_id is not None:
            uri = self.asset_uris.get(asset_bg_id)
            if uri is None:
                if self.strict:
                    raise AssetBindingError(f"Missing local asset for background slot `{asset_bg_id}`.")
                self.missing_ids.append(asset_bg_id)
            else:
                self.bound_ids.add(asset_bg_id)
                bg_rule = f"background-image:url('{uri}')"
                if style_index is not None:
                    old_style = (clean_attrs[style_index][1] or "").rstrip("; ")
                    merged = f"{old_style};{bg_rule}" if old_style else bg_rule
                    clean_attrs[style_index] = (clean_attrs[style_index][0], merged)
                else:
                    clean_attrs.append(("style", bg_rule))

        attr_str = "".join(" " + _serialize_attr(n, v) for n, v in clean_attrs)
        if self_closing and low_tag not in VOID_TAGS:
            self.out.append(f"<{tag}{attr_str} />")
        else:
            self.out.append(f"<{tag}{attr_str}>")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._emit_tag(tag, attrs, self_closing=False)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._emit_tag(tag, attrs, self_closing=True)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in FORBIDDEN_TAGS:
            raise AssetBindingError(f"Forbidden closing tag </{tag}>.")
        self.out.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        self.out.append(data)

    def handle_entityref(self, name: str) -> None:
        self.out.append(f"&{name};")

    def handle_charref(self, name: str) -> None:
        self.out.append(f"&#{name};")

    def handle_comment(self, data: str) -> None:
        # Strip HTML comments to keep output clean.
        pass

    def handle_decl(self, decl: str) -> None:
        if decl.lower().startswith("doctype"):
            self.out.append(f"<!{decl}>")


def bind_asset_slots(html_fragment: str, asset_uris: dict[str, str], *, strict: bool = True) -> str:
    """Safely bind `data-asset-id` / `data-asset-bg` slots in an HTML/SVG fragment."""
    for aid, uri in asset_uris.items():
        if not ASSET_ID_RE.fullmatch(aid):
            raise AssetBindingError(f"Invalid asset slot key `{aid}`.")
        if not (uri.startswith("data:image/") or uri.startswith("file:///")):
            raise AssetBindingError(f"Asset URI for `{aid}` must be a local data:image/ or file:/// URI.")
    parser = _SlotBinder(asset_uris, strict=strict)
    parser.feed(html_fragment)
    parser.close()
    return "".join(parser.out)


def extract_asset_slots(html_fragment: str) -> set[str]:
    """Return all `data-asset-id` and `data-asset-bg` identifiers referenced in `html_fragment`."""
    found: set[str] = set()

    class _Scanner(HTMLParser):
        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            for name, value in attrs:
                if name.lower() in ("data-asset-id", "data-asset-bg") and value:
                    found.add(value.strip())

        def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            self.handle_starttag(tag, attrs)

    scanner = _Scanner(convert_charrefs=True)
    scanner.feed(html_fragment)
    scanner.close()
    return found
