# -*- coding: utf-8 -*-
"""Zobrazenie plátna, priblíženie a posúvanie v aplikácii Crayon 1.4.

CanvasViewMixin sa pripája k hlavnej triede CrayonApp. Metódy zachovávajú
pôvodnú logiku verzie 1.2; tento modul nebuduje samotné používateľské rozhranie.
"""

import math
import os

from PIL import Image, ImageTk

from config import (
    BILINEAR,
    LANCZOS,
    MAX_ZOOM,
    MIN_ZOOM,
    NEAREST,
    RING_TOOLS,
    SHADOW,
    WORKSPACE,
    save_settings,
)
from graphics import checker_image, has_transparency
from svg_import import render_svg_view


class CanvasViewMixin:
    """Metódy na zobrazenie dokumentu, zoom a posúvanie plátna."""
    def apply_workspace_colors(self):
            self.canvas.configure(bg=WORKSPACE[self.mode])

    def on_resize(self, e):
            self.layout_view(e.width, e.height)
            self.redraw(keep_comp=True)

    def _canvas_size(self):
            return max(1, self.canvas.winfo_width()), max(1, self.canvas.winfo_height())

    def clamp_view(self, cw=None, ch=None):
            """Obrázok sa nedá odsunúť úplne mimo okna; ak sa zmestí, je vycentrovaný."""
            if cw is None:
                cw, ch = self._canvas_size()
            W, H = self.doc_size
            m = 48
            dw, dh = W * self.scale, H * self.scale
            if dw + 2 * m <= cw:
                self.ox = int(round((cw - dw) / 2.0))
            else:
                self.ox = int(round(min(m, max(cw - dw - m, self.ox))))
            if dh + 2 * m <= ch:
                self.oy = int(round((ch - dh) / 2.0))
            else:
                self.oy = int(round(min(m, max(ch - dh - m, self.oy))))

    def layout_view(self, cw=None, ch=None):
            cw = cw or self.canvas.winfo_width()
            ch = ch or self.canvas.winfo_height()
            W, H = self.doc_size
            if self.fit:
                self.scale = max(MIN_ZOOM, min(1.0, (cw - 48) / W, (ch - 48) / H))
            self.clamp_view(cw, ch)
            self.update_status()

    def zoom_to_t(self, t):
            return MIN_ZOOM * (MAX_ZOOM / MIN_ZOOM) ** max(0.0, min(1.0, t))

    @staticmethod
    def zoom_t(scale):
            return math.log(max(MIN_ZOOM, min(MAX_ZOOM, scale)) / MIN_ZOOM) / math.log(MAX_ZOOM / MIN_ZOOM)

    def zoom_to(self, ns, cx=None, cy=None):
            """Nastaví priblíženie; bod pod (cx, cy) zostane na mieste (predvolene stred okna)."""
            if self.stroke or self.pdrag:
                return
            ns = max(MIN_ZOOM, min(MAX_ZOOM, float(ns)))
            cw, ch = self._canvas_size()
            if cx is None:
                cx, cy = cw / 2.0, ch / 2.0
            dx, dy = self.to_doc(cx, cy)
            self.scale = ns
            self.fit = False
            self.ox = cx - dx * ns
            self.oy = cy - dy * ns
            self.clamp_view(cw, ch)
            self.redraw(keep_comp=True)
            self.update_status()
            self.canvas.delete("ring")

    def zoom_by(self, factor, cx=None, cy=None):
            self.zoom_to(self.scale * factor, cx, cy)

    def zoom_fit(self):
            if self.stroke or self.pdrag:
                return
            self.fit = True
            self.layout_view()
            self.redraw(keep_comp=True)

    def on_zoom_slider(self, t):
            s = self.zoom_to_t(t)
            if abs(s - 1.0) < 0.04:
                s = 1.0                                     # prilepí sa na 100 %
            self.zoom_to(s)

    def _on_wheel(self, e):
        """Jediný obsluhovač kolieska myši: nikdy nevyhodí chybu (inak by sa prerušili aj ostatné väzby)."""
        try:
            return self._wheel_dispatch(e)
        except Exception:
            return None

    @staticmethod
    def _wheel_delta(e):
        num = getattr(e, "num", None)
        d = 120 if num == 4 else (-120 if num == 5 else getattr(e, "delta", 0))
        try:
            return float(d)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _scrollable_under(w):
        """Posuvný panel (CTkScrollableFrame), v ktorom leží widget w, alebo None."""
        for _ in range(40):
            if w is None:
                return None
            if hasattr(w, "_parent_canvas") and hasattr(w, "_scrollbar"):
                return w
            w = getattr(w, "master", None)
        return None

    @staticmethod
    def _scroll_panel(sf, d):
        """Posunie panel o krok kolieska podľa polohy kurzora (nezávisle od toho, ktorý widget má fokus)."""
        cv = sf._parent_canvas
        box = cv.bbox("all")
        if not box:
            return
        total = float(box[3] - box[1])
        view = float(cv.winfo_height())
        if total <= view + 1:
            return
        top = float(cv.canvasy(0)) - box[1]
        new = max(0.0, min(total - view, top - d / 120.0 * 80.0))
        cv.yview_moveto(new / total)

    def _wheel_dispatch(self, e):
        pop = getattr(self, "_popup", None)
        if pop is not None and not pop.closed and getattr(pop, "_cv", None) is not None:
            return pop._on_wheel(e)                         # otvorený zoznam: koliesko rolujeme jeho
        try:
            w = self.winfo_containing(e.x_root, e.y_root)
        except Exception:
            return None
        if w is None:
            return None
        d = self._wheel_delta(e)
        if not d:
            return None
        sf = self._scrollable_under(w)
        if sf is not None:                                  # AI Funkcie, Vrstvy, … : posun panelu pod kurzorom
            self._scroll_panel(sf, d)
            return "break"
        if w is not self.canvas or self.stroke or self.pdrag or self._pan:
            return None
        steps = d / 120.0
        cx, cy = e.x_root - self.canvas.winfo_rootx(), e.y_root - self.canvas.winfo_rooty()
        st = int(getattr(e, "state", 0))
        if st & 0x0001:                                     # Shift + koliesko = posun do strán
            self.pan_by(steps * 90, 0)
        elif st & 0x0004:                                   # Ctrl + koliesko = posun nahor / nadol
            self.pan_by(0, steps * 90)
        else:                                               # koliesko = približovanie / odďaľovanie
            self.zoom_by(1.2 ** steps, cx, cy)
        return "break"

    def pan_by(self, dx, dy):
            self.ox += dx
            self.oy += dy
            self.clamp_view()
            self.redraw(keep_comp=True)

    def _space_on(self):
            if not self.space_down:
                self.space_down = True
                if not self.stroke and not self.pdrag:
                    self.canvas.configure(cursor="fleur")
                    self.canvas.delete("ring")

    def _space_off(self):
            self.space_down = False
            if not self._pan:
                self._apply_tool_cursor()

    def _pan_press(self, e):
            if self.stroke or self.pdrag:
                return
            self.pan_start(e)

    def pan_start(self, e):
            self.canvas.focus_set()
            self._pan = (e.x, e.y, self.ox, self.oy)
            self.canvas.configure(cursor="fleur")
            self.canvas.delete("ring")

    def pan_move(self, e):
            if not self._pan:
                return
            x0, y0, ox0, oy0 = self._pan
            self.ox, self.oy = ox0 + e.x - x0, oy0 + e.y - y0
            self.clamp_view()
            self.redraw(keep_comp=True)

    def pan_end(self, e=None):
            if not self._pan:
                return
            self._pan = None
            if self.space_down:
                self.canvas.configure(cursor="fleur")
            else:
                self._apply_tool_cursor()

    def redraw(self, keep_comp=False):
            c = self.canvas
            c.delete("paper")
            c.delete("shadow")
            c.delete("grid")
            W, H = self.doc_size
            s = self.scale
            cw, ch = self._canvas_size()
            dw, dh = W * s, H * s
            c.create_rectangle(self.ox + 5, self.oy + 6, self.ox + dw + 5, self.oy + dh + 6,
                               fill=SHADOW[self.mode], outline="", tags="shadow")
            # viditeľná časť obrázka v pixeloch obrazovky
            sx0 = max(0, int(math.floor(self.ox)))
            sy0 = max(0, int(math.floor(self.oy)))
            sx1 = min(cw, int(math.ceil(self.ox + dw)))
            sy1 = min(ch, int(math.ceil(self.oy + dh)))
            if sx1 > sx0 and sy1 > sy0:
                ow, oh = sx1 - sx0, sy1 - sy0
                box = ((sx0 - self.ox) / s, (sy0 - self.oy) / s, (sx1 - self.ox) / s, (sy1 - self.oy) / s)
                box = (max(0.0, box[0]), max(0.0, box[1]), min(float(W), box[2]), min(float(H), box[3]))
                img = Image.new("RGBA", (ow, oh), (0, 0, 0, 0))
                for layer in self.layers:
                    if not layer.visible:
                        continue
                    # do 100 % stačí hotový raster; vektor sa prekresľuje až pri väčšom priblížení
                    if getattr(layer, "svg_source", None) and s > 1.0:
                        try:
                            segment = render_svg_view(
                                layer.svg_source,
                                (W, H),
                                box,
                                (ow, oh),
                                native=layer.svg_native or (W, H),
                                resources_dir=os.path.dirname(layer.svg_path) if layer.svg_path else None,
                            )
                        except Exception:
                            segment = None
                            raster = layer.img
                            if raster.size != (W, H):
                                raster = raster.resize((W, H), LANCZOS)
                            if box[2] - box[0] < 0.5 or box[3] - box[1] < 0.5:
                                segment = raster.crop(
                                    (int(box[0]), int(box[1]), int(box[0]) + 1, int(box[1]) + 1)
                                ).resize((ow, oh), NEAREST)
                            else:
                                segment = raster.resize((ow, oh), LANCZOS, box=box)
                        if segment is not None:
                            if layer.opacity < 0.999:
                                segment = segment.copy()
                                segment.putalpha(segment.getchannel("A").point(
                                    [int(v * layer.opacity) for v in range(256)]))
                            img.alpha_composite(segment)
                    else:
                        raster = layer.img
                        if raster.size != (W, H):
                            raster = raster.resize((W, H), LANCZOS)
                        if s >= 2.0:
                            method = NEAREST
                        elif s > 1.0:
                            method = BILINEAR
                        else:
                            method = LANCZOS
                        if box[2] - box[0] < 0.5 or box[3] - box[1] < 0.5:
                            segment = raster.crop(
                                (int(box[0]), int(box[1]), int(box[0]) + 1, int(box[1]) + 1)
                            ).resize((ow, oh), NEAREST)
                        else:
                            segment = raster.resize((ow, oh), method, box=box)
                        if layer.opacity < 0.999:
                            segment = segment.copy()
                            segment.putalpha(segment.getchannel("A").point(
                                [int(v * layer.opacity) for v in range(256)]))
                        img.alpha_composite(segment)
                if has_transparency(img):
                    key = (ow, oh, self.mode)
                    if getattr(self, "_chk_key", None) != key:
                        self._chk_key = key
                        self._chk_img = checker_image((ow, oh), 10, self.mode == "dark").convert("RGBA")
                    bg = self._chk_img.copy()
                    bg.alpha_composite(img)
                    img = bg
                self.photo = ImageTk.PhotoImage(img.convert("RGB"))
                c.create_image(sx0, sy0, image=self.photo, anchor="nw", tags="paper")
                if self.show_grid and s >= 8.0:
                    self._draw_pixel_grid(sx0, sy0, sx1, sy1)
            c.tag_lower("paper")
            c.tag_lower("shadow")
            if self.pend:
                self.render_pending()

    def _draw_pixel_grid(self, sx0, sy0, sx1, sy1):
            s = self.scale
            col = "#8f8f8f" if self.mode == "dark" else "#b4b4b4"
            W, H = self.doc_size
            i0 = max(0, int(math.floor((sx0 - self.ox) / s)))
            i1 = min(W, int(math.ceil((sx1 - self.ox) / s)))
            j0 = max(0, int(math.floor((sy0 - self.oy) / s)))
            j1 = min(H, int(math.ceil((sy1 - self.oy) / s)))
            for i in range(i0, i1 + 1):
                x = int(round(self.ox + i * s))
                self.canvas.create_line(x, sy0, x, sy1, fill=col, tags="grid")
            for j in range(j0, j1 + 1):
                y = int(round(self.oy + j * s))
                self.canvas.create_line(sx0, y, sx1, y, fill=col, tags="grid")
            self.canvas.tag_raise("grid", "paper")

    def toggle_grid(self):
            self.show_grid = not self.show_grid
            self.settings["mriezka"] = self.show_grid
            save_settings(self.settings)
            self.redraw(keep_comp=True)

    def to_doc(self, cx, cy):
            return ((cx - self.ox) / self.scale, (cy - self.oy) / self.scale)

    def to_canvas(self, x, y):
            return (x * self.scale + self.ox, y * self.scale + self.oy)

    def inside(self, x, y):
            W, H = self.doc_size
            return 0 <= x < W and 0 <= y < H
