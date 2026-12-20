"""Timeline spec for lint and preview, the camera add-on of the preview file, and showcase stills.

The plan from the local core module is passed in by render.py; nothing here invents content.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import tour_camera
import tour_stage


def world_markup(result: dict, canvas: dict) -> str:
    """Bench plus the 3D plane with every item at its plane position (first scene only)."""
    lens = canvas["camera"]
    items = []
    for item in result["plane"]["items"]:
        track = ' data-ct-track="%s"' % item["id"] if item.get("track") else ""
        items.append('<div%s style="position:absolute;left:%spx;top:%spx;width:%spx;height:%spx">%s</div>'
                     % (track, item["x"], item["y"], item["w"], item["h"], item["html"]))
    return ('<div data-ct-hoist="1" style="position:absolute;left:0;top:0;width:%dpx;height:%dpx;overflow:hidden">%s'
            '<div style="position:absolute;left:0;top:0;width:100%%;height:100%%;perspective:%spx;perspective-origin:%spx %spx">'
            '<div data-ct-plane="1" style="position:absolute;left:%spx;top:%spx;width:0;height:0;transform-origin:0 0">%s</div>'
            '</div></div>' % (canvas["width"], canvas["height"], canvas["bgHtml"], lens["d"], lens["ax"], lens["ay"],
                              lens["ax"], lens["ay"], "".join(items)))


def expand(result: dict, canvas: dict) -> dict:
    """The plan of one canvas in the timeline shape that sk_motion lints and previews."""
    scenes = []
    for index, shot in enumerate(canvas["shots"]):
        scenes.append({"id": shot["id"], "start": shot["start"], "end": shot["end"],
                       "bgHtml": world_markup(result, canvas) if index == 0 else "",
                       "layers": [{"id": layer["id"], "html": layer["html"], "keyframes": layer["keyframes"]}
                                  for layer in shot["layers"]]})
    return {"width": canvas["width"], "height": canvas["height"], "fps": result["fps"], "duration": result["duration"],
            "background": result["background"], "css": result["css"], "safeZone": canvas["safeZone"], "scenes": scenes}


CAMERA_ADDON = """
(function () {
  var cam = JSON.parse(document.getElementById('ct-cam').textContent);
  var stage = document.querySelector('.stage');
  var hoist = document.querySelector('[data-ct-hoist]');
  var scrub = document.getElementById('scrubber');
  if (!stage || !hoist || !scrub) return;
  stage.insertBefore(hoist, stage.firstChild);
  var plane = hoist.querySelector('[data-ct-plane]');
  var notes = hoist.querySelectorAll('[data-ct-track]');
  function ease(name, u) {
    u = Math.max(0, Math.min(1, u));
    if (name === 'linear') return u;
    if (name === 'easeInCubic') return u * u * u;
    if (name === 'easeOutCubic') return 1 - Math.pow(1 - u, 3);
    return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
  }
  function value(keys, t, log) {
    if (t <= keys[0].t) return keys[0].v;
    if (t >= keys[keys.length - 1].t) return keys[keys.length - 1].v;
    for (var i = 0; i < keys.length - 1; i++) {
      var a = keys[i], b = keys[i + 1];
      if (t >= a.t && t <= b.t) {
        var p = ease(b.e || 'easeInOutCubic', (t - a.t) / Math.max(1e-6, b.t - a.t));
        return log ? Math.exp(Math.log(a.v) + (Math.log(b.v) - Math.log(a.v)) * p) : a.v + (b.v - a.v) * p;
      }
    }
    return keys[keys.length - 1].v;
  }
  var last = -1;
  function tick() {
    var frame = Number(scrub.value);
    if (frame !== last) {
      last = frame;
      var t = frame / cam.fps, shot = cam.shots[cam.shots.length - 1];
      for (var i = 0; i < cam.shots.length; i++) {
        if (t >= cam.shots[i].start && t < cam.shots[i].end) { shot = cam.shots[i]; break; }
      }
      var lt = Math.max(0, t - shot.start), c = shot.camera;
      plane.style.transform = 'rotateX(' + value(c.pitch, lt) + 'deg) rotateY(' + value(c.yaw, lt) + 'deg) scale('
        + value(c.zoom, lt, true) + ') translate(' + (-value(c.x, lt)) + 'px,' + (-value(c.y, lt)) + 'px)';
      for (var n = 0; n < notes.length; n++) {
        notes[n].style.opacity = value(cam.tracks[notes[n].getAttribute('data-ct-track')], t);
      }
    }
    requestAnimationFrame(tick);
  }
  tick();
})();
"""


def add_camera(preview: Path, result: dict, canvas: dict) -> None:
    """Append the camera seek to a preview written by sk_motion.write_preview_html (same keyframes, same maths)."""
    data = {"fps": result["fps"],
            "shots": [{"start": s["start"], "end": s["end"], "camera": s["camera"]} for s in canvas["shots"]],
            "tracks": {item["id"]: item["track"] for item in result["plane"]["items"] if item.get("track")}}
    blob = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    text = preview.read_text(encoding="utf-8")
    marker = "</body>"
    cut = text.rfind(marker)
    if cut < 0:
        raise tour_stage.StageError("The preview file has an unexpected shape.")
    addition = '<script type="application/json" id="ct-cam">%s</script>\n<script>%s</script>\n' % (blob, CAMERA_ADDON)
    preview.write_text(text[:cut] + addition + text[cut:], encoding="utf-8", newline="\n")


def render_stills(result: dict, plates: list, browser: Any, font_plan: Any, work: Path, out_dir: Path) -> tuple:
    """Showcase PNGs: fixed camera views of the same plates under a core-supplied overlay."""
    names, measured, problems = [], 0, []
    for index, still in enumerate(result["stills"]):
        width, height = int(still["width"]), int(still["height"])
        audit = tour_stage.dom_audit(result, "still-%d" % index, width, height, {"left": 0, "right": 0, "top": 0, "bottom": 0},
                                     0.0, [(still["file"], still["overlayHtml"])], browser, font_plan, work)
        measured += audit["measured"]
        problems += audit["problems"]
        size = (width, height)
        background = tour_stage._shoot(browser, work, "still-bg-%d" % index, still["bgHtml"], result["css"], size, font_plan,
                                       result["lang"], result["background"]).convert("RGBA")
        frame = background.copy()
        for view in still["views"]:
            piece = tour_camera.render_view(view, plates, background)
            frame.alpha_composite(piece, dest=(int(view["rect"][0]), int(view["rect"][1])))
        tones = [tour_stage._shoot(browser, work, "still-%d-%s" % (index, tone[1:3]), still["overlayHtml"], result["css"], size,
                                   font_plan, result["lang"], tone) for tone in ("#000000", "#ffffff")]
        frame.alpha_composite(tour_stage.exact_alpha(tones[0], tones[1]).convert("RGBA"))
        frame.convert("RGB").save(out_dir / still["file"], "PNG", optimize=True)
        names.append(still["file"])
    return names, measured, problems


def camera_plan(result: dict, canvas: dict) -> dict:
    """Readable camera plan for the project folder (keyframes only)."""
    return {"ratio": canvas["ratio"], "width": canvas["width"], "height": canvas["height"], "fps": result["fps"],
            "duration": result["duration"], "lens": canvas["camera"],
            "shots": [{"id": s["id"], "recipe": s["recipe"], "start": s["start"], "end": s["end"], "camera": s["camera"]}
                      for s in canvas["shots"]]}
