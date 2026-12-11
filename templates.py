# -*- coding: utf-8 -*-
"""Programovo kreslené šablóny na vyfarbovanie pre Crayon 1.3.

Modul je oddelený od dialógového okna, aby sa samotné predlohy dali
vykresľovať a testovať nezávisle od používateľského rozhrania.
"""

import math

from PIL import Image, ImageChops, ImageDraw

from config import LANCZOS
from graphics import smooth_points, star_points

__all__ = ["TEMPLATES", "render_template"]

def ellipse_pts(cx, cy, rx, ry, deg=0.0, n=72):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


class _Pen:
    """Kreslí čiary šablóny v súradniciach 1000 × 700, vycentrované na plátno."""

    def __init__(self, size, ss=3):
        W, H = size
        k = min(W / 1000.0, H / 700.0) * 0.94
        self.k = k * ss
        self.ox = (W * ss - 1000 * self.k) / 2.0
        self.oy = (H * ss - 700 * self.k) / 2.0
        self.img = Image.new("L", (W * ss, H * ss), 255)
        self.d = ImageDraw.Draw(self.img)
        self.lw = max(2, int(round(7 * self.k)))
        self.size = size

    def P(self, x, y):
        return (self.ox + x * self.k, self.oy + y * self.k)

    def _stroke(self, tp, closed=False):
        pts = tp + [tp[0]] if closed else tp
        r = self.lw / 2.0
        self.d.line(pts, fill=0, width=self.lw, joint="curve")
        for (x, y) in (pts if closed else (pts[0], pts[-1])):
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=0)

    def poly(self, pts, fill=True):
        tp = [self.P(*p) for p in pts]
        if fill:
            self.d.polygon(tp, fill=255)
        self._stroke(tp, closed=True)

    def line(self, pts):
        self._stroke([self.P(*p) for p in pts])

    def curve(self, pts):
        self.line(smooth_points(pts, 3))

    def ellipse(self, cx, cy, rx, ry, deg=0.0):
        self.poly(ellipse_pts(cx, cy, rx, ry, deg))

    def circle(self, cx, cy, r):
        self.ellipse(cx, cy, r, r)

    def dot(self, cx, cy, r):
        x, y = self.P(cx, cy)
        rr = r * self.k
        self.d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=0)

    def blob(self, circles):
        """Zjednotenie kruhov s jedným spoločným obrysom (oblaky, kríky)."""
        h = self.lw / 2.0
        for (cx, cy, r) in circles:
            x, y = self.P(cx, cy)
            rr = r * self.k + h
            self.d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=0)
        for (cx, cy, r) in circles:
            x, y = self.P(cx, cy)
            rr = r * self.k - h
            self.d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=255)

    def star(self, cx, cy, r):
        self.poly(star_points(cx - r, cy - r, cx + r, cy + r)[:-1])

    def arc(self, cx, cy, rx, ry, a0, a1, n=36):
        pts = []
        for i in range(n + 1):
            t = math.radians(a0 + (a1 - a0) * i / n)
            pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
        self.line(pts)

    def rays(self, cx, cy, r0, r1, n=12):
        for i in range(n):
            a = 2 * math.pi * i / n
            self.line([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)),
                       (cx + r1 * math.cos(a), cy + r1 * math.sin(a))])

    def result(self):
        final = self.img.resize(self.size, LANCZOS)
        out = Image.new("RGBA", self.size, (0, 0, 0, 255))
        out.putalpha(ImageChops.invert(final))
        return out


def _tpl_dom(p):
    p.circle(850, 130, 60)
    p.rays(850, 130, 88, 122)
    p.blob([(170, 150, 40), (232, 120, 52), (300, 142, 44), (245, 172, 44)])
    p.line([(30, 590), (970, 590)])
    p.poly([(770, 430), (822, 430), (822, 590), (770, 590)])
    p.blob([(796, 330, 86), (738, 392, 56), (854, 392, 56)])
    p.circle(770, 318, 13)
    p.circle(826, 372, 13)
    p.poly([(540, 120), (602, 120), (602, 270), (540, 270)])
    p.poly([(260, 300), (640, 300), (640, 590), (260, 590)])
    p.poly([(215, 305), (450, 128), (685, 305)])
    p.circle(450, 232, 40)
    p.line([(450, 192), (450, 272)])
    p.line([(410, 232), (490, 232)])
    p.poly([(402, 440), (498, 440), (498, 590), (402, 590)])
    p.dot(474, 520, 9)
    for cx in (330, 570):
        p.poly([(cx - 42, 370), (cx + 42, 370), (cx + 42, 452), (cx - 42, 452)])
        p.line([(cx, 370), (cx, 452)])
        p.line([(cx - 42, 411), (cx + 42, 411)])
    p.poly([(402, 590), (498, 590), (570, 680), (330, 680)])


def _tpl_motyl(p):
    for sx in (1, -1):
        def X(x):
            return x if sx == 1 else 1000 - x
        # spodné krídla
        pts = [(X(x), y) for (x, y) in ellipse_pts(385, 450, 125, 88, -25)]
        p.poly(pts)
        p.circle(X(385), 455, 34)
    for sx in (1, -1):
        def X(x):
            return x if sx == 1 else 1000 - x
        pts = [(X(x), y) for (x, y) in ellipse_pts(340, 270, 182, 118, 28)]
        p.poly(pts)
        p.circle(X(320), 255, 54)
        p.circle(X(320), 255, 24)
    p.ellipse(500, 340, 26, 152)
    p.circle(500, 182, 36)
    for sx in (1, -1):
        def X(x):
            return x if sx == 1 else 1000 - x
        p.curve([(X(488), 152), (X(462), 100), (X(420), 78)])
        p.circle(X(412), 74, 12)
    p.dot(488, 180, 6)
    p.dot(512, 180, 6)
    for (x, y, r) in ((130, 130, 38), (875, 150, 30), (150, 580, 28), (860, 585, 38)):
        p.star(x, y, r)


def _flower(p, cx, cy, s, ground, petals=8):
    w = 12 * s
    p.poly([(cx - w, cy), (cx + w, cy), (cx + w, ground), (cx - w, ground)])
    my = (cy + ground) / 2.0
    p.ellipse(cx - 85 * s, my + 10 * s, 80 * s, 26 * s, 28)
    p.ellipse(cx + 85 * s, my - 30 * s, 80 * s, 26 * s, -28)
    for i in range(petals):
        a = 2 * math.pi * i / petals
        d = 100 * s
        p.ellipse(cx + d * math.cos(a), cy + d * math.sin(a), 62 * s, 38 * s, math.degrees(a))
    p.circle(cx, cy, 66 * s)


def _tpl_kvetina(p):
    p.circle(140, 120, 55)
    p.rays(140, 120, 80, 112, 10)
    p.blob([(820, 130, 40), (880, 105, 52), (940, 135, 40), (885, 155, 40)])
    p.line([(30, 640), (970, 640)])
    _flower(p, 215, 470, 0.42, 640, 7)
    _flower(p, 800, 440, 0.48, 640, 7)
    _flower(p, 500, 250, 1.0, 640, 8)
    for x in (80, 330, 650, 930):
        p.curve([(x - 20, 640), (x - 8, 600), (x, 570)])
        p.curve([(x + 20, 640), (x + 8, 600), (x, 570)])


def _tpl_rybka(p):
    p.poly([(380, 215), (450, 112), (570, 205)])
    p.poly([(430, 500), (485, 575), (550, 495)])
    p.poly([(680, 350), (880, 205), (835, 350), (880, 495)])
    p.ellipse(470, 350, 250, 160)
    p.circle(320, 310, 36)
    p.dot(322, 310, 15)
    p.arc(285, 388, 34, 20, 30, 150)
    p.arc(440, 350, 66, 138, 118, 242)
    for (x, y) in ((500, 290), (500, 400), (580, 345), (420, 440)):
        p.arc(x + 25, y, 38, 38, 110, 250)
    p.circle(190, 230, 28)
    p.circle(140, 150, 18)
    p.circle(240, 125, 13)
    p.blob([(90, 650, 55), (170, 660, 45), (830, 650, 65), (920, 660, 50)])
    for x, top in ((300, 400), (680, 450)):
        pts = [(x + 22 * math.sin((640 - y) / 28.0), y) for y in range(640, top, -10)]
        p.line(pts)
        pts2 = [(x + 40 + 22 * math.sin((640 - y) / 28.0 + 1), y) for y in range(640, top + 40, -10)]
        p.line(pts2)


def _tpl_raketa(p):
    for sx in (1, -1):
        def X(x):
            return x if sx == 1 else 1000 - x
        p.poly([(X(395), 390), (X(295), 480), (X(295), 590), (X(395), 510)])
    left, right = [], []
    for y in range(60, 301, 10):
        w = 112 * (1 - (300 - y) / 240.0) ** 0.7
        left.append((500 - w, y))
        right.append((500 + w, y))
    body = left + [(388, 520)] + [(612, 520)] + right[::-1]
    p.poly(body)
    p.poly([(440, 520), (560, 520), (582, 575), (418, 575)])
    p.poly([(450, 575), (500, 685), (550, 575)])
    p.poly([(478, 575), (500, 635), (522, 575)])
    p.circle(500, 275, 62)
    p.circle(500, 275, 38)
    p.line([(389, 400), (611, 400)])
    p.line([(389, 450), (611, 450)])
    for (x, y, r) in ((140, 130, 34), (860, 230, 28), (190, 360, 22), (820, 90, 24), (880, 500, 32)):
        p.star(x, y, r)
    p.circle(165, 560, 60)
    p.circle(145, 545, 14)
    p.circle(190, 585, 10)
    p.circle(850, 360, 42)


def _crenel_pts(x0, x1, top, bottom, n, mw_gap=0.55, depth=24):
    """Obrys múru so zubami (cimburím): zľava dole, hore po zuboch, vpravo dole."""
    total = float(x1 - x0)
    # n zubov a n-1 medzier; medzera = mw_gap * šírka zuba
    mw = total / (n + (n - 1) * mw_gap)
    gap = mw * mw_gap
    pts = [(x0, bottom), (x0, top)]
    for i in range(n):
        xs = x0 + i * (mw + gap)
        pts.append((xs, top))
        pts.append((xs + mw, top))
        if i < n - 1:
            pts.append((xs + mw, top + depth))
            pts.append((xs + mw + gap, top + depth))
            pts.append((xs + mw + gap, top))
    pts.append((x1, top))
    pts.append((x1, bottom))
    return pts


def _arch_pts(cx, top, bottom, half_w, steps=18):
    """Okno / brána s oblúkom hore."""
    cy = top + half_w
    pts = [(cx - half_w, bottom), (cx - half_w, cy)]
    for i in range(1, steps):
        t = math.pi + math.pi * i / steps
        pts.append((cx + half_w * math.cos(t), cy + half_w * math.sin(t)))
    pts += [(cx + half_w, cy), (cx + half_w, bottom)]
    return pts


def _tpl_hrad(p):
    ground = 620
    # slnko a oblak
    p.circle(100, 105, 44)
    p.rays(100, 105, 66, 94, 12)
    p.blob([(860, 215, 30), (905, 195, 40), (950, 220, 30), (905, 235, 30)])
    # zem
    p.line([(30, ground), (970, ground)])
    # hlavná veža (donjon) za múrom
    p.poly(_crenel_pts(392, 608, 205, ground, 5, depth=26))
    p.line([(392, 262), (608, 262)])
    for cx in (452, 548):
        p.poly(_arch_pts(cx, 290, 380, 20))
    p.line([(500, 205), (500, 108)])
    p.poly([(500, 108), (572, 130), (500, 152)])
    # hradby medzi vežami
    p.poly(_crenel_pts(258, 742, 405, ground, 11, depth=22))
    # kamenné vrstvy
    for y in (480, 545):
        p.line([(262, y), (440, y)])
        p.line([(560, y), (738, y)])
    for x in (320, 385):
        p.line([(x, 480), (x, 545)])
    for x in (350, 415):
        p.line([(x, 545), (x, ground)])
    for x in (615, 680):
        p.line([(x, 480), (x, 545)])
    for x in (585, 650):
        p.line([(x, 545), (x, ground)])
    # brána s padacou mrežou
    p.poly(_arch_pts(500, 468, ground, 56))
    for x in (468, 500, 532):
        p.line([(x, 524), (x, ground)])
    for y in (556, 590):
        p.line([(446, y), (554, y)])
    # most
    p.poly([(446, ground), (554, ground), (606, 692), (394, 692)])
    p.line([(500, ground), (500, 692)])
    # bočné veže so strechami
    for sx in (1, -1):
        def X(x):
            return x if sx == 1 else 1000 - x
        p.poly([(X(158), 320), (X(282), 320), (X(282), ground), (X(158), ground)])
        p.line([(X(158), 372), (X(282), 372)])
        p.poly([(X(138), 322), (X(220), 168), (X(302), 322)])
        p.poly([(X(204), 430), (X(236), 430), (X(236), 500), (X(204), 500)])
        p.poly([(X(204), 540), (X(236), 540), (X(236), 600), (X(204), 600)])
    # vlajky na vežiach (v smere vetra, vpravo)
    for x0 in (220, 780):
        p.line([(x0, 168), (x0, 96)])
        p.poly([(x0, 96), (x0 + 62, 116), (x0, 136)])
    # stromčeky
    for tx in (70, 930):
        p.poly([(tx - 9, 560), (tx + 9, 560), (tx + 9, ground), (tx - 9, ground)])
        p.blob([(tx, 515, 38), (tx - 26, 548, 28), (tx + 26, 548, 28)])


def _stadium_pts(x0, y0, x1, y1, n=18):
    """Obrys „dráhy“ pásu: obdĺžnik s úplne zaoblenými koncami."""
    r = (y1 - y0) / 2.0
    cy = (y0 + y1) / 2.0
    pts = []
    for i in range(n + 1):                       # pravý koniec zhora nadol
        a = -math.pi / 2 + math.pi * i / n
        pts.append((x1 - r + r * math.cos(a), cy + r * math.sin(a)))
    for i in range(n + 1):                       # ľavý koniec zdola nahor
        a = math.pi / 2 + math.pi * i / n
        pts.append((x0 + r + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _beam_pts(a, b, wa, wb):
    """Štvoruholník okolo úsečky a–b s polovičnou šírkou wa pri a a wb pri b."""
    (ax, ay), (bx, by) = a, b
    d = math.hypot(bx - ax, by - ay) or 1.0
    nx, ny = -(by - ay) / d, (bx - ax) / d
    return [(ax + nx * wa, ay + ny * wa), (bx + nx * wb, by + ny * wb),
            (bx - nx * wb, by - ny * wb), (ax - nx * wa, ay - ny * wa)]


def _on_beam(a, b, wa, wb, t, side):
    """Bod na ráme (t = 0..1 pozdĺž, side = -1..1 naprieč; +1 = okraj v smere normály)."""
    (ax, ay), (bx, by) = a, b
    d = math.hypot(bx - ax, by - ay) or 1.0
    nx, ny = -(by - ay) / d, (bx - ax) / d
    w = (wa + (wb - wa) * t) * side
    return (ax + (bx - ax) * t + nx * w, ay + (by - ay) * t + ny * w)


def _tpl_bager(p):
    dx = -30                                      # celá scéna je posunutá doľava, aby sa lopata zmestila

    def poly(pts):
        p.poly([(x + dx, y) for x, y in pts])

    def line(pts):
        p.line([(x + dx, y) for x, y in pts])

    def circ(x, y, r):
        p.circle(x + dx, y, r)

    def pin(x, y, r=13):
        p.circle(x + dx, y, r)
        p.dot(x + dx, y, r * 0.38)

    ground = 620
    # obloha
    p.circle(110, 105, 46)
    p.rays(110, 105, 68, 98, 12)
    p.blob([(330, 125, 34), (380, 100, 46), (436, 124, 36), (386, 146, 36)])
    p.blob([(855, 95, 26), (898, 78, 36), (944, 98, 26), (900, 114, 26)])
    # zem a kopa hliny pod lopatou
    p.line([(30, ground), (970, ground)])
    mound = [(700 + 270 * i / 40.0, ground - 96 * math.sin(math.pi * i / 40.0) ** 1.3) for i in range(41)]
    p.poly(mound)
    p.circle(800, 560, 11)
    p.circle(868, 578, 9)
    p.circle(745, 596, 8)
    p.circle(620, 604, 11)
    p.circle(582, 610, 7)
    # pásy
    poly(_stadium_pts(115, 500, 510, 618))
    for cx in (174, 451):
        circ(cx, 559, 33)
        pin(cx, 559, 33)
    for cx in (254, 312, 370):
        circ(cx, 586, 14)
    for cx in (254, 312, 370):
        p.dot(cx + dx, 586, 4)
    # podvozok a otočný veniec
    poly([(138, 466), (548, 466), (548, 502), (138, 502)])
    line([(138, 484), (548, 484)])
    # motorový kryt so zaoblením vzadu
    hood = [(138, 466), (138, 392), (150, 356), (178, 336), (330, 336), (330, 466)]
    poly(hood)
    for y in (372, 400, 428):
        line([(172, y), (296, y)])
    poly([(182, 336), (198, 336), (198, 290), (182, 290)])          # výfuk
    poly([(176, 290), (204, 290), (204, 278), (176, 278)])
    # kabína
    poly([(330, 466), (330, 304), (350, 262), (478, 262), (498, 304), (498, 466)])
    poly([(350, 306), (364, 278), (466, 278), (480, 306), (480, 394), (350, 394)])
    line([(414, 278), (414, 394)])
    poly([(334, 250), (494, 250), (494, 264), (334, 264)])           # strecha
    poly([(398, 236), (430, 236), (430, 250), (398, 250)])           # maják
    p.dot(414 + dx, 424, 8)                                          # kľučka dverí
    line([(350, 440), (480, 440)])
    boom1 = ((486, 446), (650, 250), 30, 22)
    boom2 = ((650, 250), (800, 216), 22, 17)
    arm = ((800, 216), (908, 452), 20, 14)

    def cylinder(a, b, w_body=8.0, w_rod=4.5, split=0.5):
        m = (a[0] + (b[0] - a[0]) * split, a[1] + (b[1] - a[1]) * split)
        poly(_beam_pts(a, m, w_body, w_body))
        poly(_beam_pts(m, b, w_rod, w_rod))

    # valec výložníka: spodok je pred päticou výložníka, tyč ide k spodnej hrane (kreslí sa pod výložník)
    c0 = (524, 458)
    c1 = _on_beam(*boom1, 0.5, 1.0)
    cylinder(c0, c1, 9, 5, 0.52)
    poly(_beam_pts(*boom1))
    poly(_beam_pts(*boom2))
    pin(650, 250, 22)
    pin(486, 446, 17)
    pin(c0[0], c0[1], 9)
    pin(c1[0], c1[1], 8)
    # rameno a jeho valce (kreslia sa cez rameno)
    poly(_beam_pts(*arm))
    pin(800, 216, 17)
    d0 = _on_beam(*boom1, 0.88, -1.0)
    d1 = _on_beam(*arm, 0.2, -1.0)
    cylinder(d0, d1, 8, 4.5, 0.5)
    pin(d0[0], d0[1], 8)
    pin(d1[0], d1[1], 8)
    e0 = _on_beam(*arm, 0.42, -1.0)
    e1 = (878, 452)
    cylinder(e0, e1, 7, 4, 0.5)
    pin(e0[0], e0[1], 7)
    # lopata so zubami
    poly([(874, 446), (908, 430), (990, 492), (982, 522), (964, 546), (912, 552), (880, 518), (868, 480)])
    for (x0, y0, x1, y1, x2, y2) in ((990, 492, 1006, 498, 986, 508), (986, 508, 1002, 516, 982, 524),
                                     (982, 524, 996, 534, 974, 538)):
        poly([(x0, y0), (x1, y1), (x2, y2)])
    pin(908, 452, 13)
    pin(870, 452, 8)
    # kamienky a prach na zemi
    p.dot(560, 604, 5)
    p.dot(530, 612, 4)


TEMPLATES = [
    ("dom", "Domček", _tpl_dom),
    ("motyl", "Motýľ", _tpl_motyl),
    ("kvetina", "Kvetinky", _tpl_kvetina),
    ("rybka", "Rybka", _tpl_rybka),
    ("raketa", "Raketa", _tpl_raketa),
    ("hrad", "Stredoveký hrad", _tpl_hrad),
    ("bager", "Bager", _tpl_bager),
]


def render_template(key, size, ss=3):
    """Čierne čiary šablóny na priehľadnom podklade (RGBA) v rozmere plátna."""
    for k, _label, fn in TEMPLATES:
        if k == key:
            pen = _Pen(size, ss)
            fn(pen)
            return pen.result()
    raise KeyError(key)
