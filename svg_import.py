# -*- coding: utf-8 -*-
"""Import SVG pre Crayon 1.8.

SVG sa vykreslí cez knižnicu resvg-py (Rust resvg) do rastra v zvolenej veľkosti.
Čím väčšia veľkosť, tým ostrejší obraz pri priblížení. Obsahuje dialóg na výber veľkosti.
"""

import io
import re
import tkinter as tk
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
import xml.etree.ElementTree as ET

import customtkinter as ctk
from PIL import Image

from config import ACCENT, ACCENT_HOVER, LANCZOS, PANEL, TEXT, F
from svg_worker import svg_to_png
from dialogs import (
    _center_on, _make_modal, dlg_button, dlg_entry, dlg_footer, dlg_label, dlg_sep,
)

MAX_SIDE = 100_000
MAX_PIXELS = 1_000_000_000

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
    "Čím väčšia počiatočná veľkosť, tým väčší rastrový podklad. Pri priblížení sa SVG vykresľuje znova ostro.": (
        "The larger the initial size, the larger the raster backing store. The SVG is rerendered sharply while zooming."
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
    _resvg()                                  # chýbajúca knižnica sa ohlási hneď
    try:
        with open(path, "rb") as f:
            raw = f.read()
        if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
            svg_text = raw.decode("utf-16")
        else:
            svg_text = raw.decode("utf-8-sig", errors="replace")

        # resvg počas vykresľovania blokuje celý Python, preto beží v inom procese
        try:
            with ProcessPoolExecutor(max_workers=1) as pool:
                png = pool.submit(svg_to_png, svg_text, int(w), int(h)).result()
        except (BrokenProcessPool, OSError):
            png = svg_to_png(svg_text, int(w), int(h))        # proces sa nespustil: bez animácie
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


from collections import OrderedDict
_SVG_VIEW_CACHE = OrderedDict()
_SVG_VIEW_CACHE_LIMIT = 12


def read_svg_source(path):
    """Vráti textový obsah SVG pre opakované vektorové vykreslenie."""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except Exception as ex:
        raise SvgError("SVG sa nepodarilo načítať: %s" % ex)
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="replace")
    return raw.decode("utf-8-sig", errors="replace")


def _view_svg_source(svg_source, doc_size, box, native):
    """Vytvorí dočasné SVG obmedzené na viditeľnú časť plátna."""
    try:
        root = ET.fromstring(svg_source)
    except Exception:
        return svg_source

    viewbox = root.attrib.get("viewBox") or root.attrib.get("viewbox")
    vb = None
    if viewbox:
        parts = [p for p in re.split(r"[\s,]+", viewbox.strip()) if p]
        if len(parts) == 4:
            try:
                vb = tuple(float(p) for p in parts)
            except ValueError:
                vb = None

    dw, dh = doc_size
    x0, y0, x1, y1 = box
    x0 = max(0.0, x0)
    y0 = max(0.0, y0)
    x1 = min(float(dw), x1)
    y1 = min(float(dh), y1)
    if x1 <= x0:
        x1 = min(float(dw), x0 + 1.0)
    if y1 <= y0:
        y1 = min(float(dh), y0 + 1.0)

    if vb is not None:
        vx, vy, vw, vh = vb
    else:
        nw = float(native[0]) if native else float(dw)
        nh = float(native[1]) if native else float(dh)
        vx, vy, vw, vh = 0.0, 0.0, nw, nh

    cx = vx + (x0 / float(dw)) * vw
    cy = vy + (y0 / float(dh)) * vh
    cw = max(1e-9, ((x1 - x0) / float(dw)) * vw)
    ch = max(1e-9, ((y1 - y0) / float(dh)) * vh)

    root.set("viewBox", "%g %g %g %g" % (cx, cy, cw, ch))
    root.set("preserveAspectRatio", "none")
    root.set("width", "100%")
    root.set("height", "100%")
    return ET.tostring(root, encoding="unicode")


def render_svg_view(svg_source, doc_size, box, out_size, native=None, resources_dir=None):
    """Znovu vykreslí iba viditeľnú časť SVG do rozlíšenia obrazovky."""
    if not svg_source:
        raise SvgError("SVG zdroj nie je k dispozícii.")

    ow, oh = int(out_size[0]), int(out_size[1])
    box_key = tuple(round(float(v), 3) for v in box)
    key = (svg_source, tuple(doc_size), box_key, (ow, oh), tuple(native or ()))
    if key in _SVG_VIEW_CACHE:
        _SVG_VIEW_CACHE.move_to_end(key)
        return _SVG_VIEW_CACHE[key].copy()

    resvg = _resvg()
    try:
        svg_view = _view_svg_source(svg_source, doc_size, box, native)
        kwargs = {"svg_string": svg_view, "width": ow, "height": oh}
        if resources_dir:
            kwargs["resources_dir"] = resources_dir
        try:
            data = resvg.svg_to_bytes(**kwargs)
        except TypeError:
            data = resvg.svg_to_bytes(svg_view, width=ow, height=oh)
        img = Image.open(io.BytesIO(bytes(data))).convert("RGBA")
    except SvgError:
        raise
    except MemoryError:
        raise SvgError("Na vykreslenie nestačí pamäť. Oddiaľ alebo zavri iné aplikácie.")
    except Exception as ex:
        raise SvgError("SVG sa nepodarilo vykresliť: %s" % ex)

    if img.size != (ow, oh):
        img = img.resize((ow, oh), LANCZOS)

    if len(_SVG_VIEW_CACHE) >= _SVG_VIEW_CACHE_LIMIT:
        _SVG_VIEW_CACHE.pop(next(iter(_SVG_VIEW_CACHE)))
    _SVG_VIEW_CACHE[key] = img.copy()
    return img


class SvgDialog(ctk.CTkToplevel):
    """Možnosti pri otváraní SVG. result = (šírka, výška, biele_pozadie)."""

    def __init__(self, parent, native, filename):
        super().__init__(parent)
        self.result = None
        self.nw, self.nh = native
        self.title("Otvoriť SVG")
        self.resizable(False, False)
        self.configure(fg_color=PANEL)

        btns = dlg_footer(self, [("Zrušiť", self.destroy, False), ("Otvoriť", self._ok, True)])
        self.ok_btn = btns[-1]

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(side="top", fill="both", expand=True, padx=22, pady=(16, 6))
        dlg_label(body, filename, bold=True, wraplength=390, justify="left").pack(anchor="w")
        self.keep = tk.BooleanVar(value=True)
        self.white = tk.BooleanVar(value=True)

        def check(text, var):
            return ctk.CTkCheckBox(
                body, text=text, variable=var, font=F(13), text_color=TEXT,
                checkbox_width=18, checkbox_height=18, corner_radius=3, border_width=2,
                fg_color=ACCENT, hover_color=ACCENT_HOVER,
            )

        check("Zachovať pomer strán", self.keep).pack(anchor="w", pady=(12, 0))
        check("Biele pozadie (vektor bude v samostatnej vrstve)", self.white).pack(anchor="w", pady=(8, 0))
        self.bind("<Return>", lambda e: self._ok())
        _center_on(self, parent, 440, 210)
        _make_modal(self, parent)

    def _ok(self):
        w, h = default_size((self.nw, self.nh)) if self.keep.get() else (
            max(1, int(round(self.nw))),
            max(1, int(round(self.nh))),
        )
        self.result = (w, h, bool(self.white.get()))
        self.destroy()