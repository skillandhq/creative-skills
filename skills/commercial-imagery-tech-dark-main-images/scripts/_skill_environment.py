"""Local checks used by the installed entry point, before a paid task begins."""
import shutil
import subprocess
import sys


def pillow_ready():
    try:
        from PIL import Image, ImageDraw, ImageFont, ImageOps, features

        return (hasattr(Image, "Resampling") and callable(ImageDraw.Draw)
                and callable(ImageFont.truetype) and callable(ImageOps.fit)
                and features.check("freetype2") and features.check("jpg"))
    except (ImportError, OSError, AttributeError, ValueError):
        return False


def missing_encoder(command, with_audio):
    purpose = "encodes H.264 video / 编码 H.264 视频"
    if with_audio:
        purpose = "encodes H.264 video and preserves result audio / 编码 H.264 视频并保留结果片段声音"
    required = [(b"V", b"libx264")]
    if with_audio:
        required.append((b"A", b"aac"))
    executable = shutil.which(command)
    if not executable:
        return ("FFmpeg (" + ", ".join(name.decode() for _, name in required) + ")", purpose)
    try:
        result = subprocess.run([executable, "-nostdin", "-hide_banner", "-encoders"],
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=6, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return ("FFmpeg", purpose)
    if result.returncode:
        return ("FFmpeg", purpose)
    encoders = {(fields[0][:1], fields[1]) for fields in (line.split() for line in result.stdout.splitlines())
                if len(fields) >= 2}
    absent = [name.decode() for kind, name in required if (kind, name) not in encoders]
    if absent:
        return ("FFmpeg (" + ", ".join(absent) + ")", purpose)
    return None


def check_environment(requirements, *, ffmpeg="ffmpeg", extra_missing=()):
    """Return 0 if ready, otherwise report every missing tool together and return 2."""
    missing = list(extra_missing)
    if sys.version_info[:2] < (3, 9):
        missing.append(("Python 3.9+", "runs the Skill / 运行本款工具"))
    for name in requirements:
        if name == "pillow":
            if not pillow_ready():
                missing.append(("Pillow 9.1+ (FreeType, JPEG)", "draws images and typesets text / 绘图与文字排版"))
        elif name in ("ffmpeg", "ffmpeg-aac"):
            gap = missing_encoder(ffmpeg, name == "ffmpeg-aac")
            if gap:
                missing.append(gap)
        else:
            raise ValueError("Unknown environment requirement: " + name)
    if not missing:
        return 0
    lines = ["Missing or unusable tools / 以下工具缺少或不可用"]
    lines.extend("- " + name + " — " + purpose for name, purpose in missing)
    lines += ["Reply 'help me install' to continue.",
              "环境检查完成，回复『帮我安装』即可继续。"]
    message = "\n".join(lines)
    # A legacy console may only be able to display one of the two languages.
    encoding = sys.stderr.encoding or "utf-8"
    print(message.encode(encoding, errors="replace").decode(encoding), file=sys.stderr)
    return 2
