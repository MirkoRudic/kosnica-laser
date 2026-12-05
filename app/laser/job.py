"""A job from the window (sheet, layers, objects) -> layers for rd.write(), and image/vector import.

Coordinates everywhere: mm on the sheet, origin top left, y down (as the window draws).
Layer modes: "image" and "fill" = engraving (scan lines), "line" and "cut" = vectors (cut moves in the file).
Mirror: False writes (W - x, y), True writes (x, y). 3.12.2026: (x, y) shows MIRRORED on the panel and the rubber
stamp came out right (A4PECAT2); (W - x, y) shows normal on the panel (A4PECAT). What a normal job on wood needs is
not proven yet.
"""
import io
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

FONT = Path(__file__).resolve().parents[2] / "assets" / "fonts" / "Inter-SemiBold.otf"
MIN_RUN_MM = 0.05
PX_MM = 25.4 / 96


class JobError(Exception):
    """Message for the user (Serbian, no code words)."""


# ---------- shapes ----------

def shape_points(o: dict) -> list:
    """Closed outline of a rect / circle object in sheet mm."""
    x, y, w, h = o["x"], o["y"], o["w"], o["h"]
    if o.get("shape") == "circle":
        cx, cy, rx, ry = x + w / 2, y + h / 2, w / 2, h / 2
        n = max(48, int(math.pi * (rx + ry) / 0.3))
        return [(cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n)) for k in range(n + 1)]
    r = max(0.0, min(float(o.get("r", 0)), w / 2, h / 2))
    if r <= 0:
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for k in range(9):
            a = math.radians(a0 + k * 90 / 8)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append(pts[0])
    return pts


def vector_paths(o: dict) -> list:
    """Paths of an imported vector object, scaled into its box. Each: {"pts": [(x, y)], "closed": bool}."""
    ow, oh = o.get("ow") or 1, o.get("oh") or 1
    sx, sy = o["w"] / ow, o["h"] / oh
    return [{"pts": [(o["x"] + px * sx, o["y"] + py * sy) for px, py in p["pts"]], "closed": p.get("closed", False)}
            for p in o["paths"]]


def outlines(o: dict) -> list:
    if o["kind"] == "shape":
        return [{"pts": shape_points(o), "closed": True}]
    if o["kind"] == "vector":
        return vector_paths(o)
    return []


# ---------- images ----------

def load_image(data: bytes) -> Image.Image:
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception as e:
        raise JobError("Slika ne može da se otvori.") from e
    im = ImageOps.exif_transpose(im)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(bg, im)
    return im.convert("L")


def process(gray: Image.Image, px_w: int, px_h: int, p: dict) -> np.ndarray:
    """Gray image -> bool array (True = burn) of px_w x px_h. p: mode dither|threshold, threshold 0-255,
    brightness/contrast -100..100, invert."""
    im = gray.resize((max(1, px_w), max(1, px_h)), Image.LANCZOS)
    b = float(p.get("brightness", 0))
    c = float(p.get("contrast", 0))
    if b:
        im = ImageEnhance.Brightness(im).enhance(1 + b / 100)
    if c:
        im = ImageEnhance.Contrast(im).enhance(1 + c / 100)
    if p.get("invert"):
        im = ImageOps.invert(im)
    if p.get("mode") == "threshold":
        t = int(p.get("threshold", 128))
        return np.asarray(im) < t
    return np.asarray(im.convert("1")) == 0       # Floyd-Steinberg (Pillow), black = burn


def preview_png(gray: Image.Image, w_mm: float, h_mm: float, p: dict, max_px=900) -> bytes:
    k = min(1.0, max_px / max(1, gray.width, gray.height))
    pw = max(1, int(gray.width * k))
    ph = max(1, int(pw * h_mm / max(w_mm, 0.01)))
    a = process(gray, pw, ph, p)
    out = Image.fromarray(np.where(a, 0, 255).astype(np.uint8), "L")
    buf = io.BytesIO()
    out.save(buf, "PNG")
    return buf.getvalue()


# ---------- engraving ----------

def _paste(mask: np.ndarray, part: np.ndarray, x0: int, y0: int):
    H, W = mask.shape
    h, w = part.shape
    ax, ay = max(0, x0), max(0, y0)
    bx, by = min(W, x0 + w), min(H, y0 + h)
    if ax >= bx or ay >= by:
        return
    mask[ay:by, ax:bx] |= part[ay - y0:by - y0, ax - x0:bx - x0]


def _fill(mask: np.ndarray, polys: list, step: float):
    """Even-odd fill of closed paths (holes in letters stay open). A pixel burns when its centre is inside,
    so a 40 mm rect at 0,5 mm gives exactly 80 pixels (Pillow's polygon also burned the edge pixels)."""
    if not polys:
        return
    H, W = mask.shape
    e = []
    for pts in polys:
        a = np.asarray(pts, float) / step
        if len(a) < 3:
            continue
        b = np.roll(a, -1, axis=0)
        e.append(np.hstack([a, b]))
    if not e:
        return
    E = np.vstack(e)
    E = E[E[:, 1] != E[:, 3]]                                   # horizontal edges never cross a row centre
    ylo, yhi = np.minimum(E[:, 1], E[:, 3]), np.maximum(E[:, 1], E[:, 3])
    r0, r1 = max(0, int(np.floor(ylo.min()))), min(H, int(np.ceil(yhi.max())) + 1)
    flip = np.zeros(W + 1, np.int32)
    for r in range(r0, r1):
        yc = r + 0.5
        k = (ylo <= yc) & (yc < yhi)
        if not k.any():
            continue
        x0, y0, x1, y1 = E[k, 0], E[k, 1], E[k, 2], E[k, 3]
        xs = np.sort(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
        flip[:] = 0
        for xa, xb in zip(xs[0::2], xs[1::2]):                # even-odd: inside between 1st-2nd, 3rd-4th ...
            ca = min(max(int(np.ceil(xa - 0.5)), 0), W)
            cb = min(max(int(np.floor(xb - 0.5)) + 1, 0), W)
            if cb > ca:
                flip[ca] ^= 1
                flip[cb] ^= 1
        row = np.bitwise_xor.accumulate(flip[:W]).astype(bool)
        mask[r] |= row


def _text_mask(o: dict, step: float) -> tuple[np.ndarray, int, int]:
    w_px = max(1, int(round(o["w"] / step)))
    h_px = max(1, int(round(o["h"] / step)))
    size = 400
    font = ImageFont.truetype(str(FONT), size)
    text = o.get("text") or ""
    l, t, r, b = font.getbbox(text)
    if r <= l or b <= t:
        return np.zeros((h_px, w_px), bool), 0, 0
    im = Image.new("L", (r - l, b - t), 0)
    ImageDraw.Draw(im).text((-l, -t), text, font=font, fill=255)
    im = im.resize((w_px, h_px), Image.LANCZOS)
    return np.asarray(im) > 127, int(round(o["x"] / step)), int(round(o["y"] / step))


def engrave_mask(objs: list, sheet_w: float, sheet_h: float, step: float, images: dict) -> np.ndarray:
    W = int(math.ceil(sheet_w / step))
    H = int(math.ceil(sheet_h / step))
    if W * H > 120_000_000:
        raise JobError("Razmak linija je premali za ovu veličinu ploče.")
    mask = np.zeros((H, W), bool)
    for o in objs:
        if o["kind"] == "image":
            gray = images.get(o["src"])
            if gray is None:
                raise JobError("Slika iz posla nije pronađena. Učitaj je ponovo.")
            part = process(gray, int(round(o["w"] / step)), int(round(o["h"] / step)), o.get("img", {}))
            _paste(mask, part, int(round(o["x"] / step)), int(round(o["y"] / step)))
        elif o["kind"] == "text":
            part, x0, y0 = _text_mask(o, step)
            _paste(mask, part, x0, y0)
        else:
            _fill(mask, [p["pts"] for p in outlines(o) if p["closed"]], step)
    return mask


def scan_lines(mask: np.ndarray, step: float) -> list:
    """Horizontal runs, every other row backwards (as RDWorks). Pixel row r is the line at y = (r + 0.5) * step."""
    out = []
    H, W = mask.shape
    pad = np.zeros((H, 1), bool)
    d = np.diff(np.concatenate([pad, mask, pad], axis=1).astype(np.int8), axis=1)
    k = 0
    for r in range(H):
        starts = np.flatnonzero(d[r] == 1)
        if not len(starts):
            continue
        ends = np.flatnonzero(d[r] == -1)
        y = round((r + 0.5) * step, 3)
        runs = [(round(float(a) * step, 3), round(float(b) * step, 3)) for a, b in zip(starts, ends) if (b - a) * step >= MIN_RUN_MM]
        if not runs:
            continue
        if k % 2:
            runs = [(b, a) for a, b in reversed(runs)]
        out += [[(a, y), (b, y)] for a, b in runs]
        k += 1
    return out


# ---------- the whole job ----------

def _rgb(hexcolor: str):
    h = hexcolor.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _num(v):
    try:
        return None if v is None or isinstance(v, bool) else float(v)
    except (TypeError, ValueError):
        return None


def layer_value_ok(key: str, v) -> bool:
    """Power 0-100 %, speed and line interval above 0 (QA 05.12 L1: the .rd writer wraps 150 % to 50 %)."""
    v = _num(v)
    if v is None or v != v:
        return False
    return 0 <= v <= 100 if key == "power" else v > 0


def check_layer(L: dict):
    name = L.get("name") or L.get("id", "")
    if not (layer_value_ok("power", L.get("power")) and layer_value_ok("speed", L.get("speed"))):
        raise JobError(f"Sloj {name}: snaga mora biti 0–100 %, brzina veća od 0.")
    if L["mode"] in ("image", "fill") and L.get("interval") is not None and not layer_value_ok("interval", L["interval"]):
        raise JobError(f"Sloj {name}: razmak linija mora biti veći od 0.")


def build(job: dict, images: dict) -> list:
    """Job -> rd layers (engraving first, then lines, then cuts: the order proven with RDB/A4PECAT2)."""
    W, H = float(job["sheet"]["w"]), float(job["sheet"]["h"])
    mirror = bool(job.get("mirror"))
    order = {"image": 0, "fill": 0, "line": 1, "cut": 2}
    out = []
    for L in sorted((L for L in job["layers"] if L.get("output", True)), key=lambda L: order[L["mode"]]):
        objs = [o for o in job["objects"] if o.get("layer") == L["id"]]
        if not objs:
            continue
        check_layer(L)
        if L["mode"] in ("image", "fill"):
            step = float(L.get("interval") or 0.1)
            paths = scan_lines(engrave_mask(objs, W, H, step, images), step)
            mode = "scan"
        else:
            paths = [[(round(x, 3), round(y, 3)) for x, y in p["pts"]] for o in objs for p in outlines(o)]
            mode = "cut"
        if not paths:
            continue
        if not mirror:
            paths = [[(round(W - x, 3), y) for x, y in p] for p in paths]
        out.append({"mode": mode, "speed": float(L["speed"]), "power": float(L["power"]),
                    "color": _rgb(L.get("color", "#000000")), "paths": paths, "name": L.get("name", "")})
    if not out:
        raise JobError("Nema ničega za lasersku obradu: svi slojevi su prazni ili isključeni.")
    return out


# ---------- SVG import ----------

def import_svg(data: bytes) -> list:
    """SVG -> groups of paths by color: [{"color", "fill": bool, "paths": [...], "ow", "oh"}] in mm, relative to the
    group's box. Filled shapes -> one group per fill color, strokes -> one group per stroke color."""
    from svgelements import SVG, Path as SPath, Shape, Line, Move, Close

    try:
        svg = SVG.parse(io.BytesIO(data), reify=True, ppi=96)        # CSS pixels; mm = px * 25.4 / 96 (PX_MM)
    except Exception as e:
        raise JobError("SVG fajl ne može da se pročita.") from e
    groups: dict = {}
    for el in svg.elements():
        if not isinstance(el, Shape):
            continue
        try:
            path = SPath(el)
        except Exception:
            continue
        fill = el.fill is not None and el.fill.value is not None and el.fill.alpha != 0
        stroke = el.stroke is not None and el.stroke.value is not None and el.stroke.alpha != 0
        if not fill and not stroke:
            continue
        polys = []
        for sub in path.as_subpaths():
            pts, closed = [], False
            for seg in SPath(sub):
                if isinstance(seg, Move):
                    pts = [(seg.end.x, seg.end.y)]
                elif isinstance(seg, (Line, Close)):
                    if seg.end is not None:
                        pts.append((seg.end.x, seg.end.y))
                    closed = closed or isinstance(seg, Close)
                else:
                    n = max(2, int(math.ceil((seg.length(error=1e-3) or 0) / 0.2)))
                    pts += [(p.x, p.y) for p in (seg.point(k / n) for k in range(1, n + 1))]
            pts = [(x * PX_MM, y * PX_MM) for x, y in pts]
            if len(pts) > 1:
                if not closed and math.dist(pts[0], pts[-1]) < 1e-3:
                    closed = True
                polys.append({"pts": pts, "closed": closed})
        if not polys:
            continue
        key = ("fill", el.fill.hex[:7]) if fill else ("stroke", el.stroke.hex[:7])
        groups.setdefault(key, []).extend(polys)
    out = []
    for (kind, col), polys in groups.items():
        xs = [x for p in polys for x, _ in p["pts"]]
        ys = [y for p in polys for _, y in p["pts"]]
        x0, y0 = float(min(xs)), float(min(ys))
        ow, oh = max(float(max(xs)) - x0, 0.01), max(float(max(ys)) - y0, 0.01)
        out.append({"color": col, "fill": kind == "fill", "x": x0, "y": y0, "ow": ow, "oh": oh,
                    "paths": [{"pts": [(round(float(x) - x0, 3), round(float(y) - y0, 3)) for x, y in p["pts"]], "closed": p["closed"]}
                              for p in polys]})
    if not out:
        raise JobError("U SVG fajlu nema oblika za laser.")
    return out
