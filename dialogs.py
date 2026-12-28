# -*- coding: utf-8 -*-
"""Dialógy a drobné GUI komponenty aplikácie Crayon 1.4.

Obsahuje výber farby, zmenu veľkosti plátna, dialógy šablón a informácií,
potvrdenie uloženia, tooltipy a vlastné rozbaľovacie menu.
"""

import colorsys
import math
import sys
import time
import tkinter as tk
import tkinter.font as tkfont

import customtkinter as ctk
from PIL import Image, ImageChops, ImageDraw, ImageTk

from config import (
    ACCENT, ACCENT_HOVER, ACCENT_TEXT, APP_NAME, APP_VERSION, BLUE,
    BTN, BTN_BORDER, BTN_HOVER, FONT_MAIN, F, LANCZOS, PANEL, TKF,
    TEXT, TEXT_SOFT, hexc, rgb,
)
from icons import apply_window_icon, glyph_image
from localization import translate
from templates import TEMPLATES, render_template

DLG_FOOT = ("#e4e4e4", "#222222")
FIELD_BG = ("#ffffff", "#1e1e1e")
_TPL_THUMBS = {}

class Tooltip:
    """Malá nápoveda po chvíli nad ovládacím prvkom."""

    def __init__(self, widget, text, delay=500):
        self.widget, self.text, self.delay = widget, text, delay
        self.tip = None
        self.job = None
        widget.bind("<Enter>", self._enter, add="+")
        widget.bind("<Leave>", self._leave, add="+")
        widget.bind("<ButtonPress>", self._leave, add="+")

    def _enter(self, _e=None):
        self._leave()
        self.job = self.widget.after(self.delay, self._show)

    def _leave(self, _e=None):
        if self.job:
            try:
                self.widget.after_cancel(self.job)
            except Exception:
                pass
            self.job = None
        if self.tip is not None:
            try:
                self.tip.destroy()
            except Exception:
                pass
            self.tip = None

    def _show(self):
        try:
            text = self.text() if callable(self.text) else self.text
            if not text:
                return
            tw = tk.Toplevel(self.widget)
            tw.wm_overrideredirect(True)
            try:
                tw.attributes("-topmost", True)
            except Exception:
                pass
            tk.Label(tw, text=text, bg="#1f1f1f", fg="#f2f2f2", bd=0, padx=9, pady=4,
                     highlightthickness=1, highlightbackground="#4a4a4a",
                     font=TKF(10)).pack()
            x = self.widget.winfo_rootx() + self.widget.winfo_width() + 6
            y = self.widget.winfo_rooty() + max(0, (self.widget.winfo_height() - 24) // 2)
            tw.wm_geometry("+%d+%d" % (x, y))
            self.tip = tw
        except Exception:
            self.tip = None


def sv_image(hue, n=240):
    """Štvorec sýtosť × jas pre daný odtieň (hue 0..1)."""
    g = Image.linear_gradient("L").resize((n, n))
    sat = g.rotate(90)                      # zľava doprava 0 → 255
    val = ImageChops.invert(g)              # zhora nadol 255 → 0
    hh = Image.new("L", (n, n), int(round(hue * 255)))
    return Image.merge("HSV", (hh, sat, val)).convert("RGB")


def hue_bar_image(w=240, h=26):
    g = Image.linear_gradient("L").rotate(90).resize((w, h))
    full = Image.new("L", (w, h), 255)
    return Image.merge("HSV", (g, full, full)).convert("RGB")


def _center_on(win, parent, w, h):
    parent.update_idletasks()
    x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - h) // 2
    win.geometry("%dx%d+%d+%d" % (w, h, max(0, x), max(0, y)))


def _make_modal(win, parent):
    apply_window_icon(win)
    win.transient(parent)
    win.protocol("WM_DELETE_WINDOW", win.destroy)
    win.bind("<Escape>", lambda e: win.destroy())

    def grab():
        try:
            win.grab_set()
            win.focus_set()
        except tk.TclError:
            pass
    win.after(150, grab)


def dlg_button(parent, text, command, primary=False, width=104):
    if primary:
        return ctk.CTkButton(parent, text=text, width=width, height=32, corner_radius=4, font=F(13, True),
                             fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ACCENT_TEXT,
                             command=command)
    return ctk.CTkButton(parent, text=text, width=width, height=32, corner_radius=4, font=F(13, True),
                         fg_color=BTN, hover_color=BTN_HOVER, text_color=TEXT, border_width=1,
                         border_color=BTN_BORDER, command=command)


def dlg_entry(parent, var=None, width=70, justify="left", height=30, **kw):
    return ctk.CTkEntry(parent, textvariable=var, width=width, height=height, corner_radius=4,
                        font=F(13), justify=justify, fg_color=FIELD_BG, border_width=1,
                        border_color=BTN_BORDER, text_color=TEXT, **kw)


def dlg_label(parent, text, soft=False, bold=False, size=13, **kw):
    return ctk.CTkLabel(parent, text=text, text_color=TEXT_SOFT if soft else TEXT,
                        font=F(size, bold), anchor="w", **kw)


def dlg_sep(parent, **pack):
    """Tenká deliaca čiara (obyčajný tk.Frame – 1 px CTkFrame sa nevykresľuje spoľahlivo)."""
    dark = ctk.get_appearance_mode() == "Dark"
    f = tk.Frame(parent, height=1, bd=0, highlightthickness=0, bg=BTN_BORDER[1 if dark else 0])
    f.pack(**(pack or {"fill": "x"}))
    return f


def dlg_footer(win, buttons):
    """Pätička s tlačidlami vpravo. buttons = [(text, príkaz, hlavné?)] zľava doprava.
    Musí sa vytvoriť ako prvá (pack side=bottom). Vráti zoznam tlačidiel."""
    foot = ctk.CTkFrame(win, corner_radius=0, fg_color=DLG_FOOT)
    foot.pack(side="bottom", fill="x")
    dlg_sep(win, side="bottom", fill="x")
    inner = ctk.CTkFrame(foot, fg_color="transparent")
    inner.pack(side="right", padx=16, pady=12)
    out = []
    for text, cmd, primary in buttons:
        b = dlg_button(inner, text, cmd, primary)
        b.pack(side="left", padx=(8, 0))
        out.append(b)
    return out


def hue_bar_v(w=24, h=256):
    """Zvislý pás odtieňov (zhora nadol 0 → 1)."""
    g = Image.linear_gradient("L").resize((w, h))
    full = Image.new("L", (w, h), 255)
    return Image.merge("HSV", (g, full, full)).convert("RGB")


class ColorDialog(ctk.CTkToplevel):
    """Výber farby v štýle profesionálnych programov: štvorec sýtosť × jas, pás odtieňa,
    polia HSB / RGB / hex, porovnanie novej a aktuálnej farby, naposledy použité farby."""
    N = 256
    BAR_W = 24

    def __init__(self, parent, initial, mode, recent=None):
        super().__init__(parent)
        self.result = None
        self.title("Výber farby")
        self.resizable(False, False)
        self.configure(fg_color=PANEL)
        self.old = tuple(int(v) for v in initial[:3])
        self.h, self.s, self.v = colorsys.rgb_to_hsv(*[c / 255.0 for c in self.old])
        cbg = "#ececec" if mode == "light" else "#222222"
        n = self.N

        btns = dlg_footer(self, [("Zrušiť", self.destroy, False), ("OK", self._ok, True)])

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(side="top", fill="x", padx=18, pady=(18, 4))

        sv_box = ctk.CTkFrame(body, corner_radius=0, fg_color=BTN_BORDER)
        sv_box.grid(row=0, column=0, sticky="n")
        self.sv_canvas = tk.Canvas(sv_box, width=n, height=n, bg=cbg, highlightthickness=0, bd=0,
                                   cursor="crosshair")
        self.sv_canvas.pack(padx=1, pady=1)
        self.sv_canvas.bind("<Button-1>", self._on_sv)
        self.sv_canvas.bind("<B1-Motion>", self._on_sv)

        bar_box = ctk.CTkFrame(body, corner_radius=0, fg_color=BTN_BORDER)
        bar_box.grid(row=0, column=1, sticky="n", padx=(14, 0))
        self.bar_canvas = tk.Canvas(bar_box, width=self.BAR_W, height=n, bg=cbg, highlightthickness=0, bd=0,
                                    cursor="sb_v_double_arrow")
        self.bar_canvas.pack(padx=1, pady=1)
        self.bar_canvas.bind("<Button-1>", self._on_bar)
        self.bar_canvas.bind("<B1-Motion>", self._on_bar)
        self._bar_img = ImageTk.PhotoImage(hue_bar_v(self.BAR_W, n))
        self.bar_canvas.create_image(0, 0, image=self._bar_img, anchor="nw")

        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=2, sticky="n", padx=(20, 0))
        dlg_label(right, "Nová", soft=True, size=12).pack(anchor="w")
        self.new_sw = ctk.CTkButton(right, text="", width=170, height=42, corner_radius=4, fg_color="#000000",
                                    hover_color="#000000", border_width=1, border_color=BTN_BORDER,
                                    state="disabled")
        self.new_sw.pack(fill="x")
        self.old_sw = ctk.CTkButton(right, text="", width=170, height=42, corner_radius=4, fg_color=hexc(self.old),
                                    hover_color=hexc(self.old), border_width=1, border_color=BTN_BORDER,
                                    command=lambda: self._set_rgb(self.old))
        self.old_sw.pack(fill="x", pady=(4, 0))
        dlg_label(right, "Aktuálna (klikni pre návrat)", soft=True, size=12).pack(anchor="w")

        grid = ctk.CTkFrame(right, fg_color="transparent")
        grid.pack(fill="x", pady=(14, 0))
        self.vars = {k: tk.StringVar() for k in ("h", "s", "v", "r", "g", "b", "hex")}
        spec = [("H", "h", "°", 0, 0), ("S", "s", "%", 1, 0), ("J", "v", "%", 2, 0),
                ("R", "r", "", 0, 4), ("G", "g", "", 1, 4), ("B", "b", "", 2, 4)]
        for lab, key, unit, row, col in spec:
            dlg_label(grid, lab, soft=True, size=12, width=14).grid(row=row, column=col, pady=2)
            e = dlg_entry(grid, self.vars[key], width=52, justify="center", height=28)
            e.grid(row=row, column=col + 1, padx=(2, 2), pady=2)
            dlg_label(grid, unit, soft=True, size=12, width=14).grid(row=row, column=col + 2)
            e.bind("<KeyRelease>", lambda ev, k=key: self._on_field(k))
            e.bind("<FocusOut>", lambda ev: self._refresh(update_fields=True))
        grid.grid_columnconfigure(3, minsize=10)
        hexrow = ctk.CTkFrame(right, fg_color="transparent")
        hexrow.pack(fill="x", pady=(8, 0))
        dlg_label(hexrow, "#", soft=True, size=13, width=14).pack(side="left")
        self.hex_entry = dlg_entry(hexrow, self.vars["hex"], width=100, height=28)
        self.hex_entry.pack(side="left", padx=(2, 0))
        self.hex_entry.bind("<KeyRelease>", lambda ev: self._on_field("hex"))
        self.hex_entry.bind("<FocusOut>", lambda ev: self._refresh(update_fields=True))

        if recent:
            rec = ctk.CTkFrame(self, fg_color="transparent")
            rec.pack(side="top", fill="x", padx=18, pady=(10, 6))
            dlg_label(rec, "Naposledy použité", soft=True, size=12).pack(anchor="w", pady=(0, 4))
            row = ctk.CTkFrame(rec, fg_color="transparent")
            row.pack(anchor="w")
            for h in recent[:12]:
                ctk.CTkButton(row, text="", width=24, height=24, corner_radius=3, fg_color=h, hover_color=h,
                              border_width=1, border_color=BTN_BORDER,
                              command=lambda c=h: self._set_rgb(rgb(c))).pack(side="left", padx=(0, 4))

        self._draw_sv()
        self._refresh(update_fields=True)
        self.bind("<Return>", lambda e: self._ok())
        _center_on(self, parent, 548, 440 if recent else 396)
        _make_modal(self, parent)

    def current_rgb(self):
        r, g, b = colorsys.hsv_to_rgb(self.h, self.s, self.v)
        return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))

    def _draw_sv(self):
        self._sv_img = ImageTk.PhotoImage(sv_image(self.h, self.N))
        self.sv_canvas.delete("img")
        self.sv_canvas.create_image(0, 0, image=self._sv_img, anchor="nw", tags="img")
        self.sv_canvas.tag_lower("img")

    def _refresh(self, update_fields=False, skip=None):
        n = self.N
        c = self.sv_canvas
        c.delete("mark")
        x, y = self.s * (n - 1), (1 - self.v) * (n - 1)
        c.create_oval(x - 8, y - 8, x + 8, y + 8, outline="#ffffff", width=3, tags="mark")
        c.create_oval(x - 8, y - 8, x + 8, y + 8, outline="#20222c", width=1, tags="mark")
        b = self.bar_canvas
        b.delete("mark")
        by = self.h * (n - 1)
        b.create_rectangle(0, by - 3, self.BAR_W, by + 3, outline="#ffffff", width=3, tags="mark")
        b.create_rectangle(0, by - 3, self.BAR_W, by + 3, outline="#20222c", width=1, tags="mark")
        cur = self.current_rgb()
        self.new_sw.configure(fg_color=hexc(cur), hover_color=hexc(cur))
        if update_fields:
            vals = {"h": str(int(round(self.h * 360))),
                    "s": str(int(round(self.s * 100))), "v": str(int(round(self.v * 100))),
                    "r": str(cur[0]), "g": str(cur[1]), "b": str(cur[2]), "hex": hexc(cur).lstrip("#").upper()}
            for k, val in vals.items():
                if k != skip:
                    self.vars[k].set(val)

    @staticmethod
    def _int(text, lo, hi):
        try:
            v = int(float(text.strip().replace(",", ".")))
        except ValueError:
            return None
        return max(lo, min(hi, v))

    def _on_field(self, key):
        t = self.vars[key].get()
        if key == "hex":
            t = t.strip().lstrip("#")
            if len(t) == 6:
                try:
                    self._set_rgb(rgb(t), skip="hex")
                except ValueError:
                    pass
            return
        if key in ("r", "g", "b"):
            vals = [self._int(self.vars[k].get(), 0, 255) for k in ("r", "g", "b")]
            if None in vals:
                return
            self._set_rgb(tuple(vals), skip=key)
            return
        hi = 360 if key == "h" else 100
        v = self._int(t, 0, hi)
        if v is None:
            return
        if key == "h":
            self.h = min(1.0, v / 360.0)
        elif key == "s":
            self.s = v / 100.0
        else:
            self.v = v / 100.0
        self._draw_sv()
        self._refresh(update_fields=True, skip=key)

    def _on_sv(self, e):
        n = self.N
        self.s = min(1.0, max(0.0, (e.x - 0) / (n - 1)))
        self.v = 1.0 - min(1.0, max(0.0, e.y / (n - 1)))
        self._refresh(update_fields=True)

    def _on_bar(self, e):
        self.h = min(1.0, max(0.0, e.y / (self.N - 1)))
        self._draw_sv()
        self._refresh(update_fields=True)

    def _set_rgb(self, c, skip=None):
        h, s, v = colorsys.rgb_to_hsv(*[x / 255.0 for x in c])
        if v > 0 and s > 0:
            self.h = h                      # pri sivej / čiernej ostáva odtieň, aký bol
        self.s, self.v = s, v
        self._draw_sv()
        self._refresh(update_fields=True, skip=skip)

    def _ok(self):
        self.result = self.current_rgb()
        self.destroy()


class ResizeDialog(ctk.CTkToplevel):
    """Zmena veľkosti plátna – podľa percent alebo podľa pixelov."""
    MAX_SIDE = 8000
    MAX_PIXELS = 40_000_000
    H_PCT, H_PX = 378, 456          # výška okna pre režim percent / pixelov

    def __init__(self, parent, size):
        super().__init__(parent)
        self.result = None
        self.W0, self.H0 = size
        self.title("Veľkosť plátna")
        self.resizable(False, False)
        self.configure(fg_color=PANEL)
        self.mode = "percent"

        btns = dlg_footer(self, [("Zrušiť", self.destroy, False), ("Použiť", self._ok, True)])
        self.ok_btn = btns[-1]

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(side="top", fill="both", expand=True, padx=22, pady=(18, 6))

        cur = ctk.CTkFrame(body, fg_color="transparent")
        cur.pack(fill="x")
        dlg_label(cur, "Aktuálna veľkosť", soft=True).pack(side="left")
        dlg_label(cur, "%d × %d px" % (self.W0, self.H0), bold=True).pack(side="right")

        self.mode_btn = ctk.CTkSegmentedButton(
            body, values=[translate("Percentá"), translate("Pixely")], command=self._on_mode,
            height=32, font=F(13, True),
            corner_radius=4, selected_color=ACCENT, selected_hover_color=ACCENT_HOVER,
            unselected_color=BTN, unselected_hover_color=BTN_HOVER, text_color=TEXT)
        self.mode_btn.set(translate("Percentá"))
        self.mode_btn.pack(fill="x", pady=(12, 10))

        self.fields = ctk.CTkFrame(body, fg_color="transparent", height=40)
        self.fields.pack(fill="x")
        self.fields.pack_propagate(False)
        self.fields.grid_propagate(False)
        self.fields.grid_columnconfigure(0, weight=1)

        # percentá
        self.pct_var = tk.StringVar(value="100")
        self.pct_frame = ctk.CTkFrame(self.fields, fg_color="transparent")
        dlg_label(self.pct_frame, "Veľkosť", width=60).grid(row=0, column=0, pady=3)
        self.pct_entry = dlg_entry(self.pct_frame, self.pct_var, width=96, justify="right")
        self.pct_entry.grid(row=0, column=1, padx=(6, 6), pady=3)
        dlg_label(self.pct_frame, "%", soft=True, width=20).grid(row=0, column=2)
        self.pct_entry.bind("<KeyRelease>", lambda e: self._update())

        # pixely
        self.w_var = tk.StringVar(value=str(self.W0))
        self.h_var = tk.StringVar(value=str(self.H0))
        self.keep = tk.BooleanVar(value=True)
        self.px_frame = ctk.CTkFrame(self.fields, fg_color="transparent")
        dlg_label(self.px_frame, "Šírka", width=60).grid(row=0, column=0, pady=3)
        self.w_entry = dlg_entry(self.px_frame, self.w_var, width=96, justify="right")
        self.w_entry.grid(row=0, column=1, padx=(6, 6), pady=3)
        dlg_label(self.px_frame, "px", soft=True, width=20).grid(row=0, column=2)
        dlg_label(self.px_frame, "Výška", width=60).grid(row=1, column=0, pady=3)
        self.h_entry = dlg_entry(self.px_frame, self.h_var, width=96, justify="right")
        self.h_entry.grid(row=1, column=1, padx=(6, 6), pady=3)
        dlg_label(self.px_frame, "px", soft=True, width=20).grid(row=1, column=2)
        ctk.CTkCheckBox(self.px_frame, text="Zachovať pomer strán", variable=self.keep, font=F(13),
                        text_color=TEXT, checkbox_width=18, checkbox_height=18, corner_radius=3,
                        border_width=2, fg_color=ACCENT, hover_color=ACCENT_HOVER).grid(
            row=2, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self.w_entry.bind("<KeyRelease>", lambda e: self._on_px("w"))
        self.h_entry.bind("<KeyRelease>", lambda e: self._on_px("h"))
        self.pct_frame.grid(row=0, column=0, sticky="w")

        dlg_sep(body, fill="x", pady=(8, 12))
        dlg_label(body, "Čo s kresbou", soft=True, bold=True, size=12).pack(anchor="w", pady=(0, 6))
        self.how_var = tk.StringVar(value="stretch")
        for val, text in (("stretch", "Roztiahnuť kresbu na novú veľkosť"),
                          ("keep", "Ponechať kresbu v rohu (doplní sa biela alebo sa oreže)")):
            ctk.CTkRadioButton(body, text=text, variable=self.how_var, value=val, font=F(13), text_color=TEXT,
                               radiobutton_width=18, radiobutton_height=18, border_width_checked=5,
                               border_width_unchecked=2, fg_color=ACCENT, hover_color=ACCENT_HOVER).pack(
                anchor="w", pady=3)

        self.info = ctk.CTkLabel(body, text="", font=F(13, True), text_color=TEXT, anchor="w")
        self.info.pack(fill="x", pady=(12, 0))

        self._update()
        self.bind("<Return>", lambda e: self._ok())
        _center_on(self, parent, 440, self.H_PCT)
        _make_modal(self, parent)
        self.after(250, self._focus_first)

    def _focus_first(self):
        try:
            e = self.pct_entry if self.mode == "percent" else self.w_entry
            e.focus_set()
            e.select_range(0, "end")
        except tk.TclError:
            pass

    @staticmethod
    def _num(text):
        try:
            return float(text.replace(",", ".").strip())
        except ValueError:
            return None

    def _target(self):
        if self.mode == "percent":
            p = self._num(self.pct_var.get())
            if p is None or p <= 0:
                return None
            return int(round(self.W0 * p / 100.0)), int(round(self.H0 * p / 100.0))
        w, h = self._num(self.w_var.get()), self._num(self.h_var.get())
        if w is None or h is None:
            return None
        return int(round(w)), int(round(h))

    def _valid(self, t):
        if not t:
            return False
        w, h = t
        return 1 <= w <= self.MAX_SIDE and 1 <= h <= self.MAX_SIDE and w * h <= self.MAX_PIXELS

    def _update(self):
        t = self._target()
        if self._valid(t):
            self.info.configure(text="Nová veľkosť:  %d × %d px  (%.1f Mpx)" % (t[0], t[1], t[0] * t[1] / 1e6),
                                text_color=TEXT)
            self.ok_btn.configure(state="normal")
        else:
            self.info.configure(text="Zadaj rozumné číslo (najviac %d px na stranu)" % self.MAX_SIDE,
                                text_color="#ef4444")
            self.ok_btn.configure(state="disabled")

    def _on_px(self, which):
        if self.keep.get():
            if which == "w":
                w = self._num(self.w_var.get())
                if w is not None and w > 0:
                    self.h_var.set(str(int(round(w * self.H0 / self.W0))))
            else:
                h = self._num(self.h_var.get())
                if h is not None and h > 0:
                    self.w_var.set(str(int(round(h * self.W0 / self.H0))))
        self._update()

    def _on_mode(self, value):
        t = self._target()
        self.mode = "percent" if value == translate("Percentá") else "pixels"
        self.pct_frame.grid_remove()
        self.px_frame.grid_remove()
        self.fields.configure(height=40 if value == "Percentá" else 106)
        self.geometry("440x%d" % (self.H_PCT if value == "Percentá" else self.H_PX))
        if value == "Percentá":
            if self._valid(t):
                self.pct_var.set(("%.1f" % (t[0] * 100.0 / self.W0)).rstrip("0").rstrip("."))
            self.pct_frame.grid(row=0, column=0, sticky="w")
        else:
            if self._valid(t):
                self.w_var.set(str(t[0]))
                self.h_var.set(str(t[1]))
            self.px_frame.grid(row=0, column=0, sticky="w")
        self._update()
        self._focus_first()

    def _ok(self):
        t = self._target()
        if not self._valid(t):
            return
        self.result = (t[0], t[1], self.how_var.get() == "stretch")
        self.destroy()


def make_eye_icon(visible, px=96):
    k = 4
    S = px * k
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (1, 143, 255, 255) if visible else (156, 163, 175, 255)
    lw = int(S * 0.075)
    d.ellipse((S * 0.08, S * 0.28, S * 0.92, S * 0.72), outline=col, width=lw)
    if visible:
        d.ellipse((S * 0.36, S * 0.36, S * 0.64, S * 0.64), fill=col)
    else:
        d.line([(S * 0.2, S * 0.84), (S * 0.8, S * 0.16)], fill=col, width=lw)
    return im.resize((px, px), LANCZOS)


def make_check_mark(ink, px=16):
    """Malé zaškrtnutie pre položky menu (RGBA)."""
    k = 8
    S = px * k
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(S * 0.20, S * 0.54), (S * 0.42, S * 0.74), (S * 0.80, S * 0.28)]
    d.line(pts, fill=ink, width=int(S * 0.12), joint="curve")
    for (x, y) in (pts[0], pts[2]):
        r = S * 0.06
        d.ellipse((x - r, y - r, x + r, y + r), fill=ink)
    return im.resize((px, px), LANCZOS)


def make_chevron_right(ink, px=16):
    """Šípka vpravo pre položky menu s podponukou (RGBA)."""
    k = 8
    S = px * k
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(S * 0.38, S * 0.22), (S * 0.64, S * 0.50), (S * 0.38, S * 0.78)]
    d.line(pts, fill=ink, width=int(S * 0.10), joint="curve")
    r = S * 0.05
    for (x, y) in (pts[0], pts[2]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=ink)
    return im.resize((px, px), LANCZOS)


def template_thumb(key):
    if key not in _TPL_THUMBS:
        im = render_template(key, (1000, 700), ss=2)
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.getchannel("A"))
        _TPL_THUMBS[key] = bg.resize((220, 154), LANCZOS)
    return _TPL_THUMBS[key]


class TemplateDialog(ctk.CTkToplevel):
    CARD_W, CARD_H = 236, 196
    COLS = 4                                    # šablón je už 7, v štyroch stĺpcoch sa zmestia do dvoch riadkov

    def __init__(self, parent):
        super().__init__(parent)
        self.result = None
        self.title("Šablóny")
        self.resizable(False, False)
        self.configure(fg_color=PANEL)
        dlg_footer(self, [("Zavrieť", self.destroy, False)])

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(side="top", fill="x", padx=24, pady=(18, 8))
        dlg_label(head, "Vyber si obrázok na vyfarbovanie", bold=True, size=16).pack(anchor="w")
        dlg_label(head, "Šablóna sa otvorí na plátne ako samostatná vrstva s čiarami. "
                        "Vyfarbuješ pod ňou, takže čiary nikdy nezmažeš.",
                  soft=True, size=12, wraplength=900, justify="left").pack(anchor="w", pady=(2, 0))

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(side="top", padx=18, pady=(6, 10))
        self._imgs = []
        self._cards = []
        for i, (key, label, _fn) in enumerate(TEMPLATES):
            im = template_thumb(key)
            ci = ctk.CTkImage(light_image=im, dark_image=im, size=(212, 148))
            self._imgs.append(ci)
            card = ctk.CTkFrame(grid, width=self.CARD_W, height=self.CARD_H, corner_radius=6, fg_color=BTN,
                                border_width=1, border_color=BTN_BORDER)
            card.grid(row=i // self.COLS, column=i % self.COLS, padx=6, pady=6)
            card.grid_propagate(False)
            card.pack_propagate(False)
            pic = ctk.CTkLabel(card, text="", image=ci, fg_color="transparent")
            pic.pack(pady=(10, 4))
            name = ctk.CTkLabel(card, text=label, text_color=TEXT, font=F(14, True))
            name.pack()
            for w in (card, pic, name):
                w.bind("<Enter>", lambda e, c=card: self._hover(c, True))
                w.bind("<Leave>", lambda e, c=card: self._hover(c, False))
                w.bind("<Button-1>", lambda e, k=key: self._pick(k))
                try:
                    w.configure(cursor="hand2")
                except Exception:
                    pass
            self._cards.append(card)
        rows = (len(TEMPLATES) + self.COLS - 1) // self.COLS
        h = 18 + 52 + 40 + rows * (self.CARD_H + 12) + 14 + 58
        _center_on(self, parent, self.COLS * (self.CARD_W + 12) + 36, h)
        _make_modal(self, parent)

    def _hover(self, card, on):
        if on:
            card.configure(border_color=BLUE, fg_color=BTN_HOVER, border_width=2)
        else:
            try:
                x, y = self.winfo_pointerxy()
                if (card.winfo_rootx() <= x < card.winfo_rootx() + card.winfo_width() and
                        card.winfo_rooty() <= y < card.winfo_rooty() + card.winfo_height()):
                    return
            except tk.TclError:
                pass
            card.configure(border_color=BTN_BORDER, fg_color=BTN, border_width=1)

    def _pick(self, key):
        self.result = key
        self.destroy()


class AboutDialog(ctk.CTkToplevel):
    def __init__(self, parent, logo):
        super().__init__(parent)
        self.title("O programe Crayon")
        self.resizable(False, False)
        self.configure(fg_color=PANEL)
        dlg_footer(self, [("Zavrieť", self.destroy, True)])
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(side="top", fill="both", expand=True, padx=28, pady=(24, 8))
        ctk.CTkLabel(body, text="", image=logo).pack()
        ctk.CTkLabel(body, text=APP_NAME, text_color=TEXT, font=F(24, True)).pack(pady=(10, 0))
        ctk.CTkLabel(body, text="Verzia %s" % APP_VERSION, text_color=TEXT_SOFT, font=F(13)).pack()
        dlg_sep(body, fill="x", pady=14)
        ctk.CTkLabel(
            body,
            text="Crayon je jednoduchá kresliaca aplikácia pre Windows na tvorbu jednoduchších kresieb "
                 "a úpravu existujúcich obrázkov. Obsahuje aj lokálne nástroje umelej inteligencie. "
                 "Aplikácia je open source. Tvorcom je Bajt Technology; kód napísal Claude AI.",
            text_color=TEXT, font=F(13), wraplength=370, justify="left",
        ).pack(anchor="w")
        dlg_sep(body, fill="x", pady=(12, 8))
        ctk.CTkLabel(body, text="* Odstránenie pozadia: modely RMBG (BRIA AI, licencia CC BY-NC 4.0) "
                                "a onnxruntime. Zmena štýlu: SANet (Park a Lee 2019; implementácia G. Brykin, "
                                "licencia MIT) a AdaIN (Huang a Belongie 2017; model naoto0804, ONNX pnltoen). "
                                "Všetko beží priamo na tvojom počítači. "
                                "Písmo: Source Sans Pro (Adobe, licencia SIL OFL 1.1).",
                     text_color=TEXT_SOFT, font=F(10), wraplength=370, justify="left").pack(anchor="w")
        _center_on(self, parent, 440, 420)
        _make_modal(self, parent)
        self.bind("<Return>", lambda e: self.destroy())


class AskSaveDialog(ctk.CTkToplevel):
    """Neuložené zmeny: Uložiť / Neukladať / Zrušiť. result = 'save' | 'discard' | 'cancel'."""

    def __init__(self, parent, name):
        super().__init__(parent)
        self.result = "cancel"
        self.title(APP_NAME)
        self.resizable(False, False)
        self.configure(fg_color=PANEL)
        dlg_footer(self, [("Uložiť", lambda: self._set("save"), True),
                          ("Neukladať", lambda: self._set("discard"), False),
                          ("Zrušiť", self.destroy, False)])
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(side="top", fill="both", expand=True, padx=24, pady=(22, 10))
        ctk.CTkLabel(body, text="Uložiť zmeny v dokumente „%s“?" % name, text_color=TEXT, font=F(15, True),
                     wraplength=380, justify="left", anchor="w").pack(anchor="w")
        ctk.CTkLabel(body, text="Ak ich neuložíš, stratia sa.", text_color=TEXT_SOFT, font=F(13),
                     anchor="w").pack(anchor="w", pady=(6, 0))
        self.bind("<Return>", lambda e: self._set("save"))
        _center_on(self, parent, 440, 176)
        _make_modal(self, parent)

    def _set(self, value):
        self.result = value
        self.destroy()


class MessageDialog(ctk.CTkToplevel):
    """Upozornenie alebo otázka v rovnakom vzhľade ako AskSaveDialog.

    buttons = [(text, hodnota, hlavné?)] zľava doprava. Po zavretí okna bez voľby je result None."""
    WIDTH = 440

    def __init__(self, parent, heading, detail, buttons, cancelable=True):
        super().__init__(parent)
        self.result = None
        self.title(APP_NAME)
        self.resizable(False, False)
        self.configure(fg_color=PANEL)
        dlg_footer(self, [(text, lambda v=value: self._set(v), primary) for text, value, primary in buttons])
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(side="top", fill="both", expand=True, padx=24, pady=(22, 10))
        ctk.CTkLabel(body, text=heading, text_color=TEXT, font=F(15, True),
                     wraplength=380, justify="left", anchor="w").pack(anchor="w")
        if detail:
            ctk.CTkLabel(body, text=detail, text_color=TEXT_SOFT, font=F(13),
                         wraplength=380, justify="left", anchor="w").pack(anchor="w", pady=(6, 0))
        primary = [value for _text, value, is_primary in buttons if is_primary]
        if primary:
            self.bind("<Return>", lambda e: self._set(primary[0]))
        # výška okna sa prispôsobí dĺžke textu
        self.update_idletasks()
        try:
            scale = float(ctk.ScalingTracker.get_window_scaling(self))
        except Exception:
            scale = 1.0
        height = int(math.ceil(self.winfo_reqheight() / max(0.5, scale)))
        _center_on(self, parent, self.WIDTH, max(150, height))
        _make_modal(self, parent)
        if not cancelable:
            self.protocol("WM_DELETE_WINDOW", lambda: None)
            self.unbind("<Escape>")

    def _set(self, value):
        self.result = value
        self.destroy()


def ask_confirm(parent, heading, detail="", yes="OK", no="Zrušiť", cancelable=True):
    """Otázka s dvomi tlačidlami. True = potvrdené."""
    dlg = MessageDialog(parent, heading, detail, [(yes, True, True), (no, False, False)], cancelable)
    parent.wait_window(dlg)
    return dlg.result is True


def show_message(parent, heading, detail=""):
    """Oznámenie s jediným tlačidlom OK."""
    dlg = MessageDialog(parent, heading, detail, [("OK", True, True)])
    parent.wait_window(dlg)


def _round_corners(win):
    """Windows 11: zaoblené rohy okna bez rámu (na starších Windowsoch sa ticho ignoruje)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id()) or win.winfo_id()
        val = ctypes.c_int(2)                 # DWMWCP_ROUND
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(val), ctypes.sizeof(val))
    except Exception:
        pass


def _monitor_rect(x, y, sw, sh):
    """Pracovná oblasť monitora, na ktorom leží bod (x, y): (vľavo, hore, vpravo, dole).
    Pri viacerých monitoroch nestačí šírka hlavnej obrazovky, zoznam by sa potom posunul do strany."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            class MONITORINFO(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                            ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]
            user32 = ctypes.windll.user32
            user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
            user32.MonitorFromPoint.restype = wintypes.HANDLE
            user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MONITORINFO)]
            user32.GetMonitorInfoW.restype = wintypes.BOOL
            hmon = user32.MonitorFromPoint(wintypes.POINT(int(x), int(y)), 2)    # 2 = najbližší monitor
            info = MONITORINFO()
            info.cbSize = ctypes.sizeof(MONITORINFO)
            if hmon and user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
                r = info.rcWork
                return r.left, r.top, r.right, r.bottom
        except Exception:
            pass
    return 0, 0, sw, sh


class DropMenu(tk.Toplevel):
    """Jednotné rozbaľovacie menu Crayonu: horná lišta, kontextové menu aj výber z rozbaľovacieho zoznamu.

    Položky: ("cmd", text, skratka, príkaz, aktívna?, ikona) · ("check", text, zaškrtnutá?, príkaz) · ("sep",).
    Ovládanie myšou aj klávesnicou (šípky, Enter, Esc, Home/End, PageUp/PageDown). Dlhý zoznam sa dá
    rolovať kolieskom myši, ťahaním tenkého posuvníka alebo šípkami; v zozname písiem funguje aj
    rýchle hľadanie písaním prvých písmen.

    Umiestnenie: pod tlačidlo na lište (nav=True), na pozíciu myši (pos=(x, y)) alebo pod/nad
    ovládací prvok (btn bez bar)."""

    def __init__(self, app, items, btn, bar, on_close, *, pos=None, nav=True, min_w=None, max_h=None,
                 focus_index=None, typeahead=False, on_outside=None, parent_menu=None, on_motion=None,
                 flip_x=None):
        super().__init__(app)
        self.app, self.btn, self.on_close = app, btn, on_close
        self.nav, self.on_outside = nav, on_outside
        self.parent_menu, self.on_motion = parent_menu, on_motion
        self._sub, self._sub_idx, self._sub_job = None, None, None
        self.closed = False
        self.sel = None
        self.rows = []
        self._imgs = []
        self._cv = None
        self._sb = None
        self._wheel_acc = 0.0
        self._type_buf, self._type_t = "", 0.0
        self._up = False
        self._geo = None
        app._popup = self                                    # aplikácia mu presmeruje koliesko myši (Windows ho posiela oknu s fokusom)
        self.withdraw()
        self.overrideredirect(True)
        try:
            self.attributes("-topmost", True)
        except tk.TclError:
            pass
        try:
            sc = float(ctk.ScalingTracker.get_window_scaling(app))
        except Exception:
            sc = 1.0
        self.sc = sc
        S = lambda v: int(round(v * sc))
        self.S = S
        dark = app.mode == "dark"
        self.bg = "#2b2b2b" if dark else "#ffffff"
        self.hover = "#3b4d6b" if dark else "#dce8fb"
        self.fg = "#ececec" if dark else "#222222"
        self.soft = "#9d9d9d" if dark else "#6b6b6b"
        self.dis = "#6a6a6a" if dark else "#b0b0b0"
        border = "#4b4b4b" if dark else "#c6c6c6"
        self.sepc = "#454545" if dark else "#e1e1e1"
        self.thumb = "#666666" if dark else "#bdbdbd"
        self.thumb_hot = "#8a8a8a" if dark else "#8f8f8f"
        self.configure(bg=border)
        shell = tk.Frame(self, bg=self.bg, bd=0)
        shell.pack(fill="both", expand=True, padx=1, pady=1)
        self._shell = shell
        inner = tk.Frame(shell, bg=self.bg, bd=0)
        inner.pack(fill="both", expand=True)
        self._inner = inner
        tk.Frame(inner, bg=self.bg, height=S(5)).pack(fill="x")
        font = TKF(10)
        self.rfont = font
        icon_px = S(16)
        blank = ImageTk.PhotoImage(Image.new("RGBA", (icon_px, icon_px), (0, 0, 0, 0)))
        self._imgs.append(blank)
        ink_on = "#e6e6e6" if dark else "#3a3a3a"
        ink_off = "#6a6a6a" if dark else "#b8b8b8"
        chev = ImageTk.PhotoImage(make_chevron_right(ink_on, icon_px))
        self._imgs.append(chev)
        chooser = (btn is not None and not nav and pos is None)      # výber z rozbaľovacieho zoznamu

        for it in items:
            if it[0] == "sep":
                tk.Frame(inner, bg=self.sepc, height=1).pack(fill="x", padx=S(12), pady=S(5))
                continue
            sub_items = None
            if it[0] == "check":
                _k, text, checked, cmd = it
                sc_text, enabled, glyph = "", True, None
            elif it[0] == "sub":
                _k, text, sub_items = it[:3]
                sc_text, enabled, glyph, checked, cmd = "", True, None, False, None
            else:
                _k, text, sc_text, cmd, enabled, glyph = it
                checked = False
            img = blank
            if it[0] == "check" and checked:
                img = ImageTk.PhotoImage(make_check_mark(ink_on, icon_px))
            elif glyph:
                img = ImageTk.PhotoImage(glyph_image(glyph, ink_on if enabled else ink_off, icon_px))
            if img is not blank:
                self._imgs.append(img)
            row = tk.Frame(inner, bg=self.bg, bd=0)
            row.pack(fill="x", padx=S(5), pady=S(1))
            ic = tk.Label(row, image=img, bg=self.bg, bd=0)
            ic.pack(side="left", padx=(S(9), S(8)), pady=S(5))
            widgets = [row, ic]
            if sub_items is not None:
                sct = tk.Label(row, image=chev, bg=self.bg, bd=0)
                sct.pack(side="right", padx=(S(34), S(10)))
                widgets.append(sct)
            elif sc_text or not chooser:
                sct = tk.Label(row, text=sc_text, bg=self.bg, fg=self.soft if enabled else self.dis,
                               font=TKF(9), bd=0, anchor="e")
                sct.pack(side="right", padx=(S(34), S(12)))
                widgets.append(sct)
            tx = tk.Label(row, text=text, bg=self.bg, fg=self.fg if enabled else self.dis,
                          font=font, bd=0, anchor="w")
            tx.pack(side="left", fill="x", expand=True, padx=(0, S(14)) if chooser else 0)
            widgets.append(tx)
            idx = len(self.rows)
            self.rows.append({"row": row, "cmd": cmd, "enabled": enabled, "w": tuple(widgets),
                              "text": str(text).lower(), "label": str(text), "sub": sub_items})
            for w in widgets:
                w.bind("<Enter>", lambda e, i=idx: self._on_enter(i))
                w.bind("<ButtonRelease-1>", lambda e, i=idx: self._invoke(i))
        tk.Frame(inner, bg=self.bg, height=S(5)).pack(fill="x")

        self.update_idletasks()
        w = max(self.winfo_reqwidth(), S(150) if chooser else S(236), S(min_w or 0))
        h = self.winfo_reqheight()
        sw0, sh0 = self.winfo_screenwidth(), self.winfo_screenheight()
        if pos is not None:
            ax, ay = pos
        elif btn is not None:
            ax, ay = btn.winfo_rootx(), btn.winfo_rooty()
        else:
            ax, ay = 0, 0
        mL, mT, sw, sh = _monitor_rect(ax, ay, sw0, sh0)      # hranice monitora, na ktorom je ovládací prvok
        cap = S(max_h) if max_h else sh - mT
        up = False
        if pos is not None:                                  # kontextové menu pri kurzore
            x, y = pos[0] + S(2), pos[1] + S(2)
            if flip_x is not None and x + w > sw - 8:
                x = flip_x - w                               # podponuka sa otvorí vľavo od rodiča
            x = max(mL, min(x, sw - w - 8))
            fh = min(h, cap, sh - 16)
            if y + fh > sh - 8:                              # nezmestí sa dole: otvorí sa nad kurzorom
                if pos[1] - S(2) - fh >= mT + 8:
                    y, up = pos[1] - S(2) - fh, True
                else:
                    y = max(mT + 8, sh - fh - 8)
        elif chooser:                                        # pod / nad ovládacím prvkom, vždy od jeho ľavého okraja
            x = btn.winfo_rootx()
            trig = max(S(min_w or 0), btn.winfo_width())
            room_r = sw - x - 8
            w_nat = w
            if w_nat <= room_r:
                w = max(trig, w_nat)                         # všetko sa zmestí: môže byť o niečo širšie
            else:
                w = max(trig, min(w_nat, room_r))
                if w - trig < S(60):                         # miesta vpravo je málo: zarovná sa presne na ovládací prvok
                    w = trig
            if w < w_nat:
                self._ellipsize(w, h > cap)
            y_below = btn.winfo_rooty() + btn.winfo_height() + S(3)
            y_above = btn.winfo_rooty() - S(3)
            room_below, room_above = sh - y_below - 8, y_above - mT - 8
            want = min(h, cap)
            if want <= room_below:
                y, fh = y_below, want
            elif want <= room_above:
                y, fh, up = y_above - want, want, True
            elif room_below >= room_above:
                y, fh = y_below, max(S(80), room_below)
            else:
                fh, up = max(S(80), room_above), True
                y = y_above - fh
            x = max(mL, min(x, sw - w - 8))
        else:                                                # pod tlačidlom v lište
            x = btn.winfo_rootx() - S(4)
            y = bar.winfo_rooty() + bar.winfo_height()
            x = max(mL, min(x, sw - w - 8))
            fh = min(h, cap, sh - y - 8) if h + y > sh - 8 else min(h, cap)
            if fh >= h:
                y = min(y, max(mT, sh - h - 8))
        fh = int(fh)
        self._inner.pack_forget()
        if fh < h:
            self._make_scrollable(w, fh, up)
        else:
            fh = h
            self._place_content(self._inner, h - 2, up)
        self._geo = (w, fh, x, y, up)
        self._up = up
        first = S(6)                                         # začína sa tenkým prúžkom a vyroluje sa
        self.geometry("%dx%d+%d+%d" % (w, first, x, y + (fh - first if up else 0)))
        for k in ("<Escape>", "<Up>", "<Down>", "<Return>", "<KP_Enter>", "<Left>", "<Right>",
                  "<Prior>", "<Next>", "<Home>", "<End>"):
            self.bind(k, self._on_key)
        if typeahead:
            self.bind("<Key>", self._on_typeahead)
        self.bind("<Button-1>", self._on_press)
        self.bind("<Button-2>", self._on_press)
        self.bind("<Button-3>", self._on_press)
        self.bind("<Motion>", self._on_motion)
        self.bind("<MouseWheel>", self._on_wheel)
        self.bind("<Button-4>", self._on_wheel)
        self.bind("<Button-5>", self._on_wheel)
        self.bind("<FocusOut>", lambda e: self.after(120, self._check_focus))
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
        self.deiconify()
        self.lift()
        self._roll()
        if focus_index is not None and 0 <= focus_index < len(self.rows):
            self._select(focus_index)
            self.update_idletasks()                          # rozloženie riadkov je známe až po zobrazení okna
            self._reveal(focus_index, center=True)
        _round_corners(self)
        self.after(5, self._take_focus)
        self._fade(0)

    # --- posuvník (iba keď sa zoznam nezmestí na obrazovku)
    def _place_content(self, widget, height, up):
        """Obsah má pevnú výšku, aby sa pri vyrolovaní okna iba odkrýval (nezmenšoval sa)."""
        if up:
            widget.place(x=0, rely=1.0, anchor="sw", relwidth=1.0, height=height)
        else:
            widget.place(x=0, y=0, relwidth=1.0, height=height)

    def _ellipsize(self, w, scrolling):
        """Skráti dlhé názvy (…), aby sa zoznam zmestil do šírky w."""
        S = self.S
        fnt = tkfont.Font(font=self.rfont)
        over = 2 + 2 * S(5) + S(9) + S(8) + S(16) + S(14) + S(2) + (S(12) if scrolling else 0)
        avail = max(S(40), w - over)
        for r in self.rows:
            txt = r["label"]
            if fnt.measure(txt) <= avail:
                continue
            m = txt.rfind(" (")                              # koncovku v zátvorke (napr. veľkosť modelu) zachová
            tail = txt[m:] if m > 3 else ""
            head = txt[:m] if tail else txt
            room = avail - (fnt.measure(tail) if tail else 0)
            if tail and room < fnt.measure("MMMM…"):
                tail, head, room = "", txt, avail
            lo, hi = 1, len(head)
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if fnt.measure(head[:mid].rstrip() + "…") <= room:
                    lo = mid
                else:
                    hi = mid - 1
            r["w"][-1].configure(text=head[:lo].rstrip() + "…" + tail)

    def _make_scrollable(self, w, fh, up=False):
        S = self.S
        cv_h, cv_w = fh - 2, w - 2
        cv = tk.Canvas(self._shell, bg=self.bg, highlightthickness=0, bd=0, width=cv_w, height=cv_h)
        self._place_content(cv, cv_h, up)
        total = self._inner.winfo_reqheight()
        cv.create_window(0, 0, window=self._inner, anchor="nw", width=cv_w, tags="w")
        self._inner.lift()                                   # vložený rám musí byť nad plátnom, inak ho zakryje
        cv.configure(scrollregion=(0, 0, cv_w, total))
        self._pitch = (self.rows[0]["row"].winfo_reqheight() + 2 * S(1)) if self.rows else S(30)
        cv.configure(yscrollincrement=self._pitch)
        self._cv, self._total, self._cv_h = cv, total, cv_h
        sb = tk.Canvas(self._shell, bg=self.bg, highlightthickness=0, bd=0, width=S(10), cursor="arrow")
        sb.place(relx=1.0, x=-S(11), y=0, relheight=1.0, width=S(10))
        self.tk.call("raise", sb._w)                         # posuvník nad zoznamom (u Canvas je lift() niečo iné)
        self._sb = sb
        self._sb_drag = None
        sb.bind("<ButtonPress-1>", self._sb_press)
        sb.bind("<B1-Motion>", self._sb_motion)
        sb.bind("<ButtonRelease-1>", lambda e: self._sb_release())
        sb.bind("<Configure>", lambda e: self._update_thumb())
        self.after_idle(self._update_thumb)

    def _thumb_span(self):
        top, bot = self._cv.yview()
        H = max(1, self._sb.winfo_height())
        y0, y1 = top * H, bot * H
        min_len = self.S(28)
        if y1 - y0 < min_len:
            y1 = y0 + min_len
            if y1 > H:
                y0, y1 = H - min_len, H
        return y0, y1, H

    def _update_thumb(self, hot=False):
        if self._sb is None or self.closed:
            return
        try:
            y0, y1, H = self._thumb_span()
        except tk.TclError:
            return
        self._sb.delete("t")
        wdt = self.S(5)
        x = self.S(5)
        pad = wdt / 2.0 + self.S(3)
        self._sb.create_line(x, y0 + pad, x, max(y0 + pad, y1 - pad), width=wdt, capstyle="round",
                             fill=self.thumb_hot if (hot or self._sb_drag) else self.thumb, tags="t")

    def _sb_press(self, e):
        y0, y1, H = self._thumb_span()
        if y0 <= e.y <= y1:
            self._sb_drag = e.y - y0
        else:                                                # klik do dráhy = posun o stranu
            page = max(1, int(self._cv_h / self._pitch) - 1)
            self._scroll_units(page if e.y > y1 else -page)
        self._update_thumb(True)

    def _sb_motion(self, e):
        if self._sb_drag is None:
            return
        H = max(1, self._sb.winfo_height())
        top = (e.y - self._sb_drag) / float(H)
        self._cv.yview_moveto(max(0.0, min(1.0, top)))
        self._update_thumb(True)

    def _sb_release(self):
        self._sb_drag = None
        self._update_thumb()

    def _scroll_units(self, n):
        if self._cv is None or not n:
            return
        self._cv.yview_scroll(int(n), "units")
        self._update_thumb()

    def _on_wheel(self, e):
        if self._cv is None:
            return "break"
        num = getattr(e, "num", None)
        d = 120 if num == 4 else (-120 if num == 5 else getattr(e, "delta", 0))
        if abs(d) < 120 and d:                               # jemné posuny touchpadu
            d = 120 if d > 0 else -120
        self._wheel_acc += -d / 120.0 * 3                    # 3 položky na jeden „krok“ kolieska
        n = int(self._wheel_acc)
        self._wheel_acc -= n
        self._scroll_units(n)
        return "break"

    def _reveal(self, i, center=False):
        """Posunie zoznam tak, aby bola položka i vidno (alebo približne v strede)."""
        if self._cv is None:
            return
        row = self.rows[i]["row"]
        y0 = row.winfo_y()
        y1 = y0 + row.winfo_height()
        top = int(self._cv.canvasy(0))
        vis = self._cv_h
        if center:
            target = y0 + (y1 - y0) / 2.0 - vis / 2.0
            units = int(round((target - top) / float(self._pitch)))
        elif y0 < top:
            units = -int(math.ceil((top - y0 + self.S(2)) / float(self._pitch)))
        elif y1 > top + vis:
            units = int(math.ceil((y1 - top - vis + self.S(2)) / float(self._pitch)))
        else:
            return
        self._scroll_units(units)

    # --- zobrazenie
    def _roll(self, t0=None, dur=0.16):
        """Jednoduchá animácia vyrolovania: okno sa odkrýva zhora (alebo zdola, ak sa otvára nahor)."""
        if self.closed or self._geo is None:
            return
        w, fh, x, y, up = self._geo
        now = time.monotonic()
        if t0 is None:
            t0 = now
        p = min(1.0, (now - t0) / dur)
        e = 1.0 - (1.0 - p) ** 3                              # spomaľuje sa ku koncu
        hh = max(self.S(6), int(round(fh * e)))
        yy = y + (fh - hh if up else 0)
        try:
            self.geometry("%dx%d+%d+%d" % (w, hh, x, yy))
        except tk.TclError:
            return
        if p < 1.0:
            self.after(10, lambda: self._roll(t0, dur))

    def _fade(self, step):
        steps = (0.35, 0.7, 1.0)
        if self.closed:
            return
        try:
            self.attributes("-alpha", steps[min(step, 2)])
        except tk.TclError:
            return
        if step < 2:
            self.after(18, lambda: self._fade(step + 1))

    def _take_focus(self, tries=0):
        if self.closed:
            return
        try:
            self.focus_force()
            self.grab_set()
        except tk.TclError:
            if tries < 8:                   # okno ešte nemusí byť viditeľné – skúsime znova
                self.after(25, lambda: self._take_focus(tries + 1))
                return
        self.after(60, self._ensure_focus)

    def _ensure_focus(self):
        """Okno bez rámu občas fokus nezíska hneď – skúsime ešte raz (kvôli klávesom a kolieskom)."""
        if self.closed:
            return
        try:
            f = self.focus_displayof()
            if f is None or not str(f).startswith(str(self)):
                self.focus_force()
        except tk.TclError:
            pass

    def _check_focus(self):
        if self.closed:
            return
        try:
            if self.focus_displayof() is None:
                self.close()
        except tk.TclError:
            self.close()

    # --- výber položky
    def _paint(self, i, on):
        r = self.rows[i]
        col = self.hover if on else self.bg
        for w in r["w"]:
            w.configure(bg=col)

    def _select(self, i):
        if self.sel is not None and self.sel < len(self.rows):
            self._paint(self.sel, False)
        self.sel = None
        if i is not None and self.rows[i]["enabled"]:
            self.sel = i
            self._paint(i, True)

    def _invoke(self, i):
        r = self.rows[i]
        if not r["enabled"]:
            return
        if r.get("sub") is not None:
            self._open_sub(i)
            return
        cmd = r["cmd"]
        top = self
        while top.parent_menu is not None:
            top = top.parent_menu
        top.close()                                          # zavrie celý reťazec ponúk
        self.close()
        self.app.after(25, cmd)

    # --- podponuky
    def _on_enter(self, i):
        if self._sub_job is not None:
            try:
                self.after_cancel(self._sub_job)
            except Exception:
                pass
            self._sub_job = None
        self._select(i)
        r = self.rows[i]
        if r.get("sub") is not None and r["enabled"]:
            if self._sub_idx != i:
                self._sub_job = self.after(170, lambda: self._open_sub(i))
        elif self._sub is not None:
            self._close_sub()

    def _open_sub(self, i, select_first=False):
        self._sub_job = None
        if self.closed or i >= len(self.rows):
            return
        r = self.rows[i]
        items = r.get("sub")
        if items is None or not r["enabled"]:
            return
        if self._sub is not None:
            if self._sub_idx == i:
                return
            self._close_sub()
        if callable(items):
            items = items()
        S = self.S
        x = self.winfo_rootx() + self.winfo_width() - S(6)
        y = r["row"].winfo_rooty() - S(9)
        self._sub_idx = i
        self._sub = DropMenu(self.app, items, None, None, on_close=self._sub_closed, pos=(x, y), nav=False,
                             on_outside=self._sub_outside, parent_menu=self, on_motion=self._sub_motion,
                             flip_x=self.winfo_rootx() + S(4))
        if select_first:
            first = next((j for j, rw in enumerate(self._sub.rows) if rw["enabled"]), None)
            if first is not None:
                self._sub._select(first)

    def _close_sub(self):
        if self._sub_job is not None:
            try:
                self.after_cancel(self._sub_job)
            except Exception:
                pass
            self._sub_job = None
        if self._sub is not None:
            self._sub.close()

    def _sub_closed(self):
        self._sub, self._sub_idx = None, None
        if self.closed:
            return
        self.app._popup = self
        self._take_focus()                                   # grab sa vráti rodičovskej ponuke

    def _row_at(self, yr):
        for i, r in enumerate(self.rows):
            try:
                y0 = r["row"].winfo_rooty()
                if y0 <= yr < y0 + r["row"].winfo_height():
                    return i
            except tk.TclError:
                pass
        return None

    def _sub_motion(self, xr, yr):
        """Pohyb myši mimo podponuky (podponuka drží grab, preto to preposiela rodičovi)."""
        if self.closed:
            return
        if self._inside(xr, yr):
            i = self._row_at(yr)
            if i is not None and i != self._sub_idx:
                self._close_sub()
                self._on_enter(i)
        elif self.nav:
            self.app._menu_hover(xr, yr)

    def _sub_outside(self, xr, yr, num):
        if self.closed or self._inside(xr, yr):
            return
        self._outside(xr, yr, num)

    def _outside(self, xr, yr, num):
        if self.nav:
            self.app._menu_outside_click(xr, yr)
            return
        cb = self.on_outside
        self.close()
        if cb:
            self.app.after(15, lambda: cb(xr, yr, num))

    def _go(self, i):
        self._select(i)
        self._reveal(i)

    def _on_key(self, e):
        k = e.keysym
        n = len(self.rows)
        enabled = [i for i, r in enumerate(self.rows) if r["enabled"]]
        if k == "Escape":
            self.close()
        elif k in ("Up", "Down"):
            if not enabled:
                return
            i = self.sel if self.sel is not None else (n if k == "Up" else -1)
            step = -1 if k == "Up" else 1
            for _ in range(n):
                i = (i + step) % n
                if self.rows[i]["enabled"]:
                    self._go(i)
                    break
        elif k in ("Home", "End") and enabled:
            self._go(enabled[0] if k == "Home" else enabled[-1])
        elif k in ("Prior", "Next") and enabled:
            page = max(1, int((self._cv_h if self._cv is not None else self.winfo_height()) / (self._pitch if self._cv is not None else 30)) - 1)
            cur = self.sel if self.sel is not None else (0 if k == "Next" else n - 1)
            tgt = max(0, min(n - 1, cur + (page if k == "Next" else -page)))
            cand = [i for i in enabled if i >= tgt] if k == "Next" else [i for i in enabled if i <= tgt]
            if cand:
                self._go(cand[0] if k == "Next" else cand[-1])
        elif k in ("Return", "KP_Enter"):
            if self.sel is not None:
                if self.rows[self.sel].get("sub") is not None:
                    self._open_sub(self.sel, select_first=True)
                else:
                    self._invoke(self.sel)
        elif k == "Right" and self.sel is not None and self.rows[self.sel].get("sub") is not None:
            self._open_sub(self.sel, select_first=True)
        elif k == "Left" and self.parent_menu is not None:
            self.close()
        elif k in ("Left", "Right") and self.nav:
            self.app._menu_step(-1 if k == "Left" else 1)

    def _on_typeahead(self, e):
        ch = e.char or ""
        if not ch or ch < " " or ch == "\x7f":
            return
        now = time.monotonic()
        self._type_buf = (self._type_buf + ch.lower()) if now - self._type_t < 0.9 else ch.lower()
        self._type_t = now
        buf = self._type_buf
        hit = next((i for i, r in enumerate(self.rows) if r["enabled"] and r["text"].startswith(buf)), None)
        if hit is None and len(set(buf)) == 1:               # opakované stláčanie rovnakého písmena = ďalšia položka
            start = (self.sel or 0) + 1
            order = list(range(start, len(self.rows))) + list(range(0, start))
            hit = next((i for i in order if self.rows[i]["enabled"] and self.rows[i]["text"].startswith(buf[0])), None)
        if hit is not None:
            self._go(hit)

    # --- myš mimo menu (funguje vďaka grab)
    def _inside(self, xr, yr):
        return (self.winfo_rootx() <= xr < self.winfo_rootx() + self.winfo_width() and
                self.winfo_rooty() <= yr < self.winfo_rooty() + self.winfo_height())

    def _on_press(self, e):
        if self._inside(e.x_root, e.y_root):
            return
        self._outside(e.x_root, e.y_root, getattr(e, "num", 1))

    def _on_motion(self, e):
        if self._inside(e.x_root, e.y_root):
            return
        if self.on_motion:
            self.on_motion(e.x_root, e.y_root)
        elif self.nav:
            self.app._menu_hover(e.x_root, e.y_root)

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self._sub_job is not None:
            try:
                self.after_cancel(self._sub_job)
            except Exception:
                pass
            self._sub_job = None
        if self._sub is not None:
            self._sub.close()
        if getattr(self.app, "_popup", None) is self:
            self.app._popup = None
        try:
            self.grab_release()
        except tk.TclError:
            pass
        try:
            self.destroy()
        except tk.TclError:
            pass
        if self.on_close:
            self.on_close()


class Dropdown(ctk.CTkFrame):
    """Rozbaľovací výber v rovnakom dizajne ako menu v lište (nahrádza CTkOptionMenu).

    Rozhranie je podobné: get(), set(), configure(values=…, command=…), voliteľná premenná StringVar."""

    def __init__(self, master, app, values, variable=None, command=None, width=140, height=28,
                 font=None, max_h=420):
        super().__init__(master, width=width, height=height, corner_radius=4, fg_color=BTN_HOVER,
                         border_width=1, border_color=BTN_BORDER)
        self.app = app
        self.values = list(values)
        self.command = command
        self.max_h = max_h
        self.var = variable if variable is not None else tk.StringVar(value=self.values[0] if self.values else "")
        self._menu = None
        self._hover = False
        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.lbl = ctk.CTkLabel(self, text=self.var.get(), anchor="w", font=font or F(12), text_color=TEXT)
        self.lbl.grid(row=0, column=0, sticky="nsew", padx=(10, 0))
        self.chev = ctk.CTkLabel(self, text="", image=app.glyph("down", 12), width=26)
        self.chev.grid(row=0, column=1, sticky="ns", padx=(0, 4))
        for w in (self, self.lbl, self.chev):
            w.bind("<Button-1>", self._toggle)
            w.bind("<Enter>", self._enter)
            w.bind("<Leave>", self._leave)
        self.var.trace_add("write", lambda *a: self._sync())

    def _sync(self):
        try:
            self.lbl.configure(text=self.var.get())
        except tk.TclError:
            pass

    def get(self):
        return self.var.get()

    def set(self, value):
        self.var.set(value)

    def configure(self, require_redraw=False, **kw):
        if "values" in kw:
            self.values = list(kw.pop("values"))
        if "command" in kw:
            self.command = kw.pop("command")
        if kw:
            super().configure(require_redraw=require_redraw, **kw)

    # --- vzhľad
    def _paint(self):
        if self._menu is not None:
            super().configure(border_color=ACCENT, fg_color=BTN_HOVER)
        elif self._hover:
            super().configure(border_color=BTN_BORDER, fg_color=BTN_BORDER)
        else:
            super().configure(border_color=BTN_BORDER, fg_color=BTN_HOVER)

    def _enter(self, _e=None):
        self._hover = True
        self._paint()

    def _leave(self, _e=None):
        self.after(30, self._check_hover)

    def _check_hover(self):
        try:
            px, py = self.winfo_pointerxy()
            inside = (self.winfo_rootx() <= px < self.winfo_rootx() + self.winfo_width() and
                      self.winfo_rooty() <= py < self.winfo_rooty() + self.winfo_height())
        except tk.TclError:
            return
        self._hover = inside
        self._paint()

    # --- otvorenie zoznamu
    def _toggle(self, _e=None):
        if self._menu is not None:
            self._menu.close()
            return
        cur = self.var.get()
        items = [("check", v, v == cur, (lambda v=v: self._pick(v))) for v in self.values]
        idx = self.values.index(cur) if cur in self.values else None
        self._menu = DropMenu(self.app, items, self, None, on_close=self._closed, nav=False,
                              min_w=int(self.winfo_width() / max(0.5, float(ctk.ScalingTracker.get_window_scaling(self.app)))),
                              max_h=self.max_h, focus_index=idx, typeahead=True)
        self._paint()

    def _closed(self):
        self._menu = None
        try:
            self._paint()
        except tk.TclError:
            pass

    def _pick(self, value):
        self.var.set(value)
        if self.command:
            self.command(value)
