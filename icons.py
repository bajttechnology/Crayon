# -*- coding: utf-8 -*-
"""Ikony aplikácie Crayon 1.3.

Obsahuje farebné ikony nástrojov, jednofarebné ovládacie glyphy a
pomocné funkcie na nastavenie ikony okna. Ikony sa kreslia programovo,
preto aplikácia nepotrebuje externé obrazové súbory.
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageTk

from config import BICUBIC, LANCZOS, resource_path, settings_file
from graphics import star_points



_ICON_TMP = [None]

def window_icon_path():
    """Cesta k .ico: tvoja crayon.ico; ak ju program nenájde, vyrobí sa dočasná zo vstavanej ikony."""
    ico = resource_path("crayon.ico")
    if os.path.exists(ico):
        return ico
    if _ICON_TMP[0] and os.path.exists(_ICON_TMP[0]):
        return _ICON_TMP[0]
    try:
        folder = settings_file()[0]
        os.makedirs(folder, exist_ok=True)
        p = os.path.join(folder, "ikona.ico")
        make_icon("crayon", 256).save(p, format="ICO",
                                      sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        _ICON_TMP[0] = p
        return p
    except Exception:
        return None

def apply_window_icon(win):
    """Nastaví ikonu okna. customtkinter si pri dialógoch po ~200 ms dosadí vlastnú, preto to zopakujeme."""
    def go():
        try:
            if not win.winfo_exists():
                return
        except Exception:
            return
        p = window_icon_path()
        if p and sys.platform == "win32":
            try:
                win.iconbitmap(p)
                return
            except Exception:
                pass
        try:
            img = ImageTk.PhotoImage(make_icon("crayon", 64))
            win._icon_ref = img
            win.iconphoto(False, img)
        except Exception:
            pass
    go()
    try:
        win.after(260, go)
        win.after(800, go)
    except Exception:
        pass

def _layer(fn, rotate=None):
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fn(d)
    if rotate is not None:
        im = im.rotate(rotate, resample=BICUBIC)
    return im

def _icon_pencil(d):
    d.rounded_rectangle((216, 56, 296, 120), 22, fill="#f472b6")
    d.rectangle((216, 112, 296, 138), fill="#cbd5e1")
    d.rectangle((216, 138, 296, 340), fill="#fbbf24")
    d.rectangle((216, 138, 238, 340), fill="#f59e0b")
    d.rectangle((274, 138, 296, 340), fill="#fcd34d")
    d.polygon([(216, 340), (296, 340), (256, 436)], fill="#f5cf9b")
    d.polygon([(243, 404), (269, 404), (256, 436)], fill="#374151")

def _icon_brush(d):
    d.rounded_rectangle((238, 50, 274, 290), 16, fill="#a16207")
    d.rectangle((228, 280, 284, 345), fill="#cbd5e1")
    d.rectangle((228, 300, 284, 308), fill="#94a3b8")
    d.polygon([(230, 345), (282, 345), (296, 400), (256, 456), (216, 400)], fill="#ec4899")
    d.polygon([(256, 345), (282, 345), (296, 400), (256, 456)], fill="#db2777")

def _icon_crayon(d):
    d.rounded_rectangle((206, 70, 306, 150), 18, fill="#5cb4ff")
    d.rectangle((206, 110, 306, 385), fill="#5cb4ff")
    d.rectangle((198, 150, 314, 335), fill="#018fff")
    d.rectangle((198, 172, 314, 182), fill="#e6f3ff")
    d.rectangle((198, 303, 314, 313), fill="#e6f3ff")
    d.rounded_rectangle((226, 232, 286, 252), 8, fill="#e6f3ff")
    d.polygon([(206, 385), (306, 385), (256, 452)], fill="#5cb4ff")
    d.polygon([(256, 385), (306, 385), (256, 452)], fill="#2a9dff")

def _icon_marker(d):
    d.rounded_rectangle((196, 60, 316, 170), 22, fill="#f59e0b")
    d.rectangle((196, 150, 316, 330), fill="#fde047")
    d.rectangle((196, 150, 222, 330), fill="#facc15")
    d.rectangle((196, 235, 316, 255), fill="#ffffff")
    d.polygon([(206, 330), (306, 330), (290, 410), (222, 410)], fill="#facc15")
    d.polygon([(222, 410), (290, 410), (284, 440), (228, 440)], fill="#eab308")

def _icon_eraser(d):
    d.rounded_rectangle((170, 110, 342, 400), 40, fill="#f472b6")
    d.rounded_rectangle((170, 110, 342, 250), 40, fill="#60a5fa")
    d.rectangle((170, 200, 342, 250), fill="#60a5fa")
    d.rectangle((170, 246, 342, 258), fill="#ffffff")
    d.rounded_rectangle((170, 258, 214, 400), 30, fill="#ec4899")

def _icon_fill(d):
    d.polygon([(130, 210), (342, 210), (310, 430), (162, 430)], fill="#60a5fa")
    d.polygon([(250, 210), (342, 210), (310, 430), (250, 430)], fill="#3b82f6")
    d.ellipse((130, 180, 342, 240), fill="#93c5fd")
    d.ellipse((150, 192, 322, 228), fill="#dbeafe")
    d.arc((170, 70, 302, 250), 180, 360, fill="#94a3b8", width=16)
    d.ellipse((350, 300, 430, 380), fill="#f43f5e")
    d.polygon([(390, 236), (352, 330), (428, 330)], fill="#f43f5e")
    d.polygon([(150, 300), (190, 300), (180, 420), (160, 420)], fill="#f43f5e")

def _icon_picker(d):
    d.ellipse((208, 40, 304, 136), fill="#f43f5e")
    d.rectangle((226, 120, 286, 170), fill="#cbd5e1")
    d.rounded_rectangle((222, 160, 290, 385), 24, fill="#bfdbfe")
    d.rectangle((232, 270, 280, 385), fill="#3b82f6")
    d.polygon([(232, 385), (280, 385), (256, 448)], fill="#94a3b8")

def _icon_line(d):
    d.line([(110, 402), (402, 110)], fill="#8b5cf6", width=44)
    for p in ((110, 402), (402, 110)):
        d.ellipse((p[0] - 50, p[1] - 50, p[0] + 50, p[1] + 50), fill="#f9a8d4")
        d.ellipse((p[0] - 26, p[1] - 26, p[0] + 26, p[1] + 26), fill="#ec4899")

def _icon_rect(d):
    d.rounded_rectangle((84, 120, 428, 392), 36, outline="#22c55e", width=40)

def _icon_ellipse(d):
    d.ellipse((76, 76, 436, 436), outline="#f97316", width=40)

def _icon_star(d):
    pts = star_points(70, 70, 442, 442)
    d.line(pts, fill="#f59e0b", width=40, joint="curve")
    for p in pts[:-1]:
        d.ellipse((p[0] - 20, p[1] - 20, p[0] + 20, p[1] + 20), fill="#f59e0b")

def _icon_spray(d):
    d.rounded_rectangle((190, 190, 340, 450), 36, fill="#38bdf8")
    d.rounded_rectangle((190, 190, 240, 450), 24, fill="#0ea5e9")
    d.rectangle((190, 290, 340, 370), fill="#fde68a")
    d.rectangle((218, 140, 312, 196), fill="#64748b")
    d.rectangle((246, 100, 286, 144), fill="#f43f5e")
    for (x, y, r) in [(200, 96, 11), (150, 80, 9), (170, 130, 8), (110, 108, 12),
                      (80, 70, 8), (118, 150, 7), (60, 120, 8), (150, 40, 8),
                      (210, 50, 7), (90, 30, 6)]:
        d.ellipse((x - r, y - r, x + r, y + r), fill="#38bdf8")

def _icon_curve(d):
    d.arc((76, 56, 436, 416), 18, 162, fill="#06b6d4", width=44)
    for ang in (18, 162):
        a = math.radians(ang)
        cx, cy = 256 + 180 * math.cos(a), 236 + 180 * math.sin(a)
        d.ellipse((cx - 48, cy - 48, cx + 48, cy + 48), fill="#a5f3fc")
        d.ellipse((cx - 24, cy - 24, cx + 24, cy + 24), fill="#06b6d4")

def _icon_triangle(d):
    pts = [(256, 74), (448, 410), (64, 410), (256, 74)]
    d.line(pts, fill="#ec4899", width=40, joint="curve")
    for p in pts[:-1]:
        d.ellipse((p[0] - 20, p[1] - 20, p[0] + 20, p[1] + 20), fill="#ec4899")

def _icon_select(d):
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        rr = 150 + 26 * math.sin(3 * a) + 14 * math.cos(5 * a)
        pts.append((256 + rr * 1.12 * math.cos(a), 226 + rr * 0.86 * math.sin(a)))
    d.polygon(pts, fill="#dbeafe")
    n = len(pts)
    for i in range(0, n, 4):
        d.line([pts[(i + j) % n] for j in range(3)], fill="#018fff", width=26, joint="curve")
    d.polygon([(300, 290), (300, 440), (336, 404), (366, 462), (392, 449), (362, 392), (414, 392)],
              fill="#334155", outline="#ffffff")

ICON_DRAW = {
    "curve": (_icon_curve, None),
    "triangle": (_icon_triangle, None),
    "select": (_icon_select, None),
    "pencil": (_icon_pencil, -45),
    "brush": (_icon_brush, -45),
    "crayon": (_icon_crayon, -45),
    "marker": (_icon_marker, -45),
    "eraser": (_icon_eraser, 40),
    "fill": (_icon_fill, None),
    "picker": (_icon_picker, -45),
    "line": (_icon_line, None),
    "rect": (_icon_rect, None),
    "ellipse": (_icon_ellipse, None),
    "star": (_icon_star, None),
    "spray": (_icon_spray, None),
}

def make_icon(name, px=128):
    fn, rot = ICON_DRAW[name]
    return _layer(fn, rot).resize((px, px), LANCZOS)

def make_size_preview(rgb_color, diameter_px):
    """Obrázok kruhu – ukážka veľkosti a farby štetca (v skutočnej mierke)."""
    W, H = 110, 60
    k = 4
    im = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    dia = max(3.0, min(float(diameter_px), 56.0)) * k
    cx, cy = W * k / 2.0, H * k / 2.0
    d.ellipse((cx - dia / 2, cy - dia / 2, cx + dia / 2, cy + dia / 2),
              fill=tuple(rgb_color) + (255,), outline=(120, 124, 140, 255), width=k)
    return im.resize((W, H), LANCZOS)

def _rot_rect(cx, cy, length, width, ang):
    """Body obdĺžnika so stredom (cx, cy), dĺžkou v smere uhla ang (stupne) a danou šírkou."""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    hl, hw = length / 2.0, width / 2.0
    return [(cx - ux * hl - nx * hw, cy - uy * hl - ny * hw), (cx + ux * hl - nx * hw, cy + uy * hl - ny * hw),
            (cx + ux * hl + nx * hw, cy + uy * hl + ny * hw), (cx - ux * hl + nx * hw, cy - uy * hl + ny * hw)]

def _outline(d, pts, ink, w=14, closed=True):
    pts = list(pts) + ([pts[0]] if closed else [])
    d.line(pts, fill=ink, width=w, joint="curve")
    for p in pts[:-1] if closed else (pts[0], pts[-1]):
        d.ellipse((p[0] - w / 2.0, p[1] - w / 2.0, p[0] + w / 2.0, p[1] + w / 2.0), fill=ink)

def _dot(d, x, y, r, ink):
    d.ellipse((x - r, y - r, x + r, y + r), fill=ink)

def _pen_like(d, ink, width, tip_len, band=False):
    """Ceruzka / pastelka: telo + hrot, naklonené do uhla 45° (hrot vľavo dole)."""
    tail, tipbase, tip = (198, 58), (96, 160), (46, 210)
    ux, uy = (tipbase[0] - tail[0]) / 144.2, (tipbase[1] - tail[1]) / 144.2
    nx, ny = -uy, ux
    hw = width / 2.0
    body = [(tail[0] - nx * hw, tail[1] - ny * hw), (tail[0] + nx * hw, tail[1] + ny * hw),
            (tipbase[0] + nx * hw, tipbase[1] + ny * hw), (tipbase[0] - nx * hw, tipbase[1] - ny * hw)]
    _outline(d, body, ink, 14)
    d.polygon([body[2], body[3], tip], fill=ink)
    if band:
        for t in (0.25, 0.42):
            bx, by = tail[0] + (tipbase[0] - tail[0]) * t, tail[1] + (tipbase[1] - tail[1]) * t
            d.line([(bx - nx * hw, by - ny * hw), (bx + nx * hw, by + ny * hw)], fill=ink, width=10)

def _g_select(d, ink):
    for a0 in range(0, 360, 40):
        d.arc((36, 40, 220, 170), a0, a0 + 24, fill=ink, width=14)
    d.line([(88, 164), (74, 196), (92, 226), (118, 214)], fill=ink, width=12, joint="curve")
    _dot(d, 118, 214, 8, ink)

def _g_rectsel(d, ink):
    x0, y0, x1, y1 = 44, 56, 212, 200
    for x in range(x0, x1, 36):
        xe = min(x + 20, x1)
        d.line([(x, y0), (xe, y0)], fill=ink, width=14)
        d.line([(x, y1), (xe, y1)], fill=ink, width=14)
    for y in range(y0, y1, 36):
        ye = min(y + 20, y1)
        d.line([(x0, y), (x0, ye)], fill=ink, width=14)
        d.line([(x1, y), (x1, ye)], fill=ink, width=14)

def _g_pencil(d, ink):
    _pen_like(d, ink, 40, 60)

def _g_crayon(d, ink):
    _pen_like(d, ink, 58, 60, band=True)

def _g_brush(d, ink):
    d.line([(206, 48), (126, 128)], fill=ink, width=22)
    _dot(d, 206, 48, 11, ink)
    d.line([(134, 120), (110, 144)], fill=ink, width=40)
    d.polygon([(100, 146), (136, 150), (120, 200), (62, 210), (60, 196), (84, 184)], fill=ink)

def _g_marker(d, ink):
    body = _rot_rect(150, 112, 120, 54, -45)
    _outline(d, body, ink, 14)
    tip = _rot_rect(92, 170, 34, 40, -45)
    d.polygon([tip[0], tip[3], (60, 214), (84, 196)], fill=ink)
    d.line([(44, 226), (116, 226)], fill=ink, width=14)

def _g_fixka(d, ink):
    body = _rot_rect(150, 106, 124, 40, -45)
    _outline(d, body, ink, 14)
    d.polygon(_rot_rect(184, 72, 30, 40, -45), fill=ink)
    d.polygon([(114, 158), (98, 142), (60, 196)], fill=ink)
    d.line([(40, 226), (110, 226)], fill=ink, width=12)

def _g_spray(d, ink):
    d.rounded_rectangle((60, 108, 142, 226), 14, outline=ink, width=14)
    d.rectangle((84, 66, 118, 104), fill=ink)
    d.line([(60, 150), (142, 150)], fill=ink, width=10)
    for (x, y, r) in ((176, 80, 8), (204, 106, 8), (176, 122, 8), (212, 70, 8), (230, 128, 8), (196, 148, 8)):
        _dot(d, x, y, r, ink)

def _g_eraser(d, ink):
    body = _rot_rect(128, 118, 150, 78, -40)
    _outline(d, body, ink, 14)
    half = _rot_rect(93, 143, 80, 78, -40)
    d.polygon(half, fill=ink)
    d.line([(52, 226), (212, 226)], fill=ink, width=12)

def _g_fill(d, ink):
    body = _rot_rect(112, 128, 100, 86, -20)
    body = [(70, 100), (148, 72), (192, 150), (112, 186)]
    _outline(d, body, ink, 14)
    d.polygon([(78, 114), (132, 94), (146, 124), (92, 146)], fill=ink)
    d.line([(100, 88), (118, 40), (170, 40), (160, 76)], fill=ink, width=12, joint="curve")
    d.polygon([(210, 176), (226, 206), (210, 226), (194, 206)], fill=ink)

def _g_picker(d, ink):
    d.line([(184, 72), (104, 152)], fill=ink, width=30)
    d.line([(100, 156), (52, 204)], fill=ink, width=12)
    _dot(d, 52, 204, 8, ink)
    d.line([(172, 60), (200, 88)], fill=ink, width=14)
    d.ellipse((184, 30, 232, 78), fill=ink)
    d.line([(150, 106), (134, 90)], fill=ink, width=12)

def _g_line(d, ink):
    d.line([(60, 196), (196, 60)], fill=ink, width=16)
    for (x, y) in ((60, 196), (196, 60)):
        d.ellipse((x - 20, y - 20, x + 20, y + 20), outline=ink, width=12, fill=None)

def _g_curve(d, ink):
    d.arc((44, 24, 212, 192), 16, 164, fill=ink, width=16)
    for ang in (16, 164):
        a = math.radians(ang)
        x, y = 128 + 84 * math.cos(a), 108 + 84 * math.sin(a)
        d.ellipse((x - 18, y - 18, x + 18, y + 18), outline=ink, width=12)

def _g_rect(d, ink):
    d.rounded_rectangle((44, 66, 212, 190), 10, outline=ink, width=16)

def _g_triangle(d, ink):
    _outline(d, [(128, 48), (216, 204), (40, 204)], ink, 16)

def _g_ellipse(d, ink):
    d.ellipse((40, 56, 216, 200), outline=ink, width=16)

def _g_star(d, ink):
    pts = star_points(36, 36, 220, 220)
    _outline(d, pts[:-1] if pts[0] == pts[-1] else pts, ink, 14)

def _g_undo(d, ink):
    d.arc((60, 70, 220, 210), 200, 360 + 10, fill=ink, width=18)
    d.polygon([(30, 118), (110, 86), (100, 170)], fill=ink)

def _g_plus(d, ink):
    d.line([(128, 48), (128, 208)], fill=ink, width=20)
    d.line([(48, 128), (208, 128)], fill=ink, width=20)

def _g_trash(d, ink):
    d.line([(56, 76), (200, 76)], fill=ink, width=16)
    d.line([(104, 76), (104, 52), (152, 52), (152, 76)], fill=ink, width=14, joint="curve")
    d.polygon([(72, 96), (184, 96), (172, 214), (84, 214)], outline=ink, width=14)
    for x in (108, 128, 148):
        d.line([(x, 120), (x, 190)], fill=ink, width=10)

def _g_up(d, ink):
    d.line([(60, 164), (128, 92), (196, 164)], fill=ink, width=22, joint="curve")

def _g_down(d, ink):
    d.line([(60, 92), (128, 164), (196, 92)], fill=ink, width=22, joint="curve")

def _g_merge(d, ink):
    d.line([(128, 40), (128, 140)], fill=ink, width=20)
    d.line([(84, 104), (128, 150), (172, 104)], fill=ink, width=20, joint="curve")
    d.line([(52, 206), (204, 206)], fill=ink, width=22)

def _g_eye(d, ink):
    d.arc((28, 64, 228, 192), 200, 340, fill=ink, width=16)
    d.arc((28, 64, 228, 192), 20, 160, fill=ink, width=16)
    _dot(d, 128, 128, 30, ink)

def _g_eye_off(d, ink):
    _g_eye(d, ink)
    d.line([(52, 212), (204, 44)], fill=ink, width=18)

def _g_layers(d, ink):
    for dy, a in ((0, True), (44, False)):
        pts = [(128, 52 + dy), (220, 100 + dy), (128, 148 + dy), (36, 100 + dy)]
        if a:
            _outline(d, pts, ink, 14)
        else:
            d.line([(36, 100 + dy), (128, 148 + dy), (220, 100 + dy)], fill=ink, width=14, joint="curve")

def _g_sparkle(d, ink):
    def star4(cx, cy, r):
        d.polygon([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
                   (cx, cy + r), (cx - r * 0.28, cy + r * 0.28), (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)],
                  fill=ink)
    star4(110, 138, 84)
    star4(196, 62, 40)
    star4(204, 196, 28)

def _g_text(d, ink):
    d.rectangle((48, 44, 208, 78), fill=ink)            # horná čiara písmena T
    d.rectangle((48, 44, 70, 104), fill=ink)            # pätky
    d.rectangle((186, 44, 208, 104), fill=ink)
    d.rectangle((113, 44, 143, 204), fill=ink)          # driek
    d.rectangle((84, 186, 172, 208), fill=ink)          # pätka dolu

def _g_align_left(d, ink):
    for y, x1 in ((60, 208), (108, 148), (156, 208), (204, 120)):
        d.rectangle((48, y - 9, x1, y + 9), fill=ink)

def _g_align_center(d, ink):
    for y, w in ((60, 160), (108, 100), (156, 160), (204, 70)):
        d.rectangle((128 - w // 2, y - 9, 128 + w // 2, y + 9), fill=ink)

def _g_align_right(d, ink):
    for y, x0 in ((60, 48), (108, 108), (156, 48), (204, 136)):
        d.rectangle((x0, y - 9, 208, y + 9), fill=ink)

def _g_copy(d, ink):
    d.line([(168, 44), (52, 44), (52, 160)], fill=ink, width=16, joint="curve")
    d.rectangle((92, 88, 208, 212), outline=ink, width=16)

def _g_rename(d, ink):
    """Textové pole s kurzorom (premenovanie)."""
    d.line([(132, 76), (28, 76), (28, 180), (132, 180)], fill=ink, width=16, joint="curve")
    d.line([(196, 76), (228, 76), (228, 180), (196, 180)], fill=ink, width=16, joint="curve")
    d.line([(164, 48), (164, 208)], fill=ink, width=16)
    d.line([(136, 40), (192, 40)], fill=ink, width=16)
    d.line([(136, 216), (192, 216)], fill=ink, width=16)
    d.line([(64, 128), (116, 128)], fill=ink, width=16)

def _g_invert(d, ink):
    """Invertovaný výber: okolie je vyplnené (vybrané), stred ostal prázdny; okraj je čiarkovaný."""
    for p0 in (16, 76, 136, 196):                       # čiarkovaný obrys výberu
        p1 = p0 + 44
        d.rectangle((p0, 16, p1, 34), fill=ink)
        d.rectangle((p0, 222, p1, 240), fill=ink)
        d.rectangle((16, p0, 34, p1), fill=ink)
        d.rectangle((222, p0, 240, p1), fill=ink)
    d.rectangle((54, 54, 202, 202), fill=ink)
    d.rectangle((94, 94, 162, 162), fill=(0, 0, 0, 0))  # otvor = pôvodný výber

def _g_crop(d, ink):
    d.line([(80, 28), (80, 176), (228, 176)], fill=ink, width=20, joint="curve")
    d.line([(28, 80), (176, 80), (176, 228)], fill=ink, width=20, joint="curve")

def _g_upscale(d, ink):
    d.rectangle((36, 120, 120, 204), outline=ink, width=14)
    d.line([(100, 156), (206, 50)], fill=ink, width=16)
    d.polygon([(216, 40), (216, 114), (142, 40)], fill=ink)

GLYPHS = {
    "select": _g_select, "rectsel": _g_rectsel, "pencil": _g_pencil, "brush": _g_brush, "crayon": _g_crayon, "fixka": _g_fixka, "marker": _g_marker,
    "spray": _g_spray, "eraser": _g_eraser, "fill": _g_fill, "picker": _g_picker, "line": _g_line,
    "curve": _g_curve, "rect": _g_rect, "triangle": _g_triangle, "ellipse": _g_ellipse, "star": _g_star,
    "copy": _g_copy, "rename": _g_rename, "invert": _g_invert, "crop": _g_crop, "upscale": _g_upscale,
    "undo": _g_undo, "plus": _g_plus, "trash": _g_trash, "up": _g_up, "down": _g_down, "merge": _g_merge,
    "eye": _g_eye, "eye_off": _g_eye_off, "layers": _g_layers, "sparkle": _g_sparkle,
    "text": _g_text, "align_left": _g_align_left, "align_center": _g_align_center, "align_right": _g_align_right,
}

def glyph_image(name, ink, px=64):
    """Jednofarebná ikona (RGBA, px × px) v zadanej farbe."""
    S = 256
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if name == "redo":
        _g_undo(d, ink)
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    else:
        GLYPHS[name](d, ink)
    return im.resize((px, px), LANCZOS)

__all__ = [
    "window_icon_path",
    "apply_window_icon",
    "make_icon",
    "make_size_preview",
    "glyph_image",
]
