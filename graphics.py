# -*- coding: utf-8 -*-
"""Obrazové a kresliace operácie aplikácie Crayon 1.2.

Obsahuje dátový model vrstvy, kompozíciu obrázkov, geometrické pomocné funkcie,
antialiasované masky ťahov a algoritmus vyplňovania oblasti. Neobsahuje GUI.

Použitie v ostatných moduloch:
    from graphics import Layer, blank_layer, compose_layers, make_mask
"""

import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from config import BILINEAR, DOT_R, LANCZOS, SS

class Layer:
    """Jedna vrstva kresby (RGBA, rovnako veľká ako plátno)."""
    __slots__ = ("name", "img", "visible", "opacity", "svg_source", "svg_native", "svg_path")

    def __init__(self, name, img, visible=True, opacity=1.0,
                 svg_source=None, svg_native=None, svg_path=None):
        self.name = name
        self.img = img
        self.visible = visible
        self.opacity = opacity
        self.svg_source = svg_source
        self.svg_native = svg_native
        self.svg_path = svg_path


def blank_layer(name, size, white=False):
    col = (255, 255, 255, 255) if white else (0, 0, 0, 0)
    return Layer(name, Image.new("RGBA", size, col))


def compose_layers(layers, size=None, transparent=False):
    """Zloží viditeľné vrstvy: na bielu podložku -> RGB, alebo (transparent=True) na priehľadnú -> RGBA."""
    size = size or layers[0].img.size
    base = Image.new("RGBA", size, (0, 0, 0, 0) if transparent else (255, 255, 255, 255))
    for L in layers:
        if not L.visible:
            continue
        im = L.img
        if L.opacity < 0.999:
            im = im.copy()
            im.putalpha(im.getchannel("A").point([int(v * L.opacity) for v in range(256)]))
        base = Image.alpha_composite(base, im)
    return base if transparent else base.convert("RGB")


def load_raw(path):
    """Vyvolá fotku RAW (vyváženie bielej a otočenie podľa fotoaparátu) a vráti RGBA obrázok."""
    try:
        import rawpy
    except ImportError:
        raise ValueError("Na otváranie fotiek RAW chýba knižnica rawpy. Nainštaluj ju príkazom:  "
                         "python -m pip install rawpy")
    # súbor otvára Python, aby nerobila problém diakritika v ceste
    with open(path, "rb") as f, rawpy.imread(f) as raw:
        rgb = raw.postprocess(use_camera_wb=True, output_bps=8)
    return Image.fromarray(rgb, "RGB").convert("RGBA")


def has_transparency(img_rgba):
    return img_rgba.getchannel("A").getextrema()[0] < 255


def checker_image(size, cell=10, dark=False):
    """Šachovnica pod priehľadnými miestami."""
    w, h = size
    a, b = ((78, 78, 78), (62, 62, 62)) if dark else ((255, 255, 255), (214, 214, 214))
    tile = Image.new("RGB", (cell * 2, cell * 2), a)
    td = ImageDraw.Draw(tile)
    td.rectangle((cell, 0, cell * 2 - 1, cell - 1), fill=b)
    td.rectangle((0, cell, cell - 1, cell * 2 - 1), fill=b)
    out = Image.new("RGB", (w, h))
    for yy in range(0, h, cell * 2):
        for xx in range(0, w, cell * 2):
            out.paste(tile, (xx, yy))
    return out


_CHECKER = {}


def layer_thumb(layer, doc_size, box=(64, 40)):
    w, h = doc_size
    k = min(box[0] / float(w), box[1] / float(h))
    tw, th = max(1, int(w * k)), max(1, int(h * k))
    key = (tw, th)
    if key not in _CHECKER:
        bg = Image.new("RGBA", (tw, th), (255, 255, 255, 255))
        d = ImageDraw.Draw(bg)
        for yy in range(0, th, 6):
            for xx in range(0, tw, 6):
                if ((xx // 6) + (yy // 6)) % 2:
                    d.rectangle((xx, yy, xx + 5, yy + 5), fill=(222, 225, 234, 255))
        _CHECKER[key] = bg
    small = layer.img.resize((tw, th), getattr(Image, "Resampling", Image).BOX)
    out = _CHECKER[key].copy()
    out.alpha_composite(small)
    canvas = Image.new("RGBA", box, (0, 0, 0, 0))
    canvas.paste(out, ((box[0] - tw) // 2, (box[1] - th) // 2))
    return canvas


def paint_on_layer(img, origin, mask, color, erase=False):
    """Správne (alfa) vykreslenie farby cez masku do RGBA vrstvy. Vráti (box, pôvodný výrez)."""
    ox, oy = origin
    box = (ox, oy, ox + mask.width, oy + mask.height)
    region = img.crop(box)
    if erase:
        new = region.copy()
        new.putalpha(ImageChops.multiply(region.getchannel("A"), ImageChops.invert(mask)))
    else:
        src = Image.new("RGBA", mask.size, tuple(color) + (255,))
        src.putalpha(mask)
        new = Image.alpha_composite(region, src)
    img.paste(new, box)
    return box, region


def smooth_points(pts, rounds=2):
    """Chaikinovo vyhladenie – ťah myšou je potom plynulý, nie lomený."""
    pts = list(pts)
    for _ in range(rounds):
        if len(pts) < 3:
            break
        new = [pts[0]]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            new.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            new.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        new.append(pts[-1])
        pts = new
    return pts


def star_points(l, t, r, b):
    cx, cy = (l + r) / 2.0, (t + b) / 2.0
    rx, ry = (r - l) / 2.0, (b - t) / 2.0
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        k = 1.0 if i % 2 == 0 else 0.42
        pts.append((cx + rx * k * math.cos(ang), cy + ry * k * math.sin(ang)))
    pts.append(pts[0])
    return pts


def triangle_points(l, t, r, b):
    mx = (l + r) / 2.0
    return [(mx, t), (r, b), (l, b), (mx, t)]


def arc_apex(p0, p1, k):
    """Vrchol oblúka (stred výšky) pre úchyt „ohnutia“."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    c = math.hypot(dx, dy)
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    if c < 1e-6:
        return (mx, my)
    h = max(-1.0, min(1.0, k)) * c / 2.0
    return (mx - dy / c * h, my + dx / c * h)


def arc_points(p0, p1, k=1.0):
    """
    Kruhový oblúk cez body p0 a p1. k = výška oblúka voči polovici tetivy:
    1 = polkružnica, menej = plochší oblúk, záporné = na druhú stranu, ~0 = rovná čiara.
    Pri ťahu zľava doprava sa oblúk vyklenie nadol (úsmev).
    """
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    c = math.hypot(dx, dy)
    k = max(-1.0, min(1.0, k))
    if c < 1.0 or abs(k) < 0.03:
        return [p0, p1]
    nx, ny = -dy / c, dx / c
    sgn = 1.0 if k > 0 else -1.0
    h = abs(k) * c / 2.0
    R = (c * c / 4.0 + h * h) / (2.0 * h)
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    cx, cy = mx + sgn * nx * (h - R), my + sgn * ny * (h - R)
    a_apex = math.atan2(sgn * ny, sgn * nx)
    phi = math.atan2(c / 2.0, R - h)
    n = int(min(240, max(24, R * 2 * phi / 4.0)))
    pts = [(cx + R * math.cos(a_apex - phi + 2 * phi * i / n),
            cy + R * math.sin(a_apex - phi + 2 * phi * i / n)) for i in range(n + 1)]
    if (pts[0][0] - x0) ** 2 + (pts[0][1] - y0) ** 2 > (pts[0][0] - x1) ** 2 + (pts[0][1] - y1) ** 2:
        pts.reverse()
    pts[0], pts[-1] = (x0, y0), (x1, y1)
    return pts


def seg_dist(px, py, ax, ay, bx, by):
    """Vzdialenosť bodu od úsečky."""
    vx, vy = bx - ax, by - ay
    L = vx * vx + vy * vy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / L))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


def shape_points(kind, p0, p1):
    x0, y0 = p0
    x1, y1 = p1
    if kind == "line":
        return [p0, p1]
    if kind == "curve":
        return arc_points(p0, p1, 1.0)
    l, r = sorted((x0, x1))
    t, b = sorted((y0, y1))
    if kind == "rect":
        return [(l, t), (r, t), (r, b), (l, b), (l, t)]
    if kind == "ellipse":
        cx, cy = (l + r) / 2.0, (t + b) / 2.0
        rx, ry = (r - l) / 2.0, (b - t) / 2.0
        n = int(min(360, max(48, max(rx, ry))))
        return [(cx + rx * math.cos(2 * math.pi * i / n),
                 cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    if kind == "star":
        return star_points(l, t, r, b)
    if kind == "triangle":
        return triangle_points(l, t, r, b)
    return [p0, p1]


def ss_for(w, h):
    """Supersampling podľa veľkosti oblasti – pri obrovských ťahoch sa znižuje, aby nechýbala pamäť."""
    a = w * h
    return SS if a <= 4_500_000 else (2 if a <= 16_000_000 else 1)


def make_mask(size, kind, pts, width, filled=False):
    """
    Vykreslí masku ťahu (antialiasovanú) len pre oblasť okolo ťahu.
    Vráti (maska 'L', (x0, y0)) alebo None.
    kind: 'line' (lomená čiara) alebo 'dots' (bodky).
    """
    W, H = size
    if not pts:
        return None
    pad = width / 2.0 + 8
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0 = max(0, int(math.floor(min(xs) - pad)))
    y0 = max(0, int(math.floor(min(ys) - pad)))
    x1 = min(W, int(math.ceil(max(xs) + pad)))
    y1 = min(H, int(math.ceil(max(ys) + pad)))
    if x1 <= x0 or y1 <= y0:
        return None
    w, h = x1 - x0, y1 - y0
    ss = ss_for(w, h)
    big = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(big)

    def T(p):
        return ((p[0] - x0) * ss, (p[1] - y0) * ss)

    if kind == "dots":
        r = max(DOT_R, DOT_R * (width / 2.0) / 25.0) * ss    # veľký sprej = väčšie bodky
        for p in pts:
            cx, cy = T(p)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    else:
        tp = [T(p) for p in pts]
        lw = max(1, int(round(width * ss)))
        r = lw / 2.0
        if filled and len(tp) >= 3:
            d.polygon(tp, fill=255)
        for i, (cx, cy) in enumerate(tp):
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
            if i > 0:
                d.line([tp[i - 1], (cx, cy)], fill=255, width=lw)
    mask = big.resize((w, h), LANCZOS)
    return mask, (x0, y0)


def crayon_grain(size):
    """Zrnitá textúra voskovky."""
    w, h = size
    small = Image.effect_noise((w // 2 + 2, h // 2 + 2), 70)
    small = small.resize((w, h), BILINEAR)
    table = [255 if v > 92 else 70 for v in range(256)]
    return small.point(table)


def fill_region_mask(img, x, y, tol=40):
    """
    Rýchle zaplnenie oblasti (riadkový flood fill nad bajtami, bez numpy).
    Vráti masku 'L' (0..255) oblasti – s mäkkými okrajmi, aby nezostal biely lem
    pri antialiasovaných čiarach – alebo None.
    """
    W, H = img.size
    if not (0 <= x < W and 0 <= y < H):
        return None
    target = img.getpixel((x, y))
    diff = ImageChops.difference(img, Image.new("RGB", img.size, target))
    r, g, b = diff.split()
    dmax = ImageChops.lighter(ImageChops.lighter(r, g), b)
    sim = dmax.point([1 if v <= tol else 0 for v in range(256)])
    m = bytearray(sim.tobytes())
    fill = bytearray(W * H)

    stack = [(x, y)]
    while stack:
        cx, cy = stack.pop()
        row = cy * W
        idx = row + cx
        if not m[idx]:
            continue
        left = m.rfind(0, row, idx)
        left = row if left == -1 else left + 1
        end = m.find(0, idx, row + W)
        end = row + W if end == -1 else end
        n = end - left
        m[left:end] = bytes(n)
        fill[left:end] = b"\xff" * n
        for ny in (cy - 1, cy + 1):
            if 0 <= ny < H:
                nrow = ny * W
                a = nrow + (left - row)
                bnd = nrow + (end - row)
                i = a
                while i < bnd:
                    s = m.find(1, i, bnd)
                    if s == -1:
                        break
                    stack.append((s - nrow, ny))
                    e = m.find(0, s, bnd)
                    if e == -1:
                        break
                    i = e

    M = Image.frombytes("L", (W, H), bytes(fill))
    edge = ImageChops.subtract(M.filter(ImageFilter.MaxFilter(3)), M)
    soft = ImageChops.multiply(ImageChops.invert(dmax), edge)
    return ImageChops.lighter(M, soft)

__all__ = [
    "Layer",
    "blank_layer",
    "compose_layers",
    "has_transparency",
    "load_raw",
    "checker_image",
    "layer_thumb",
    "paint_on_layer",
    "smooth_points",
    "star_points",
    "triangle_points",
    "arc_apex",
    "arc_points",
    "seg_dist",
    "shape_points",
    "ss_for",
    "make_mask",
    "crayon_grain",
    "fill_region_mask",
]
