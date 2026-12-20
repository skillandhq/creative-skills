"""Brief checks, the shared step timeline, camera plans, captions and SRT for render.py.

Pure Python: reads only the brief dictionary and numbers passed in, never the recording itself.
"""
from __future__ import annotations

import colorsys
import math
import random
import re
from pathlib import Path

FPS = 30
KINDS = ("click", "type", "shortcut", "drag", "scroll")
LANGS = ("en", "zh", "ja", "ko")
CANVASES = {"16x9": (1920, 1080), "9x16": (1080, 1920)}
PRESETS = ("studio-spotlight", "blueprint-annotator", "marker-coach")
MAX_STEPS = 9
MAX_RATIO = 1.5      # output pixels per recording pixel while zoomed
MAX_ZOOM = 2.4       # relative to the overview
MIN_ZOOM = 1.15      # below this the camera stays wide
MOVE_GAP = 1.2       # seconds between the starts of two camera moves
OUT_GAP = 1.4        # gap that allows zoom-out then push-in
LINE_LIMITS = {"16x9": {"en": 42, "zh": 20, "ja": 20, "ko": 22}, "9x16": {"en": 32, "zh": 14, "ja": 14, "ko": 16}}
NO_LINE_START = set("，。、；：？！）」』】》〉・ー…％,.;:?!)]}'\"’”〕｝〙〗〟ゝゞーァィゥェォッャュョヮヵヶぁぃぅぇぉっゃゅょゎゕゖ々")
NO_LINE_END = set("（「『【《〈([{‘“〔｛")


class BriefError(ValueError):
    """A list of problems in the brief, written for the user."""

    def __init__(self, problems):
        super().__init__("\n".join(problems))
        self.problems = problems


# ---------------------------------------------------------------- geometry and curves

def bezier(x1: float, y1: float, x2: float, y2: float):
    def axis(t, a, b):
        return 3 * a * t * (1 - t) ** 2 + 3 * b * t * t * (1 - t) + t ** 3

    def ease(x: float) -> float:
        if x <= 0:
            return 0.0
        if x >= 1:
            return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if axis(mid, x1, x2) < x:
                lo = mid
            else:
                hi = mid
        return axis((lo + hi) / 2, y1, y2)

    return ease


def progress(t: float, t0: float, dur: float, curve=None) -> float:
    if dur <= 0:
        return 1.0 if t >= t0 else 0.0
    p = (t - t0) / dur
    p = max(0.0, min(1.0, p))
    return curve(p) if curve else p


def lerp(a, b, p):
    return a + (b - a) * p


def lerp_rect(a, b, p):
    return tuple(lerp(x, y, p) for x, y in zip(a, b))


def expand(rect, dx, dy=None):
    dy = dx if dy is None else dy
    x, y, w, h = rect
    return (x - dx, y - dy, w + 2 * dx, h + 2 * dy)


def union(rects):
    x0 = min(r[0] for r in rects)
    y0 = min(r[1] for r in rects)
    x1 = max(r[0] + r[2] for r in rects)
    y1 = max(r[1] + r[3] for r in rects)
    return (x0, y0, x1 - x0, y1 - y0)


def inter_area(a, b):
    w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return max(0.0, w) * max(0.0, h)


def inside(inner, outer, tol=0.5):
    return (inner[0] >= outer[0] - tol and inner[1] >= outer[1] - tol
            and inner[0] + inner[2] <= outer[0] + outer[2] + tol and inner[1] + inner[3] <= outer[1] + outer[3] + tol)


def to_out(rect, view, win):
    s = win[2] / view[2]
    return (win[0] + (rect[0] - view[0]) * s, win[1] + (rect[1] - view[1]) * s, rect[2] * s, rect[3] * s)


def point_out(x, y, view, win):
    s = win[2] / view[2]
    return (win[0] + (x - view[0]) * s, win[1] + (y - view[1]) * s)


# ---------------------------------------------------------------- colour

def hex_rgb(value: str):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgb_hex(rgb) -> str:
    return "#" + "".join(f"{max(0, min(255, round(c * 255))):02X}" for c in rgb)


def luminance(value: str) -> float:
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(c) for c in hex_rgb(value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _oklab(rgb):
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(c) for c in rgb)
    l_ = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m_ = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s_ = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
            1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
            0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_)


def _from_oklab(lab):
    L, a, b = lab
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    rgb = (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
           -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
           -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)

    def enc(c):
        c = max(0.0, min(1.0, c))
        return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055

    return tuple(enc(c) for c in rgb)


def fit_accent(accent: str, against: str, minimum: float):
    """Keep the brand hue; change only OKLCH lightness until the contrast reaches minimum."""
    if contrast(accent, against) >= minimum:
        return accent, False
    L, a, b = _oklab(hex_rgb(accent))
    darker = luminance(against) > 0.4
    for _ in range(100):
        L += -0.01 if darker else 0.01
        candidate = rgb_hex(_from_oklab((L, a, b)))
        if contrast(candidate, against) >= minimum:
            return candidate, True
    return accent, False


def rgba(value: str, alpha: float) -> str:
    r, g, b = (round(c * 255) for c in hex_rgb(value))
    return f"rgba({r},{g},{b},{alpha:.3f})"


def hue_shift(value: str, amount: float) -> str:
    r, g, b = hex_rgb(value)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return rgb_hex(colorsys.hls_to_rgb((h + amount) % 1, l, s))


# ---------------------------------------------------------------- brief

def _num(value, name, problems, minimum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        problems.append(f"{name} must be a number of seconds / {name} 要写成秒数")
        return None
    if minimum is not None and value < minimum:
        problems.append(f"{name} must be ≥ {minimum} / {name} 不能小于 {minimum}")
        return None
    return float(value)


def _rect(value, name, problems):
    if (not isinstance(value, (list, tuple)) or len(value) != 4
            or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value)):
        problems.append(f"{name} must be [x, y, w, h] in recording pixels / {name} 要写成录屏像素 [x, y, w, h]")
        return None
    x, y, w, h = (float(v) for v in value)
    if w <= 0 or h <= 0:
        problems.append(f"{name} needs a positive width and height / {name} 的宽高要大于 0")
        return None
    return (x, y, w, h)


def word_count(text: str, lang: str) -> int:
    if lang in ("zh", "ja"):
        return len(re.sub(r"\s", "", text))
    return len(text.split())


def load_brief(data: dict, brief_dir: Path) -> dict:
    """Validate the brief and fill defaults. Raises BriefError with every problem found."""
    problems: list[str] = []
    if not isinstance(data, dict):
        raise BriefError(["The brief must be a JSON object / 简报要是一个 JSON 对象"])
    out: dict = {}
    recording = data.get("recording")
    if not isinstance(recording, str) or not recording.strip():
        problems.append("recording: give the path of your screen recording / recording：写录屏文件的路径")
    else:
        path = Path(recording)
        out["recording"] = path if path.is_absolute() else (brief_dir / path)
    out["product_name"] = str(data.get("product_name") or "").strip()
    out["guide_title"] = str(data.get("guide_title") or "").strip()
    if not out["guide_title"]:
        problems.append("guide_title: one line naming the task, for example \"Set up reminders\" / guide_title：一句话写这条教程做什么")
    out["doc_version"] = str(data.get("doc_version") or "").strip()
    lang = data.get("lang", "en")
    if lang not in LANGS:
        problems.append(f"lang must be one of {', '.join(LANGS)} / lang 只能是 {', '.join(LANGS)}")
        lang = "en"
    out["lang"] = lang
    preset = data.get("preset", "studio-spotlight")
    if preset not in PRESETS:
        problems.append(f"preset must be one of {', '.join(PRESETS)} / preset 只能是 {', '.join(PRESETS)}")
        preset = PRESETS[0]
    out["preset"] = preset
    out["variant"] = str(data.get("variant", "auto"))
    out["palette"] = str(data.get("palette", "auto"))
    seed = data.get("seed", 1)
    out["seed"] = seed if isinstance(seed, int) and not isinstance(seed, bool) else 1
    canvas = data.get("canvas", ["16x9", "9x16"])
    if isinstance(canvas, str):
        canvas = ["16x9", "9x16"] if canvas == "both" else [canvas]
    if not isinstance(canvas, list) or not canvas or any(c not in CANVASES for c in canvas):
        problems.append("canvas must be 16x9, 9x16 or both / canvas 只能是 16x9、9x16 或 both")
        canvas = ["16x9"]
    out["canvas"] = list(dict.fromkeys(canvas))
    out["agenda"] = data.get("agenda")
    out["recap"] = data.get("recap", True) is not False
    out["steps_confirmed"] = data.get("steps_confirmed") is True
    out["brand_profile"] = data.get("brand_profile")

    raw_steps = data.get("steps")
    steps = []
    if not isinstance(raw_steps, list) or not raw_steps:
        problems.append("steps: list each step with title, t_click and target / steps：逐步写 title、t_click 和 target")
        raw_steps = []
    if len(raw_steps) > MAX_STEPS:
        problems.append(f"{len(raw_steps)} steps: one video holds at most {MAX_STEPS}. Split the recording into parts of "
                        f"≤ {MAX_STEPS} steps and render each part with the same task ID / 一段视频最多 {MAX_STEPS} 步，"
                        "请按功能切成几段，用同一个任务号分别生成")
    for i, item in enumerate(raw_steps, 1):
        name = f"steps[{i}]"
        if not isinstance(item, dict):
            problems.append(f"{name} must be an object / {name} 要是对象")
            continue
        title = str(item.get("title") or "").strip()
        if not title:
            problems.append(f"{name}.title is missing / {name} 缺 title")
        click = _num(item.get("t_click"), f"{name}.t_click", problems, 0)
        target = _rect(item.get("target"), f"{name}.target", problems) if "target" in item else None
        if "target" not in item:
            problems.append(f"{name}.target is missing: run --inspect and read the box from the gridded frames / "
                            f"{name} 缺 target：先用 --inspect 抽帧，从网格图读出目标框")
        kind = item.get("kind", "click")
        if kind not in KINDS:
            problems.append(f"{name}.kind must be one of {', '.join(KINDS)} / {name}.kind 只能是 {', '.join(KINDS)}")
            kind = "click"
        step = {"index": i, "title": title, "detail": str(item.get("detail") or "").strip(), "t_click": click,
                "target": target, "kind": kind, "keys": [str(k) for k in item.get("keys") or []],
                "tip": str(item.get("tip") or "").strip(), "label": str(item.get("label") or "").strip(),
                "source": item.get("source", "user")}
        for key in ("t_start", "t_result"):
            if key in item and item[key] is not None:
                step[key] = _num(item[key], f"{name}.{key}", problems, 0)
        if kind == "drag":
            step["from"] = _rect(item.get("from"), f"{name}.from", problems) if "from" in item else None
            if "from" not in item:
                problems.append(f"{name}: a drag step needs from [x, y, w, h] / {name} 是拖拽，要写起点 from")
        if kind == "shortcut" and not step["keys"]:
            problems.append(f"{name}: a shortcut step needs keys, for example [\"Ctrl\", \"K\"] / {name} 是快捷键，要写 keys")
        if step["source"] not in ("user", "agent_confirmed"):
            problems.append(f"{name}.source must be user or agent_confirmed / {name}.source 只能是 user 或 agent_confirmed")
        steps.append(step)
    if steps and any(s["source"] == "agent_confirmed" for s in steps) and not out["steps_confirmed"]:
        problems.append("Some step times or boxes were read by the Agent. Show the full step table to the user, then set "
                        "\"steps_confirmed\": true / 有步骤的时间或目标框是 Agent 读出的：先把整张步骤表给用户确认一次，"
                        "再写 \"steps_confirmed\": true")
    clicks = [s["t_click"] for s in steps if s.get("t_click") is not None]
    if clicks != sorted(clicks):
        problems.append("Steps must be in time order of t_click / 步骤要按 t_click 的时间顺序排列")
    out["steps"] = steps

    masks = []
    raw_masks = data.get("masks") or []
    if not isinstance(raw_masks, list):
        problems.append("masks must be a list / masks 要是列表")
        raw_masks = []
    for i, item in enumerate(raw_masks, 1):
        name = f"masks[{i}]"
        if not isinstance(item, dict):
            problems.append(f"{name} must be an object / {name} 要是对象")
            continue
        mode = item.get("mode", "mosaic")
        if mode not in ("solid", "mosaic"):
            problems.append(f"{name}.mode must be solid or mosaic / {name}.mode 只能是 solid 或 mosaic")
        start = _num(item.get("start", 0), f"{name}.start", problems, 0)
        end = _num(item.get("end"), f"{name}.end", problems, 0) if "end" in item else None
        frames = []
        if "keyframes" in item:
            for k, key in enumerate(item.get("keyframes") or [], 1):
                if not isinstance(key, dict):
                    problems.append(f"{name}.keyframes[{k}] must be an object")
                    continue
                t = _num(key.get("t"), f"{name}.keyframes[{k}].t", problems, 0)
                box = _rect(key.get("box"), f"{name}.keyframes[{k}].box", problems)
                if t is not None and box:
                    frames.append((t, box))
            frames.sort()
        else:
            box = _rect(item.get("box"), f"{name}.box", problems)
            if box:
                frames = [(start or 0.0, box)]
        masks.append({"index": i, "label": str(item.get("label") or f"Mask {i}"), "mode": mode, "start": start or 0.0,
                      "end": end, "keyframes": frames, "confirmed": item.get("confirmed") is True,
                      "category": str(item.get("category") or "")})
    out["masks"] = masks
    review = data.get("privacy_review") or {}
    out["privacy_review"] = review if isinstance(review, dict) else {}

    captions = data.get("captions") or {"mode": "titles"}
    if not isinstance(captions, dict):
        problems.append("captions must be an object / captions 要是对象")
        captions = {"mode": "titles"}
    mode = captions.get("mode", "titles")
    if mode not in ("script", "srt", "titles", "none"):
        problems.append("captions.mode must be script, srt, titles or none / captions.mode 只能是 script、srt、titles 或 none")
        mode = "titles"
    cap = {"mode": mode, "burn": captions.get("burn", True) is not False and mode != "none"}
    if mode == "script":
        lines = captions.get("script")
        if not isinstance(lines, list) or not lines:
            problems.append("captions.script: list the narration lines with their start times / captions.script：逐句写讲解稿和开始时间")
            lines = []
        cues = []
        for k, line in enumerate(lines, 1):
            if not isinstance(line, dict) or not str(line.get("text") or "").strip():
                problems.append(f"captions.script[{k}] needs text / captions.script[{k}] 缺 text")
                continue
            start = line.get("start")
            step_no = line.get("step")
            if start is None and isinstance(step_no, int) and 1 <= step_no <= len(steps):
                start = None
                cues.append({"text": str(line["text"]).strip(), "start": None, "step": step_no, "end": line.get("end")})
                continue
            start = _num(start, f"captions.script[{k}].start", problems, 0)
            end = line.get("end")
            if end is not None:
                end = _num(end, f"captions.script[{k}].end", problems, 0)
            cues.append({"text": str(line["text"]).strip(), "start": start, "end": end})
        cap["script"] = cues
    elif mode == "srt":
        srt = captions.get("srt")
        if not isinstance(srt, str) or not srt.strip():
            problems.append("captions.srt: give the path of your SRT file / captions.srt：写 SRT 文件路径")
        else:
            p = Path(srt)
            cap["srt"] = p if p.is_absolute() else brief_dir / p
    out["captions"] = cap
    if problems:
        raise BriefError(problems)
    return out


def parse_srt(text: str) -> list[dict]:
    cues = []
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").replace("\ufeff", "").strip())
    stamp = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")
    for block in blocks:
        lines = [line for line in block.split("\n") if line.strip()]
        for i, line in enumerate(lines):
            m = stamp.search(line)
            if m:
                g = [int(v) for v in m.groups()]
                start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
                end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
                text_lines = lines[i + 1:]
                if text_lines:
                    cues.append({"start": start, "end": end, "text": " ".join(text_lines), "lines": text_lines})
                break
    return cues


def step_times(steps: list[dict], duration: float) -> None:
    """Fill t_start, t_result and t_end on each step (seconds in the recording)."""
    prev_result = -1.0
    for i, s in enumerate(steps):
        click = s["t_click"]
        if s.get("t_result") is None or s["t_result"] < click:
            s["t_result"] = click + 0.4
        if s.get("t_start") is None:
            s["t_start"] = max(0.0, click - 1.5, prev_result + 0.3)
        s["t_start"] = min(s["t_start"], click)
        prev_result = s["t_result"]
    for i, s in enumerate(steps):
        s["t_end"] = steps[i + 1]["t_start"] if i + 1 < len(steps) else duration


def check_targets(steps: list[dict], masks: list[dict], rec: dict) -> list[str]:
    problems = []
    W, H, D = rec["width"], rec["height"], rec["duration"]
    for s in steps:
        x, y, w, h = s["target"]
        if x < -1 or y < -1 or x + w > W + 1 or y + h > H + 1:
            problems.append(f"Step {s['index']}: target {list(s['target'])} lies outside the {W}×{H} recording / "
                            f"第 {s['index']} 步的目标框超出录屏 {W}×{H}")
        if s["t_click"] > D:
            problems.append(f"Step {s['index']}: t_click {s['t_click']} is after the end ({D:.2f} s) / 第 {s['index']} 步的点击时间晚于录屏结尾")
    for m in masks:
        for _, (x, y, w, h) in m["keyframes"]:
            if x < -1 or y < -1 or x + w > W + 1 or y + h > H + 1:
                problems.append(f"Mask {m['index']} ({m['label']}): box lies outside the recording / 打码框超出录屏")
    return problems


# ---------------------------------------------------------------- choices (seeded)

def choose(brief: dict, style: dict, canvas: str, can_zoom: bool, portrait: bool) -> dict:
    """Pick variant, palette, recap style and click-mark set. Same seed gives the same choices."""
    seed = brief["seed"]
    rng = random.Random(f"{brief['preset']}:{seed}")
    variants = list(style["variants"])
    steps = len(brief["steps"])
    wanted = brief["variant"]
    reason = "requested"
    if wanted not in variants:
        wanted = None
    if brief["preset"] == "studio-spotlight" and not can_zoom:
        variant, reason = "C", "recording too small to push in; magnifier"
    elif wanted:
        variant = wanted
    elif portrait and "B" in variants:
        variant, reason = "B", "portrait recording"
    elif steps <= 3 and "B" in variants:
        variant, reason = "B", "three steps or fewer"
    else:
        pool = [v for v in variants if v != "C"]
        variant, reason = pool[(seed - 1) % len(pool)], "seed"
    recaps = style["recaps"]
    combos = [(v, r) for v in [v for v in variants if v != "C"] for r in recaps]
    recap = recaps[(seed - 1 + (seed - 1) // len(recaps)) % len(recaps)]
    palette = brief["palette"] if brief["palette"] in style["palettes"] else ["main", "r1", "r2"][(seed - 1) % 3]
    marks = style["marks"][rng.randrange(len(style["marks"]))]
    agenda = brief["agenda"] if isinstance(brief["agenda"], bool) else (variant == "B" and brief["preset"] == "studio-spotlight")
    return {"variant": variant, "variant_reason": reason, "palette": palette, "recap": recap, "marks": marks,
            "agenda": agenda, "recap_on": brief["recap"], "seed": seed, "combos": len(combos),
            "side_pref": "left" if rng.random() < 0.5 else "right", "tilt": rng.choice([1, -1])}


# ---------------------------------------------------------------- camera

def wide_view(rec, win):
    rw, rh = rec["width"], rec["height"]
    r0 = min(win[2] / rw, win[3] / rh)
    w, h = win[2] / r0, win[3] / r0
    return (rw - w) / 2, (rh - h) / 2, w, h


def zoom_limits(rec, win):
    r0 = min(win[2] / rec["width"], win[3] / rec["height"])
    s_max = min(MAX_RATIO, MAX_ZOOM * r0)
    return r0, s_max, s_max / r0 >= MIN_ZOOM


def frame_view(target, rec, win, focus):
    """View rectangle (recording px) that puts the target, padded by 40 %, inside the focus area."""
    r0, s_max, can = zoom_limits(rec, win)
    if not can:
        return None
    x, y, w, h = target
    e = expand(target, 0.4 * w, 0.4 * h)
    s = min(focus[2] / e[2], focus[3] / e[3], s_max)
    if s < r0 * MIN_ZOOM:
        return None
    vw, vh = win[2] / s, win[3] / s
    ecx, ecy = e[0] + e[2] / 2, e[1] + e[3] / 2
    fcx = (focus[0] + focus[2] / 2 - win[0]) / s
    fcy = (focus[1] + focus[3] / 2 - win[1]) / s
    vx, vy = ecx - fcx, ecy - fcy
    rw, rh = rec["width"], rec["height"]
    vx = max(0.0, min(rw - vw, vx)) if vw <= rw else (rw - vw) / 2
    vy = max(0.0, min(rh - vh, vy)) if vh <= rh else (rh - vh) / 2
    return (vx, vy, vw, vh)


def shot_box(step):
    """What the camera must show for a step: a drag needs its start and its drop target in view."""
    if step["kind"] == "drag" and step.get("from"):
        return union([step["from"], step["target"]])
    return step["target"]


def plan_camera(steps, rec, layout, motion, smooth=True):
    """Shared step timeline: groups, camera moves (or cuts) and the per-step focus move."""
    win, focus = layout["win"], layout["focus"]
    wide = wide_view(rec, win)
    r0, s_max, can_zoom = zoom_limits(rec, win)
    if smooth:
        push, travel, out = motion["push"], motion["travel"], motion["out"]
        before = motion["arrive_before"]
    else:
        push = travel = out = 0.0
        before = motion["cut_before"]
    groups = []
    for s in steps:
        arrive = s["t_click"] - before
        if groups:
            g = groups[-1]
            view = g["view"]
            if view is not None and inside(to_out(shot_box(s), view, win), focus):
                g["steps"].append(s)
                continue
            if not can_zoom and g["view"] is None:
                g["steps"].append(s)
                continue
            if arrive - travel - g["move_start"] < MOVE_GAP:
                members = g["steps"] + [s]
                g["steps"] = members
                g["view"] = frame_view(union([shot_box(m) for m in members]), rec, win, focus)
                continue
        view = frame_view(shot_box(s), rec, win, focus) if can_zoom else None
        groups.append({"steps": [s], "view": view, "move_start": arrive - (travel if groups else push)})
    moves = []
    current = wide
    last_move = -10.0
    for k, g in enumerate(groups):
        first = g["steps"][0]
        arrive = first["t_click"] - before
        target_view = g["view"] or wide
        if target_view == current:
            g["move"] = None
            continue
        if not smooth:
            t0 = max(arrive, last_move + MOVE_GAP, 0.0)
            moves.append({"t0": t0, "t1": t0, "from": current, "to": target_view, "kind": "cut", "group": k})
            g["move"] = moves[-1]
            last_move = t0
            current = target_view
            continue
        if current != wide and g["view"] is not None:
            prev_result = groups[k - 1]["steps"][-1]["t_result"]
            out_start = max(prev_result + 0.4, last_move + MOVE_GAP)
            push_start = arrive - push
            if arrive - prev_result >= OUT_GAP and push_start - out_start >= MOVE_GAP:
                moves.append({"t0": out_start, "t1": out_start + out, "from": current, "to": wide, "kind": "out", "group": k - 1})
                moves.append({"t0": push_start, "t1": arrive, "from": wide, "to": target_view, "kind": "push", "group": k})
                last_move = push_start
            else:
                t0 = max(arrive - travel, last_move + MOVE_GAP)
                moves.append({"t0": t0, "t1": t0 + travel, "from": current, "to": target_view, "kind": "travel", "group": k})
                last_move = t0
        else:
            kind = "push" if current == wide else "out"
            dur = push if kind == "push" else out
            t0 = max(arrive - dur, last_move + MOVE_GAP, 0.0)
            moves.append({"t0": t0, "t1": t0 + dur, "from": current, "to": target_view, "kind": kind, "group": k})
            last_move = t0
        g["move"] = moves[-1]
        current = target_view
    if current != wide and steps:
        last = groups[-1]["steps"][-1]
        t0 = max(last["t_result"] + (0.6 if smooth else motion["cut_back_after"]), last_move + MOVE_GAP)
        if t0 < rec["duration"]:
            moves.append({"t0": t0, "t1": t0 + out, "from": current, "to": wide, "kind": "out" if smooth else "cut",
                          "group": len(groups) - 1})
    if not smooth:
        # Cut back to the overview between close-ups when there is room for two cuts.
        extra = []
        for k in range(len(groups) - 1):
            a, b = groups[k], groups[k + 1]
            if a.get("move") is None or a["view"] is None:
                continue
            back = a["steps"][-1]["t_result"] + motion["cut_back_after"]
            nxt = b["move"]["t0"] if b.get("move") else None
            if nxt is not None and back - a["move"]["t0"] >= MOVE_GAP and nxt - back >= MOVE_GAP:
                extra.append({"t0": back, "t1": back, "from": a["view"], "to": wide, "kind": "cut", "group": k})
                b["move"]["from"] = wide
        moves = sorted(moves + extra, key=lambda m: m["t0"])
    # focus moves: when the per-step indicator (rail bar, current row, note) starts and lands
    for k, g in enumerate(groups):
        for j, s in enumerate(g["steps"]):
            if j == 0 and g.get("move") is not None:
                m = g["move"]
                s["focus_t0"], s["focus_t1"] = m["t0"], m["t1"]
            else:
                arrive = s["t_click"] - before
                dur = travel if smooth else 0.0
                prev_click = steps[s["index"] - 2]["t_click"] if s["index"] > 1 else -1.0
                t0 = max(arrive - dur, prev_click + 0.1, 0.0)
                s["focus_t0"], s["focus_t1"] = t0, max(t0, arrive)
            s["group"] = k
    return {"wide": wide, "groups": groups, "moves": moves, "r0": r0, "s_max": s_max, "can_zoom": can_zoom,
            "smooth": smooth}


def view_at(plan, t, curve):
    view = plan["wide"]
    for m in plan["moves"]:
        if t < m["t0"]:
            break
        if m["kind"] == "cut" or t >= m["t1"]:
            view = m["to"]
        else:
            view = lerp_rect(m["from"], m["to"], progress(t, m["t0"], m["t1"] - m["t0"], curve))
    return view


def camera_checks(plan, steps, rec, win, focus, captions_rect, canvas):
    notes = []
    starts = [m["t0"] for m in plan["moves"]]
    for a, b in zip(starts, starts[1:]):
        if b - a < MOVE_GAP - 1e-6:
            notes.append(f"camera moves {a:.2f}s and {b:.2f}s are closer than {MOVE_GAP}s")
    worst = 0.0
    for m in plan["moves"]:
        ratio = win[2] / m["to"][2]
        worst = max(worst, ratio)
        if ratio > MAX_RATIO + 1e-6 and m["to"] != plan["wide"]:
            notes.append(f"zoom ratio {ratio:.2f} exceeds {MAX_RATIO}")
    late = []
    for s in steps:
        view = view_at(plan, s["t_click"] - 0.3 + 1e-6, None) if plan["smooth"] else view_at(plan, s["t_click"], None)
        box = to_out(shot_box(s), view, win)
        if not inside(box, win, 2):
            late.append(s["index"])
        if captions_rect and view != plan["wide"] and inter_area(box, expand(captions_rect, 0, 24)) > 0:
            notes.append(f"step {s['index']} target is under the captions at its click (y {box[1]:.0f}-{box[1] + box[3]:.0f})")
        if s["kind"] == "drag" and s.get("from"):
            for t in (s["t_click"], (s["t_click"] + s["t_result"]) / 2, s["t_result"]):
                if not inside(to_out(shot_box(s), view_at(plan, t, None), win), win, 2):
                    notes.append(f"step {s['index']}: the drag leaves the view at {t:.2f}s")
                    break
    if late:
        notes.append("targets not fully in view at their click: steps " + ", ".join(map(str, late)))
    return {"max_ratio": round(worst, 3), "moves": len(plan["moves"]), "problems": notes}


# ---------------------------------------------------------------- captions

def _wrap_words(words, limit, sep=" "):
    lines, line = [], ""
    for w in words:
        cand = (line + sep + w) if line else w
        if len(cand) <= limit or not line:
            line = cand
        else:
            lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines


def _balance(lines, words, limit, sep=" "):
    if len(lines) == 2:
        best = lines
        for cut in range(1, len(words)):
            a, b = sep.join(words[:cut]), sep.join(words[cut:])
            if len(a) <= limit and len(b) <= limit and len(words[cut:]) >= 2:
                if abs(len(a) - len(b)) < abs(len(best[0]) - len(best[1])) or len(best[1].split(sep)) < 2:
                    best = [a, b]
        return best
    return lines


def _wrap_cjk(text, limit):
    chars = list(text.replace(" ", "") if False else text)
    lines, line = [], ""
    for ch in chars:
        if len(line) >= limit:
            if ch in NO_LINE_START:
                line += ch
                continue
            if line and line[-1] in NO_LINE_END:
                lines.append(line[:-1])
                line = line[-1] + ch
                continue
            lines.append(line)
            line = ch
        else:
            line += ch
    if line:
        lines.append(line)
    if len(lines) >= 2 and len(lines[-1]) < 2:
        lines[-2], lines[-1] = lines[-2][:-1], lines[-2][-1] + lines[-1]
    return lines


def wrap(text, lang, limit):
    text = " ".join(text.split())
    if lang in ("zh", "ja"):
        return _wrap_cjk(text, limit)
    words = text.split(" ")
    lines = _wrap_words(words, limit)
    if len(lines) == 2:
        lines = _balance(lines, words, limit)
    if len(lines) >= 2 and len(lines[-1].split(" ")) < 2 and len(lines[-2].split(" ")) > 2:
        prev = lines[-2].split(" ")
        lines[-2], lines[-1] = " ".join(prev[:-1]), prev[-1] + " " + lines[-1]
    for k in range(1, len(lines)):
        if lines[k].startswith("— ") and len(lines[k - 1]) + 2 <= limit:
            lines[k - 1], lines[k] = lines[k - 1] + " —", lines[k][2:]
    return lines


def _split_text(text, lang, limit):
    """Split text into pieces that each fit on two lines."""
    if len(wrap(text, lang, limit)) <= 2:
        return [text]
    parts = re.split(r"(?<=[.!?。！？])\s*|(?<=[,;，；、])\s*", text) if lang in ("zh", "ja") else \
        re.split(r"(?<=[.!?;])\s+|(?<=,)\s+", text)
    parts = [p for p in parts if p and p.strip()]
    chunks, cur = [], ""
    joiner = "" if lang in ("zh", "ja") else " "
    for p in parts:
        cand = (cur + joiner + p) if cur else p
        if len(wrap(cand, lang, limit)) <= 2:
            cur = cand
        else:
            if cur:
                chunks.append(cur)
            cur = p
    if cur:
        chunks.append(cur)
    out = []
    for c in chunks:
        if len(wrap(c, lang, limit)) <= 2:
            out.append(c)
            continue
        lines = wrap(c, lang, limit)
        for i in range(0, len(lines), 2):
            out.append(joiner.join(lines[i:i + 2]))
    return out


def reading_time(text, lang):
    if lang in ("zh", "ja"):
        return len(re.sub(r"\s", "", text)) / 6 + 0.6
    if lang == "ko":
        return len(text.split()) / 4 + 0.6
    return len(text.split()) / 3 + 0.6


def build_cues(brief, steps, rec_duration, canvas, srt_cues=None):
    lang = brief["lang"]
    limit = LINE_LIMITS[canvas][lang if lang in LINE_LIMITS[canvas] else "en"]
    cap = brief["captions"]
    gap = 2 / FPS
    raw = []
    if cap["mode"] == "none":
        return []
    if cap["mode"] == "srt":
        for c in srt_cues or []:
            raw.append({"start": c["start"], "end": c["end"], "text": c["text"], "given": c.get("lines")})
    elif cap["mode"] == "script":
        for c in cap["script"]:
            start = c["start"] if c["start"] is not None else steps[c["step"] - 1]["t_start"]
            raw.append({"start": start, "end": c.get("end"), "text": c["text"]})
    else:
        for s in steps:
            raw.append({"start": s["t_start"], "end": None, "text": s["title"] + (" — " + s["detail"] if s["detail"] and lang == "en" else
                                                                                  ("：" + s["detail"] if s["detail"] and lang in ("zh", "ja") else
                                                                                   (" — " + s["detail"] if s["detail"] else "")))})
    raw.sort(key=lambda c: c["start"])
    cues = []
    for i, c in enumerate(raw):
        nxt = raw[i + 1]["start"] if i + 1 < len(raw) else rec_duration
        end = c["end"] if c.get("end") is not None else min(nxt - gap, c["start"] + 6.0)
        end = max(end, c["start"] + 1.0)
        pieces = [c["text"]] if c.get("given") and all(len(line) <= limit for line in c["given"]) and len(c["given"]) <= 2 \
            else _split_text(c["text"], lang, limit)
        total = sum(max(1, len(p)) for p in pieces)
        t = c["start"]
        for p in pieces:
            dur = (end - c["start"]) * max(1, len(p)) / total
            lines = c["given"] if len(pieces) == 1 and c.get("given") and all(len(x) <= limit for x in c["given"]) \
                else wrap(p, lang, limit)
            cues.append({"start": t, "end": t + dur, "lines": lines[:2], "text": p})
            t += dur
    for i in range(len(cues) - 1):
        if cues[i + 1]["start"] - cues[i]["end"] < gap:
            cues[i]["end"] = cues[i + 1]["start"] - gap
    for c in cues:
        c["start"] = round(c["start"] * FPS) / FPS
        c["end"] = max(c["start"] + 1 / FPS, round(c["end"] * FPS) / FPS)
    for a, b in zip(cues, cues[1:]):
        if round((b["start"] - a["end"]) * FPS) < 2:
            a["end"] = round(b["start"] * FPS - 2) / FPS
    return cues


def caption_checks(cues, lang, canvas):
    limit = LINE_LIMITS[canvas][lang]
    problems = []
    for i, c in enumerate(cues, 1):
        dur = c["end"] - c["start"]
        if len(c["lines"]) > 2:
            problems.append(f"cue {i}: more than 2 lines")
        for line in c["lines"]:
            if len(line) > limit:
                problems.append(f"cue {i}: line over {limit} characters")
            if line and line[0] in NO_LINE_START:
                problems.append(f"cue {i}: line starts with a closing mark")
        if len(c["lines"]) == 2:
            last = c["lines"][-1]
            if (lang in ("zh", "ja") and len(last) < 2) or (lang not in ("zh", "ja") and len(last.split()) < 2):
                problems.append(f"cue {i}: orphan on the last line")
        if dur < 1.0 - 1e-6 or dur > 6.0 + 1e-6:
            text = c["text"] if len(c["text"]) <= 40 else c["text"][:39] + "…"
            fix = ("shorten the title or detail, or start the caption earlier (t_start)" if dur < 1.0
                   else "split the caption or add an end time")
            problems.append(f"cue {i} \"{text}\": {dur:.2f}s is outside 1.0–6.0 s; {fix}")
        if i < len(cues) and cues[i]["start"] - c["end"] < 2 / FPS - 1e-6:
            problems.append(f"cue {i}: gap to the next cue is under 2 frames")
    return problems


def srt_stamp(t):
    ms = int(round(max(0.0, t) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def srt_text(cues, offset=0.0):
    blocks = []
    for i, c in enumerate(cues, 1):
        blocks.append(f"{i}\n{srt_stamp(c['start'] + offset)} --> {srt_stamp(c['end'] + offset)}\n" + "\n".join(c["lines"]))
    return "\n\n".join(blocks) + "\n"


# ---------------------------------------------------------------- marker paths (seeded jitter)

def loop_path(box, clearance, seed, turns=1.15, points=72):
    rng = random.Random(seed)
    x, y, w, h = box
    cx, cy = x + w / 2, y + h / 2
    rx, ry = w / 2 + clearance + 6, h / 2 + clearance + 6
    rx, ry = rx * 1.08, ry * 1.18
    start = rng.uniform(-2.6, -2.0)
    pts = []
    wobble = [rng.uniform(1.5, 3.0) * rng.choice((-1, 1)) for _ in range(6)]
    for i in range(points + 1):
        a = start + turns * 2 * math.pi * i / points
        jitter = sum(wv * math.sin(a * (k + 2) + k) for k, wv in enumerate(wobble)) / 3
        grow = 1 + 0.06 * i / points
        pts.append((cx + (rx * grow + jitter) * math.cos(a), cy + (ry * grow + jitter) * math.sin(a)))
    return pts


def arrow_path(box, side, seed):
    rng = random.Random(seed)
    x, y, w, h = box
    if side == "left":
        tip = (x - 14, y + h / 2)
        tail = (tip[0] - 150, tip[1] - 90)
    elif side == "right":
        tip = (x + w + 14, y + h / 2)
        tail = (tip[0] + 150, tip[1] - 90)
    elif side == "below":
        tip = (x + w / 2, y + h + 14)
        tail = (tip[0] + 110, tip[1] + 140)
    else:
        tip = (x + w / 2, y - 14)
        tail = (tip[0] - 120, tip[1] - 130)
    ctrl = ((tip[0] + tail[0]) / 2 + rng.uniform(-30, 30), min(tip[1], tail[1]) - 40)
    pts = []
    for i in range(41):
        t = i / 40
        pts.append(((1 - t) ** 2 * tail[0] + 2 * (1 - t) * t * ctrl[0] + t * t * tip[0],
                    (1 - t) ** 2 * tail[1] + 2 * (1 - t) * t * ctrl[1] + t * t * tip[1]))
    ang = math.atan2(tip[1] - pts[-3][1], tip[0] - pts[-3][0])
    head = [(tip[0] - 22 * math.cos(ang - 0.5), tip[1] - 22 * math.sin(ang - 0.5)), tip,
            (tip[0] - 22 * math.cos(ang + 0.5), tip[1] - 22 * math.sin(ang + 0.5))]
    return pts, head


def underline_path(box, seed):
    rng = random.Random(seed)
    x, y, w, h = box
    y0 = y + h + 10
    pts = []
    for i in range(25):
        t = i / 24
        pts.append((x - 6 + (w + 12) * t, y0 + math.sin(t * 3.1 + rng.uniform(0, 0.3)) * 2 + rng.uniform(-1, 1)))
    return pts


def poly_len(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def poly_d(pts):
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def stroke_time(length, marker):
    return max(marker["min"], min(marker["max"], length / 100 * marker["ms_per_100px"] / 1000))
