# -*- coding: utf-8 -*-
"""Práca so súbormi a dokumentmi aplikácie Crayon 1.2.

Obsahuje serializáciu projektov .crn, načítanie bežných obrázkov (aj SVG) a mixin s operáciami nového/otvoreného/uloženého
plátna. Trieda FileManagerMixin sa pripája ku CrayonApp v app.py.
"""

import io
import json
import os
import re
import sys
import zipfile
import tkinter as tk
from tkinter import filedialog

from PIL import Image

from config import (
    APP_NAME, APP_VERSION, CRN_MAGIC, CRN_VERZIA, HAS_AVIF, IMAGE_EXTS, LANCZOS, RAW_EXTS,
    save_settings, settings_file,
)
from graphics import Layer, blank_layer, compose_layers, has_transparency, load_raw
from dialogs import AskSaveDialog, ask_confirm, show_message
from localization import translate
from svg_import import SvgDialog, SvgError, read_svg_source, render_svg, svg_info


_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {"COM%d" % i for i in range(1, 10)} | {"LPT%d" % i for i in range(1, 10)}
RECENT_MAX = 5


def _norm_path(p):
    return os.path.normcase(os.path.abspath(p))


def save_crn(layers, active, path):
    """Uloží projekt do .crn (ZIP: meta.json, vrstvy ako PNG, kresba.png, nahlad.png)."""
    size = layers[0].img.size
    flat = compose_layers(layers, transparent=True)
    if not has_transparency(flat):
        flat = flat.convert("RGB")
    buf = io.BytesIO()
    flat.save(buf, "PNG")
    thumb = flat.copy()
    thumb.thumbnail((256, 256))
    tbuf = io.BytesIO()
    thumb.save(tbuf, "PNG")
    meta = {
        "format": CRN_MAGIC,
        "verzia": CRN_VERZIA,
        "aplikacia": "%s %s" % (APP_NAME, APP_VERSION),
        "sirka": size[0],
        "vyska": size[1],
        "aktivna": int(active),
        "vrstvy": [
            {
                "nazov": L.name,
                "viditelna": bool(L.visible),
                "viditelnost": float(L.opacity),
                "subor": "vrstva_%d.png" % i,
                "svg_subor": ("vrstva_%d.svg" % i) if getattr(L, "svg_source", None) else None,
                "svg_native": list(getattr(L, "svg_native", None) or []),
            }
            for i, L in enumerate(layers)
        ],
    }
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED) as z:
        z.writestr("meta.json", json.dumps(meta, ensure_ascii=False, indent=2))
        z.writestr("kresba.png", buf.getvalue())
        z.writestr("nahlad.png", tbuf.getvalue())
        for i, L in enumerate(layers):
            b = io.BytesIO()
            L.img.save(b, "PNG")
            z.writestr("vrstva_%d.png" % i, b.getvalue())
            svg_source = getattr(L, "svg_source", None)
            if svg_source:
                z.writestr("vrstva_%d.svg" % i, svg_source.encode("utf-8"))
    os.replace(tmp, path)

def load_crn(path):
    """Vráti (vrstvy, index aktívnej)."""
    with zipfile.ZipFile(path) as z:
        meta = json.loads(z.read("meta.json").decode("utf-8"))
        defs = meta.get("vrstvy")
        if meta.get("format") != CRN_MAGIC or not defs:
            raise ValueError(translate("Toto nie je projekt Crayon."))
        layers = []
        for i, v in enumerate(defs):
            im = Image.open(io.BytesIO(z.read(v["subor"])))
            im.load()
            svg_source = None
            svg_name = v.get("svg_subor")
            if svg_name:
                try:
                    svg_source = z.read(svg_name).decode("utf-8")
                except Exception:
                    svg_source = None
            svg_native = v.get("svg_native") or None
            if svg_native:
                svg_native = tuple(max(1.0, float(n)) for n in svg_native[:2])
            layers.append(Layer(
                v.get("nazov", "Vrstva %d" % (i + 1)),
                im.convert("RGBA"),
                bool(v.get("viditelna", True)),
                max(0.0, min(1.0, float(v.get("viditelnost", 1.0)))),
                svg_source=svg_source,
                svg_native=svg_native,
            ))
        size = layers[0].img.size
        for L in layers:
            if L.img.size != size:
                fixed = Image.new("RGBA", size, (0, 0, 0, 0))
                fixed.paste(L.img, (0, 0))
                L.img = fixed
        act = max(0, min(len(layers) - 1, int(meta.get("aktivna", len(layers) - 1))))
        return layers, act

def load_any_layers(path):
    """Načíta .crn (s vrstvami) alebo bežný obrázok (ako jedna vrstva)."""
    if path.lower().endswith(".crn"):
        return load_crn(path)
    if path.lower().endswith(RAW_EXTS):                      # pred Pillow: z RAW by načítal iba malý náhľad
        return [Layer("Pozadie", load_raw(path))], 0
    with Image.open(path) as im:                             # GIF / TIFF: prvá snímka, ICO: najväčšia veľkosť
        im.load()
        if im.mode == "I" or im.mode.startswith("I;16"):     # 16-bitové odtiene sivej (PNG, TIFF)
            im = im.convert("I").point(lambda v: v * (1 / 256.0)).convert("L")
        rgba = im.convert("RGBA")                            # priehľadnosť sa zachová
    return [Layer("Pozadie", rgba)], 0

def safe_filename(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name or "").strip().rstrip(". ")
    if not name:
        return ""
    if name.split(".")[0].upper() in _RESERVED:
        name = "_" + name
    return name[:80]

def unique_path(folder, base, ext):
    p = os.path.join(folder, base + ext)
    n = 2
    while os.path.exists(p):
        p = os.path.join(folder, "%s (%d)%s" % (base, n, ext))
        n += 1
    return p

AUTOSAVE_MS = 60_000


def _display_document_name(name):
    if name in ("Nová kresba", "Moja kresba", "Obnovená kresba"):
        return translate(name)
    prefix = "Šablóna – "
    if name.startswith(prefix):                  # preloží sa aj názov samotnej šablóny
        return translate("Šablóna – %s") % translate(name[len(prefix):])
    return name


def _flat_on_white(img):
    """RGBA obrázok vyrovnaný na bielom podklade (RGB)."""
    out = Image.new("RGB", img.size, (255, 255, 255))
    out.paste(img, mask=img.getchannel("A"))
    return out


def _save_gif(img, path):
    """GIF: najviac 256 farieb a priehľadnosť iba áno / nie."""
    if not has_transparency(img):
        img.convert("RGB").quantize(256).save(path, "GIF")
        return
    out = _flat_on_white(img).quantize(255)
    palette = out.getpalette()
    out.putpalette((palette + [0] * 768)[:768])
    out.paste(255, mask=img.getchannel("A").point(lambda a: 255 if a < 128 else 0))
    out.save(path, "GIF", transparency=255, optimize=False)


def _save_ico(img, path):
    """ICO: štvorec najviac 256 px, v súbore sú aj menšie veľkosti."""
    if max(img.size) > 256:
        img = img.copy()
        img.thumbnail((256, 256), LANCZOS)
    side = max(img.size)
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    square.paste(img, ((side - img.width) // 2, (side - img.height) // 2))
    sizes = [(s, s) for s in (16, 24, 32, 48, 64, 128) if s < side] + [(side, side)]
    square.save(path, "ICO", sizes=sizes)


def recovery_path():
    return os.path.join(settings_file()[0], "obnova.crn")


def desktop_dir():
    """Pracovná plocha aktuálneho používateľa – aj pri slovenskom Windowse a OneDrive."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            class GUID(ctypes.Structure):
                _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                            ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]
            fid = GUID(0xB4BFCC3A, 0xDB2C, 0x424C,
                       (ctypes.c_ubyte * 8)(0xB0, 0x29, 0x7F, 0xE9, 0x9A, 0x87, 0xC6, 0x41))
            ptr = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(fid), 0, None, ctypes.byref(ptr)) == 0:
                p = ptr.value
                ctypes.windll.ole32.CoTaskMemFree(ptr)
                if p and os.path.isdir(p):
                    return p
        except Exception:
            pass
    home = os.path.expanduser("~")
    for cand in (os.path.join(home, "Desktop"),
                 os.path.join(os.environ.get("OneDrive", home), "Desktop"),
                 os.path.join(home, "Pracovná plocha"),
                 os.path.join(home, "Plocha")):
        if os.path.isdir(cand):
            return cand
    return home

class FileManagerMixin:
    SAVE_TYPES = ((".png", "Obrázok PNG", "*.png"), (".jpg", "Obrázok JPG", "*.jpg *.jpeg"),
                  (".webp", "Obrázok WEBP", "*.webp"), (".gif", "Obrázok GIF", "*.gif"),
                  (".bmp", "Bitmapa", "*.bmp"), (".tif", "Obrázok TIFF", "*.tif *.tiff"),
                  (".ico", "Ikona ICO", "*.ico"), (".tga", "Obrázok TGA", "*.tga"),
                  (".pdf", "Dokument PDF", "*.pdf")) \
        + (((".avif", "Obrázok AVIF", "*.avif"),) if HAS_AVIF else ()) \
        + ((".crn", "Projekt Crayon (.crn)", "*.crn"),)
    EXT_ALIASES = {".jpeg": ".jpg", ".tiff": ".tif"}
    NO_ALPHA_EXTS = (".jpg", ".jpeg", ".bmp", ".pdf")        # formáty bez priehľadnosti

    # ---------- nedávne projekty ----------
    def get_recent_projects(self):
        items = self.settings.get("nedavne_projekty", [])
        out, seen = [], set()
        if isinstance(items, list):
            for p in items:
                if isinstance(p, str) and p and _norm_path(p) not in seen:
                    seen.add(_norm_path(p))
                    out.append(p)
        return out[:RECENT_MAX]

    def add_recent_project(self, path):
        path = os.path.abspath(path)
        cur = self.get_recent_projects()
        if cur and _norm_path(cur[0]) == _norm_path(path) and self.settings.get("nedavne_projekty") == cur:
            return
        items = [p for p in cur if _norm_path(p) != _norm_path(path)]
        items.insert(0, path)
        self.settings["nedavne_projekty"] = items[:RECENT_MAX]
        save_settings(self.settings)

    def remove_recent_project(self, path):
        key = _norm_path(path)
        self.settings["nedavne_projekty"] = [p for p in self.get_recent_projects() if _norm_path(p) != key]
        save_settings(self.settings)

    def clear_recent_projects(self):
        self.settings["nedavne_projekty"] = []
        save_settings(self.settings)

    def open_recent_project(self, path):
        if not self.confirm_discard():
            return
        if not os.path.isfile(path):
            self.remove_recent_project(path)
            show_message(self, "Súbor sa nenašiel",
                         translate("„%s“ sa nenašiel a odstránil sa zo zoznamu nedávnych projektov.")
                         % os.path.basename(path))
            return
        self.load_path(path)

    def recent_menu_items(self):
        """Položky menu Súbor pre nedávne projekty (začínajú oddeľovačom)."""
        items = [("sep",)]
        recent = self.get_recent_projects()
        if not recent:
            items.append(("cmd", "Žiadne nedávne projekty", "", lambda: None, False, None))
            return items
        for i, p in enumerate(recent, 1):
            name = os.path.basename(p)
            if len(name) > 40:
                name = name[:37] + "…"
            items.append(("cmd", "%d  %s" % (i, name), "", lambda q=p: self.open_recent_project(q), True, None))
        items.append(("cmd", "Vymazať zoznam nedávnych", "", self.clear_recent_projects, True, None))
        return items

    # ---------- automatické ukladanie ----------
    def init_autosave(self):
        self.autosave_on = bool(self.settings.get("autosave", True))
        self._autosave_job = self.after(AUTOSAVE_MS, self._autosave_tick)
        self.after(1500, self._offer_recovery)

    def toggle_autosave(self):
        self.autosave_on = not self.autosave_on
        self.settings["autosave"] = self.autosave_on
        save_settings(self.settings)
        self.toast("Automatické ukladanie zapnuté" if self.autosave_on else "Automatické ukladanie vypnuté")

    def _autosave_tick(self):
        delay = AUTOSAVE_MS
        if self.autosave_on and self.dirty:
            if self.stroke or self.pdrag or self.pend:
                delay = 5000                      # rozpracovaný ťah / tvar / výber: skúsi sa o chvíľu
            else:
                self._autosave_now()
        self._autosave_job = self.after(delay, self._autosave_tick)

    def _autosave_now(self):
        try:
            if self.path:
                self.write_file(self.path)
                self.set_dirty(False)
            else:                                 # kresba bez súboru: uloží sa záloha na obnovenie
                os.makedirs(settings_file()[0], exist_ok=True)
                save_crn(self.layers, self.active, recovery_path())
            self.toast("Automaticky uložené", 1400)
        except Exception:
            pass

    def _clear_recovery(self):
        try:
            os.remove(recovery_path())
        except OSError:
            pass

    def _offer_recovery(self):
        p = recovery_path()
        if not os.path.isfile(p):
            return
        if ask_confirm(self, "Našla sa automaticky uložená kresba",
                       "Pochádza z predchádzajúceho spustenia. Chceš ju obnoviť?",
                       yes="Obnoviť kresbu", no="Zahodiť", cancelable=False):
            try:
                layers, act = load_crn(p)
            except Exception as ex:
                show_message(self, "Zálohu sa nepodarilo otvoriť.", str(ex))
                return
            self.reset_document(layers, None, "Obnovená kresba", active=act)
            self.set_dirty(True)
        self._clear_recovery()

    def set_dirty(self, value):
        self.dirty = value
        self.update_title()

    def update_status(self):
        if not hasattr(self, "status_size"):
            return
        W, H = self.doc_size
        self.status_size.configure(text="%d × %d px" % (W, H))
        self.status_zoom.configure(text="%d %%" % int(round(self.scale * 100)))
        try:
            self.zoom_slider.set(self.zoom_t(self.scale))
        except Exception:
            pass
        self.doc_label.configure(text=_display_document_name(self.name) + ("  •" if self.dirty else ""))

    def update_title(self):
        self.title("%s – %s%s" % (APP_NAME, _display_document_name(self.name), " *" if self.dirty else ""))
        self.update_status()

    def confirm_discard(self):
        """True = môže sa pokračovať (uložené alebo zahodené)."""
        self.commit_pending()
        if not self.dirty:
            return True
        dlg = AskSaveDialog(self, _display_document_name(self.name))
        self.wait_window(dlg)
        if dlg.result == "save":
            return self.save()
        return dlg.result == "discard"

    def reset_document(self, layers, path, name, active=None):
        self.pend = None
        self.pdrag = None
        self.clear_pending_items()
        self.update_options_bar()
        self.layers = layers
        self.active = len(layers) - 1 if active is None else max(0, min(active, len(layers) - 1))
        self.path = path
        self.name = name
        self.layer_counter = len(layers)
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.dirty = False
        self.update_title()
        self.fit = True
        self.layout_view()
        self.redraw()
        self.rebuild_layers_ui()

    def new_drawing(self):
        if not self.confirm_discard():
            return
        self.reset_document([blank_layer("Pozadie", self.doc_size, white=True)], None, "Nová kresba")

    def _start_dir(self):
        for cand in (os.path.dirname(self.path) if self.path else None, self.settings.get("posledny_priecinok")):
            if cand and os.path.isdir(cand):
                return cand
        return desktop_dir()

    def open_file(self):
        if not self.confirm_discard():
            return
        p = filedialog.askopenfilename(
            parent=self, title="Otvoriť", initialdir=self._start_dir(),
            filetypes=[("Projekty a obrázky",
                        " ".join("*" + e for e in (".crn", ".svg") + IMAGE_EXTS + RAW_EXTS)),
                       ("Fotky RAW", " ".join("*" + e for e in RAW_EXTS)),
                       ("Projekt Crayon (.crn)", "*.crn"),
                       ("Obrázok PNG", "*.png"),
                       ("Obrázok JPG", "*.jpg *.jpeg"),
                       ("Obrázok WEBP", "*.webp"),
                       ("Obrázok GIF", "*.gif"),
                       ("Bitmapa", "*.bmp"),
                       ("Obrázok TIFF", "*.tif *.tiff"),
                       ("Ikona ICO", "*.ico"),
                       ("Obrázok TGA", "*.tga")]
                      + ([("Obrázok AVIF", "*.avif")] if HAS_AVIF else [])
                      + [("Vektorový obrázok SVG", "*.svg"),
                         ("Všetky súbory", "*.*")])
        if not p:
            return
        self.settings["posledny_priecinok"] = os.path.dirname(p)
        save_settings(self.settings)
        self.load_path(p)

    def _load_svg(self, p):
        """SVG: počiatočné rozlíšenie plátna, vektor zostáva zdrojom pre ďalšie priblíženie."""
        try:
            native = svg_info(p)
            svg_source = read_svg_source(p)
        except SvgError as ex:
            show_message(self, "SVG sa nepodarilo otvoriť.", translate(str(ex)))
            return
        dlg = SvgDialog(self, native, os.path.basename(p))
        self.wait_window(dlg)
        if not dlg.result:
            return
        w, h, white = dlg.result
        try:
            self.configure(cursor="watch")
            self.update_idletasks()
            img = self.run_busy(lambda: render_svg(p, w, h), "Vykresľujem SVG…")
        except SvgError as ex:
            show_message(self, "SVG sa nepodarilo otvoriť.", translate(str(ex)))
            return
        finally:
            self.configure(cursor="")
        if white:
            layers = [
                blank_layer("Pozadie", img.size, white=True),
                Layer("SVG", img, svg_source=svg_source, svg_native=(w, h), svg_path=p),
            ]
        else:
            layers = [Layer("SVG", img, svg_source=svg_source, svg_native=(w, h), svg_path=p)]
        self.reset_document(layers, None, os.path.splitext(os.path.basename(p))[0], active=len(layers) - 1)

    def load_path(self, p):
        if p.lower().endswith(".svg"):
            self._load_svg(p)
            return
        try:
            self.configure(cursor="watch")                   # vyvolanie RAW trvá niekoľko sekúnd
            self.update_idletasks()
            layers, act = self.run_busy(lambda: load_any_layers(p), "Otváram súbor…")
        except Exception as ex:
            self.configure(cursor="")
            show_message(self, "Tento súbor sa nepodarilo otvoriť.", str(ex))
            return
        self.configure(cursor="")
        base = os.path.splitext(os.path.basename(p))[0]
        is_crn = p.lower().endswith(".crn")       # obrázky sa pri uložení ukladajú ako nový súbor
        self.reset_document(layers, p if is_crn else None, base, active=act)
        if is_crn:
            self.add_recent_project(p)

    def write_file(self, p):
        ext = os.path.splitext(p)[1].lower()
        if ext == ".crn":
            save_crn(self.layers, self.active, p)
        elif ext in (".jpg", ".jpeg"):
            compose_layers(self.layers).save(p, "JPEG", quality=95, subsampling=0)
        elif ext == ".bmp":
            compose_layers(self.layers).save(p, "BMP")
        elif ext == ".pdf":
            compose_layers(self.layers).save(p, "PDF", resolution=96.0)
        else:
            comp = compose_layers(self.layers, transparent=True)
            img = comp if has_transparency(comp) else comp.convert("RGB")
            if ext == ".png":
                img.save(p, "PNG")
            elif ext == ".webp":
                img.save(p, "WEBP", lossless=True)
            elif ext in (".tif", ".tiff"):
                img.save(p, "TIFF", compression="tiff_adobe_deflate")
            elif ext == ".tga":
                img.save(p, "TGA")
            elif ext == ".avif":
                img.save(p, "AVIF", quality=90)
            elif ext == ".gif":
                _save_gif(comp, p)
            elif ext == ".ico":
                _save_ico(comp, p)
            else:
                raise ValueError(translate("Nepodporovaný formát súboru: %s") % ext)

    def confirm_flatten(self, ext, path):
        """Viac vrstiev a formát bez vrstiev: upozorní, že sa vrstvy spoja a už sa nedajú upravovať."""
        if ext == ".crn" or len(self.layers) < 2:
            return True
        key = _norm_path(path)
        confirmed = self.__dict__.setdefault("_flat_ok", set())
        if key in confirmed:
            return True
        label = {".jpeg": "JPG", ".tif": "TIFF"}.get(ext, ext.lstrip(".").upper())
        if not ask_confirm(
                self, "Spojiť vrstvy pri ukladaní?",
                translate("Formát %s spojí všetky vrstvy do jednej, takže ich už nebudeš môcť samostatne "
                          "upravovať.\n\nAk ich chceš zachovať, ulož kresbu ako projekt Crayon (.crn).") % label,
                yes="Uložiť aj tak", no="Zrušiť"):
            return False
        confirmed.add(key)
        return True

    def save(self):
        self.commit_pending()
        if self.path:
            if not self.confirm_flatten(os.path.splitext(self.path)[1].lower(), self.path):
                return False
            try:
                self.run_busy(lambda: self.write_file(self.path), "Ukladám…")
            except Exception as ex:
                show_message(self, "Kresbu sa nepodarilo uložiť.", str(ex))
                return False
            self.set_dirty(False)
            self._clear_recovery()
            self.toast("Uložené ✓")
            return True
        return self.save_as()

    def save_as(self):
        """Klasický dialóg Windows „Uložiť ako“. Vráti True, ak sa uložilo."""
        if self.stroke:
            return False
        self.commit_pending()
        ext0 = self.settings.get("format", ".png")
        if ext0 not in [t[0] for t in self.SAVE_TYPES]:
            ext0 = ".png"
        types = sorted(self.SAVE_TYPES, key=lambda t: t[0] != ext0)          # posledný formát je predvolený
        nm = "" if (self.name == "Nová kresba" or self.name.startswith("Šablóna")) else self.name
        chosen = tk.StringVar(value=translate(types[0][1]))
        p = filedialog.asksaveasfilename(
            parent=self, title="Uložiť ako", initialdir=self._start_dir(), initialfile=safe_filename(nm),
            filetypes=[(lab, pat) for _e, lab, pat in types], typevariable=chosen)
        if not p:
            return False
        p = os.path.normpath(p)
        ext = os.path.splitext(p)[1].lower()
        if self.EXT_ALIASES.get(ext, ext) not in [t[0] for t in self.SAVE_TYPES]:
            # názov bez (známej) prípony: použije sa formát vybraný v zozname typov súborov
            by_label = {translate(lab): e for e, lab, _pat in types}
            ext = by_label.get(chosen.get(), types[0][0])
            p += ext
            if os.path.exists(p) and not self._confirm_replace(p):
                return False
        if not self.confirm_flatten(ext, p):
            return False
        alpha_loss = ext in self.NO_ALPHA_EXTS and has_transparency(compose_layers(self.layers, transparent=True))
        try:
            self.run_busy(lambda: self.write_file(p), "Ukladám…")
        except Exception as ex:
            show_message(self, "Kresbu sa nepodarilo uložiť.", str(ex))
            return False
        self.path = p
        self.name = os.path.splitext(os.path.basename(p))[0]
        self.set_dirty(False)
        self._clear_recovery()
        self.settings["format"] = self.EXT_ALIASES.get(ext, ext)
        self.settings["posledny_priecinok"] = os.path.dirname(p)
        save_settings(self.settings)
        if ext == ".crn":
            self.add_recent_project(p)
        self.toast("Tento formát nepodporuje priehľadnosť – priehľadné miesta sú biele" if alpha_loss
                   else "Uložené: %s" % os.path.basename(p), 3200 if alpha_loss else 2400)
        return True

    def _confirm_replace(self, path):
        return ask_confirm(self, "Súbor už existuje",
                           translate("„%s“ už existuje. Chceš ho nahradiť?") % os.path.basename(path),
                           yes="Nahradiť", no="Zrušiť")

    def on_close(self):
        if self._busy_modal:
            return
        if self.confirm_discard():
            self._clear_recovery()
            self.destroy()

__all__ = [
    "save_crn", "load_crn", "load_any_layers", "safe_filename",
    "unique_path", "desktop_dir", "FileManagerMixin",
]
