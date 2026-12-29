# -*- coding: utf-8 -*-
"""Korekcie obrázka (expozícia, kontrast, sýtosť, pomer RGB, ...) pre Crayon 1.9.

AdjustMixin pridáva záložku Korekcie. Posuvníky ukazujú živý náhľad na aktívnej vrstve;
výsledok sa potvrdí tlačidlom Použiť. Ak je zapnuté automatické použitie, potvrdí sa aj sám pri odchode
zo záložky alebo pri ďalšej akcii (kreslenie, zmena vrstvy, uloženie...). Ak je vypnuté, náhľad sa vtedy
iba skryje a posuvníky si hodnoty pamätajú. Späť (Ctrl+Z) počas náhľadu ho zahodí.
"""

import tkinter as tk

import customtkinter as ctk
from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps, ImageStat

from config import ACCENT, ACCENT_HOVER, ACCENT_TEXT, BILINEAR, BTN_BORDER, BTN_HOVER, F, NEAREST, PANEL, TEXT, TEXT_SOFT, TKF
from config import save_settings
from dialogs import FIELD_BG, Tooltip
from localization import translate

# (nadpis, [(kľúč, popisok, min, max)])
ADJ_GROUPS = [
    ("Tón", [("exposure", "Expozícia", -100, 100), ("contrast", "Kontrast", -100, 100),
             ("highlights", "Svetlá", -100, 100), ("shadows", "Tiene", -100, 100)]),
    ("Farba", [("saturation", "Sýtosť", -100, 100), ("hue", "Odtieň", -180, 180),
               ("temp", "Teplota", -100, 100)]),
    ("Pomer RGB", [("red", "Červená", -100, 100), ("green", "Zelená", -100, 100),
                   ("blue", "Modrá", -100, 100)]),
    ("Detail", [("sharp", "Ostrosť", 0, 100), ("blur", "Rozmazanie (px)", 0, 50),
                ("mosaic", "Veľkosť mozaiky (px)", 0, 100)]),
]
ADJ_KEYS = [k for _t, items in ADJ_GROUPS for k, *_r in items]
ADJ_TOOLTIPS = {
    "blur": "Sila rozmazania v pixeloch; úprava sa zobrazuje v živom náhľade.",
    "mosaic": "Veľkosť štvorcových buniek mozaiky v pixeloch; úprava sa zobrazuje v živom náhľade.",
}


def is_default(p):
    return not any(p.get(k) for k in ADJ_KEYS)


def shadows_highlights(rgb, alpha, shadows, highlights):
    """Zosvetlí / stmaví tiene a svetlá. Maska je rozmazaný jas, aby ostal zachovaný miestny kontrast."""
    lum = rgb.convert("L")
    mean = ImageStat.Stat(lum, mask=alpha).mean if alpha.getbbox() else [128]
    base = Image.new("L", rgb.size, int(mean[0]))         # priehľadné miesta nesmú ovplyvniť okraje
    base.paste(lum, mask=alpha)
    base = base.filter(ImageFilter.GaussianBlur(max(2.0, min(rgb.size) / 80.0)))
    delta = [0.8 * (shadows * (1 - v / 255.0) ** 2 + highlights * (v / 255.0) ** 2) for v in range(256)]
    up = base.point([min(255, max(0, int(round(d)))) for d in delta])
    down = base.point([min(255, max(0, int(round(-d)))) for d in delta])
    rgb = ImageChops.add(rgb, Image.merge("RGB", (up, up, up)))
    return ImageChops.subtract(rgb, Image.merge("RGB", (down, down, down)))


def adjust_image(img, p):
    """Vráti upravenú kópiu RGBA obrázka (priehľadnosť sa zachová)."""
    img = img.convert("RGBA")
    alpha = img.getchannel("A")
    rgb = img.convert("RGB")
    if any(p[k] for k in ("exposure", "contrast", "temp", "red", "green", "blue")):
        ev = 2.0 ** (p["exposure"] / 50.0)
        f = 1.0 + p["contrast"] / 100.0
        t = p["temp"] / 250.0
        gains = ((1.0 + p["red"] / 200.0) * (1.0 + t),
                 1.0 + p["green"] / 200.0,
                 (1.0 + p["blue"] / 200.0) * (1.0 - t))
        lut = []
        for g in gains:
            for v in range(256):
                x = (v * ev * g - 128.0) * f + 128.0
                lut.append(0 if x < 0 else (255 if x > 255 else int(x + 0.5)))
        rgb = rgb.point(lut)
    if p["shadows"] or p["highlights"]:
        rgb = shadows_highlights(rgb, alpha, p["shadows"], p["highlights"])
    if p["saturation"]:
        rgb = ImageEnhance.Color(rgb).enhance(max(0.0, 1.0 + p["saturation"] / 100.0))
    if p["hue"]:
        h, s, v = rgb.convert("HSV").split()
        shift = int(round(p["hue"] * 256 / 360.0))
        h = h.point([(i + shift) % 256 for i in range(256)])
        rgb = Image.merge("HSV", (h, s, v)).convert("RGB")
    if p["sharp"] > 0:
        rgb = rgb.filter(ImageFilter.UnsharpMask(radius=2, percent=int(p["sharp"] * 2), threshold=2))
    if p["blur"] > 0:
        rgb = rgb.filter(ImageFilter.GaussianBlur(radius=p["blur"]))
    if p["mosaic"] > 1:
        block = p["mosaic"]
        width, height = rgb.size
        small_size = (max(1, (width + block - 1) // block),
                      max(1, (height + block - 1) // block))
        rgb = rgb.resize(small_size, BILINEAR).resize((width, height), NEAREST)
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    return out


def quick_op(img, kind):
    img = img.convert("RGBA")
    alpha = img.getchannel("A")
    rgb = img.convert("RGB")
    if kind == "gray":
        rgb = ImageOps.grayscale(rgb).convert("RGB")
    elif kind == "invert":
        rgb = ImageOps.invert(rgb)
    else:
        rgb = ImageOps.autocontrast(rgb, cutoff=1)
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    return out


class AdjustMixin:
    adj = None            # {"layer": vrstva, "base": pôvodný obrázok}, kým trvá náhľad
    _adj_job = None
    _hist_job = None
    hist_canvas = None
    HIST_W = 262

    # ---------- graf pomeru RGB ----------
    def hist_refresh(self):
        if self.hist_canvas is not None and self.cur_tab == "adjust" and self._hist_job is None:
            self._hist_job = self.after(120, self._hist_draw)

    def _hist_draw(self):
        self._hist_job = None
        c = self.hist_canvas
        k = c._k
        c.configure(bg=self.c(PANEL))
        c.delete("all")
        img = self.layer.img
        scale = min(1.0, 256.0 / max(img.size))
        small = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), NEAREST)
        alpha = small.getchannel("A")
        means = None
        if alpha.getbbox():
            means = ImageStat.Stat(small.convert("RGB"), mask=alpha).mean
        total = sum(means) if means else 0
        for i, (name, color) in enumerate((("R", "#e5484d"), ("G", "#30a46c"), ("B", "#3b82f6"))):
            y = (6 + i * 22) * k
            share = means[i] / total if total else 0.0
            x0, x1 = 16 * k, (self.HIST_W - 52) * k
            c.create_text(4 * k, y + 7 * k, text=name, anchor="w", fill=self.c(TEXT), font=TKF(10))
            c.create_rectangle(x0, y, x1, y + 14 * k, fill=self.c(BTN_BORDER), outline="")
            c.create_rectangle(x0, y, x0 + (x1 - x0) * share, y + 14 * k, fill=color, outline="")
            c.create_text(self.HIST_W * k, y + 7 * k, anchor="e", fill=self.c(TEXT), font=TKF(10),
                          text="%.1f %%" % (share * 100) if total else "–")

    def redraw(self, keep_comp=False):
        super().redraw(keep_comp)
        if not keep_comp:
            self.hist_refresh()

    def refresh_layer_styles(self):
        super().refresh_layer_styles()
        self.hist_refresh()

    # ---------- panel ----------
    def _build_adjust_tab(self, tab):
        self.adj_ctrl = {}
        self.adj_range = {}
        sc = ctk.CTkScrollableFrame(tab, corner_radius=0, fg_color="transparent")
        sc.pack(fill="both", expand=True)
        sc.grid_columnconfigure(0, weight=1)
        r = 0
        ctk.CTkLabel(sc, text="Korekcie sa použijú na aktívnu vrstvu.", text_color=TEXT_SOFT, font=F(12),
                     wraplength=262, justify="left", anchor="w").grid(row=r, column=0, sticky="w", padx=12,
                                                                      pady=(12, 0))
        r += 1
        for title, items in ADJ_GROUPS:
            ctk.CTkLabel(sc, text=title, text_color=TEXT, font=F(13, True), anchor="w").grid(
                row=r, column=0, sticky="w", padx=12, pady=(14, 0))
            r += 1
            if title == "Pomer RGB":
                ctk.CTkLabel(sc, text="Aktuálny pomer RGB", text_color=TEXT_SOFT, font=F(12), anchor="w").grid(
                    row=r, column=0, sticky="w", padx=12, pady=(4, 0))
                r += 1
                k = ctk.ScalingTracker.get_widget_scaling(self)
                self.hist_canvas = tk.Canvas(sc, width=int(self.HIST_W * k), height=int(70 * k),
                                             highlightthickness=0, bd=0)
                self.hist_canvas._k = k
                self.hist_canvas.grid(row=r, column=0, sticky="w", padx=int(12 * k))
                r += 1
            for key, label, lo, hi in items:
                row = ctk.CTkFrame(sc, fg_color="transparent")
                row.grid(row=r, column=0, sticky="ew", padx=12, pady=(6, 0))
                r += 1
                row.grid_columnconfigure(0, weight=1)
                ctk.CTkLabel(row, text=label, text_color=TEXT_SOFT, font=F(12), anchor="w").grid(
                    row=0, column=0, sticky="w")
                val = tk.StringVar(value="0")
                ent = ctk.CTkEntry(row, textvariable=val, width=56, height=26, corner_radius=4, font=F(12, True),
                                   justify="center", fg_color=FIELD_BG, border_width=1, border_color=BTN_BORDER,
                                   text_color=TEXT)
                ent.grid(row=0, column=1)
                for seq in ("<Return>", "<KP_Enter>"):
                    ent.bind(seq, lambda e, k=key: self._adj_entry(k, True))
                ent.bind("<FocusOut>", lambda e, k=key: self._adj_entry(k))
                sl = ctk.CTkSlider(row, from_=lo, to=hi, number_of_steps=hi - lo, height=16,
                                   button_color=ACCENT, button_hover_color=ACCENT_HOVER, progress_color=ACCENT,
                                   command=lambda v, k=key: self._adj_changed(k, v))
                sl.set(0)
                sl.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 0))
                if key in ADJ_TOOLTIPS:
                    Tooltip(sl, lambda k=key: translate(ADJ_TOOLTIPS[k]))
                self.adj_ctrl[key] = (sl, val)
                self.adj_range[key] = (lo, hi)
                for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):      # koliesko posúva panel, nie posuvník
                    for w in (sl, sl._canvas):
                        try:
                            tk.Misc.unbind(w, seq)
                        except Exception:
                            pass
                    sl._canvas.bind(seq, lambda e, s=sc: self._adj_wheel(s, e))
        self.adj_auto = tk.BooleanVar(value=bool(self.settings.get("korekcie_auto", True)))
        auto = ctk.CTkCheckBox(sc, text="Použiť automaticky", variable=self.adj_auto, command=self._adj_auto_changed,
                               text_color=TEXT, font=F(12), checkbox_width=18, checkbox_height=18, corner_radius=3,
                               fg_color=ACCENT, hover_color=ACCENT_HOVER, border_width=2)
        auto.grid(row=r, column=0, sticky="w", padx=12, pady=(16, 0))
        Tooltip(auto, lambda: translate(
            "Zapnuté: korekcie sa použijú pri odchode zo záložky alebo pri ďalšej akcii. "
            "Vypnuté: použijú sa iba tlačidlom Použiť."))
        r += 1
        brow = ctk.CTkFrame(sc, fg_color="transparent")
        brow.grid(row=r, column=0, sticky="ew", padx=12, pady=(10, 0))
        r += 1
        brow.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(brow, text="Použiť", height=32, corner_radius=4, font=F(13, True), fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, text_color=ACCENT_TEXT, command=self.adj_apply).grid(
            row=0, column=0, sticky="ew", padx=(0, 4))
        ctk.CTkButton(brow, text="Obnoviť", height=32, corner_radius=4, font=F(13, True), fg_color=BTN_HOVER,
                      hover_color=BTN_BORDER, text_color=TEXT, command=self.adj_reset).grid(
            row=0, column=1, sticky="ew", padx=(4, 0))
        ctk.CTkLabel(sc, text="Rýchle úpravy", text_color=TEXT, font=F(13, True), anchor="w").grid(
            row=r, column=0, sticky="w", padx=12, pady=(18, 0))
        r += 1
        qrow = ctk.CTkFrame(sc, fg_color="transparent")
        qrow.grid(row=r, column=0, sticky="ew", padx=12, pady=(6, 0))
        r += 1
        qrow.grid_columnconfigure((0, 1), weight=1)
        for col, (text, kind) in enumerate((("Čiernobiele", "gray"), ("Negatív", "invert"))):
            ctk.CTkButton(qrow, text=text, height=30, corner_radius=4, font=F(12), fg_color=BTN_HOVER,
                          hover_color=BTN_BORDER, text_color=TEXT, command=lambda k=kind: self.adj_quick(k)).grid(
                row=0, column=col, sticky="ew", padx=(0, 4) if col == 0 else (4, 0))
        ctk.CTkButton(qrow, text="Automatický kontrast", height=30, corner_radius=4, font=F(12),
                      fg_color=BTN_HOVER, hover_color=BTN_BORDER, text_color=TEXT,
                      command=lambda: self.adj_quick("auto")).grid(row=1, column=0, columnspan=2, sticky="ew",
                                                                   pady=(6, 0))
        self.adj_msg = ctk.CTkLabel(sc, text="", text_color=TEXT_SOFT, font=F(12), wraplength=262,
                                    justify="left", anchor="w")
        self.adj_msg.grid(row=r, column=0, sticky="w", padx=12, pady=(10, 12))

    # ---------- náhľad ----------
    def adj_params(self):
        return {k: int(round(sl.get())) for k, (sl, _v) in self.adj_ctrl.items()}

    def _adj_zero_all(self):
        for sl, val in self.adj_ctrl.values():
            sl.set(0)
            val.set("0")

    def _adj_changed(self, key, value):
        v = int(round(value))
        self.adj_ctrl[key][1].set(("%+d" % v) if v else "0")
        if self._adj_job is None:
            self._adj_job = self.after(40, self._adj_preview)

    def _adj_wheel(self, panel, e):
        d = self._wheel_delta(e)
        if d:
            self._scroll_panel(panel, d)
        return "break"

    def _adj_entry(self, key, enter=False):
        sl, var = self.adj_ctrl[key]
        lo, hi = self.adj_range[key]
        cur = int(round(sl.get()))
        try:
            v = int(round(float(var.get().strip().replace(",", "."))))
        except ValueError:
            v = cur
        v = max(lo, min(hi, v))
        if v != cur:
            sl.set(v)
            self._adj_changed(key, v)
        else:
            var.set(("%+d" % v) if v else "0")
        if enter:
            self.canvas.focus_set()
            return "break"                  # Enter iba potvrdí číslo, nesmie spustiť Použiť

    def _adj_start(self):
        if self.stroke or self.pdrag:
            self._adj_zero_all()
            return False
        super().commit_pending()
        layer = self.layer
        if layer.img.getchannel("A").getbbox() is None:
            self.adj_msg.configure(text="Aktívna vrstva je prázdna – nie je čo upravovať.")
            if self.adj_auto.get():
                self._adj_zero_all()
            return False
        self.adj_msg.configure(text="")
        self.ensure_active_visible()
        self.adj = {"layer": layer, "base": layer.img}
        return True

    def _adj_preview(self):
        self._adj_job = None
        p = self.adj_params()
        if self.adj is None:
            if is_default(p) or not self._adj_start():
                return
        layer = self.adj["layer"]
        if layer not in self.layers:
            self.adj = None
            self._adj_zero_all()
            return
        layer.img = self.adj["base"] if is_default(p) else adjust_image(self.adj["base"], p)
        self.redraw()
        self.update_thumb(layer)

    def _adj_suspend(self):
        """Skryje náhľad bez použitia; hodnoty posuvníkov ostanú."""
        if self._adj_job is not None:
            self.after_cancel(self._adj_job)
            self._adj_job = None
        a, self.adj = self.adj, None
        if a is not None and a["layer"] in self.layers:
            a["layer"].img = a["base"]
            self.update_thumb(a["layer"])
            self.redraw()

    def _adj_restore(self):
        """Znova zobrazí náhľad zapamätaných hodnôt (ak na plátne nič nie je rozpracované)."""
        if self.adj is None and not (self.stroke or self.pdrag or self.pend) and not is_default(self.adj_params()):
            self._adj_preview()

    def adj_tab_changed(self, old, new):
        if old == "adjust" and new != "adjust":
            if self.adj is not None or self._adj_job is not None:
                self.adj_commit()                   # použije, alebo iba skryje (podľa zaškrtnutia)
        elif new == "adjust" and old != "adjust" and not self.adj_auto.get():
            self._adj_restore()

    def _adj_auto_changed(self):
        self.settings["korekcie_auto"] = bool(self.adj_auto.get())
        save_settings(self.settings)
        if self.adj_auto.get():
            self._adj_restore()

    def adj_commit(self, force=False):
        """Potvrdí náhľad do histórie. Vráti True, ak sa niečo použilo.

        force = tlačidlo Použiť; inak sa pri vypnutom automatickom použití náhľad iba skryje."""
        if not (force or self.adj_auto.get()):
            self._adj_suspend()
            return False
        if self._adj_job is not None:
            self.after_cancel(self._adj_job)
            self._adj_job = None
            self._adj_preview()
        a, self.adj = self.adj, None
        if a is None or a["layer"] not in self.layers:
            if self.adj_auto.get():
                self._adj_zero_all()
            return False
        p = self.adj_params()
        self._adj_zero_all()
        layer = a["layer"]
        if is_default(p):
            layer.img = a["base"]
            self.redraw()
            return False
        self.push_entry({"t": "px", "layer": layer, "box": (0, 0) + layer.img.size, "img": a["base"]})
        self.update_thumb(layer)
        self.redraw()
        return True

    def adj_reset(self):
        if self._adj_job is not None:
            self.after_cancel(self._adj_job)
            self._adj_job = None
        a, self.adj = self.adj, None
        self._adj_zero_all()
        self.adj_msg.configure(text="")
        if a is not None and a["layer"] in self.layers:
            a["layer"].img = a["base"]
            self.update_thumb(a["layer"])
            self.redraw()

    def adj_apply(self):
        if self._adj_job is None:
            self._adj_restore()                     # náhľad mohol byť skrytý inou akciou
        if self.adj_commit(force=True):
            self.toast("Korekcia použitá")

    def adj_quick(self, kind):
        self.commit_pending()                       # potvrdí aj rozpracované posuvníky
        if self.stroke or self.pdrag:
            return
        layer = self.layer
        if layer.img.getchannel("A").getbbox() is None:
            self.adj_msg.configure(text="Aktívna vrstva je prázdna – nie je čo upravovať.")
            return
        self.adj_msg.configure(text="")
        self.ensure_active_visible()
        out = quick_op(layer.img, kind)
        self.push_entry({"t": "px", "layer": layer, "box": (0, 0) + layer.img.size, "img": layer.img.copy()})
        layer.img.paste(out, (0, 0))
        self.update_thumb(layer)
        self.redraw()
        self._adj_restore()                         # zapamätané posuvníky sa zobrazia nad výsledkom
        self.toast("Korekcia použitá")

    # ---------- napojenie na históriu a potvrdzovanie ----------
    def reset_document(self, *args, **kwargs):
        if self._adj_job is not None:
            self.after_cancel(self._adj_job)
            self._adj_job = None
        self.adj = None
        self._adj_zero_all()                        # nový dokument začína s vynulovanými posuvníkmi
        super().reset_document(*args, **kwargs)

    def _autosave_now(self):
        a = self.adj
        if a is None or self.adj_auto.get():
            super()._autosave_now()
            return
        layer, preview = a["layer"], a["layer"].img
        layer.img = a["base"]                       # nepoužitý náhľad sa do súboru neukladá
        try:
            super()._autosave_now()
        finally:
            layer.img = preview

    def commit_pending(self):
        if self.adj is not None or self._adj_job is not None:
            self.adj_commit()
        super().commit_pending()

    def do_undo(self):
        if self.adj is not None or self._adj_job is not None:
            self.adj_reset()
            return
        super().do_undo()

    def do_redo(self):
        if self.adj is not None or self._adj_job is not None:
            return
        super().do_redo()
