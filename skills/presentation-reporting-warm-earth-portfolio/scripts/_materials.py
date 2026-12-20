"""Local reader of the brief and its pictures.

Picture files never leave this machine. For each picture the brief names, this module checks that
the file is inside the workspace, measures it, and replaces the path by a slot id with the
picture's width and height; only that goes to the layout step. After the layout is back, the
pictures are prepared for the PPTX (upright, at most 2400 px on the long side).
"""

from __future__ import annotations

import copy
import io
import json
from pathlib import Path

import sk_assets

MAX_BRIEF_BYTES = 120 * 1024
MAX_SIDE = 2400
SUFFIXES = (".jpg", ".jpeg", ".png", ".webp")


class MaterialError(ValueError):
    """A brief or picture file that cannot be used; the message names the file."""


def load_brief(path: Path) -> dict:
    if not path.is_file():
        raise MaterialError("file not found: %s" % path.name)
    if path.stat().st_size > MAX_BRIEF_BYTES:
        raise MaterialError("the brief is larger than %d KB" % (MAX_BRIEF_BYTES // 1024))
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise MaterialError("not valid UTF-8 JSON (%s)" % exc) from None
    if not isinstance(data, dict):
        raise MaterialError("the top level must be a JSON object")
    return data


def _measure(raw_path: str, roots: list, label: str) -> tuple:
    from PIL import Image, ImageOps  # noqa: PLC0415

    cand = Path(raw_path).expanduser()
    if not cand.is_absolute():
        cand = roots[0] / cand
    try:
        target = sk_assets.validate_workspace_path(cand, roots)
    except sk_assets.AssetBindingError as exc:
        raise MaterialError("%s: %s" % (label, exc)) from None
    if target.suffix.lower() not in SUFFIXES:
        raise MaterialError("%s: %s is not a JPEG, PNG or WebP picture" % (label, target.name))
    try:
        with Image.open(target) as im:
            im = ImageOps.exif_transpose(im)
            width, height = im.size
    except Exception as exc:  # noqa: BLE001 - Pillow raises many types for damaged files
        raise MaterialError("%s: %s could not be read as a picture (%s)" % (label, target.name, exc)) from None
    return target, int(width), int(height)


def bind_slots(brief: dict, brief_dir: Path, workspace: Path) -> tuple:
    """Returns (brief without any path, {slot id: picture file}). Reads only picture sizes."""
    clean = copy.deepcopy(brief)
    roots = [brief_dir.resolve(), workspace.resolve()]
    files: dict = {}

    def bind(node, slot_id: str, label: str) -> None:
        if not isinstance(node, dict):
            return
        raw = node.pop("path", None)
        node.pop("slot", None)
        if raw is None or not str(raw).strip():
            raise MaterialError("%s: give the picture file in \"path\"" % label)
        target, width, height = _measure(str(raw).strip(), roots, label)
        files[slot_id] = target
        node["slot"] = {"id": slot_id, "w": width, "h": height}

    if clean.get("cover_image"):
        bind(clean["cover_image"], "cover", "cover_image")
    profile = clean.get("profile")
    if isinstance(profile, dict) and profile.get("portrait"):
        bind(profile["portrait"], "portrait", "profile.portrait")
    projects = clean.get("projects")
    if isinstance(projects, list):
        for p_i, project in enumerate(projects):
            images = project.get("images") if isinstance(project, dict) else None
            if isinstance(images, list):
                for i_i, image in enumerate(images):
                    if i_i >= 6 and isinstance(image, dict):
                        image.pop("path", None)
                        continue
                    bind(image, "w%02d-%d" % (p_i + 1, i_i + 1), "projects[%d].images[%d]" % (p_i, i_i))
    return clean, files


def prepare_picture(path: Path, paper_hex: str) -> bytes:
    """Upright JPEG bytes for the deck. Transparent areas are laid on the paper colour."""
    from PIL import Image, ImageOps  # noqa: PLC0415

    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            ground = Image.new("RGBA", im.size, tuple(int(paper_hex[i:i + 2], 16) for i in (0, 2, 4)) + (255,))
            im = Image.alpha_composite(ground, im)
        im = im.convert("RGB")
        if max(im.size) > MAX_SIDE:
            im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=88, optimize=True)
    return buf.getvalue()
