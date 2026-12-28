# -*- coding: utf-8 -*-
"""Konfigurácia, používateľské nastavenia a správa písiem aplikácie Crayon 1.9.

Tento modul neobsahuje používateľské rozhranie ani kresliace algoritmy.
Vstavané binárne dáta písiem sú oddelené v module font_data.py.
"""

import base64
import colorsys
import json
import os
import sys
import zlib
import tkinter.font as tkfont

import customtkinter as ctk
from PIL import Image

APP_NAME = "Crayon"
APP_VERSION = "1.9"
CRN_MAGIC = "crayon-kresba"
CRN_VERZIA = 3

# AVIF je dostupný iba v novších verziách knižnice Pillow
Image.init()
HAS_AVIF = "AVIF" in Image.OPEN and "AVIF" in Image.SAVE
# bežné obrázky, ktoré sa dajú otvoriť aj vložiť zo schránky
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tif", ".tiff", ".ico", ".tga") \
    + ((".avif",) if HAS_AVIF else ())
# fotky RAW z fotoaparátov (iba otváranie, cez knižnicu rawpy / LibRaw)
RAW_EXTS = (".dng", ".cr2", ".cr3", ".crw", ".nef", ".nrw", ".arw", ".srf", ".sr2", ".raf", ".orf", ".rw2",
            ".rwl", ".raw", ".pef", ".srw", ".3fr", ".fff", ".iiq", ".erf", ".kdc", ".dcr", ".mrw", ".mef",
            ".mos", ".x3f")
MIN_ZOOM = 0.05   # najmenšie priblíženie (5 %)
MAX_ZOOM = 1_000_000.0   # prakticky bez limitu; ostrosť SVG určuje výkon počítača

SS = 3            # supersampling pre hladké (antialiasované) ťahy
DOT_R = 0.9       # polomer bodky sprejí v pixeloch kresby (pri veľkých sprejoch sa zväčšuje)
MAX_SIZE = 400    # najväčšia hrúbka nástroja v pixeloch
LANCZOS = getattr(Image, "Resampling", Image).LANCZOS
BICUBIC = getattr(Image, "Resampling", Image).BICUBIC
BILINEAR = getattr(Image, "Resampling", Image).BILINEAR
NEAREST = getattr(Image, "Resampling", Image).NEAREST

# Farby rozhrania: neutrálne sivé + jediná akcentová modrá (v páre: svetlý, tmavý režim)
ACCENT = ("#1473e6", "#2680eb")
ACCENT_HOVER = ("#0d66d0", "#378ef0")
ACCENT_TEXT = "#ffffff"
BLUE = "#2680eb"             # akcent pre prvky rozhrania (hover kariet a pod.)
BLUE_HOVER = "#378ef0"

# Obrys výberu / rozpracovaného tvaru: tenká sivá čiarkovaná čiara na bielom podklade, úchyty = malé štvorčeky
SEL_UNDER = "#ffffff"        # biely podklad pod čiarkami (aby bola čiara vidno na tmavom aj svetlom)
SEL_DASH = "#5c5c5c"         # sivé čiarky
SEL_UNDER_W = 3
SEL_DASH_W = 1
HANDLE_HALF = 4              # polovica strany štvorčeka úchytu v pixeloch (štvorček = 9 × 9 px)

APP_BG = ("#d6d6d6", "#1b1b1b")       # pozadie okna (škáry medzi panelmi)
PANEL = ("#f0f0f0", "#2a2a2a")
TOPBAR = ("#f8f8f8", "#323232")
BTN = ("#ffffff", "#3a3a3a")
BTN_HOVER = ("#e6e6e6", "#474747")
BTN_BORDER = ("#cfcfcf", "#4b4b4b")
BTN_SELECTED = ("#d3e3fb", "#3b4d6b")
TEXT = ("#222222", "#e6e6e6")
TEXT_SOFT = ("#6b6b6b", "#9d9d9d")

WORKSPACE = {"light": "#e3e3e3", "dark": "#1e1e1e"}
SHADOW = {"light": "#bdbdbd", "dark": "#0c0c0c"}


def _make_palette():
    out = ["#%02x%02x%02x" % (v, v, v) for v in (0, 24, 48, 72, 96, 120, 144, 168, 192, 216, 240, 255)]
    for s, v in ((0.85, 0.55), (0.80, 0.92), (0.38, 1.0)):
        for k in range(12):
            r, g, b = colorsys.hsv_to_rgb(k / 12.0, s, v)
            out.append("#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255)))
    return out


PALETTE = _make_palette()

# (id, popisok, klávesová skratka)
TOOLS = [
    ("select", "Výber voľnou rukou", "V"), ("rectsel", "Obdĺžnikový výber", "Q"),
    ("pencil", "Ceruzka", "P"), ("brush", "Štetec", "B"), ("crayon", "Pastelka", "C"), ("fixka", "Fixka", "F"),
    ("marker", "Zvýrazňovač", "M"), ("spray", "Sprej", "S"), ("eraser", "Guma", "E"),
    ("fill", "Vedro (vyplnenie)", "G"), ("picker", "Pipeta", "I"),
    ("line", "Čiara", "L"), ("curve", "Krivka / oblúk", "U"), ("rect", "Štvorec", "R"),
    ("triangle", "Trojuholník", "T"), ("ellipse", "Kruh", "O"), ("star", "Hviezda", "H"),
    ("text", "Text", "A"),
]
TOOL_GROUPS = [("select", "rectsel"), ("pencil", "brush", "crayon", "fixka", "marker", "spray", "eraser"),
               ("fill", "picker"), ("line", "curve", "rect", "triangle", "ellipse", "star"), ("text",)]
TOOL_HINTS = {
    "select": "Obkresli oblasť voľnou rukou. Potom ju môžeš presúvať a meniť jej veľkosť. Enter = potvrdiť, Del = vymazať.",
    "rectsel": "Ťahaním nakresli obdĺžnik. Potom ho môžeš presúvať, meniť mu veľkosť a otáčať ho. "
               "Enter = potvrdiť, Del = vymazať.",
    "fill": "Klikni do oblasti, ktorú chceš vyplniť farbou.",
    "picker": "Klikni na plátno a prevezmeš farbu z daného miesta.",
    "curve": "Ťahaj z jedného konca na druhý. Oblúk upravíš tmavým úchytom v strede.",
    "text": "Ťahaním nakresli rámček a píš. Enter = nový riadok · Ctrl+Enter alebo klik mimo = potvrdiť · "
            "Esc = zrušiť · rámček posúvaš za jeho okraj.",
}
FREEHAND = ("pencil", "brush", "crayon", "fixka", "marker", "eraser")
SHAPES = ("line", "curve", "rect", "triangle", "ellipse", "star")
RING_TOOLS = ("pencil", "brush", "crayon", "fixka", "marker", "eraser", "spray")

# Písmo: Source Sans Pro. (Ak by sa vstavané písmo nenačítalo, použije sa náhradné – pozri resolve_fonts.)
# (Ak by sa vstavané písma nenačítali, použije sa náhradné – pozri resolve_fonts.)
FONT_MAIN = "Source Sans Pro"
FONT_HAND = FONT_MAIN


FONT_SCALE = 1.1   # Source Sans Pro je pri rovnakej veľkosti drobnejšie než pôvodné Nunito, preto sa mierne zväčšuje


def _sz(size):
    return max(1, int(round(size * FONT_SCALE)))


def F(size, bold=False):
    """Hlavné písmo (Source Sans Pro)."""
    return ctk.CTkFont(family=FONT_MAIN, size=_sz(size), weight="bold" if bold else "normal")


def TKF(size):
    """Písmo pre čisté tkinter widgety (menu, nápovedy, plátno): (rodina, veľkosť)."""
    return (FONT_MAIN, _sz(size))


def FH(size):
    """Malé poznámky – rovnaké písmo, normálna hrúbka."""
    return ctk.CTkFont(family=FONT_MAIN, size=_sz(size))


# ---------------------------------------------------------------------------
#  Pomocné funkcie (bez GUI – dajú sa testovať samostatne)
# ---------------------------------------------------------------------------

def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def settings_file():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, APP_NAME)
    return folder, os.path.join(folder, "nastavenia.json")


def load_settings():
    try:
        with open(settings_file()[1], "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_settings(data):
    try:
        folder, path = settings_file()
        os.makedirs(folder, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def hexc(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c)


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def blend(c, alpha, bg=(255, 255, 255)):
    return tuple(int(c[i] * alpha + bg[i] * (1 - alpha)) for i in range(3))


def _font_dir():
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, APP_NAME, "pisma")


def install_fonts():
    """Zaregistruje vstavané písma – iba pre Crayon, nie systémovo pre Windows."""
    # Dáta písiem sú v samostatnom module, aby sa pri úpravách konfigurácie
    # nemusel načítavať ani posielať celý objemný blok base64 dát.
    from font_data import FONT_BLOBS as _FONT_BLOBS

    try:
        folder = _font_dir()
        os.makedirs(folder, exist_ok=True)
        for old in os.listdir(folder):                      # zvyšky starších písem (napr. Fredoka)
            if old.endswith(".ttf") and old not in _FONT_BLOBS:
                try:
                    os.remove(os.path.join(folder, old))
                except OSError:
                    pass
        for fname, blob in _FONT_BLOBS.items():
            data = zlib.decompress(base64.b64decode("".join(blob)))
            path = os.path.join(folder, fname)
            if not (os.path.exists(path) and os.path.getsize(path) == len(data)):
                with open(path, "wb") as f:
                    f.write(data)
            if sys.platform == "win32":
                import ctypes
                ctypes.windll.gdi32.AddFontResourceExW(path, 0x10, 0)      # FR_PRIVATE
            else:
                try:
                    ctk.FontManager.load_font(path)
                except Exception:
                    pass
    except Exception:
        pass


def resolve_fonts():
    """Po vytvorení okna over, že sa písma načítali; inak použi náhradné, aby text nikdy nezmizol."""
    global FONT_MAIN, FONT_HAND

    def has(name):
        try:
            return (name in set(tkfont.families())
                    or tkfont.Font(family=name, size=12).actual("family").lower() == name.lower())
        except Exception:
            return False
    if not has(FONT_MAIN):
        FONT_MAIN = "Segoe UI" if has("Segoe UI") else "Arial"
    FONT_HAND = FONT_MAIN
    try:
        ctk.ThemeManager.theme["CTkFont"]["family"] = FONT_MAIN
    except Exception:
        pass
