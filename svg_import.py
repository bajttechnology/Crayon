# -*- coding: utf-8 -*-
"""Import SVG pre Crayon 1.5.

SVG sa vykreslí cez knižnicu resvg-py (Rust resvg) do rastra v zvolenej veľkosti.
Čím väčšia veľkosť, tým ostrejší obraz pri priblížení. Obsahuje dialóg na výber veľkosti.
"""

import io
import re
import tkinter as tk
import xml.etree.ElementTree as ET

import customtkinter as ctk
from PIL import Image

from config import ACCENT, ACCENT_HOVER, LANCZOS, PANEL, TEXT, F
from dialogs import (
    _center_on, _make_modal, dlg_button, dlg_entry, dlg_footer, dlg_label, dlg_sep,
)

MAX_SIDE = 8000
MAX_PIXELS = 40_000_000

# preklady nových textov (doplnia sa do katalógu z localization.py)
_TR = {
    "Otvoriť SVG": "Open SVG",
    "Pôvodná veľkosť": "Original size",
    "Dlhšia strana": "Longer side",
    "Biele pozadie (vektor bude v samostatnej vrstve)": "White background (the vector goes on its own layer)",
    "Výsledok:  %d × %d px  (%.1f Mpx)": "Result:  %d × %d px  (%.1f MP)",
    "Vektorový obrázok SVG": "SVG Vector Image",
    "Na otváranie SVG chýba knižnica resvg-py. Nainštaluj ju príkazom:  python -m pip install resvg-py": (
        "The resvg-py package is missing, so SVG files cannot be opened. Install it with:  "
        "python -m pip install resvg-py"
    ),
    "SVG sa nepodarilo načítať: %s": "Could not read the SVG: %s",
    "SVG sa nepodarilo vykresliť: %s": "Could not render the SVG: %s",
    "SVG obsahuje neplatné rozmery.": "The SVG has invalid dimensions.",
    "Čím väčšia veľkosť, tým ostrejší obraz pri priblížení. Po otvorení je SVG bežný rastrový obrázok.": (
        "The larger the size, the sharper the image when zoomed in. Once opened, the SVG is a regular raster image."
    ),
}


def _register():
    try:
        import localization as loc
        loc._SK_EN.update(_TR)
        loc._EN_SK.update({v: k for k, v in _TR.items()})
    except Exception:
        pass


_register()


class SvgError(Exception):
    """Chyba, ktorej text je určený rovno používateľovi."""


def _resvg():
    try:
        import resvg_py
        return resvg_py
    except Exception:
        raise SvgError(
            "Na otváranie SVG chýba knižnica resvg-py. Nainštaluj ju príkazom:  "
            "python -m pip install resvg-py"
        )


_LEN_RE = re.compile(
    r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*([a-zA-Z%]*)\s*$"
)
_UNITS = {
    "": 1.0,
    "px": 1.0,
    "pt": 96.0 / 72.0,
    "pc": 16.0,
    "in": 96.0,
    "cm": 96.0 / 2.54,
    "mm": 96.0 / 25.4,
    "q": 96.0 / 101.6,
}


def _parse_length(text):
    if not text:
        return None
    m = _LEN_RE.match(text)
    if not m:
        return None
    val = float(m.group(1))
    unit = m.group(2).lower()
    if unit == "%":
        return None
    k = _UNITS.get(unit)
    if k is None:
        return None
    return val * k


def _svg_dims_from_xml(path):
    """Získa (šírka, výška) z atribútov width/height alebo viewBox."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except Exception as ex:
        raise SvgError("SVG sa nepodarilo načítať: %s" % ex)
    try:
        root = ET.fromstring(data)
    except Exception as ex:
        raise SvgError("SVG sa nepodarilo načítať: %s" % ex)

    tag = root.tag.split("}")[-1].lower()
    if tag != "svg":
        raise SvgError("Súbor nie je platné SVG.")

    w = _parse_length(root.attrib.get("width"))
    h = _parse_length(root.attrib.get("height"))
    vb = root.attrib.get("viewBox") or root.attrib.get("viewbox")
    vbw = vbh = None
    if vb:
        parts = [p for p in re.split(r"[\s,]+", vb.strip()) if p]
        if len(parts) == 4:
            try:
                vbw, vbh = float(parts[2]), float(parts[3])
            except ValueError:
                vbw = vbh = None

    if (w is None or w <= 0) and (h is None or h <= 0):
        if vbw and vbw > 0 and vbh and vbh > 0:
            w, h = vbw, vbh
    elif w is not None and w > 0 and (h is None or h <= 0):
        if vbw and vbw > 0 and vbh and vbh > 0:
            h = w * vbh / vbw
    elif h is not None and h > 0 and (w is None or w <= 0):
        if vbw and vbw > 0 and vbh and vbh > 0:
            w = h * vbw / vbh

    if not w or not h or w <= 0 or h <= 0:
        raise SvgError("SVG obsahuje neplatné rozmery.")
    return float(w), float(h)


def svg_info(path):
    """Pôvodná veľkosť SVG (šírka, výška)."""
    return _svg_dims_from_xml(path)


def default_size(native):
    """Rozumná predvolená veľkosť: malé SVG sa zväčší (~1600 px), obrovské zmenší (~4000 px)."""
    w, h = native
    m = max(w, h)
    k = 1600.0 / m if m < 1000 else (4000.0 / m if m > 4000 else 1.0)
    return max(1, int(round(w * k))), max(1, int(round(h * k)))


def render_svg(path, w, h):
    """Vykreslí SVG do RGBA obrázka s priehľadným pozadím v rozmere w × h."""
    resvg = _resvg()
    try:
        with open(path, "rb") as f:
            raw = f.read()
        if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
            svg_text = raw.decode("utf-16")
        else:
            svg_text = raw.decode("utf-8-sig", errors="replace")

        try:
            data = resvg.svg_to_bytes(svg_string=svg_text, width=int(w), height=int(h))
        except TypeError:
            data = resvg.svg_to_bytes(svg_text, width=int(w), height=int(h))

        png = bytes(data)
        img = Image.open(io.BytesIO(png)).convert("RGBA")
    except SvgError:
        raise
    except MemoryError:
        raise SvgError("Na vykreslenie nestačí pamäť. Skús menšiu veľkosť.")
    except Exception as ex:
        raise SvgError("SVG sa nepodarilo vykresliť: %s" % ex)

    if img.size != (w, h):
        img = img.resize((w, h), LANCZOS)
    return img


class SvgDialog(ctk.CTkToplevel):
    """Výber veľkosti pre otváraný SVG. result = (šírka, výška, biele_pozadie)."""

    def __init__(self, parent, native, filename):
        super().__init__(parent)
        self.result = None
        self.nw, self.nh = native
        self.ratio = self.nw / self.nh
        self.title("Otvoriť SVG")
        self.resizable(False, False)
        self.configure(fg_color=PANEL)

        btns = dlg_footer(self, [("Zrušiť", self.destroy, False), ("Otvoriť", self._ok, True)])
        self.ok_btn = btns[-1]

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(side="top", fill="both", expand=True, padx=22, pady=(16, 6))
        dlg_label(body, filename, bold=True, wraplength=390, justify="left").pack(anchor="w")
        cur = ctk.CTkFrame(body, fg_color="transparent")
        cur.pack(fill="x", pady=(8, 0))
        dlg_label(cur, "Pôvodná veľkosť", soft=True).pack(side="left")
        dlg_label(cur, "%d × %d px" % (int(round(self.nw)), int(round(self.nh))), bold=True).pack(side="right")
        dlg_sep(body, fill="x", pady=(10, 10))

        w0, h0 = default_size(native)
        self.w_var = tk.StringVar(value=str(w0))
        self.h_var = tk.StringVar(value=str(h0))
        self.keep = tk.BooleanVar(value=True)
        self.white = tk.BooleanVar(value=True)

        grid = ctk.CTkFrame(body, fg_color="transparent")
        grid.pack(fill="x")
        dlg_label(grid, "Šírka", width=60).grid(row=0, column=0, pady=3)
        self.w_entry = dlg_entry(grid, self.w_var, width=96, justify="right")
        self.w_entry.grid(row=0, column=1, padx=(6, 6), pady=3)
        dlg_label(grid, "px", soft=True, width=20).grid(row=0, column=2)
        dlg_label(grid, "Výška", width=60).grid(row=1, column=0, pady=3)
        self.h_entry = dlg_entry(grid, self.h_var, width=96, justify="right")
        self.h_entry.grid(row=1, column=1, padx=(6, 6), pady=3)
        dlg_label(grid, "px", soft=True, width=20).grid(row=1, column=2)
        self.w_entry.bind("<KeyRelease>", lambda e: self._on_px("w"))
        self.h_entry.bind("<KeyRelease>", lambda e: self._on_px("h"))

        pre = ctk.CTkFrame(body, fg_color="transparent")
        pre.pack(fill="x", pady=(8, 0))
        dlg_label(pre, "Dlhšia strana", soft=True).pack(side="left", padx=(0, 10))
        for v in (1024, 2048, 4096):
            dlg_button(pre, str(v), lambda v=v: self._set_long(v), width=64).pack(side="left", padx=(0, 6))

        def check(text, var):
            return ctk.CTkCheckBox(
                body, text=text, variable=var, font=F(13), text_color=TEXT,
                checkbox_width=18, checkbox_height=18, corner_radius=3, border_width=2,
                fg_color=ACCENT, hover_color=ACCENT_HOVER,
            )

        check("Zachovať pomer strán", self.keep).pack(anchor="w", pady=(12, 0))
        check("Biele pozadie (vektor bude v samostatnej vrstve)", self.white).pack(anchor="w", pady=(8, 0))

        self.info = ctk.CTkLabel(body, text="", font=F(13, True), text_color=TEXT, anchor="w")
        self.info.pack(fill="x", pady=(12, 0))
        dlg_label(
            body,
            "Čím väčšia veľkosť, tým ostrejší obraz pri priblížení. Po otvorení je SVG bežný "
            "rastrový obrázok.",
            soft=True, size=11, wraplength=390, justify="left",
        ).pack(anchor="w", pady=(4, 0))

        self._update()
        self.bind("<Return>", lambda e: self._ok())
        _center_on(self, parent, 440, 470)
        _make_modal(self, parent)
        self.after(250, self._focus_first)

    def _focus_first(self):
        try:
            self.w_entry.focus_set()
            self.w_entry.select_range(0, "end")
        except tk.TclError:
            pass

    @staticmethod
    def _num(text):
        try:
            return float(text.replace(",", ".").strip())
        except ValueError:
            return None

    def _target(self):
        w, h = self._num(self.w_var.get()), self._num(self.h_var.get())
        if w is None or h is None:
            return None
        return int(round(w)), int(round(h))

    @staticmethod
    def _valid(t):
        if not t:
            return False
        w, h = t
        return 1 <= w <= MAX_SIDE and 1 <= h <= MAX_SIDE and w * h <= MAX_PIXELS

    def _update(self):
        t = self._target()
        if self._valid(t):
            self.info.configure(
                text="Výsledok:  %d × %d px  (%.1f Mpx)" % (t[0], t[1], t[0] * t[1] / 1e6),
                text_color=TEXT,
            )
            self.ok_btn.configure(state="normal")
        else:
            self.info.configure(
                text="Zadaj rozumné číslo (najviac %d px na stranu)" % MAX_SIDE,
                text_color="#ef4444",
            )
            self.ok_btn.configure(state="disabled")

    def _on_px(self, which):
        if self.keep.get():
            if which == "w":
                w = self._num(self.w_var.get())
                if w is not None and w > 0:
                    self.h_var.set(str(max(1, int(round(w / self.ratio)))))
            else:
                h = self._num(self.h_var.get())
                if h is not None and h > 0:
                    self.w_var.set(str(max(1, int(round(h * self.ratio)))))
        self._update()

    def _set_long(self, v):
        if self.ratio >= 1:
            self.w_var.set(str(v))
            self.h_var.set(str(max(1, int(round(v / self.ratio)))))
        else:
            self.h_var.set(str(v))
            self.w_var.set(str(max(1, int(round(v * self.ratio)))))
        self._update()

    def _ok(self):
        t = self._target()
        if not self._valid(t):
            return
        self.result = (t[0], t[1], bool(self.white.get()))
        self.destroy()