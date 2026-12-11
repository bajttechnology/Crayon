# -*- coding: utf-8 -*-
"""Nástroj Text pre Crayon 1.4.

Používateľ ťahom nakreslí rámček a píše priamo do neho (zalamovanie riadkov,
kurzor, výber myšou aj klávesnicou, Ctrl+A/C/X/V/Z/Y, Ctrl+B/I/U). Rámček sa dá
posúvať za okraj a meniť mu veľkosť úchytmi, rovnako ako ostatné tvary.
Potvrdením (Ctrl+Enter, klik mimo, zmena nástroja) sa text vykreslí do aktívnej vrstvy.

Zoznam fontov: pri prvom použití sa preskenujú všetky systémové priečinky
s písmami (Windows, Linux, macOS) a výsledok sa uloží do
%APPDATA%\\Crayon\\fonty.json. Pri ďalších spusteniach sa použije cache;
obnoví sa automaticky, keď sa zmení obsah niektorého priečinka s písmami.
Poškodené alebo neznáme súbory sa potichu preskočia.

Obsahuje:
    * vyhľadanie dostupných písiem (sken systému + vstavané Source Sans Pro),
    * rozloženie textu do riadkov (Layout) a jeho vykreslenie cez Pillow,
    * TextMixin – ovládacie prvky v paneli možností a obsluhu myši a klávesnice.
"""

import bisect
import json
import math
import os
import re
import tkinter as tk

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont, ImageTk

from config import (
    BICUBIC, BTN, BTN_BORDER, BTN_HOVER, BTN_SELECTED, F, FONT_MAIN, LANCZOS,
    SEL_DASH, SEL_DASH_W, SEL_UNDER, SEL_UNDER_W, TEXT, TEXT_SOFT, _font_dir, save_settings,
    settings_file,
)
from dialogs import FIELD_BG, Dropdown, Tooltip
from graphics import paint_on_layer

PAD = 3                      # vnútorný okraj textového rámčika (px kresby)
MIN_TEXT_W = 30.0            # najmenšia šírka rámčika
MIN_PX, MAX_PX = 6, 1000     # rozsah veľkosti písma (px kresby)

# (názov, normálne, tučné, kurzíva, tučná kurzíva) – názvy súborov sú len informatívne;
# prioritu v ponuke určuje prvý stĺpec (label). Skutočné súbory sa hľadajú skenovaním.
_FONT_SPECS = [
    ("Source Sans Pro", "SourceSansPro-Regular.ttf", "SourceSansPro-Bold.ttf", "SourceSansPro-It.ttf",
     "SourceSansPro-BoldIt.ttf"),
    ("Arial", "arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf"),
    ("Segoe UI", "segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf"),
    ("Calibri", "calibri.ttf", "calibrib.ttf", "calibrii.ttf", "calibriz.ttf"),
    ("Times New Roman", "times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf"),
    ("Georgia", "georgia.ttf", "georgiab.ttf", "georgiai.ttf", "georgiaz.ttf"),
    ("Palatino Linotype", "pala.ttf", "palab.ttf", "palai.ttf", "palabi.ttf"),
    ("Verdana", "verdana.ttf", "verdanab.ttf", "verdanai.ttf", "verdanaz.ttf"),
    ("Tahoma", "tahoma.ttf", "tahomabd.ttf", None, None),
    ("Trebuchet MS", "trebuc.ttf", "trebucbd.ttf", "trebucit.ttf", "trebucbi.ttf"),
    ("Century Gothic", "gothic.ttf", "gothicb.ttf", "gothici.ttf", "gothicbi.ttf"),
    ("Comic Sans MS", "comic.ttf", "comicbd.ttf", "comici.ttf", "comicz.ttf"),
    ("Impact", "impact.ttf", None, None, None),
    ("Courier New", "cour.ttf", "courbd.ttf", "couri.ttf", "courbi.ttf"),
    ("Consolas", "consola.ttf", "consolab.ttf", "consolai.ttf", "consolaz.ttf"),
    # záloha pre iné systémy než Windows
    ("DejaVu Sans", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf", "DejaVuSans-BoldOblique.ttf"),
    ("DejaVu Serif", "DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf", "DejaVuSerif-Italic.ttf", "DejaVuSerif-BoldItalic.ttf"),
    ("DejaVu Sans Mono", "DejaVuSansMono.ttf", "DejaVuSansMono-Bold.ttf", "DejaVuSansMono-Oblique.ttf",
     "DejaVuSansMono-BoldOblique.ttf"),
]
_REGISTRY = None
_FONT_CACHE = {}


def _font_dirs():
    """Všetky priečinky s písmami, ktoré sa majú preskenovať (poradie = priorita pri duplicitách)."""
    dirs = []
    win = os.environ.get("WINDIR") or os.environ.get("SystemRoot")
    if win:
        dirs.append(os.path.join(win, "Fonts"))
    local = os.environ.get("LOCALAPPDATA")
    if local:
        dirs.append(os.path.join(local, "Microsoft", "Windows", "Fonts"))
    try:
        dirs.append(_font_dir())                       # vstavané Source Sans Pro (zapisuje ho install_fonts)
    except Exception:
        pass
    # Linux
    dirs += ["/usr/share/fonts", "/usr/local/share/fonts",
             os.path.expanduser("~/.local/share/fonts"), os.path.expanduser("~/.fonts")]
    # macOS
    dirs += ["/System/Library/Fonts", "/System/Library/Fonts/Supplemental",
             "/Library/Fonts", os.path.expanduser("~/Library/Fonts")]
    return dirs


# ---------------------------------------------------------------------------
#  Skenovanie fontov + cache
# ---------------------------------------------------------------------------

def _fonts_cache_path():
    try:
        folder, _path = settings_file()
        return os.path.join(folder, "fonty.json")
    except Exception:
        return None


def _dirs_signature(dirs):
    """Podpis priečinkov pre cache: zoznam [abs_cesta, mtime] pre každý existujúci priečinok."""
    sig = []
    for d in dirs:
        try:
            sig.append([os.path.abspath(d), int(os.path.getmtime(d))])
        except OSError:
            pass
    return sig


def _classify_style(style):
    """Zaradí štýl písma do slotu: 0=regular, 1=bold, 2=italic, 3=bold-italic.
    Vráti (slot, priorita) alebo None, ak sa štýl nedá rozpoznať (taký súbor sa preskočí).
    Menšia priorita = presnejšia zhoda (napr. „bold" je priorita 0, „semibold" priorita 1)."""
    s = (style or "").strip().lower()
    if s in ("", "regular", "normal", "book", "roman"):
        return 0, 0
    if s == "bold":
        return 1, 0
    if s in ("italic", "oblique"):
        return 2, 0
    if s in ("bold italic", "bold oblique", "italic bold", "oblique bold"):
        return 3, 0
    has_bold = "bold" in s or "black" in s or "heavy" in s
    has_italic = "italic" in s or "oblique" in s
    if has_bold and has_italic:
        return 3, 1
    if has_bold:
        return 1, 1
    if has_italic:
        return 2, 1
    if "regular" in s or "normal" in s or "book" in s:
        return 0, 1
    return None


def _scan_font_file(path):
    """Prejde jeden súbor (alebo všetky indexy .ttc/.otc kolekcie).
    Vráti zoznam (family, style). Pri chybe vráti prázdny zoznam – súbor sa potichu preskočí."""
    ext = os.path.splitext(path)[1].lower()
    is_collection = ext in (".ttc", ".otc")
    out = []
    i = 0
    while True:
        try:
            font = ImageFont.truetype(path, 12, index=i)
        except Exception:
            break                                   # súbor sa nedá načítať / došli indexy kolekcie
        try:
            name = font.getname()
        except Exception:
            name = None
        if name and name[0]:
            family = name[0].strip()
            style = (name[1] or "").strip()
            if family:
                out.append((family, style))
        i += 1
        if not is_collection:
            break
        if i > 30:                                  # poistka pre prípad patologickej kolekcie
            break
    return out


def _scan_all_fonts(dirs):
    """Oskenuje všetky zadané priečinky rekurzívne.
    Vráti {family: [regular, bold, italic, bolditalic]} – cesty alebo None."""
    raw = {}                                        # family -> {slot: (priorita, cesta)}
    seen = set()
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for root, _subdirs, files in os.walk(d, onerror=lambda _e: None):
            for fname in files:
                ext = os.path.splitext(fname)[1].lower()
                if ext not in (".ttf", ".otf", ".ttc", ".otc"):
                    continue
                full = os.path.join(root, fname)
                try:
                    key = os.path.normcase(full)
                except Exception:
                    key = full
                if key in seen:
                    continue
                seen.add(key)
                for family, style in _scan_font_file(full):
                    info = _classify_style(style)
                    if info is None:
                        continue                    # neznámy štýl – ticho preskočiť
                    slot, prio = info
                    slots = raw.setdefault(family, {})
                    cur = slots.get(slot)
                    if cur is None or prio < cur[0]:
                        slots[slot] = (prio, full)
    result = {}
    for family, slots in raw.items():
        arr = [None, None, None, None]
        for slot, (_prio, path) in slots.items():
            arr[slot] = path
        if any(arr):
            result[family] = arr
    return result


def _load_or_scan_fonts(dirs):
    """Ak cache sedí s aktuálnymi priečinkami, vráti ju; inak oskenuje a cache uloží.
    Prvý beh je pomalší (1–3 s), ďalšie sú okamžité."""
    cache_path = _fonts_cache_path()
    sig = _dirs_signature(dirs)
    if cache_path and os.path.isfile(cache_path):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and data.get("sig") == sig and isinstance(data.get("families"), dict):
                return data["families"]
        except Exception:
            pass
    families = _scan_all_fonts(dirs)
    if cache_path:
        try:
            os.makedirs(os.path.dirname(cache_path), exist_ok=True)
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump({"sig": sig, "families": families}, f, ensure_ascii=False)
        except Exception:
            pass
    return families


def font_registry():
    """Slovník {názov písma: [normálne, tučné, kurzíva, tučná kurzíva]} (cesty alebo None).
    Poradie: najprv rodiny z _FONT_SPECS (priorita), potom všetky ostatné objavené abecedne."""
    global _REGISTRY
    if _REGISTRY is not None:
        return _REGISTRY
    dirs = _font_dirs()
    scanned = _load_or_scan_fonts(dirs)
    reg = {}
    for label, *_rest in _FONT_SPECS:
        if label in scanned:
            reg[label] = scanned[label]
    for family in sorted(scanned.keys()):
        if family not in reg:
            reg[family] = scanned[family]
    _REGISTRY = reg
    return reg


def font_families():
    return list(font_registry().keys()) or ["Predvolené"]


def get_font(family, bold, italic, size):
    """Vráti (písmo Pillow, nepravá_tučnosť). Ak chýba tučný rez, tučnosť sa dosiahne obrysom.
    Pri akomkoľvek zlyhaní sa použije predvolené písmo Pillow – nikdy nepadne."""
    reg = font_registry()
    files = reg.get(family) or (next(iter(reg.values())) if reg else [None] * 4)
    want_b, want_i = bool(bold), bool(italic)
    path, used_b = None, False
    for b, i in ((want_b, want_i), (False, want_i), (want_b, False), (False, False)):
        path = files[(1 if b else 0) + (2 if i else 0)]
        used_b = b
        if path:
            break
    size = max(MIN_PX, min(MAX_PX, int(round(size))))
    key = (path, size)
    font = _FONT_CACHE.get(key)
    if font is None:
        try:
            font = ImageFont.truetype(path, size) if path else ImageFont.load_default(size)
        except Exception:
            try:
                font = ImageFont.load_default(size)
            except Exception:
                font = ImageFont.load_default()
        if len(_FONT_CACHE) > 64:
            _FONT_CACHE.clear()
        _FONT_CACHE[key] = font
    return font, (want_b and not used_b)


class _Line:
    __slots__ = ("s", "e", "x", "w")

    def __init__(self, s, e):
        self.s, self.e, self.x, self.w = s, e, 0.0, 0.0


class Layout:
    """Rozloženie textu do riadkov v danej šírke. Indexy sú pozície znakov v texte."""

    def __init__(self, text, font, width, align="left", px=48, fake_bold=False):
        self.text = text
        self.font = font
        self.width = max(4.0, float(width))
        self.align = align
        self.px = px
        self.fake_bold = fake_bold
        try:
            asc, desc = font.getmetrics()
        except Exception:
            asc, desc = int(px * 0.9), int(px * 0.25)
        self.asc = asc
        self.lh = max(1, int((asc + desc) * 1.04))
        self.lines = []
        pos = 0
        for para in text.split("\n"):
            for s, e in self._wrap(para, pos):
                self.lines.append(_Line(s, e))
            pos += len(para) + 1
        for ln in self.lines:
            ln.w = self._len(text[ln.s:ln.e].rstrip(" "))
            if align == "center":
                ln.x = (self.width - ln.w) / 2.0
            elif align == "right":
                ln.x = self.width - ln.w
        self.starts = [ln.s for ln in self.lines]
        self.height = len(self.lines) * self.lh

    def _len(self, s):
        return self.font.getlength(s) if s else 0.0

    def _wrap(self, para, pos):
        if not para:
            return [(pos, pos)]
        lines = []
        start, cur, i = 0, "", 0
        for tok in re.findall(r"\s+|\S+", para):
            if tok.isspace():
                cur += tok
                i += len(tok)
                continue
            if cur.strip() and self._len(cur + tok) > self.width:
                lines.append((start, i))
                start, cur = i, ""
            if self._len(cur + tok) <= self.width:
                cur += tok
                i += len(tok)
            else:                                       # príliš dlhé slovo: zalomí sa po znakoch
                for ch in tok:
                    if cur and self._len(cur + ch) > self.width:
                        lines.append((start, i))
                        start, cur = i, ""
                    cur += ch
                    i += 1
        lines.append((start, i))
        return [(pos + a, pos + b) for a, b in lines]

    def line_of(self, idx):
        k = bisect.bisect_right(self.starts, idx) - 1
        return max(0, min(len(self.lines) - 1, k))

    def line_max(self, k):
        """Najvyšší index, na ktorý sa dá v riadku umiestniť kurzor (pri zalomení pred koncovú medzeru)."""
        ln = self.lines[k]
        if k + 1 < len(self.lines) and self.lines[k + 1].s == ln.e and ln.e > ln.s and self.text[ln.e - 1] == " ":
            return ln.e - 1
        return ln.e

    def caret_xy(self, idx):
        k = self.line_of(idx)
        ln = self.lines[k]
        return ln.x + self._len(self.text[ln.s:min(idx, ln.e)]), k * self.lh

    def index_at_line(self, k, x):
        ln = self.lines[k]
        s, e = ln.s, self.line_max(k)
        local = x - ln.x
        if local <= 0:
            return s
        lo, hi = s, e
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self._len(self.text[s:mid]) <= local:
                lo = mid
            else:
                hi = mid - 1
        if lo < e and (local - self._len(self.text[s:lo])) > (self._len(self.text[s:lo + 1]) - local):
            lo += 1
        return lo

    def index_at(self, x, y):
        k = int(y // self.lh) if y >= 0 else 0
        k = max(0, min(len(self.lines) - 1, k))
        return self.index_at_line(k, x)

    def draw_mask(self, w, h, underline=False):
        """Maska 'L' (255 = písmo) veľkosti w × h."""
        mask = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(mask)
        sw = max(1, int(round(self.px / 30.0))) if self.fake_bold else 0
        th = max(1, int(round(self.px / 16.0)))
        for k, ln in enumerate(self.lines):
            txt = self.text[ln.s:ln.e]
            if not txt.strip():
                continue
            x, y = PAD + ln.x, PAD + k * self.lh
            d.text((x, y), txt.rstrip(" "), font=self.font, fill=255, stroke_width=sw)
            if underline:
                yy = y + self.asc + max(1, int(round(self.px / 14.0)))
                d.rectangle((x, yy, x + ln.w, yy + th - 1), fill=255)
        return mask

    def preview(self, w, h, color, underline=False, sel=None):
        """Náhľad na plátne: RGBA, voliteľne so zvýrazneným výberom."""
        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        if sel:
            a, b = sel
            hd = ImageDraw.Draw(out)
            for k, ln in enumerate(self.lines):
                sa, sb = max(a, ln.s), min(b, ln.e)
                has_nl = b > ln.e and (k + 1 >= len(self.lines) or self.lines[k + 1].s > ln.e)
                if sb < sa or (sb == sa and not has_nl):
                    continue
                x0 = PAD + ln.x + self._len(self.text[ln.s:sa])
                x1 = PAD + ln.x + self._len(self.text[ln.s:sb]) + (self.px * 0.3 if has_nl else 0)
                y0 = PAD + k * self.lh
                hd.rectangle((x0, y0, max(x1, x0 + 1), y0 + self.lh), fill=(38, 128, 235, 100))
        mask = self.draw_mask(w, h, underline)
        ink = Image.new("RGBA", (w, h), tuple(int(v) for v in color[:3]) + (255,))
        ink.putalpha(mask)
        out.alpha_composite(ink)
        return out


def _prev_word(t, i):
    while i > 0 and t[i - 1].isspace():
        i -= 1
    while i > 0 and not t[i - 1].isspace():
        i -= 1
    return i


def _next_word(t, i):
    n = len(t)
    while i < n and not t[i].isspace():
        i += 1
    while i < n and t[i].isspace():
        i += 1
    return i


_MODIFIER_KEYS = ("Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R", "Caps_Lock", "Num_Lock",
                  "Scroll_Lock", "Win_L", "Win_R", "Super_L", "Super_R", "Meta_L", "Meta_R", "ISO_Level3_Shift")


class TextMixin:
    """Nástroj Text: možnosti v hornom paneli, tvorba rámčeka, úprava textu a jeho vykreslenie."""

    # ------------------------------------------------------------------ panel možností
    def _build_text_options(self, opt):
        families = font_families()
        fam = self.settings.get("text_pismo")
        self.text_family = fam if fam in families else ("Arial" if "Arial" in families else families[0])
        try:
            self.text_px = max(MIN_PX, min(MAX_PX, int(self.settings.get("text_velkost", 48))))
        except (TypeError, ValueError):
            self.text_px = 48
        self.text_bold = bool(self.settings.get("text_tucne", False))
        self.text_italic = bool(self.settings.get("text_kurziva", False))
        self.text_underline = bool(self.settings.get("text_podciarknute", False))
        al = self.settings.get("text_zarovnanie", "left")
        self.text_align = al if al in ("left", "center", "right") else "left"

        box = ctk.CTkFrame(opt, fg_color="transparent")
        self.text_opts = box
        self.text_font_var = tk.StringVar(value=self.text_family)
        Dropdown(box, self, families, variable=self.text_font_var, command=self._text_pick_font,
                 width=190, height=28, max_h=440).pack(side="left")
        ctk.CTkLabel(box, text="Veľkosť", text_color=TEXT_SOFT, font=F(12)).pack(side="left", padx=(16, 6))

        def small(text, cmd, tip):
            b = ctk.CTkButton(box, text=text, width=24, height=26, corner_radius=4, font=F(14, True),
                              fg_color="transparent", hover_color=BTN_HOVER, text_color=TEXT, command=cmd)
            Tooltip(b, tip)
            return b
        small("−", lambda: self._text_step_size(-1), "Zmenšiť písmo").pack(side="left")
        self.text_size_var = tk.StringVar(value=str(self.text_px))
        self.text_size_entry = ctk.CTkEntry(box, textvariable=self.text_size_var, width=50, height=26,
                                            corner_radius=4, font=F(12, True), justify="center", fg_color=FIELD_BG,
                                            border_width=1, border_color=BTN_BORDER, text_color=TEXT)
        self.text_size_entry.pack(side="left", padx=2)
        self.text_size_entry.bind("<Return>", self._text_size_entered)
        self.text_size_entry.bind("<FocusOut>", self._text_size_entered)
        small("+", lambda: self._text_step_size(1), "Zväčšiť písmo").pack(side="left")
        ctk.CTkLabel(box, text="px", text_color=TEXT_SOFT, font=F(12)).pack(side="left", padx=(4, 0))

        ctk.CTkFrame(box, width=1, height=24, fg_color=BTN_BORDER).pack(side="left", padx=12)
        self.text_style_btns = {}
        for key, label, tip, fnt in (
                ("bold", "B", "Tučné (Ctrl+B)", ctk.CTkFont(family=FONT_MAIN, size=14, weight="bold")),
                ("italic", "I", "Kurzíva (Ctrl+I)", ctk.CTkFont(family=FONT_MAIN, size=14, slant="italic")),
                ("underline", "U", "Podčiarknuté (Ctrl+U)",
                 ctk.CTkFont(family=FONT_MAIN, size=14, underline=True))):
            b = ctk.CTkButton(box, text=label, width=30, height=28, corner_radius=4, font=fnt, text_color=TEXT,
                              fg_color="transparent", hover_color=BTN_HOVER,
                              command=lambda k=key: self._text_toggle(k))
            b.pack(side="left", padx=1)
            Tooltip(b, tip)
            self.text_style_btns[key] = b
        ctk.CTkFrame(box, width=1, height=24, fg_color=BTN_BORDER).pack(side="left", padx=12)
        for key, tip in (("left", "Zarovnať vľavo"), ("center", "Zarovnať na stred"), ("right", "Zarovnať vpravo")):
            b = ctk.CTkButton(box, text="", image=self.glyph("align_" + key, 16), width=30, height=28,
                              corner_radius=4, fg_color="transparent", hover_color=BTN_HOVER,
                              command=lambda k=key: self._text_set_align(k))
            b.pack(side="left", padx=1)
            Tooltip(b, tip)
            self.text_style_btns["align_" + key] = b
        self._text_style_refresh()

    def _text_style_refresh(self):
        on = {"bold": self.text_bold, "italic": self.text_italic, "underline": self.text_underline,
              "align_left": self.text_align == "left", "align_center": self.text_align == "center",
              "align_right": self.text_align == "right"}
        for key, b in self.text_style_btns.items():
            b.configure(fg_color=BTN_SELECTED if on[key] else "transparent")

    def _text_changed(self):
        self.settings.update({"text_pismo": self.text_family, "text_velkost": self.text_px,
                              "text_tucne": self.text_bold, "text_kurziva": self.text_italic,
                              "text_podciarknute": self.text_underline, "text_zarovnanie": self.text_align})
        save_settings(self.settings)
        self._text_style_refresh()
        self.text_size_var.set(str(self.text_px))
        self.refresh_pending()
        self.canvas.focus_set()

    def _text_pick_font(self, value):
        self.text_family = value
        self._text_changed()

    def _text_toggle(self, key):
        setattr(self, "text_" + key, not getattr(self, "text_" + key))
        self._text_changed()

    def _text_set_align(self, key):
        self.text_align = key
        self._text_changed()

    def _text_step_size(self, direction):
        step = max(1, int(round(self.text_px * 0.1)))
        self.text_px = max(MIN_PX, min(MAX_PX, self.text_px + direction * step))
        self._text_changed()

    def _text_size_entered(self, e=None):
        try:
            v = int(float(self.text_size_var.get().strip().replace(",", ".")))
        except ValueError:
            v = self.text_px
        v = max(MIN_PX, min(MAX_PX, v))
        if v != self.text_px or self.text_size_var.get() != str(v):
            self.text_px = v
            self._text_changed()
        if e is not None and getattr(e, "keysym", "") == "Return":
            self.canvas.focus_set()

    # ------------------------------------------------------------------ rozloženie a vykreslenie
    def text_layout(self, p):
        """Prepočíta rozloženie textu a upraví výšku rámčika (rastie podľa potreby, nezmenšuje sa pod ťahom)."""
        font, fake = get_font(self.text_family, self.text_bold, self.text_italic, self.text_px)
        l, t, r, b = p["box"]
        if r - l < MIN_TEXT_W:
            r = l + MIN_TEXT_W
        lay = Layout(p["text"], font, r - l - 2 * PAD, self.text_align, self.text_px, fake)
        need = lay.height + 2 * PAD
        b = t + max(float(p.get("h0", b - t)), float(need))
        p["box"] = [l, t, r, b]
        p["_lay"] = lay
        return lay

    def text_render_pending(self, p):
        """Nakreslí náhľad textu, výber a kurzor (obrys a úchyty dokreslí render_pending)."""
        c = self.canvas
        lay = self.text_layout(p)
        l, t, r, b = p["box"]
        w, h = max(1, int(round(r - l))), max(1, int(round(b - t)))
        a, z = sorted((p["anc"], p["cur"]))
        img = lay.preview(w, h, self.color, self.text_underline, (a, z) if a != z else None)
        s = self.scale
        sx0, sy0 = self.to_canvas(l, t)
        sx1, sy1 = self.to_canvas(l + w, t + h)
        cw, ch = self._canvas_size()
        vx0, vy0 = max(0, int(math.floor(sx0))), max(0, int(math.floor(sy0)))
        vx1, vy1 = min(cw, int(math.ceil(sx1))), min(ch, int(math.ceil(sy1)))
        c.delete("pimg")
        if vx1 > vx0 and vy1 > vy0:
            box = ((vx0 - sx0) / s, (vy0 - sy0) / s, (vx1 - sx0) / s, (vy1 - sy0) / s)
            box = (max(0.0, box[0]), max(0.0, box[1]), min(float(w), box[2]), min(float(h), box[3]))
            if box[2] - box[0] >= 0.5 and box[3] - box[1] >= 0.5:
                method = BICUBIC if s >= 1.0 else LANCZOS
                self._pimg = ImageTk.PhotoImage(img.resize((vx1 - vx0, vy1 - vy0), method, box=box))
                c.create_image(vx0, vy0, image=self._pimg, anchor="nw", tags="pimg")
        cx, cy = lay.caret_xy(p["cur"])
        x = l + PAD + cx
        y0 = t + PAD + cy
        X0, Y0 = self.to_canvas(x, y0)
        X1, Y1 = self.to_canvas(x, y0 + lay.lh)
        c.create_line(X0, Y0, X1, Y1, fill=SEL_UNDER, width=3, tags="pcaret")
        c.create_line(X0, Y0, X1, Y1, fill="#1c1c1c", width=1, tags="pcaret")
        self._caret_on = True
        if getattr(self, "_caret_job", None) is None:
            self._caret_job = self.after(530, self._text_blink)

    def _text_blink(self):
        self._caret_job = None
        p = self.pend
        if not p or p["type"] != "text":
            return
        if not self.pdrag:
            self._caret_on = not self._caret_on
            self.canvas.itemconfigure("pcaret", state="normal" if self._caret_on else "hidden")
        self._caret_job = self.after(530, self._text_blink)

    def _commit_text(self, p):
        """Vykreslí text do vrstvy (jeden krok histórie)."""
        if not p["text"].strip():
            return
        lay = self.text_layout(p)
        l, t, r, b = p["box"]
        w, h = max(1, int(round(r - l))), max(1, int(round(b - t)))
        ox, oy = int(round(l)), int(round(t))
        mask = lay.draw_mask(w, h, self.text_underline)
        layer = p["layer"]
        W, H = layer.img.size
        cx0, cy0, cx1, cy1 = max(0, ox), max(0, oy), min(W, ox + w), min(H, oy + h)
        if cx1 <= cx0 or cy1 <= cy0:
            return
        mask = mask.crop((cx0 - ox, cy0 - oy, cx1 - ox, cy1 - oy))
        box, before = paint_on_layer(layer.img, (cx0, cy0), mask, self.color)
        self.push_entry({"t": "px", "layer": layer, "box": box, "img": before})
        self.redraw()
        self.update_thumb(layer)

    # ------------------------------------------------------------------ vytvorenie rámčeka
    def text_rubber(self, p0, p1):
        """Rámček, ktorý sa kreslí ťahaním."""
        c = self.canvas
        c.delete("live")
        x0, y0 = self.to_canvas(*p0)
        x1, y1 = self.to_canvas(*p1)
        c.create_rectangle(x0, y0, x1, y1, outline=SEL_UNDER, width=SEL_UNDER_W, tags="live")
        c.create_rectangle(x0, y0, x1, y1, outline=SEL_DASH, width=SEL_DASH_W, dash=(4, 3), tags="live")

    def text_release(self, s, x, y):
        W, H = self.doc_size
        x0, y0 = s["start"]
        if not self.inside(x0, y0):
            return
        sc = self.scale
        if abs(x - x0) * sc < 6 and abs(y - y0) * sc < 6:      # obyčajný klik: rámček predvolenej šírky
            l, t = x0, y0
            r, b = l + max(200.0, self.text_px * 10.0), t + 1.0
        else:
            l, r = sorted((x0, x))
            t, b = sorted((y0, y))
        l, t = max(0.0, l), max(0.0, t)
        r, b = min(float(W), r), min(float(H), b)
        if r - l < MIN_TEXT_W:
            l = max(0.0, min(l, W - MIN_TEXT_W))
            r = l + MIN_TEXT_W
        self.pend = {"type": "text", "layer": self.layer, "text": "", "cur": 0, "anc": 0,
                     "box": [l, t, r, max(b, t + 1.0)], "h0": max(b - t, 1.0), "hist": [], "redo": []}
        self.render_pending()
        self.update_status_hint("Píš text. Ctrl+Enter alebo klik mimo = potvrdiť · Esc = zrušiť · "
                                "rámček posúvaš za jeho okraj.")
        self.canvas.focus_set()

    # ------------------------------------------------------------------ myš v rámčeku
    def _text_index_at_event(self, p, e):
        x, y = self.to_doc(e.x, e.y)
        lay = p.get("_lay") or self.text_layout(p)
        return lay.index_at(x - p["box"][0] - PAD, y - p["box"][1] - PAD), (x, y)

    def text_click(self, e):
        p = self.pend
        idx, (x, y) = self._text_index_at_event(p, e)
        p["cur"] = idx
        if not (int(getattr(e, "state", 0)) & 0x0001):
            p["anc"] = idx
        self.pdrag = {"hit": "caret", "start": (x, y), "orig": {}}
        self.render_pending()

    def text_drag(self, e):
        p = self.pend
        p["cur"], _ = self._text_index_at_event(p, e)
        self.render_pending()

    # ------------------------------------------------------------------ klávesnica
    def _text_snapshot(self, p):
        p["hist"].append((p["text"], p["cur"], p["anc"]))
        del p["hist"][:-200]
        p["redo"].clear()

    def _text_replace(self, p, new, a=None, b=None):
        """Nahradí výber (alebo úsek a..b) textom new."""
        if a is None:
            a, b = sorted((p["cur"], p["anc"]))
        self._text_snapshot(p)
        p["text"] = p["text"][:a] + new + p["text"][b:]
        p["cur"] = p["anc"] = a + len(new)
        self.render_pending()

    def _text_selected(self, p):
        a, b = sorted((p["cur"], p["anc"]))
        return p["text"][a:b]

    def _text_move(self, p, ks, ctrl, shift):
        txt, cur = p["text"], p["cur"]
        lay = p.get("_lay") or self.text_layout(p)
        a, b = sorted((p["cur"], p["anc"]))
        has_sel = a != b
        if ks == "Left":
            new = _prev_word(txt, cur) if ctrl else max(0, cur - 1)
            if has_sel and not shift and not ctrl:
                new = a
        elif ks == "Right":
            new = _next_word(txt, cur) if ctrl else min(len(txt), cur + 1)
            if has_sel and not shift and not ctrl:
                new = b
        elif ks == "Home":
            new = 0 if ctrl else lay.lines[lay.line_of(cur)].s
        elif ks == "End":
            new = len(txt) if ctrl else lay.line_max(lay.line_of(cur))
        else:                                              # Up / Down
            k = lay.line_of(cur)
            x = lay.caret_xy(cur)[0]
            k2 = k - 1 if ks == "Up" else k + 1
            if k2 < 0:
                new = 0
            elif k2 >= len(lay.lines):
                new = len(txt)
            else:
                new = lay.index_at_line(k2, x)
        p["cur"] = new
        if not shift:
            p["anc"] = new
        self.render_pending()

    def _text_do(self, op):
        """Úpravy textu v rámčeku (z klávesnice aj z ponuky). Vráti False, ak sa operácia nedala vykonať."""
        p = self.pend
        if not p or p["type"] != "text":
            return False
        if op == "all":
            p["anc"], p["cur"] = 0, len(p["text"])
            self.render_pending()
            return True
        if op in ("copy", "cut"):
            sel = self._text_selected(p)
            if sel:
                self.clipboard_clear()
                self.clipboard_append(sel)
                if op == "cut":
                    self._text_replace(p, "")
            return True
        if op == "paste":
            try:
                data = self.clipboard_get()
            except tk.TclError:
                return False                                 # v schránke nie je text (napr. obrázok)
            data = data.replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    ")
            data = "".join(chh for chh in data if chh == "\n" or chh >= " ")
            if not data:
                return False
            self._text_replace(p, data)
            return True
        if op in ("undo", "redo"):
            self._text_undo(p, redo=(op == "redo"))
            return True
        return False

    def text_context_items(self):
        """Položky kontextového menu pri pravom kliknutí do textového rámčeka."""
        p = self.pend
        has_sel = p["anc"] != p["cur"]
        return [("cmd", "Späť", "Ctrl+Z", lambda: self._text_do("undo"), bool(p["hist"]), "undo"),
                ("cmd", "Znova", "Ctrl+Y", lambda: self._text_do("redo"), bool(p["redo"]), "redo"),
                ("sep",),
                ("cmd", "Vystrihnúť", "Ctrl+X", lambda: self._text_do("cut"), has_sel, None),
                ("cmd", "Kopírovať", "Ctrl+C", lambda: self._text_do("copy"), has_sel, None),
                ("cmd", "Vložiť", "Ctrl+V", self.do_paste, True, None),
                ("sep",),
                ("cmd", "Vybrať všetko", "Ctrl+A", lambda: self._text_do("all"), bool(p["text"]), None),
                ("sep",),
                ("cmd", "Potvrdiť text", "Ctrl+Enter", self.commit_pending, True, None),
                ("cmd", "Zrušiť úpravu", "Esc", self.cancel_pending, True, None)]

    def _text_undo(self, p, redo=False):
        src, dst = (p["redo"], p["hist"]) if redo else (p["hist"], p["redo"])
        if not src:
            return
        dst.append((p["text"], p["cur"], p["anc"]))
        p["text"], p["cur"], p["anc"] = src.pop()
        self.render_pending()

    def text_key(self, e):
        """Obsluha klávesnice počas písania; vráti "break", aby klávesy nespustili skratky aplikácie."""
        p = self.pend
        if not p or p["type"] != "text":
            return None
        ks = e.keysym
        state = int(getattr(e, "state", 0))
        ctrl, shift = bool(state & 0x0004), bool(state & 0x0001)
        ch = e.char or ""
        printable = bool(ch) and ch >= " " and ch != "\x7f"
        if ks in _MODIFIER_KEYS:
            return None
        if ks == "Escape":
            self.cancel_pending()
            return "break"
        if ks in ("Return", "KP_Enter"):
            if ctrl:
                self.commit_pending()
            else:
                self._text_replace(p, "\n")
            return "break"
        if ctrl and not printable:
            k = ks.lower()
            if k == "a":
                self._text_do("all")
            elif k in ("c", "x"):
                self._text_do("cut" if k == "x" else "copy")
            elif k == "v":
                if not self._text_do("paste"):
                    return None                              # v schránke je obrázok: vloží ho aplikácia
            elif k == "z" and not shift:
                self._text_undo(p)
            elif k == "y" or (k == "z" and shift):
                self._text_undo(p, redo=True)
            elif k in ("b", "i", "u"):
                self._text_toggle({"b": "bold", "i": "italic", "u": "underline"}[k])
            else:
                return None                                  # ostatné Ctrl+… skratky (uložiť, priblížiť…) nechá aplikácii
            return "break"
        if ks in ("Left", "Right", "Up", "Down", "Home", "End"):
            self._text_move(p, ks, ctrl, shift)
            return "break"
        if ks in ("BackSpace", "Delete"):
            a, b = sorted((p["cur"], p["anc"]))
            if a == b:
                if ks == "BackSpace":
                    a = _prev_word(p["text"], b) if ctrl else max(0, b - 1)
                else:
                    b = _next_word(p["text"], a) if ctrl else min(len(p["text"]), a + 1)
            if a != b:
                self._text_replace(p, "", a, b)
            return "break"
        if ks == "Tab":
            self._text_replace(p, "    ")
            return "break"
        if printable:
            self._text_replace(p, ch)
            return "break"
        return "break" if len(ks) == 1 else None