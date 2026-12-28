"""Výber a úprava rozpracovaných tvarov pre Crayon 1.3.

Metódy sú mixinom a používajú stav a pomocné metódy hlavnej aplikácie.
Implementácia metód bola prenesená z Crayon 1.3.
"""

import bisect
import math
import sys
import tkinter as tk

from PIL import Image, ImageChops, ImageDraw, ImageTk

from config import (
    BICUBIC, BILINEAR, HANDLE_HALF, LANCZOS, SEL_DASH, SEL_DASH_W, SEL_UNDER, SEL_UNDER_W,
)
from graphics import arc_apex, arc_points, make_mask, paint_on_layer, seg_dist, shape_points, ss_for


class SelectionMixin:
    """Správa výberu voľnou rukou a editovateľných tvarov na plátne."""

    _CUR_WIN = {
        "nw": "size_nw_se", "se": "size_nw_se",
        "ne": "size_ne_sw", "sw": "size_ne_sw",
        "n": "size_ns", "s": "size_ns",
        "e": "size_we", "w": "size_we",
    }
    _CUR_X11 = {
        "nw": "top_left_corner", "ne": "top_right_corner",
        "sw": "bottom_left_corner", "se": "bottom_right_corner",
        "n": "top_side", "s": "bottom_side",
        "e": "right_side", "w": "left_side",
    }

    ROT_DIST = 26.0          # vzdialenosť úchytu otáčania nad horným okrajom (px obrazovky)

    @staticmethod
    def _rot_pt(x, y, cx, cy, a):
        ca, sa = math.cos(a), math.sin(a)
        dx, dy = x - cx, y - cy
        return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)

    def pend_rot(self, p=None):
        """Uhol otočenia (rad, v smere hodinových ručičiek) – iba výber a tvary s rámčekom."""
        p = p or self.pend
        if p and "box" in p and p.get("type") in ("sel", "shape"):
            a = float(p.get("rot", 0.0))
            return a if abs(a) > 1e-4 else 0.0
        return 0.0

    def pend_can_rotate(self):
        p = self.pend
        return bool(p) and "box" in p and p["type"] in ("sel", "shape")

    def pend_corners_screen(self):
        """Obrys rámčeka (aj otočeného) ako plochý zoznam súradnic obrazovky, uzavretý."""
        x0, y0, x1, y1 = self.pend_outline_screen()
        a = self.pend_rot()
        mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        flat = []
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)):
            if a:
                x, y = self._rot_pt(x, y, mx, my, a)
            flat.extend((x, y))
        return flat

    def pend_points(self, p=None):
        p = p or self.pend
        k = p["kind"]
        if k == "curve":
            return arc_points(p["p0"], p["p1"], p["k"])
        if k == "line":
            return [p["p0"], p["p1"]]
        l, t, r, b = p["box"]
        pts = shape_points(k, (l, t), (r, b))
        a = self.pend_rot(p)
        if a:
            cx, cy = (l + r) / 2.0, (t + b) / 2.0
            pts = [self._rot_pt(x, y, cx, cy, a) for x, y in pts]
        return pts

    def pend_box(self):
        p = self.pend
        if "box" in p:
            return tuple(p["box"])
        pts = self.pend_points()
        xs = [q[0] for q in pts]
        ys = [q[1] for q in pts]
        return (min(xs), min(ys), max(xs), max(ys))

    def pend_pad(self):
        if self.pend["type"] == "crop":
            return 0.0
        if self.pend["type"] in ("sel", "text"):
            return 5.0 / self.scale
        return self.eff_width(self.pend["kind"]) / 2.0 + 7.0 / self.scale

    def pend_outline_screen(self):
        l, t, r, b = self.pend_box()
        pad = self.pend_pad()
        x0, y0 = self.to_canvas(l - pad, t - pad)
        x1, y1 = self.to_canvas(r + pad, b + pad)
        return x0, y0, x1, y1

    def pend_is_linear(self):
        p = self.pend
        return p["type"] == "shape" and p["kind"] in ("line", "curve")

    def pend_handles(self):
        p = self.pend
        if self.pend_is_linear():
            hs = {"p0": self.to_canvas(*p["p0"]), "p1": self.to_canvas(*p["p1"])}
            if p["kind"] == "curve":
                hs["bend"] = self.to_canvas(*arc_apex(p["p0"], p["p1"], p["k"]))
            return hs
        x0, y0, x1, y1 = self.pend_outline_screen()
        mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        hs = {"nw": (x0, y0), "n": (mx, y0), "ne": (x1, y0), "e": (x1, my),
              "se": (x1, y1), "s": (mx, y1), "sw": (x0, y1), "w": (x0, my)}
        a = self.pend_rot()
        if a:
            hs = {k: self._rot_pt(x, y, mx, my, a) for k, (x, y) in hs.items()}
        if self.pend_can_rotate():
            hs["rot"] = self._rot_pt(mx, y0 - self.ROT_DIST, mx, my, a)
        return hs

    def pend_hit(self, sx, sy):
        if not self.pend:
            return None
        R = self.HANDLE_R + 5
        for name, (hx, hy) in self.pend_handles().items():
            if (sx - hx) ** 2 + (sy - hy) ** 2 <= R * R:
                return name
        x0, y0, x1, y1 = self.pend_outline_screen()
        a = self.pend_rot()
        if a:                                    # bod sa prevedie do súradníc neotočeného rámčeka
            sx, sy = self._rot_pt(sx, sy, (x0 + x1) / 2.0, (y0 + y1) / 2.0, -a)
        if self.pend["type"] == "text":
            # okraj rámčika = posun; vnútro = umiestnenie kurzora (Ctrl + ťah vo vnútri tiež posúva)
            band = 7.0
            if x0 - band <= sx <= x1 + band and y0 - band <= sy <= y1 + band:
                inner = x0 + band < sx < x1 - band and y0 + band < sy < y1 - band
                return "caret" if inner else "move"
            return None
        if self.pend_is_linear():
            pts = [self.to_canvas(*q) for q in self.pend_points()]
            tol = max(11.0, self.eff_width(self.pend["kind"]) * self.scale / 2.0 + 8)
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                if seg_dist(sx, sy, ax, ay, bx, by) <= tol:
                    return "move"
            return None
        if x0 <= sx <= x1 and y0 <= sy <= y1:
            return "move"
        return None

    def _set_cursor(self, name):
        if name == self._hover_cursor:
            return
        for cand in (name, "fleur"):
            try:
                self.canvas.configure(cursor=cand)
                self._hover_cursor = name
                return
            except tk.TclError:
                continue

    def update_hover(self, e):
        if self.stroke or self.pdrag:
            return
        if not self.pend:
            if self._hover_cursor is not None:
                self._apply_tool_cursor()
            return
        hit = self.pend_hit(e.x, e.y)
        if hit is None:
            if self._hover_cursor is not None:
                self._apply_tool_cursor()
        elif hit == "move":
            self._set_cursor("fleur")
        elif hit == "caret":
            self._set_cursor("xterm")
        elif hit == "rot":
            self._set_cursor("exchange")
        elif hit in ("p0", "p1", "bend"):
            self._set_cursor("hand2")
        else:
            table = self._CUR_WIN if sys.platform == "win32" else self._CUR_X11
            self._set_cursor(table[hit])

    def start_pend_drag(self, hit, e):
        if hit == "caret":
            if int(getattr(e, "state", 0)) & 0x0004:         # Ctrl + ťah vo vnútri textového rámčeka = posun
                hit = "move"
            else:
                self.text_click(e)
                return
        x, y = self.to_doc(e.x, e.y)
        p = self.pend
        orig = ({"box": list(p["box"]), "rot": p.get("rot", 0.0)} if "box" in p
                else {"p0": p["p0"], "p1": p["p1"]})
        self.pdrag = {"hit": hit, "start": (x, y), "orig": orig}
        if hit == "rot":
            l, t, r, b = p["box"]
            self.pdrag["a0"] = math.atan2(y - (t + b) / 2.0, x - (l + r) / 2.0)

    def bend_k(self, p, x, y):
        (x0, y0), (x1, y1) = p["p0"], p["p1"]
        c = math.hypot(x1 - x0, y1 - y0)
        if c < 1e-6:
            return p["k"]
        nx, ny = -(y1 - y0) / c, (x1 - x0) / c
        h = (x - (x0 + x1) / 2.0) * nx + (y - (y0 + y1) / 2.0) * ny
        k = max(-1.0, min(1.0, h / (c / 2.0)))
        if abs(k) > 0.92:
            k = 1.0 if k > 0 else -1.0          # „prichytí“ sa polkružnica
        elif abs(k) < 0.07:
            k = 0.0
        return k

    def pend_drag_to(self, e):
        d, p = self.pdrag, self.pend
        if not p:
            self.pdrag = None
            return
        if d["hit"] == "caret":
            self.text_drag(e)
            return
        x, y = self.to_doc(e.x, e.y)
        hit = d["hit"]
        if hit == "move":
            dx, dy = x - d["start"][0], y - d["start"][1]
            o = d["orig"]
            if "box" in o:
                l, t, r, b = o["box"]
                p["box"] = [l + dx, t + dy, r + dx, b + dy]
                if p["type"] == "crop":
                    self._clamp_crop(p, move=True)
            else:
                p["p0"] = (o["p0"][0] + dx, o["p0"][1] + dy)
                p["p1"] = (o["p1"][0] + dx, o["p1"][1] + dy)
        elif hit in ("p0", "p1"):
            p[hit] = (x, y)
        elif hit == "bend":
            p["k"] = self.bend_k(p, x, y)
        elif hit == "rot":
            o = d["orig"]
            l, t, r, b = o["box"]
            ang = math.atan2(y - (t + b) / 2.0, x - (l + r) / 2.0)
            rot = o["rot"] + ang - d["a0"]
            rot = (rot + math.pi) % (2 * math.pi) - math.pi
            if int(getattr(e, "state", 0)) & 0x0001:           # Shift = po 15°
                step = math.pi / 12.0
                rot = round(rot / step) * step
            else:                                              # „prichytí“ sa k 0°, 90°, 180°
                for k in range(-2, 3):
                    if abs(rot - k * math.pi / 2.0) < math.radians(3):
                        rot = k * math.pi / 2.0
            p["rot"] = rot
        else:
            l, t, r, b = p["box"]
            pad = self.pend_pad()
            m = 30.0 if p["type"] == "text" else self.MIN_BOX
            a = self.pend_rot(p)
            cx, cy = (l + r) / 2.0, (t + b) / 2.0
            qx, qy = (x, y) if not a else self._rot_pt(x, y, cx, cy, -a)
            qx, qy = qx - cx, qy - cy
            L, R, T, B = l - cx, r - cx, t - cy, b - cy
            if "w" in hit:
                L = min(qx + pad, R - m)
            if "e" in hit:
                R = max(qx - pad, L + m)
            if "n" in hit:
                T = min(qy + pad, B - m)
            if "s" in hit:
                B = max(qy - pad, T + m)
            shift = bool(int(getattr(e, "state", 0)) & 0x0001)
            if p["type"] == "sel" and len(hit) == 2 and self.keep_ratio.get() != shift:
                # rohový úchyt so zachovaním pomeru strán (Shift dočasne prepne); protiľahlý roh stojí
                ol, ot, orr, ob = d["orig"]["box"]
                ow, oh = max(1e-6, orr - ol), max(1e-6, ob - ot)
                k = max((R - L) / ow, (B - T) / oh, m / ow, m / oh)
                if "w" in hit:
                    L = R - ow * k
                else:
                    R = L + ow * k
                if "n" in hit:
                    T = B - oh * k
                else:
                    B = T + oh * k
            ox, oy = (L + R) / 2.0, (T + B) / 2.0
            if a:
                ox, oy = ox * math.cos(a) - oy * math.sin(a), ox * math.sin(a) + oy * math.cos(a)
            ncx, ncy = cx + ox, cy + oy
            hw, hh = (R - L) / 2.0, (B - T) / 2.0
            p["box"] = [ncx - hw, ncy - hh, ncx + hw, ncy + hh]
            if p["type"] == "crop":
                self._clamp_crop(p)
            if p["type"] == "text":
                p["h0"] = max(1.0, p["box"][3] - p["box"][1])    # výška, ktorú používateľ nastavil úchytom
        self.render_pending(redo_image=(hit != "move"))

    def _ants_line(self, flat):
        """Tenký biely podklad + (animované) sivé čiarky. Čiarky kreslíme sami, lebo Tk vo Windowse
        nepodporuje posun vzoru (dashoffset), takže by sa nič nehýbalo."""
        self.canvas.create_line(flat, fill=SEL_UNDER, width=SEL_UNDER_W, joinstyle="round", capstyle="butt",
                                tags="pants")
        self._ants_paths.append(flat)

    @staticmethod
    def _dash_pieces(flat, phase, dash=8.0, gap=6.0):
        """Rozseká uzavretú čiaru na čiarky; výsledok sa dá plynule posúvať (phase) a nikde nemá „šev“."""
        pts = list(zip(flat[0::2], flat[1::2]))
        if len(pts) < 2:
            return []
        cum = [0.0]
        for i in range(1, len(pts)):
            cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
        L = cum[-1]
        if L < 4:
            return []
        n = max(1, int(round(L / (dash + gap))))
        period = L / n                          # celý počet čiarok na obvod = bez šva
        dl = period * dash / (dash + gap)

        def at(sd):
            k = min(max(bisect.bisect_right(cum, sd) - 1, 0), len(pts) - 2)
            seg = cum[k + 1] - cum[k]
            t = 0.0 if seg <= 0 else (sd - cum[k]) / seg
            return (pts[k][0] + (pts[k + 1][0] - pts[k][0]) * t,
                    pts[k][1] + (pts[k + 1][1] - pts[k][1]) * t)

        out = []
        off = (phase % (dash + gap)) / (dash + gap) * period
        for j in range(n + 1):
            a = j * period + off - period
            b = a + dl
            s0, s1 = max(a, 0.0), min(b, L)
            if s1 - s0 < 0.5:
                continue
            lo, hi = bisect.bisect_right(cum, s0), bisect.bisect_left(cum, s1)
            seg_pts = [at(s0)] + pts[lo:hi] + [at(s1)]
            out.append([v for p in seg_pts for v in p])
        return out

    def _draw_dashes(self):
        c = self.canvas
        c.delete("pdash")
        for flat in self._ants_paths:
            for piece in self._dash_pieces(flat, self._ants_off):
                c.create_line(piece, fill=SEL_DASH, width=SEL_DASH_W, capstyle="butt", joinstyle="round",
                              tags="pdash")
        if c.find_withtag("phandle"):
            c.tag_lower("pdash", "phandle")

    def render_pending(self, redo_image=True):
        c = self.canvas
        p = self.pend
        c.delete("pshape", "pants", "pdash", "phandle", "pcaret")
        self._ants_paths = []
        if not p:
            c.delete("pimg")
            return
        if p["type"] == "sel":
            l, t, r, b = p["box"]
            sx0, sy0 = self.to_canvas(l, t)
            sx1, sy1 = self.to_canvas(r, b)
            w, h = max(1, int(round(sx1 - sx0))), max(1, int(round(sy1 - sy0)))
            rot = self.pend_rot(p)
            if rot:
                cxs, cys = (sx0 + sx1) / 2.0, (sy0 + sy1) / 2.0
                if redo_image or not c.find_withtag("pimg"):
                    c.delete("pimg")
                    ca, sa = abs(math.cos(rot)), abs(math.sin(rot))
                    if (w * ca + h * sa) * (w * sa + h * ca) > 25_000_000:
                        self._pimg_half = (0.0, 0.0)           # obrovský náhľad: zobrazí sa len obrys
                    else:
                        base = p["img"].resize((w, h), BILINEAR)
                        rimg = base.rotate(-math.degrees(rot), BILINEAR, expand=True)
                        self._pimg = ImageTk.PhotoImage(rimg)
                        self._pimg_half = (rimg.width / 2.0, rimg.height / 2.0)
                        c.create_image(cxs - self._pimg_half[0], cys - self._pimg_half[1],
                                       image=self._pimg, anchor="nw", tags="pimg")
                else:
                    hx_, hy_ = getattr(self, "_pimg_half", (0.0, 0.0))
                    c.coords("pimg", cxs - hx_, cys - hy_)
            elif w * h > 4_000_000:                       # obrovský náhľad: vykreslí sa len viditeľná časť
                cw, ch = self._canvas_size()
                vx0, vy0 = max(0, int(math.floor(sx0))), max(0, int(math.floor(sy0)))
                vx1, vy1 = min(cw, int(math.ceil(sx0)) + w), min(ch, int(math.ceil(sy0)) + h)
                c.delete("pimg")
                if vx1 > vx0 and vy1 > vy0:
                    iw, ih = p["img"].size
                    box = ((vx0 - sx0) / w * iw, (vy0 - sy0) / h * ih, (vx1 - sx0) / w * iw, (vy1 - sy0) / h * ih)
                    box = (max(0.0, box[0]), max(0.0, box[1]), min(float(iw), box[2]), min(float(ih), box[3]))
                    if box[2] - box[0] >= 0.5 and box[3] - box[1] >= 0.5:
                        self._pimg = ImageTk.PhotoImage(p["img"].resize((vx1 - vx0, vy1 - vy0), BILINEAR, box=box))
                        c.create_image(vx0, vy0, image=self._pimg, anchor="nw", tags="pimg")
            elif redo_image or not c.find_withtag("pimg"):
                c.delete("pimg")
                self._pimg = ImageTk.PhotoImage(p["img"].resize((w, h), BILINEAR))
                c.create_image(sx0, sy0, image=self._pimg, anchor="nw", tags="pimg")
            else:
                c.coords("pimg", sx0, sy0)
            flat = []
            cxd, cyd = (l + r) / 2.0, (t + b) / 2.0
            for (nx, ny) in p["poly"]:
                X, Y = l + nx * (r - l), t + ny * (b - t)
                if rot:
                    X, Y = self._rot_pt(X, Y, cxd, cyd, rot)
                flat.extend(self.to_canvas(X, Y))
            flat.extend(flat[:2])
            self._ants_line(flat)
        elif p["type"] == "text":
            self.text_render_pending(p)
            x0, y0, x1, y1 = self.pend_outline_screen()
            self._ants_line([x0, y0, x1, y0, x1, y1, x0, y1, x0, y0])
        elif p["type"] == "crop":
            l, t, r, b = p["box"]
            W, H = self.doc_size
            dx0, dy0 = self.to_canvas(0, 0)
            dx1, dy1 = self.to_canvas(W, H)
            x0, y0 = self.to_canvas(l, t)
            x1, y1 = self.to_canvas(r, b)
            for rc in ((dx0, dy0, dx1, y0), (dx0, y1, dx1, dy1), (dx0, y0, x0, y1), (x1, y0, dx1, y1)):
                c.create_rectangle(rc, fill="#000000", stipple="gray50", outline="", tags="pshape")
            self._ants_line([x0, y0, x1, y0, x1, y1, x0, y1, x0, y0])
            self.update_status_hint("Orezanie: %d × %d px  ·  Použiť: Enter  ·  Zrušiť: Esc"
                                    % (max(1, int(round(r - l))), max(1, int(round(b - t)))))
        else:
            self.draw_shape_items(p["kind"], self.pend_points(), "pshape")
            self._ants_line(self.pend_corners_screen())
        hh = HANDLE_HALF
        hs = self.pend_handles()
        if "rot" in hs:
            c.create_line(hs["n"][0], hs["n"][1], hs["rot"][0], hs["rot"][1], fill=SEL_DASH, width=1,
                          tags="phandle")
        for name, (hx, hy) in hs.items():
            if name == "rot":
                c.create_oval(hx - hh - 1, hy - hh - 1, hx + hh + 1, hy + hh + 1, outline=SEL_DASH,
                              width=1, fill="#ffffff", tags="phandle")
                continue
            c.create_rectangle(hx - hh, hy - hh, hx + hh, hy + hh, outline=SEL_DASH, width=1,
                               fill=SEL_DASH if name == "bend" else "#ffffff", tags="phandle")
        self._draw_dashes()
        if self._ants_job is None:
            self._ants_job = self.after(40, self._ants_tick)

    def _ants_tick(self):
        self._ants_job = None
        if not self.pend:
            return
        if not self.pdrag:                      # pri ťahaní sa čiarky nehýbu, aby nerušili
            self._ants_off = (self._ants_off + 0.9) % 14.0
            self._draw_dashes()
        self._ants_job = self.after(40, self._ants_tick)

    def clear_pending_items(self):
        """Zmaže z plátna všetko, čo patrí rozpracovanému tvaru/výberu (tvar, obrys, čiarky, úchyty, obraz výberu)."""
        self.canvas.delete("pshape", "pants", "pdash", "phandle", "pimg", "pcaret")
        self._ants_paths = []
        if hasattr(self, "status_tool"):
            self.update_status_hint()

    def refresh_pending(self, *_):
        if self.pend and self.pend["type"] in ("shape", "text"):
            self.render_pending(redo_image=False)

    def begin_pending_shape(self, kind, p0, p1):
        p = {"type": "shape", "kind": kind}
        if kind in ("line", "curve"):
            p["p0"], p["p1"], p["k"] = p0, p1, 1.0
        else:
            l, r = sorted((p0[0], p1[0]))
            t, b = sorted((p0[1], p1[1]))
            p["box"] = [l, t, r, b]
        self.pend = p
        self.render_pending()
        if kind in ("line", "curve"):
            self.update_status_hint("Tvar môžeš presúvať a meniť veľkosť. Potvrdenie: klik mimo tvaru alebo Enter · Zrušenie: Esc.")
        else:
            self.update_status_hint("Tvar môžeš presúvať, meniť mu veľkosť a otáčať ho (kruhový úchyt hore, Shift = po 15°). "
                                    "Potvrdenie: klik mimo alebo Enter · Zrušenie: Esc.")

    def make_selection(self, pts):
        W, H = self.doc_size
        pts = [(min(max(x, 0.0), W - 1.0), min(max(y, 0.0), H - 1.0)) for x, y in pts]
        if len(pts) > 1500:
            pts = pts[::len(pts) // 1500 + 1] + [pts[-1]]
        l = int(math.floor(min(q[0] for q in pts)))
        t = int(math.floor(min(q[1] for q in pts)))
        r = min(W, int(math.ceil(max(q[0] for q in pts))) + 1)
        b = min(H, int(math.ceil(max(q[1] for q in pts))) + 1)
        if r - l < 3 or b - t < 3:
            return
        w, h = r - l, b - t
        ss = ss_for(w, h)
        big = Image.new("L", (w * ss, h * ss), 0)
        ImageDraw.Draw(big).polygon([((x - l) * ss, (y - t) * ss) for x, y in pts], fill=255)
        mask = big.resize((w, h), LANCZOS)
        if mask.getbbox() is None:
            return
        self._begin_selection((l, t, r, b), mask,
                              [((x - l) / float(w), (y - t) / float(h)) for x, y in pts])

    def rect_rubber(self, p0, p1):
        """Náhľad obdĺžnikového výberu počas ťahania."""
        c = self.canvas
        c.delete("live")
        x0, y0 = self.to_canvas(*p0)
        x1, y1 = self.to_canvas(*p1)
        c.create_rectangle(x0, y0, x1, y1, outline=SEL_UNDER, width=SEL_UNDER_W, tags="live")
        c.create_rectangle(x0, y0, x1, y1, outline=SEL_DASH, width=SEL_DASH_W, dash=(4, 3), tags="live")

    def make_rect_selection(self, p0, p1):
        """Obdĺžnikový výber z dvoch protiľahlých rohov (súradnice kresby)."""
        W, H = self.doc_size
        x0, x1 = sorted((p0[0], p1[0]))
        y0, y1 = sorted((p0[1], p1[1]))
        l, t = max(0, int(math.floor(x0))), max(0, int(math.floor(y0)))
        r, b = min(W, int(math.ceil(x1))), min(H, int(math.ceil(y1)))
        if r - l < 3 or b - t < 3:
            return
        self._begin_selection((l, t, r, b), Image.new("L", (r - l, b - t), 255),
                              [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])

    def select_all(self):
        """Vybrať všetko: celá aktívna vrstva sa zdvihne ako výber (dá sa kopírovať, vystrihnúť, presúvať)."""
        if self.stroke or self.pdrag:
            return
        if self.pend and self.pend["type"] == "text":        # počas písania = označiť celý text
            self._text_do("all")
            return
        self.commit_pending()
        self.set_tool("select")
        W, H = self.doc_size
        self._begin_selection((0, 0, W, H), Image.new("L", (W, H), 255),
                              [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])

    def _begin_selection(self, box, mask, poly):
        l, t, r, b = box
        layer = self.layer
        region = layer.img.crop((l, t, r, b))
        floating = region.copy()
        floating.putalpha(ImageChops.multiply(region.getchannel("A"), mask))
        white = (self.active == 0 and self.layer_opaque(layer))   # nepriehľadné pozadie ostane biele
        paint_on_layer(layer.img, (l, t), mask, (255, 255, 255), erase=not white)
        self.pend = {"type": "sel", "layer": layer, "img": floating, "src": region,
                     "box0": (l, t, r, b), "box": [float(l), float(t), float(r), float(b)],
                     "poly": poly, "mask": mask.copy()}
        self.redraw()
        self.update_thumb(layer)
        self.update_status_hint("Výber môžeš presúvať, meniť mu veľkosť a otáčať ho (kruhový úchyt hore, Shift = po 15°). Potvrdenie: klik mimo alebo Enter · Vymazať: Del · Zrušiť: Esc.")
        self.update_options_bar()

    def invert_selection(self):
        """Invertuje aktívny výber tak, že vyberie všetko okrem pôvodnej masky."""
        p = self.pend
        if not p or p["type"] != "sel":
            return
        if p.get("paste"):
            self.cancel_pending()
            return

        l, t, r, b = p["box0"]
        original_mask = p.get("mask")
        if original_mask is None:
            original_mask = p["img"].getchannel("A")
            original_mask = original_mask.resize((r - l, b - t), LANCZOS)

        p["layer"].img.paste(p["src"], (l, t))
        self.pend = None
        self.pdrag = None
        self.clear_pending_items()
        self._apply_tool_cursor()

        W, H = self.doc_size
        inverse = Image.new("L", (W, H), 255)
        inverse.paste(0, (l, t), original_mask)
        self._begin_selection((0, 0, W, H), inverse,
                              [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        self.toast("Výber bol invertovaný")

    def commit_pending(self):
        p = self.pend
        if not p:
            return
        self.pend = None
        self.pdrag = None
        self.clear_pending_items()
        self._apply_tool_cursor()
        self.update_options_bar()
        if p["type"] == "sel":
            self._commit_selection(p)
            return
        if p["type"] == "text":
            self._commit_text(p)
            return
        if p["type"] == "crop":              # orezanie sa použije len cez Enter (confirm_pending)
            return
        kind = p["kind"]
        pts = self.pend_points(p)
        filled = self.filled.get() and kind != "line"
        if filled and kind == "curve":
            pts = pts + [pts[0]]
        res = make_mask(self.doc_size, "line", pts, self.eff_width(kind), filled=filled)
        if res is not None:
            self.apply_mask(kind, res[0], res[1])

    def _commit_selection(self, p, drop=False):
        layer = p["layer"]
        x0, y0, x1, y1 = p["box0"]
        W, H = layer.img.size
        l, t, r, b = p["box"]
        dw, dh = max(1, int(round(r - l))), max(1, int(round(b - t)))
        dx, dy = int(round(l)), int(round(t))
        rot = self.pend_rot(p)
        dest, img = None, None
        if not drop:
            if not rot and not p.get("paste") and (dw, dh, dx, dy) == (x1 - x0, y1 - y0, x0, y0):
                layer.img.paste(p["src"], (x0, y0))          # nič sa nezmenilo
                self.redraw()
                self.update_thumb(layer)
                return
            img = p["img"] if (dw, dh) == p["img"].size else p["img"].resize((dw, dh), LANCZOS)
            if rot:
                img = img.rotate(-math.degrees(rot), BICUBIC, expand=True)
                dx = int(round((l + r) / 2.0 - img.width / 2.0))
                dy = int(round((t + b) / 2.0 - img.height / 2.0))
                dw, dh = img.size
            cx0, cy0, cx1, cy1 = max(0, dx), max(0, dy), min(W, dx + dw), min(H, dy + dh)
            if cx1 > cx0 and cy1 > cy0:
                dest = (cx0, cy0, cx1, cy1)
        ub = [x0, y0, x1, y1]
        if dest:
            ub = [min(ub[0], dest[0]), min(ub[1], dest[1]), max(ub[2], dest[2]), max(ub[3], dest[3])]
        before = layer.img.crop(tuple(ub))
        before.paste(p["src"], (x0 - ub[0], y0 - ub[1]))     # stav pred vybratím
        if dest:
            sub = img.crop((dest[0] - dx, dest[1] - dy, dest[2] - dx, dest[3] - dy))
            reg = layer.img.crop(dest)
            layer.img.paste(Image.alpha_composite(reg, sub), (dest[0], dest[1]))
        self.push_entry({"t": "px", "layer": layer, "box": tuple(ub), "img": before})
        self.redraw()
        self.update_thumb(layer)

    def cancel_pending(self):
        p = self.pend
        if not p:
            return
        self.pend = None
        self.pdrag = None
        self.clear_pending_items()
        self._apply_tool_cursor()
        self.update_options_bar()
        if p["type"] == "sel":
            p["layer"].img.paste(p["src"], p["box0"][:2])
            self.update_thumb(p["layer"])
        self.redraw()

    def delete_selection(self):
        p = self.pend
        if not p or p["type"] != "sel":
            return
        if p.get("paste"):                       # vložený obrázok, ktorý ešte nie je potvrdený: stačí ho zahodiť
            self.cancel_pending()
            return
        self.pend = None
        self.pdrag = None
        self.clear_pending_items()
        self._apply_tool_cursor()
        self.update_options_bar()
        self._commit_selection(p, drop=True)

    # ---------- manuálne orezanie ----------
    def _clamp_crop(self, p, move=False):
        W, H = self.doc_size
        l, t, r, b = p["box"]
        if move:
            w, h = r - l, b - t
            l = min(max(0.0, l), max(0.0, W - w))
            t = min(max(0.0, t), max(0.0, H - h))
            p["box"] = [l, t, l + w, t + h]
        else:
            p["box"] = [max(0.0, l), max(0.0, t), min(float(W), r), min(float(H), b)]

    def start_crop(self):
        if self.stroke or self.pdrag:
            return
        self.commit_pending()
        W, H = self.doc_size
        mx, my = W * 0.1, H * 0.1
        self.set_tool("select")
        self.pend = {"type": "crop", "box": [mx, my, W - mx, H - my]}
        self.render_pending()

    def confirm_pending(self):
        """Enter: potvrdí tvar / výber / text; pri orezaní orezanie použije."""
        if self.pend and self.pend["type"] == "crop":
            self.apply_crop()
        else:
            self.commit_pending()

    def apply_crop(self):
        p = self.pend
        if not p or p["type"] != "crop":
            return
        W, H = self.doc_size
        l, t, r, b = p["box"]
        l, t = max(0, int(round(l))), max(0, int(round(t)))
        r, b = min(W, int(round(r))), min(H, int(round(b)))
        self.pend = None
        self.pdrag = None
        self.clear_pending_items()
        if r - l < 1 or b - t < 1:
            self.redraw()
            return
        if (l, t, r, b) == (0, 0, W, H):
            self.redraw()
            self.toast("Celé plátno – nič sa neorezalo")
            return
        st = self.capture_state(heavy=True)
        for L in self.layers:
            L.img = L.img.crop((l, t, r, b))
        self.push_entry(st)
        self.fit = True
        self.layout_view()
        self.redraw()
        self.rebuild_layers_ui()
        self.toast("Orezané na %d × %d px" % (r - l, b - t))
