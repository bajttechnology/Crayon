# -*- coding: utf-8 -*-
"""Práca so súbormi a dokumentmi aplikácie Crayon 1.2.

Obsahuje serializáciu projektov .crn, načítanie starších projektov .pstk,
načítanie bežných obrázkov (aj SVG) a mixin s operáciami nového/otvoreného/uloženého
plátna. Trieda FileManagerMixin sa pripája ku CrayonApp v app.py.
"""

import io
import json
import os
import re
import sys
import zipfile
import tkinter as tk
from tkinter import filedialog, messagebox

from PIL import Image

from config import APP_NAME, APP_VERSION, CRN_MAGIC, CRN_VERZIA, PSTK_MAGIC, save_settings, settings_file
from graphics import Layer, blank_layer, compose_layers, has_transparency
from dialogs import AskSaveDialog
from localization import translate
from svg_import import SvgDialog, SvgError, render_svg, svg_info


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
        "vrstvy": [{"nazov": L.name, "viditelna": bool(L.visible), "viditelnost": float(L.opacity),
                    "subor": "vrstva_%d.png" % i} for i, L in enumerate(layers)],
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
    os.replace(tmp, path)

def load_crn(path):
    """Vráti (vrstvy, index aktívnej). Zvláda .crn aj staré .pstk (aj bez vrstiev)."""
    with zipfile.ZipFile(path) as z:
        meta = json.loads(z.read("meta.json").decode("utf-8"))
        if meta.get("format") not in (CRN_MAGIC, PSTK_MAGIC):
            raise ValueError("Toto nie je projekt Crayon ani kresba z Pastelky.")
        defs = meta.get("vrstvy")
        if defs:
            layers = []
            for i, v in enumerate(defs):
                im = Image.open(io.BytesIO(z.read(v["subor"])))
                im.load()
                layers.append(Layer(v.get("nazov", "Vrstva %d" % (i + 1)), im.convert("RGBA"),
                                    bool(v.get("viditelna", True)),
                                    max(0.0, min(1.0, float(v.get("viditelnost", 1.0))))))
            size = layers[0].img.size
            for L in layers:
                if L.img.size != size:
                    fixed = Image.new("RGBA", size, (0, 0, 0, 0))
                    fixed.paste(L.img, (0, 0))
                    L.img = fixed
            act = max(0, min(len(layers) - 1, int(meta.get("aktivna", len(layers) - 1))))
            return layers, act
        img = Image.open(io.BytesIO(z.read("kresba.png")))
        img.load()
    return [Layer("Pozadie", img.convert("RGB").convert("RGBA"))], 0

def load_any_layers(path):
    """Načíta .crn / .pstk (s vrstvami) alebo bežný obrázok (ako jedna vrstva)."""
    if path.lower().endswith((".crn", ".pstk")):
        return load_crn(path)
    im = Image.open(path)
    im.load()
    return [Layer("Pozadie", im.convert("RGBA"))], 0          # priehľadnosť sa zachová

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
    if name in ("Nová kresba", "Moja kresba") or name.startswith("Šablóna – "):
        return translate(name)
    return name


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
                  (".crn", "Projekt Crayon (.crn)", "*.crn"))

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
            messagebox.showwarning(APP_NAME, "Súbor „%s“ sa nenašiel a odstránil sa zo zoznamu nedávnych projektov."
                                   % os.path.basename(path), parent=self)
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
        if messagebox.askyesno(APP_NAME, "Našla sa automaticky uložená kresba z predchádzajúceho spustenia.\n\n"
                                         "Chceš ju obnoviť?", parent=self):
            try:
                layers, act = load_crn(p)
            except Exception as ex:
                messagebox.showerror(APP_NAME, "Zálohu sa nepodarilo otvoriť.\n\n%s" % ex, parent=self)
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
        dlg = AskSaveDialog(self, self.name)
        self.wait_window(dlg)
        if dlg.result == "save":
            return self.save()
        return dlg.result == "discard"

    def reset_document(self, layers, path, name, active=None):
        self.pend = None
        self.pdrag = None
        self.clear_pending_items()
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
            filetypes=[("Projekty a obrázky", "*.crn *.pstk *.png *.jpg *.jpeg *.bmp *.svg"),
                       ("Projekt Crayon (.crn)", "*.crn"),
                       ("Kresba z Pastelky (.pstk)", "*.pstk"),
                       ("Obrázok PNG", "*.png"),
                       ("Obrázok JPG", "*.jpg *.jpeg"),
                       ("Bitmapa", "*.bmp"),
                       ("Vektorový obrázok SVG", "*.svg"),
                       ("Všetky súbory", "*.*")])
        if not p:
            return
        self.settings["posledny_priecinok"] = os.path.dirname(p)
        save_settings(self.settings)
        self.load_path(p)

    def _load_svg(self, p):
        """SVG: dialóg s veľkosťou, vykreslenie do rastra (biele pozadie + vrstva SVG, alebo len priehľadná vrstva)."""
        try:
            native = svg_info(p)
        except SvgError as ex:
            messagebox.showerror(APP_NAME, str(ex), parent=self)
            return
        dlg = SvgDialog(self, native, os.path.basename(p))
        self.wait_window(dlg)
        if not dlg.result:
            return
        w, h, white = dlg.result
        try:
            self.configure(cursor="watch")
            self.update_idletasks()
            img = render_svg(p, w, h)
        except SvgError as ex:
            messagebox.showerror(APP_NAME, str(ex), parent=self)
            return
        finally:
            self.configure(cursor="")
        if white:
            layers = [blank_layer("Pozadie", img.size, white=True), Layer("SVG", img)]
        else:
            layers = [Layer("SVG", img)]
        self.reset_document(layers, None, os.path.splitext(os.path.basename(p))[0], active=len(layers) - 1)

    def load_path(self, p):
        if p.lower().endswith(".svg"):
            self._load_svg(p)
            return
        try:
            layers, act = load_any_layers(p)
        except Exception as ex:
            messagebox.showerror(APP_NAME, "Tento súbor sa nepodarilo otvoriť.\n\n%s" % ex)
            return
        base = os.path.splitext(os.path.basename(p))[0]
        is_crn = p.lower().endswith(".crn")       # staré .pstk a obrázky sa pri uložení ukladajú ako nový súbor
        self.reset_document(layers, p if is_crn else None, base, active=act)
        if is_crn:
            self.add_recent_project(p)

    def write_file(self, p):
        ext = os.path.splitext(p)[1].lower()
        if ext == ".crn":
            save_crn(self.layers, self.active, p)
        elif ext == ".png":
            comp = compose_layers(self.layers, transparent=True)
            (comp if has_transparency(comp) else comp.convert("RGB")).save(p, "PNG")
        else:
            compose_layers(self.layers).save(p, "JPEG", quality=95, subsampling=0)

    def confirm_flatten(self, ext, path):
        """Viac vrstiev a formát bez vrstiev: upozorní, že sa vrstvy spoja a už sa nedajú upravovať."""
        if ext == ".crn" or len(self.layers) < 2:
            return True
        key = _norm_path(path)
        confirmed = self.__dict__.setdefault("_flat_ok", set())
        if key in confirmed:
            return True
        label = "JPG" if ext in (".jpg", ".jpeg") else ext.lstrip(".").upper()
        if not messagebox.askyesno(
                APP_NAME, "Kresba má viac vrstiev. Formát %s ich spojí do jedného obrázka, takže ich obsah už "
                          "nebudeš môcť upravovať.\n\nUložiť aj tak? Ak chceš vrstvy zachovať, ulož kresbu ako "
                          "projekt Crayon (.crn)." % label, icon="warning", parent=self):
            return False
        confirmed.add(key)
        return True

    def save(self):
        self.commit_pending()
        if self.path:
            if not self.confirm_flatten(os.path.splitext(self.path)[1].lower(), self.path):
                return False
            try:
                self.write_file(self.path)
            except Exception as ex:
                messagebox.showerror(APP_NAME, "Kresbu sa nepodarilo uložiť.\n\n%s" % ex)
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
        if ext0 == ".pstk":
            ext0 = ".crn"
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
        if ext == ".pstk":                           # .pstk je formát Pastelky – Crayon ukladá do .crn
            p = os.path.splitext(p)[0] + ".crn"
            ext = ".crn"
            if os.path.exists(p) and not messagebox.askyesno(
                    APP_NAME, "Súbor „%s“ už existuje.\n\nChceš ho nahradiť?" % os.path.basename(p),
                    icon="warning", parent=self):
                return False
        if ext not in (".png", ".jpg", ".jpeg", ".crn"):
            # názov bez (známej) prípony: použije sa formát vybraný v zozname typov súborov
            by_label = {translate(lab): e for e, lab, _pat in types}
            ext = by_label.get(chosen.get(), types[0][0])
            p += ext
            if os.path.exists(p) and not messagebox.askyesno(
                    APP_NAME, "Súbor „%s“ už existuje.\n\nChceš ho nahradiť?" % os.path.basename(p),
                    icon="warning", parent=self):
                return False
        if not self.confirm_flatten(ext, p):
            return False
        jpg_loss = ext in (".jpg", ".jpeg") and has_transparency(compose_layers(self.layers, transparent=True))
        try:
            self.write_file(p)
        except Exception as ex:
            messagebox.showerror(APP_NAME, "Kresbu sa nepodarilo uložiť.\n\n%s" % ex, parent=self)
            return False
        self.path = p
        self.name = os.path.splitext(os.path.basename(p))[0]
        self.set_dirty(False)
        self._clear_recovery()
        self.settings["format"] = ".jpg" if ext == ".jpeg" else ext
        self.settings["posledny_priecinok"] = os.path.dirname(p)
        save_settings(self.settings)
        if ext == ".crn":
            self.add_recent_project(p)
        self.toast("JPG nepodporuje priehľadnosť – priehľadné miesta sú biele" if jpg_loss
                   else "Uložené: %s" % os.path.basename(p), 3200 if jpg_loss else 2400)
        return True

    def on_close(self):
        if self.confirm_discard():
            self._clear_recovery()
            self.destroy()

__all__ = [
    "save_crn", "load_crn", "load_any_layers", "safe_filename",
    "unique_path", "desktop_dir", "FileManagerMixin",
]
