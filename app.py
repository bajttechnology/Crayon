# -*- coding: utf-8 -*-
"""Hlavná trieda aplikácie Crayon 1.9.

Používateľské rozhranie a koordinácia nástrojov sú tu; jednotlivé oblasti
funkcionality sú rozdelené do samostatných mixinov a modulov.
Spúšťacím bodom programu je main.py.
"""

import math
import os
import queue
import random
import threading
import tkinter as tk
from tkinter import filedialog, font as tkfont

import customtkinter as ctk
from PIL import Image, ImageChops, ImageFilter

from config import (
    ACCENT, ACCENT_HOVER, ACCENT_TEXT, APP_BG, APP_NAME, BTN, BTN_BORDER,
    BTN_HOVER, BTN_SELECTED, DOT_R, F, FONT_MAIN, FREEHAND, LANCZOS, MAX_SIZE,
    PALETTE, PANEL, RING_TOOLS, SEL_DASH, SEL_DASH_W, SEL_UNDER, SEL_UNDER_W, SHAPES,
    TEXT, TEXT_SOFT, TKF, TOOL_GROUPS, TOOLS, TOOL_HINTS, TOPBAR, blend, hexc,
    install_fonts, load_settings, resolve_fonts, rgb, save_settings,
)
from graphics import (
    Layer, blank_layer, compose_layers, crayon_grain, fill_region_mask, make_mask,
    paint_on_layer, shape_points, smooth_points, star_points,
)
from icons import apply_window_icon, glyph_image, make_icon, make_size_preview, window_icon_path
from ai_engine import (
    AICancelled, AIEngine, AIError, AI_DEVICES, AI_MODELS, AI_STYLE_MODELS, STYLE_RESOLUTIONS,
    AI_UPSCALE_MODELS, UPSCALE_FACTORS, UP_MAX_PIXELS, UP_MAX_SIDE, UpscaleEngine,
    StyleEngine, ai_model_ready, ai_probe, apply_cutout, download_model, download_style_model,
    style_model_ready,
)
from dialogs import (
    AboutDialog, ColorDialog, DropMenu, Dropdown, FIELD_BG, TemplateDialog, Tooltip,
)
from templates import TEMPLATES, render_template
from adjust_tab import AdjustMixin
from busy import BusyMixin
from eraser import EraseMixin
from canvas_view import CanvasViewMixin
from clipboard import ClipboardMixin
from file_manager import FileManagerMixin
from layers import LayerMixin
from selection import SelectionMixin
from text_tool import TextMixin
from localization import (
    LANGUAGE_EN, LANGUAGE_SK, current_language, install_localization, set_language, translate,
)


__all__ = ["CrayonApp"]


class CrayonApp(
    AdjustMixin,
    BusyMixin,
    EraseMixin,
    FileManagerMixin,
    LayerMixin,
    SelectionMixin,
    ClipboardMixin,
    CanvasViewMixin,
    TextMixin,
    ctk.CTk,
):
    """Hlavné okno Crayonu; logika modulov je pripojená cez mixiny."""
    UNDO_BYTES = 100_000_000      # rezerva pamäte pre Ctrl+Z (stačí na desiatky ťahov)
    UNDO_COUNT = 100
    HANDLE_R = 7
    MIN_BOX = 4.0
    def __init__(self):
        self.settings = load_settings()
        self.language = set_language(self.settings.get("language", LANGUAGE_EN))
        install_localization()
        self.mode = self.settings.get("rezim", "dark")
        if self.mode not in ("light", "dark"):
            self.mode = "dark"
        ctk.set_appearance_mode(self.mode)
        ctk.set_default_color_theme("blue")
        install_fonts()
        super().__init__()
        resolve_fonts()

        self.title(APP_NAME)
        self.geometry("1440x860")
        self.minsize(1180, 700)
        self.configure(fg_color=APP_BG)

        # --- stav ---
        self.tool = "brush"
        self.prev_tool = "brush"
        self.color = (0, 0, 0)
        self.size = 10
        self.filled = tk.BooleanVar(value=False)
        self.keep_ratio = tk.BooleanVar(value=bool(self.settings.get("pomer_stran", False)))
        self.path = None
        self.name = "Nová kresba"
        self.dirty = False
        self.undo_stack = []
        self.redo_stack = []
        self.stroke = None
        self.spray_job = None
        self.pend = None               # tvar / výber, ktorý sa ešte upravuje (Profi, Výber)
        self.pdrag = None
        self._pimg = None
        self._ants_job = None
        self._ants_off = 0.0
        self._ants_paths = []
        self._toast_job = None
        self._hover_cursor = None
        self._sel_hint_shown = False
        self.swatch_btns = {}
        self.recent = []
        self.cur_tab = "layers"
        self.ai_engine = AIEngine()
        self.ai_info = None
        self.ai_running = False
        self.ai_queue = None
        self.ai_cancel = None
        self.ai_target = None
        self.style_engine = StyleEngine()
        self.st_running = False
        self.st_queue = None
        self.st_cancel = None
        self.st_target = None
        self.st_base = None
        self.st_img = None
        self.st_path = None
        self.upscale_engine = UpscaleEngine()
        self.up_running = False
        self.up_queue = None
        self.up_cancel = None
        self.up_target = None
        self.up_src_size = None
        self.scale = 1.0
        self.ox = self.oy = 0
        self.photo = None
        self.fit = True                 # True = obrázok sa prispôsobuje oknu; False = vlastné priblíženie
        self._comp = None               # uložený zloženy obraz (pri približovaní a posune sa nemusí skladať znova)
        self._comp_alpha = False
        self.space_down = False
        self._pan = None
        self.clip = None                # vnútorná schránka (obrázok), pretrvá aj po otvorení iného súboru
        self.show_grid = bool(self.settings.get("mriezka", True))
        self._icons = {}
        self.layer_counter = 1
        self.row_widgets = {}
        self._eye = {}
        self._menu = None
        self._menu_label = None
        self._menu_switching = False
        self._ctx = None

        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        W = max(640, min(1920, sw - 460))
        H = max(400, min(1080, sh - 300))
        W, H = W - W % 2, H - H % 2
        self.layers = [blank_layer("Pozadie", (W, H), white=True)]
        self.active = 0

        self.tool_btns = {}
        self._build_ui()
        self.apply_workspace_colors()
        self.set_tool("brush")
        self.set_color(self.color, remember=False)
        self.rebuild_layers_ui()
        self.update_title()
        self.update_status_hint()
        self._bind_keys()
        self.init_autosave()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(120, self._maximize)
        self.after(350, self._set_window_icon)
        self.after(900, self._ai_probe_async)
    @property
    def doc_size(self):
        return self.layers[0].img.size
    @property
    def layer(self):
        return self.layers[self.active]
    def c(self, pair):
        """Farba z páru (svetlý, tmavý) podľa aktuálneho režimu – pre prvky Tk, ktoré páry nepoznajú."""
        return pair[1] if self.mode == "dark" else pair[0]
    def glyph(self, name, size=20, ink_light="#2a2a2a", ink_dark="#d6d6d6", px=64):
        key = (name, size, ink_light, ink_dark)
        if key not in self._icons:
            self._icons[key] = ctk.CTkImage(light_image=glyph_image(name, ink_light, px),
                                            dark_image=glyph_image(name, ink_dark, px), size=(size, size))
        return self._icons[key]
    def _logo_image(self, size=20):
        im = None
        try:
            ico = window_icon_path()
            if ico and os.path.exists(ico) and not os.path.basename(ico).startswith("ikona"):
                pic = Image.open(ico)
                sizes = pic.info.get("sizes")
                if sizes:
                    pic.size = max(sizes)
                pic.load()
                im = pic.convert("RGBA").resize((128, 128), LANCZOS)
        except Exception:
            im = None
        if im is None:
            im = make_icon("crayon", 128)
        return ctk.CTkImage(light_image=im, dark_image=im, size=(size, size))
    def _maximize(self):
        try:
            self.state("zoomed")
        except Exception:
            pass
    def _set_window_icon(self):
        apply_window_icon(self)
    def _sep_h(self, row, span=5):
        ctk.CTkFrame(self, height=1, corner_radius=0, fg_color=BTN_BORDER).grid(
            row=row, column=0, columnspan=span, sticky="ew")
    def _icon_btn(self, parent, glyph, command, tip, size=30, icon=18):
        b = ctk.CTkButton(parent, text="", image=self.glyph(glyph, icon), width=size, height=size,
                          corner_radius=4, fg_color="transparent", hover_color=BTN_HOVER,
                          border_width=0, command=command)
        Tooltip(b, tip)
        return b
    def _build_ui(self):
        self.configure(fg_color=APP_BG)
        self.grid_columnconfigure(2, weight=1)
        self.grid_rowconfigure(4, weight=1)

        # ---------- menu (riadok 0) ----------
        menubar = ctk.CTkFrame(self, height=34, corner_radius=0, fg_color=TOPBAR)
        menubar.grid(row=0, column=0, columnspan=5, sticky="ew")
        self.menubar = menubar
        menubar.grid_propagate(False)
        ctk.CTkLabel(menubar, text="", image=self._logo_image(20)).pack(side="left", padx=(12, 6))
        ctk.CTkLabel(menubar, text="Crayon", text_color=TEXT, font=F(14, True)).pack(side="left", padx=(0, 14))
        self.menu_btns = {}
        for label in self.MENU_ORDER:
            b = ctk.CTkButton(menubar, text=label, width=10, height=26, corner_radius=4,
                              fg_color="transparent", hover_color=BTN_HOVER, text_color=TEXT,
                              font=F(13), border_width=0)
            b.configure(command=lambda l=label, bb=b: self._open_menu(l, bb))
            b.pack(side="left", padx=1)
            self.menu_btns[label] = b
        self.doc_label = ctk.CTkLabel(menubar, text="", text_color=TEXT_SOFT, font=F(12))
        self.doc_label.pack(side="right", padx=14)
        self._sep_h(1)

        # ---------- panel možností nástroja (riadok 2) ----------
        opt = ctk.CTkFrame(self, height=46, corner_radius=0, fg_color=TOPBAR)
        opt.grid(row=2, column=0, columnspan=5, sticky="ew")
        opt.grid_propagate(False)
        self.opt_bar = opt
        # vpravo: späť / znova / aktuálna farba
        self.fg_btn = ctk.CTkButton(opt, text="", width=30, height=30, corner_radius=4, border_width=2,
                                    border_color=("#9a9a9a", "#6a6a6a"), command=self.pick_custom_color)
        self.fg_btn.pack(side="right", padx=(6, 14), pady=8)
        Tooltip(self.fg_btn, "Farba – klikni pre vlastnú farbu")
        self.redo_btn = self._icon_btn(opt, "redo", self.do_redo, "Znova (Ctrl+Y)")
        self.redo_btn.pack(side="right", padx=1, pady=8)
        self.undo_btn = self._icon_btn(opt, "undo", self.do_undo, "Späť (Ctrl+Z)")
        self.undo_btn.pack(side="right", padx=1, pady=8)
        # vľavo: názov nástroja a jeho možnosti
        self.opt_icon = ctk.CTkLabel(opt, text="", width=22)
        self.opt_icon.pack(side="left", padx=(14, 6))
        self.opt_name = ctk.CTkLabel(opt, text="", text_color=TEXT, font=F(13, True), width=150, anchor="w")
        self.opt_name.pack(side="left")
        self.invert_btn = self._icon_btn(
            opt, "invert", self.invert_selection,
            lambda: translate("Invertovať výber (Ctrl+Shift+M)"), size=30, icon=18
        )
        self.ratio_switch = ctk.CTkSwitch(opt, text="Zachovať pomer strán", variable=self.keep_ratio,
                                          text_color=TEXT, progress_color=ACCENT, font=F(12),
                                          command=self._save_keep_ratio, switch_width=34, switch_height=16)
        Tooltip(self.ratio_switch, lambda: translate(
            "Pri ťahaní rohového úchytu výberu sa zachová pomer strán. Shift to dočasne prepne."))
        self.opt_sep = ctk.CTkFrame(opt, width=1, height=24, fg_color=BTN_BORDER)
        self.size_box = ctk.CTkFrame(opt, fg_color="transparent")
        self.size_caption = ctk.CTkLabel(self.size_box, text="Veľkosť", text_color=TEXT_SOFT, font=F(12))
        self.size_caption.pack(side="left", padx=(0, 8))
        self.size_slider = ctk.CTkSlider(self.size_box, from_=0, to=1, command=self.on_size_slider,
                                         button_color=ACCENT, button_hover_color=ACCENT_HOVER,
                                         progress_color=ACCENT, width=190, height=16)
        self.size_slider.set(self.size_to_t(self.size))
        self.size_slider.pack(side="left")
        self.size_var = tk.StringVar(value=str(self.size))
        self.size_entry = ctk.CTkEntry(self.size_box, textvariable=self.size_var, width=54, height=26,
                                       corner_radius=4, font=F(12, True), justify="center", fg_color=FIELD_BG,
                                       border_width=1, border_color=BTN_BORDER, text_color=TEXT)
        self.size_entry.pack(side="left", padx=(12, 0))
        self.size_entry.bind("<Return>", self._on_size_entry)
        self.size_entry.bind("<FocusOut>", self._on_size_entry)
        ctk.CTkLabel(self.size_box, text="px", text_color=TEXT_SOFT, font=F(12)).pack(side="left", padx=(5, 0))
        self.fill_box = ctk.CTkFrame(opt, fg_color="transparent")
        self.fill_switch = ctk.CTkSwitch(self.fill_box, text="Výplň", variable=self.filled, text_color=TEXT,
                                         progress_color=ACCENT, font=F(12), command=self.refresh_pending,
                                         switch_width=34, switch_height=16)
        self.fill_switch.pack(side="left")
        self._build_text_options(opt)
        self.opt_hint = ctk.CTkLabel(opt, text="", text_color=TEXT_SOFT, font=F(12), anchor="w", justify="left")
        self._sep_h(3)

        # ---------- ľavý panel s nástrojmi (riadok 4, stĺpec 0) ----------
        tools = ctk.CTkFrame(self, width=52, corner_radius=0, fg_color=PANEL)
        tools.grid(row=4, column=0, sticky="ns")
        tools.grid_propagate(False)
        tools.grid_columnconfigure(0, weight=1)
        info = {t[0]: t for t in TOOLS}
        r = 0
        for gi, group in enumerate(TOOL_GROUPS):
            if gi:
                ctk.CTkFrame(tools, height=1, width=30, fg_color=BTN_BORDER).grid(row=r, column=0, pady=5)
                r += 1
            for tid in group:
                _id, label, key = info[tid]
                b = ctk.CTkButton(tools, text="", image=self.glyph(tid, 22), width=38, height=34,
                                  corner_radius=4, fg_color="transparent", hover_color=BTN_HOVER,
                                  border_width=0, command=lambda t=tid: self.set_tool(t))
                b.grid(row=r, column=0, pady=1, padx=7)
                Tooltip(b, lambda l=label, k=key: "%s  (%s)" % (translate(l), k))
                self.tool_btns[tid] = b
                r += 1
        ctk.CTkFrame(self, width=1, corner_radius=0, fg_color=BTN_BORDER).grid(row=4, column=1, sticky="ns")

        # ---------- plátno (riadok 4, stĺpec 2) ----------
        self.canvas = tk.Canvas(self, highlightthickness=0, bd=0, cursor="crosshair")
        self.canvas.grid(row=4, column=2, sticky="nsew")
        self.canvas.bind("<Configure>", self.on_resize)
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Motion>", self.on_move)
        self.canvas.bind("<Leave>", lambda e: self.canvas.delete("ring"))
        self.canvas.bind("<Enter>", lambda e: self._focus_if_lost(), add="+")
        self.canvas.bind("<ButtonPress-2>", self._pan_press)
        self.canvas.bind("<B2-Motion>", self.pan_move)
        self.canvas.bind("<ButtonRelease-2>", self.pan_end)
        self.canvas.bind("<ButtonPress-3>", self.on_context)          # pravé tlačidlo = kontextové menu
        self.bind_all("<MouseWheel>", self._on_wheel, add="+")
        self.bind_all("<Button-4>", self._on_wheel, add="+")
        self.bind_all("<Button-5>", self._on_wheel, add="+")

        # ---------- pravý panel so záložkami (riadok 4, stĺpec 4) ----------
        ctk.CTkFrame(self, width=1, corner_radius=0, fg_color=BTN_BORDER).grid(row=4, column=3, sticky="ns")
        right = ctk.CTkFrame(self, width=308, corner_radius=0, fg_color=PANEL)
        right.grid(row=4, column=4, sticky="ns")
        right.grid_propagate(False)
        right.bind("<Enter>", lambda e: self._focus_if_lost(), add="+")
        right.grid_rowconfigure(2, weight=1)
        right.grid_columnconfigure(0, weight=1)
        tabbar = ctk.CTkFrame(right, height=36, corner_radius=0, fg_color="transparent")
        tabbar.grid(row=0, column=0, sticky="ew")
        tabbar.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self.tab_btns, self.tab_marks = {}, {}
        for i, (key, label) in enumerate((("layers", "Vrstvy"), ("colors", "Farby"), ("adjust", "Korekcie"), ("ai", "AI Funkcie"))):
            cell = ctk.CTkFrame(tabbar, fg_color="transparent", corner_radius=0)
            cell.grid(row=0, column=i, sticky="ew")
            b = ctk.CTkButton(cell, text=label, height=33, corner_radius=0, fg_color="transparent",
                              hover_color=BTN_HOVER, text_color=TEXT_SOFT, font=F(12, True), border_width=0,
                              command=lambda k=key: self.show_tab(k))
            b.pack(fill="x")
            mark = ctk.CTkFrame(cell, height=2, corner_radius=0, fg_color="transparent")
            mark.pack(fill="x")
            self.tab_btns[key], self.tab_marks[key] = b, mark
        ctk.CTkFrame(right, height=1, corner_radius=0, fg_color=BTN_BORDER).grid(row=1, column=0, sticky="ew")
        holder = ctk.CTkFrame(right, corner_radius=0, fg_color="transparent")
        holder.grid(row=2, column=0, sticky="nsew")
        holder.grid_rowconfigure(0, weight=1)
        holder.grid_columnconfigure(0, weight=1)
        self.tabs = {}
        for key in ("layers", "colors", "adjust", "ai"):
            fr = ctk.CTkFrame(holder, corner_radius=0, fg_color="transparent")
            fr.grid(row=0, column=0, sticky="nsew")
            self.tabs[key] = fr
        self._build_layers_tab(self.tabs["layers"])
        self._build_colors_tab(self.tabs["colors"])
        self._build_adjust_tab(self.tabs["adjust"])
        self._build_ai_tab(self.tabs["ai"])

        # ---------- stavový riadok (riadok 6) ----------
        self._sep_h(5)
        status = ctk.CTkFrame(self, height=26, corner_radius=0, fg_color=TOPBAR)
        status.grid(row=6, column=0, columnspan=5, sticky="ew")
        status.grid_propagate(False)
        self.status_tool = ctk.CTkLabel(status, text="", text_color=TEXT_SOFT, font=F(12), anchor="w")
        self.status_tool.pack(side="left", padx=(12, 0))
        self.status_dev = ctk.CTkLabel(status, text="", text_color=TEXT_SOFT, font=F(12))
        self.status_dev.pack(side="right", padx=(10, 12))
        self.status_zoom = ctk.CTkLabel(status, text="", text_color=TEXT_SOFT, font=F(12), width=90)
        self.status_zoom.pack(side="right")

        def zbtn(text, cmd, tip, w):
            b = ctk.CTkButton(status, text=text, width=w, height=20, corner_radius=4, font=F(13, True),
                              fg_color="transparent", hover_color=BTN_HOVER, text_color=TEXT, command=cmd)
            Tooltip(b, tip)
            return b
        zbtn("+", lambda: self.zoom_by(1.25), "Priblížiť  (Ctrl +, koliesko myši)", 24).pack(side="right")
        self.zoom_slider = ctk.CTkSlider(status, from_=0, to=1, width=150, height=14, command=self.on_zoom_slider,
                                         button_color=ACCENT, button_hover_color=ACCENT_HOVER,
                                         progress_color=ACCENT)
        self.zoom_slider.pack(side="right", padx=4)
        zbtn("−", lambda: self.zoom_by(0.8), "Oddialiť  (Ctrl −, koliesko myši)", 24).pack(side="right")
        zbtn("Celé", self.zoom_fit, "Prispôsobiť oknu  (Ctrl 0)", 42).pack(side="right", padx=(0, 6))
        self.status_size = ctk.CTkLabel(status, text="", text_color=TEXT_SOFT, font=F(12), width=110)
        self.status_size.pack(side="right")
        self.show_tab("layers")
    def _focus_if_lost(self):
        """Windows posiela koliesko myši oknu s fokusom; ak po zatvorení menu/dialógu nemá fokus nič, koliesko nepôjde nikde."""
        try:
            if self.focus_displayof() is None:
                self.canvas.focus_set()
        except Exception:
            pass
    def show_tab(self, key):
        for k, fr in self.tabs.items():
            if k == key:
                fr.tkraise()
            self.tab_btns[k].configure(text_color=TEXT if k == key else TEXT_SOFT)
            self.tab_marks[k].configure(fg_color=ACCENT if k == key else "transparent")
        old, self.cur_tab = self.cur_tab, key
        self.adj_tab_changed(old, key)
        if key == "ai":
            self.ai_refresh_status()
        elif key == "adjust":
            self.hist_refresh()
    def _build_layers_tab(self, tab):
        tab.grid_rowconfigure(0, weight=1)
        tab.grid_columnconfigure(0, weight=1)
        self.layer_list = ctk.CTkScrollableFrame(tab, corner_radius=0, fg_color="transparent")
        self.layer_list.grid(row=0, column=0, sticky="nsew", padx=(4, 0), pady=(6, 0))
        ctrl = ctk.CTkFrame(tab, fg_color="transparent")
        ctrl.grid(row=1, column=0, sticky="ew", padx=12, pady=(6, 10))
        ctrl.grid_columnconfigure(0, weight=1)
        orow = ctk.CTkFrame(ctrl, fg_color="transparent")
        orow.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(orow, text="Nepriehľadnosť", text_color=TEXT_SOFT, font=F(12)).pack(side="left")
        self.opacity_label = ctk.CTkLabel(orow, text="100 %", text_color=TEXT, font=F(12, True))
        self.opacity_label.pack(side="right")
        self.opacity_slider = ctk.CTkSlider(ctrl, from_=0, to=100, number_of_steps=100, command=self.on_opacity,
                                            button_color=ACCENT, button_hover_color=ACCENT_HOVER,
                                            progress_color=ACCENT, height=16)
        self.opacity_slider.set(100)
        self.opacity_slider.grid(row=1, column=0, sticky="ew", pady=(4, 8))
        brow = ctk.CTkFrame(ctrl, fg_color="transparent")
        brow.grid(row=2, column=0, sticky="ew")
        for g, cmd, tip in (("plus", self.add_layer, "Nová vrstva"),
                            ("copy", self.duplicate_layer, "Duplikovať vrstvu (Ctrl+J)"),
                            ("rename", self.rename_layer, "Premenovať vrstvu (F2)"),
                            ("up", lambda: self.move_layer(1), "Posunúť vrstvu vyššie"),
                            ("down", lambda: self.move_layer(-1), "Posunúť vrstvu nižšie"),
                            ("merge", self.merge_down, "Spojiť s nižšou vrstvou"),
                            ("trash", self.delete_layer, "Zmazať vrstvu")):
            self._icon_btn(brow, g, cmd, tip, size=34, icon=20).pack(side="left", padx=2)
    def _build_colors_tab(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 6))
        self.cur_swatch = ctk.CTkButton(top, text="", width=58, height=58, corner_radius=4, border_width=2,
                                        border_color=("#9a9a9a", "#6a6a6a"), command=self.pick_custom_color)
        self.cur_swatch.pack(side="left")
        col = ctk.CTkFrame(top, fg_color="transparent")
        col.pack(side="left", padx=12)
        self.hex_label = ctk.CTkLabel(col, text="", text_color=TEXT, font=F(16, True), anchor="w")
        self.hex_label.pack(anchor="w")
        self.rgb_label = ctk.CTkLabel(col, text="", text_color=TEXT_SOFT, font=F(12), anchor="w")
        self.rgb_label.pack(anchor="w")
        ctk.CTkButton(col, text="Vlastná farba…", command=self.pick_custom_color, height=28, width=130,
                      corner_radius=4, font=F(12), fg_color=BTN, hover_color=BTN_HOVER, text_color=TEXT,
                      border_width=1, border_color=BTN_BORDER).pack(anchor="w", pady=(6, 0))
        ctk.CTkLabel(tab, text="Paleta", text_color=TEXT_SOFT, font=F(12, True), anchor="w").grid(
            row=1, column=0, sticky="w", padx=14, pady=(10, 4))
        grid = ctk.CTkFrame(tab, fg_color="transparent")
        grid.grid(row=2, column=0, sticky="w", padx=12)
        for i, h in enumerate(PALETTE):
            b = ctk.CTkButton(grid, text="", width=20, height=20, corner_radius=3, fg_color=h, hover_color=h,
                              border_width=1, border_color=("#b5b5b5", "#555555"),
                              command=lambda c=h: self.on_swatch(c))
            b.grid(row=i // 12, column=i % 12, padx=1, pady=1)
            self.swatch_btns[h] = b
        ctk.CTkLabel(tab, text="Naposledy použité", text_color=TEXT_SOFT, font=F(12, True), anchor="w").grid(
            row=3, column=0, sticky="w", padx=14, pady=(14, 4))
        self.recent_frame = ctk.CTkFrame(tab, fg_color="transparent", height=26)
        self.recent_frame.grid(row=4, column=0, sticky="w", padx=12)
    def refresh_recent(self):
        for w in self.recent_frame.winfo_children():
            w.destroy()
        for i, h in enumerate(self.recent):
            ctk.CTkButton(self.recent_frame, text="", width=20, height=20, corner_radius=3, fg_color=h,
                          hover_color=h, border_width=1, border_color=("#b5b5b5", "#555555"),
                          command=lambda c=h: self.on_swatch(c)).grid(row=0, column=i, padx=1, pady=1)
    def _build_ai_tab(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        sc = ctk.CTkScrollableFrame(tab, corner_radius=0, fg_color="transparent")
        sc.pack(fill="both", expand=True)
        sc.grid_columnconfigure(0, weight=1)
        self.ai_sections = {}
        self._build_device_card(sc)
        card = self._make_ai_section(sc, 1, "bg", "Odstrániť pozadie", "sparkle")
        ctk.CTkLabel(card, text="Lokálna AI vystrihne predmet z aktívnej vrstvy. Obrázok sa nikam neodosiela.",
                     text_color=TEXT_SOFT, font=F(12), wraplength=236, justify="left", anchor="w").grid(
            row=1, column=0, sticky="w", padx=12, pady=(2, 8))

        def lab(text, row):
            ctk.CTkLabel(card, text=text, text_color=TEXT_SOFT, font=F(12), anchor="w").grid(
                row=row, column=0, sticky="w", padx=12, pady=(4, 0))
        lab("Model", 2)
        self.ai_model_var = tk.StringVar(value=AI_MODELS["rmbg2"]["label"])
        Dropdown(card, self, [m["label"] for m in AI_MODELS.values()], variable=self.ai_model_var,
                 command=lambda _v: self.ai_refresh_status()).grid(row=3, column=0, sticky="ew", padx=12)
        lab("Zjemnenie okraja", 8)
        frow = ctk.CTkFrame(card, fg_color="transparent")
        frow.grid(row=9, column=0, sticky="ew", padx=12)
        frow.grid_columnconfigure(0, weight=1)
        self.ai_feather = ctk.CTkSlider(frow, from_=0, to=5, number_of_steps=10, height=16, button_color=ACCENT,
                                        button_hover_color=ACCENT_HOVER, progress_color=ACCENT,
                                        command=lambda v: self.ai_feather_lbl.configure(text="%.1f px" % v))
        self.ai_feather.set(1.0)
        self.ai_feather.grid(row=0, column=0, sticky="ew")
        self.ai_feather_lbl = ctk.CTkLabel(frow, text="1.0 px", text_color=TEXT, font=F(12, True), width=48)
        self.ai_feather_lbl.grid(row=0, column=1)
        self.ai_newlayer = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(card, text="Výsledok do novej vrstvy\n(pôvodná sa skryje)", variable=self.ai_newlayer,
                        text_color=TEXT, font=F(12), checkbox_width=18, checkbox_height=18, corner_radius=3,
                        fg_color=ACCENT, hover_color=ACCENT_HOVER, border_width=2).grid(
            row=10, column=0, sticky="w", padx=12, pady=(10, 0))
        self.ai_run = ctk.CTkButton(card, text="Odstrániť pozadie", height=34, corner_radius=4, font=F(13, True),
                                    fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ACCENT_TEXT,
                                    command=self.ai_start)
        self.ai_run.grid(row=11, column=0, sticky="ew", padx=12, pady=(12, 0))
        self.ai_bar = ctk.CTkProgressBar(card, height=6, corner_radius=3, progress_color=ACCENT)
        self.ai_bar.set(0)
        self.ai_bar.grid(row=12, column=0, sticky="ew", padx=12, pady=(10, 0))
        self.ai_msg = ctk.CTkLabel(card, text="Pripravené.", text_color=TEXT_SOFT, font=F(12), wraplength=236,
                                   justify="left", anchor="w")
        self.ai_msg.grid(row=13, column=0, sticky="w", padx=12, pady=(4, 12))
        note = ctk.CTkFrame(card, corner_radius=6, fg_color="transparent", border_width=1, border_color=ACCENT)
        note.grid(row=14, column=0, sticky="ew", padx=8, pady=(4, 10))
        ctk.CTkLabel(note, text="Pri prvom použití sa model stiahne z internetu (RMBG-2.0 približne 1 GB), "
                                "preto musíš byť online. Potom už funguje aj bez internetu.",
                     text_color=TEXT, font=F(12), wraplength=244, justify="left", anchor="w").pack(
            padx=10, pady=8, anchor="w")
        self.ai_scroll = sc
        self._build_style_card(sc)
        self._build_upscale_card(sc)
        self._build_erase_card(sc, 4)
        ctk.CTkLabel(sc, text="Modely RMBG © BRIA AI – licencia CC BY-NC 4.0 (nekomerčné použitie).",
                     text_color=TEXT_SOFT, font=F(11), wraplength=262, justify="left", anchor="w").grid(
            row=5, column=0, sticky="w", padx=10, pady=(2, 2))
        ctk.CTkLabel(sc, text="Zväčšovač: Real-ESRGAN (Wang a kol. 2021, licencia BSD-3-Clause; ONNX export jonathanst29 a SkillSafe).",
                     text_color=TEXT_SOFT, font=F(11), wraplength=262, justify="left", anchor="w").grid(
            row=6, column=0, sticky="w", padx=10, pady=(2, 2))
        ctk.CTkLabel(sc, text="Guma: LaMa (Suvorov a kol., Apache-2.0; ONNX Carve) a MI-GAN (Picsart AI Research, MIT).",
                     text_color=TEXT_SOFT, font=F(11), wraplength=262, justify="left", anchor="w").grid(
            row=7, column=0, sticky="w", padx=10, pady=(2, 8))
    def _ai_model_key(self):
        for k, m in AI_MODELS.items():
            if m["label"] == self.ai_model_var.get():
                return k
        return "rmbg2"
    def _ai_device_key(self):
        for k, lab in AI_DEVICES:
            if lab == self.ai_dev_var.get():
                return k
        return "auto"
    def _ai_probe_async(self):
        """Zistenie GPU/onnxruntime beží na pozadí (nemá spomaliť štart); výsledok si prevezme hlavné vlákno."""
        self._probe_box = []
        threading.Thread(target=lambda: self._probe_box.append(ai_probe()), daemon=True).start()
        self.after(200, self._probe_poll)
    def _probe_poll(self):
        if self._probe_box:
            self._ai_probe_done(self._probe_box[0])
        else:
            self.after(200, self._probe_poll)
    def _ai_probe_done(self, info):
        self.ai_info = info
        self.ai_refresh_status()
    def ai_refresh_status(self):
        """Text o zariadení (GPU / CPU) – v záložke AI aj v stavovom riadku."""
        info = self.ai_info
        if info is None:
            return
        dev = self._ai_device_key()
        dml = info.get("dml", False)
        gpu = " – %s" % info["nvidia"] if info.get("nvidia") else ""
        hint, short, show_copy = "", "", False
        if info["error"]:
            hint = ("Chýba knižnica onnxruntime – AI funkcie nie sú dostupné. "
                    "Skopíruj príkaz nižšie a vlož ho do príkazového riadka.")
            short = "AI: nedostupná"
            show_copy = True
        elif dev == "cpu":
            hint = "Zvolený procesor (CPU). Grafická karta sa nepoužije."
            short = "AI: CPU"
        elif dml:
            hint = "Grafická karta je pripravená (DirectML)%s. Výpočty pobežia na nej." % gpu
            short = "AI: GPU (DirectML)"
        elif dev == "dml":
            hint = "DirectML nie je nainštalované. Skopíruj príkaz nižšie a vlož ho do príkazového riadka."
            short = "AI: DirectML nie je dostupné"
            show_copy = True
        else:
            hint = ("Podpora grafickej karty (DirectML) nie je nainštalovaná – výpočty pobežia na procesore (CPU), "
                    "čo je pomalšie. DirectML funguje s kartami NVIDIA, AMD aj Intel.")
            short = "AI: CPU"
            show_copy = True
        if self.ai_engine.sess is not None and dev == "auto" and self.ai_engine.key:
            short = "AI: %s" % self.ai_engine.device_label
        if info["frozen"] and show_copy:
            hint = ("Toto je zostavená aplikácia (.exe) – balíky nainštalované cez pip sa do nej nepremietnu. "
                    "Podpora GPU sa musí pridať pri zostavení .exe (onnxruntime-directml).")
            show_copy = False
        elif show_copy:
            hint = translate(hint)
            hint += translate("\n\nDiagnostika:\nPython: %s\nonnxruntime: %s\nDostupné: %s") % (
                info["python"], info["ort"] or translate("nenainštalovaný"),
                ", ".join(x.replace("ExecutionProvider", "") for x in info["providers"]) or "–")
        self.ai_dev_label.configure(text=hint)
        self.status_dev.configure(text=short)
        if show_copy:
            self.ai_copy_btn.grid(row=3, column=0, sticky="ew", padx=12, pady=(0, 10))
        else:
            self.ai_copy_btn.grid_remove()
    def ai_copy_gpu_cmd(self):
        py = '"%s"' % ((self.ai_info or {}).get("python") or "python")      # presne ten Python, v ktorom beží Crayon
        cmd = ("%s -m pip uninstall onnxruntime onnxruntime-gpu onnxruntime-directml -y && "
               "%s -m pip install onnxruntime-directml" % (py, py))
        self.clipboard_clear()
        self.clipboard_append(cmd)
        self.toast("Príkaz je v schránke – vlož ho do príkazového riadka")
    def ai_set_busy(self, busy):
        self.ai_running = busy
        self.ai_run.configure(text="Zrušiť" if busy else "Odstrániť pozadie",
                              fg_color=BTN_HOVER if busy else ACCENT,
                              hover_color=BTN_BORDER if busy else ACCENT_HOVER,
                              text_color=TEXT if busy else ACCENT_TEXT)
        if busy:
            self.busy_show(self.ai_msg, self.ai_start)
            self.ai_bar.configure(mode="indeterminate")
            self.ai_bar.start()
        else:
            self.busy_hide()
            self.ai_bar.stop()
            self.ai_bar.configure(mode="determinate")
            self.ai_bar.set(0)
    def ai_start(self):
        if getattr(self, "ai_running", False):
            self.ai_cancel.set()
            self.ai_msg.configure(text="Ruším…")
            return
        if self.stroke:
            return
        self.commit_pending()
        layer = self.layer
        if layer.img.getchannel("A").getbbox() is None:
            self.ai_msg.configure(text="Aktívna vrstva je prázdna – nie je z čoho odstrániť pozadie.")
            return
        if self.up_running:
            self.ai_msg.configure(text="Beží zvyšovanie rozlíšenia – počkaj, kým skončí.")
            return
        if self.st_running:
            self.ai_msg.configure(text="Beží zmena štýlu – počkaj, kým skončí.")
            return
        self.ai_target = layer
        base = Image.new("RGBA", layer.img.size, (255, 255, 255, 255))
        rgb_src = Image.alpha_composite(base, layer.img).convert("RGB")
        params = {"model": self._ai_model_key(), "device": self._ai_device_key()}
        self.ai_queue = queue.Queue()
        self.ai_cancel = threading.Event()
        self.ai_set_busy(True)
        self.ai_msg.configure(text="Začínam…")
        threading.Thread(target=self._ai_worker, args=(self.ai_queue, self.ai_cancel, params, rgb_src),
                         daemon=True).start()
        self.after(80, self._ai_poll)
    def _ai_worker(self, q, cancel, params, img):
        try:
            spec = AI_MODELS[params["model"]]
            if not ai_model_ready(spec):
                q.put(("msg", "Pripravujem model %s… (pri prvom použití)" % spec["short"]))
                download_model(spec, lambda d, t: q.put(("dl", d, t)), cancel)
            if cancel.is_set():
                raise AICancelled()
            q.put(("msg", "Načítavam model…"))
            self.ai_engine.load(params["model"], params["device"])
            if cancel.is_set():
                raise AICancelled()
            q.put(("msg", "Odstraňujem pozadie (%s)…" % self.ai_engine.device_label))
            mask = self.ai_engine.matte(params["model"], img)
            summary = self.ai_engine.summary()
            self.ai_engine.unload()                       # model sa po použití uvoľní z RAM
            q.put(("done", mask, summary))
        except AICancelled:
            q.put(("cancel",))
        except AIError as ex:
            q.put(("error", str(ex)))
        except Exception as ex:
            q.put(("error", "Neočakávaná chyba: %s" % ex))
        finally:
            self.ai_engine.unload()
    def _ai_poll(self):
        try:
            while True:
                m = self.ai_queue.get_nowait()
                kind = m[0]
                if kind == "msg":
                    self.ai_bar.configure(mode="indeterminate")
                    self.ai_bar.start()
                    self.ai_msg.configure(text=m[1])
                elif kind == "dl":
                    d, t = m[1], m[2]
                    if d < 0:
                        self.ai_msg.configure(text="Overujem stiahnutý model…")
                    elif t > 0:
                        self.ai_bar.stop()
                        self.ai_bar.configure(mode="determinate")
                        self.ai_bar.set(d / float(t))
                        self.ai_msg.configure(text="Sťahujem model… %d / %d MB" % (d >> 20, t >> 20))
                elif kind == "done":
                    self.ai_set_busy(False)
                    self._ai_apply(m[1], m[2] if len(m) > 2 else "")
                    return
                elif kind == "cancel":
                    self.ai_set_busy(False)
                    self.ai_msg.configure(text="Zrušené.")
                    return
                elif kind == "error":
                    self.ai_set_busy(False)
                    self.ai_msg.configure(text=m[1])
                    return
        except queue.Empty:
            pass
        self.after(80, self._ai_poll)
    def _ai_apply(self, mask, summary=""):
        layer = self.ai_target
        if layer not in self.layers or layer.img.size != mask.size:
            self.ai_msg.configure(text="Vrstva sa medzitým zmenila, skús to znova.")
            return
        out = apply_cutout(layer.img, mask, float(self.ai_feather.get()))
        if self.ai_newlayer.get():
            st = self.capture_state()
            self.layer_counter += 1
            L = Layer("Bez pozadia", out)
            idx = self.layers.index(layer)
            self.layers.insert(idx + 1, L)
            layer.visible = False
            self.active = idx + 1
            self.push_entry(st)
            self.rebuild_layers_ui()
        else:
            box = (0, 0) + layer.img.size
            self.push_entry({"t": "px", "layer": layer, "box": box, "img": layer.img.copy()})
            layer.img.paste(out, (0, 0))
            self.update_thumb(layer)
        self.redraw()
        self.ai_refresh_status()
        self.ai_msg.configure(text="Hotovo (%s). Pozadie je odstránené (zobrazí sa ako šachovnica)." % summary
                              if summary else "Hotovo. Pozadie je odstránené (zobrazí sa ako šachovnica).")
        self.toast("Pozadie odstránené")
    def _build_style_card(self, sc):
        card = self._make_ai_section(sc, 2, "style", "Zmeniť štýl", "brush")
        ctk.CTkLabel(card, text="Prenesie štýl z iného obrázka na aktívnu vrstvu. Zariadenie sa berie z nastavenia "
                                "vyššie. Obrázok sa nikam neodosiela.",
                     text_color=TEXT_SOFT, font=F(12), wraplength=236, justify="left", anchor="w").grid(
            row=1, column=0, sticky="w", padx=12, pady=(2, 8))

        def lab(text, row):
            ctk.CTkLabel(card, text=text, text_color=TEXT_SOFT, font=F(12), anchor="w").grid(
                row=row, column=0, sticky="w", padx=12, pady=(4, 0))
        lab("Model", 2)
        self.style_model_var = tk.StringVar(value=AI_STYLE_MODELS["sanet"]["label"])
        Dropdown(card, self, [m["label"] for m in AI_STYLE_MODELS.values()], variable=self.style_model_var,
                 command=lambda _v: None).grid(row=3, column=0, sticky="ew", padx=12)
        lab("Štýlový obrázok", 4)
        ctk.CTkButton(card, text="Vybrať obrázok…", height=28, corner_radius=4, font=F(12), fg_color=BTN_HOVER,
                      hover_color=BTN_BORDER, text_color=TEXT, command=self.ai_pick_style).grid(
            row=5, column=0, sticky="ew", padx=12)
        self.st_thumb = ctk.CTkLabel(card, text="", fg_color="transparent")
        self.st_thumb.grid(row=6, column=0, sticky="w", padx=12, pady=(6, 0))
        self.st_name = ctk.CTkLabel(card, text="Nie je vybraný žiadny obrázok.", text_color=TEXT_SOFT, font=F(11),
                                    wraplength=236, justify="left", anchor="w")
        self.st_name.grid(row=7, column=0, sticky="w", padx=12, pady=(2, 0))
        lab("Sila štýlu", 8)
        srow = ctk.CTkFrame(card, fg_color="transparent")
        srow.grid(row=9, column=0, sticky="ew", padx=12)
        srow.grid_columnconfigure(0, weight=1)
        self.st_strength = ctk.CTkSlider(srow, from_=10, to=100, number_of_steps=90, height=16, button_color=ACCENT,
                                         button_hover_color=ACCENT_HOVER, progress_color=ACCENT,
                                         command=lambda v: self.st_strength_lbl.configure(text="%d %%" % int(round(v))))
        self.st_strength.set(100)
        self.st_strength.grid(row=0, column=0, sticky="ew")
        self.st_strength_lbl = ctk.CTkLabel(srow, text="100 %", text_color=TEXT, font=F(12, True), width=48)
        self.st_strength_lbl.grid(row=0, column=1)
        lab("Rozlíšenie (SANet)", 10)
        self.style_res_var = tk.StringVar(value=STYLE_RESOLUTIONS[1][0])
        Dropdown(card, self, [r[0] for r in STYLE_RESOLUTIONS], variable=self.style_res_var,
                 command=lambda _v: None).grid(row=11, column=0, sticky="ew", padx=12)
        self.st_newlayer = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(card, text="Výsledok do novej vrstvy\n(pôvodná sa skryje)", variable=self.st_newlayer,
                        text_color=TEXT, font=F(12), checkbox_width=18, checkbox_height=18, corner_radius=3,
                        fg_color=ACCENT, hover_color=ACCENT_HOVER, border_width=2).grid(
            row=12, column=0, sticky="w", padx=12, pady=(10, 0))
        self.st_run = ctk.CTkButton(card, text="Zmeniť štýl", height=34, corner_radius=4, font=F(13, True),
                                    fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ACCENT_TEXT,
                                    command=self.style_start)
        self.st_run.grid(row=13, column=0, sticky="ew", padx=12, pady=(12, 0))
        self.st_bar = ctk.CTkProgressBar(card, height=6, corner_radius=3, progress_color=ACCENT)
        self.st_bar.set(0)
        self.st_bar.grid(row=14, column=0, sticky="ew", padx=12, pady=(10, 0))
        self.st_msg = ctk.CTkLabel(card, text="Pripravené.", text_color=TEXT_SOFT, font=F(12), wraplength=236,
                                   justify="left", anchor="w")
        self.st_msg.grid(row=15, column=0, sticky="w", padx=12, pady=(4, 8))
        note = ctk.CTkFrame(card, corner_radius=6, fg_color="transparent", border_width=1, border_color=ACCENT)
        note.grid(row=16, column=0, sticky="ew", padx=8, pady=(4, 10))
        ctk.CTkLabel(note, text="Pri prvom použití sa model stiahne z internetu (SANet približne 100 MB váh, ktoré sa "
                                "jednorazovo prevedú na ONNX; AdaIN približne 28 MB), preto musíš byť online. "
                                "Potom už funguje aj bez internetu.",
                     text_color=TEXT, font=F(12), wraplength=244, justify="left", anchor="w").pack(
            padx=10, pady=8, anchor="w")

    def _make_ai_section(self, sc, row, key, title, glyph, first=False):
        """Rozbaľovacia sekcia v záložke AI Funkcie: vidno len názov, po kliknutí sa rozvinie obsah (vráti ho)."""
        outer = ctk.CTkFrame(sc, corner_radius=6, fg_color=BTN, border_width=1, border_color=BTN_BORDER)
        outer.grid(row=row, column=0, sticky="ew", padx=8, pady=(10 if first else 4, 4))
        outer.grid_columnconfigure(0, weight=1)
        hdr = ctk.CTkFrame(outer, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=12, pady=8)
        ic = ctk.CTkLabel(hdr, text="", image=self.glyph(glyph, 18))
        ic.pack(side="left", padx=(0, 8))
        tl = ctk.CTkLabel(hdr, text=title, text_color=TEXT, font=F(14, True))
        tl.pack(side="left")
        chev = ctk.CTkLabel(hdr, text="", image=self.glyph("down", 14))
        chev.pack(side="right")
        body = ctk.CTkFrame(outer, fg_color="transparent")
        body.grid_columnconfigure(0, weight=1)
        self.ai_sections[key] = {"body": body, "chev": chev, "open": False}
        for w in (hdr, ic, tl, chev):
            w.bind("<Button-1>", lambda e, k=key: self.toggle_ai_section(k))
        return body

    def toggle_ai_section(self, key, open_=None):
        s = self.ai_sections[key]
        want = (not s["open"]) if open_ is None else bool(open_)
        s["open"] = want
        if want:
            s["body"].grid(row=1, column=0, sticky="ew")
        else:
            s["body"].grid_remove()
        s["chev"].configure(image=self.glyph("up" if want else "down", 14))

    def show_ai_section(self, key):
        self.show_tab("ai")
        self.toggle_ai_section(key, True)

    def _style_model_key(self):
        for k, m in AI_STYLE_MODELS.items():
            if m["label"] == self.style_model_var.get():
                return k
        return "sanet"

    def _style_res(self):
        for lab, px in STYLE_RESOLUTIONS:
            if lab == self.style_res_var.get():
                return px
        return 768

    def ai_pick_style(self):
        p = filedialog.askopenfilename(
            parent=self, title="Vybrať štýlový obrázok", initialdir=self._start_dir(),
            filetypes=[("Obrázky", "*.png *.jpg *.jpeg *.bmp *.webp"), ("Všetky súbory", "*.*")])
        if not p:
            return
        try:
            with Image.open(p) as im:
                im.load()
                rgba = im.convert("RGBA")
            img = Image.alpha_composite(Image.new("RGBA", rgba.size, (255, 255, 255, 255)), rgba).convert("RGB")
        except Exception as ex:
            self.st_msg.configure(text="Obrázok sa nepodarilo otvoriť: %s" % ex)
            return
        img.thumbnail((2048, 2048), LANCZOS)
        self.st_img = img
        self.st_path = p
        th = img.copy()
        th.thumbnail((200, 110), LANCZOS)
        ci = ctk.CTkImage(light_image=th, dark_image=th, size=th.size)
        self.st_thumb.configure(image=ci)
        self.st_thumb._thumb_ref = ci
        self.st_name.configure(text=os.path.basename(p))
        self.st_msg.configure(text="Pripravené.")

    def style_set_busy(self, busy):
        self.st_running = busy
        self.st_run.configure(text="Zrušiť" if busy else "Zmeniť štýl",
                              fg_color=BTN_HOVER if busy else ACCENT,
                              hover_color=BTN_BORDER if busy else ACCENT_HOVER,
                              text_color=TEXT if busy else ACCENT_TEXT)
        if busy:
            self.busy_show(self.st_msg, self.style_start)
            self.st_bar.configure(mode="indeterminate")
            self.st_bar.start()
        else:
            self.busy_hide()
            self.st_bar.stop()
            self.st_bar.configure(mode="determinate")
            self.st_bar.set(0)

    def style_start(self):
        if self.st_running:
            self.st_cancel.set()
            self.st_msg.configure(text="Ruším…")
            return
        if self.ai_running:
            self.st_msg.configure(text="Beží odstraňovanie pozadia – počkaj, kým skončí.")
            return
        if self.up_running:
            self.st_msg.configure(text="Beží zvyšovanie rozlíšenia – počkaj, kým skončí.")
            return
        if self.stroke:
            return
        if self.st_img is None:
            self.st_msg.configure(text="Najprv vyber štýlový obrázok.")
            return
        self.commit_pending()
        layer = self.layer
        if layer.img.getchannel("A").getbbox() is None:
            self.st_msg.configure(text="Aktívna vrstva je prázdna – nie je čo štylizovať.")
            return
        self.st_target = layer
        base = Image.new("RGBA", layer.img.size, (255, 255, 255, 255))
        self.st_base = Image.alpha_composite(base, layer.img).convert("RGB")
        params = {"model": self._style_model_key(), "device": self._ai_device_key(), "max_side": self._style_res()}
        self.st_queue = queue.Queue()
        self.st_cancel = threading.Event()
        self.style_set_busy(True)
        self.st_msg.configure(text="Začínam…")
        threading.Thread(target=self._style_worker,
                         args=(self.st_queue, self.st_cancel, params, self.st_base, self.st_img),
                         daemon=True).start()
        self.after(80, self._style_poll)

    def _style_worker(self, q, cancel, params, content, style):
        try:
            spec = AI_STYLE_MODELS[params["model"]]
            if not style_model_ready(spec):
                q.put(("msg", "Pripravujem model %s… (pri prvom použití)" % spec["short"]))
                download_style_model(spec, lambda d, t: q.put(("dl", d, t)), cancel)
            if cancel.is_set():
                raise AICancelled()
            q.put(("msg", "Mením štýl (%s)… to môže chvíľu trvať." % spec["short"]))
            out = self.style_engine.stylize(params["model"], content, style, params["device"], params["max_side"])
            q.put(("done", out, self.style_engine.summary()))
        except AICancelled:
            q.put(("cancel",))
        except AIError as ex:
            q.put(("error", str(ex)))
        except Exception as ex:
            q.put(("error", "Neočakávaná chyba: %s" % ex))

    def _style_poll(self):
        try:
            while True:
                m = self.st_queue.get_nowait()
                kind = m[0]
                if kind == "msg":
                    self.st_bar.configure(mode="indeterminate")
                    self.st_bar.start()
                    self.st_msg.configure(text=m[1])
                elif kind == "dl":
                    d, t = m[1], m[2]
                    if d == -3:
                        self.st_bar.configure(mode="indeterminate")
                        self.st_bar.start()
                        self.st_msg.configure(text="Prevádzam váhy SANet na ONNX… robí sa iba raz a môže trvať "
                                                   "chvíľu.")
                    elif d < 0:
                        self.st_msg.configure(text="Overujem stiahnutý model…")
                    elif t > 0:
                        self.st_bar.stop()
                        self.st_bar.configure(mode="determinate")
                        self.st_bar.set(d / float(t))
                        self.st_msg.configure(text="Sťahujem model… %d / %d MB" % (d >> 20, t >> 20))
                elif kind == "done":
                    self.style_set_busy(False)
                    self._style_apply(m[1], m[2] if len(m) > 2 else "")
                    return
                elif kind == "cancel":
                    self.style_set_busy(False)
                    self.st_msg.configure(text="Zrušené.")
                    return
                elif kind == "error":
                    self.style_set_busy(False)
                    self.st_msg.configure(text=m[1])
                    return
        except queue.Empty:
            pass
        self.after(80, self._style_poll)

    def _style_apply(self, result, summary=""):
        layer = self.st_target
        if layer not in self.layers or layer.img.size != result.size:
            self.st_msg.configure(text="Vrstva sa medzitým zmenila, skús to znova.")
            return
        k = float(self.st_strength.get()) / 100.0
        mixed = result if k >= 0.999 else Image.blend(self.st_base, result, k)
        out = mixed.convert("RGBA")
        out.putalpha(layer.img.getchannel("A"))
        if self.st_newlayer.get():
            st = self.capture_state()
            self.layer_counter += 1
            L = Layer("Nový štýl", out)
            idx = self.layers.index(layer)
            self.layers.insert(idx + 1, L)
            layer.visible = False
            self.active = idx + 1
            self.push_entry(st)
            self.rebuild_layers_ui()
        else:
            box = (0, 0) + layer.img.size
            self.push_entry({"t": "px", "layer": layer, "box": box, "img": layer.img.copy()})
            layer.img.paste(out, (0, 0))
            self.update_thumb(layer)
        self.redraw()
        self.st_msg.configure(text="Hotovo (%s)." % summary if summary else "Hotovo.")
        self.toast("Štýl zmenený")
    def _build_device_card(self, sc):
        """Spoločný výber zariadenia (GPU / CPU) pre všetky AI funkcie."""
        card = ctk.CTkFrame(sc, corner_radius=6, fg_color=BTN, border_width=1, border_color=BTN_BORDER)
        card.grid(row=0, column=0, sticky="ew", padx=8, pady=(10, 4))
        card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(card, text="Zariadenie pre AI funkcie", text_color=TEXT, font=F(14, True), anchor="w").grid(
            row=0, column=0, sticky="w", padx=12, pady=(8, 4))
        self.ai_dev_var = tk.StringVar(value=AI_DEVICES[0][1])
        Dropdown(card, self, [d[1] for d in AI_DEVICES], variable=self.ai_dev_var,
                 command=lambda _v: self.ai_refresh_status()).grid(row=1, column=0, sticky="ew", padx=12)
        self.ai_dev_label = ctk.CTkLabel(card, text="Zisťujem zariadenie…", text_color=TEXT_SOFT, font=F(12),
                                         wraplength=236, justify="left", anchor="w")
        self.ai_dev_label.grid(row=2, column=0, sticky="w", padx=12, pady=(6, 10))
        self.ai_copy_btn = ctk.CTkButton(card, text="Skopírovať príkaz na inštaláciu GPU (DirectML)", height=26,
                                         corner_radius=4, font=F(11), fg_color=BTN_HOVER, hover_color=BTN_BORDER,
                                         text_color=TEXT, command=self.ai_copy_gpu_cmd)

    def _build_upscale_card(self, sc):
        card = self._make_ai_section(sc, 3, "up", "Zvýšiť rozlíšenie", "upscale")
        ctk.CTkLabel(card, text="Lokálna AI zväčší a zostrí aktívnu vrstvu. Plátno a ostatné vrstvy sa zväčšia na "
                                "rovnakú veľkosť. Obrázok sa nikam neodosiela.",
                     text_color=TEXT_SOFT, font=F(12), wraplength=236, justify="left", anchor="w").grid(
            row=1, column=0, sticky="w", padx=12, pady=(2, 8))

        def lab(text, row):
            ctk.CTkLabel(card, text=text, text_color=TEXT_SOFT, font=F(12), anchor="w").grid(
                row=row, column=0, sticky="w", padx=12, pady=(4, 0))
        lab("Model", 2)
        self.up_model_var = tk.StringVar(value=AI_UPSCALE_MODELS["x4plus"]["label"])
        Dropdown(card, self, [m["label"] for m in AI_UPSCALE_MODELS.values()], variable=self.up_model_var,
                 command=lambda _v: None).grid(row=3, column=0, sticky="ew", padx=12)
        lab("Zväčšenie", 4)
        self.up_factor_var = tk.StringVar(value=UPSCALE_FACTORS[0][0])
        Dropdown(card, self, [f[0] for f in UPSCALE_FACTORS], variable=self.up_factor_var,
                 command=lambda _v: None).grid(row=5, column=0, sticky="ew", padx=12)
        self.up_run = ctk.CTkButton(card, text="Zvýšiť rozlíšenie", height=34, corner_radius=4, font=F(13, True),
                                    fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ACCENT_TEXT,
                                    command=self.up_start)
        self.up_run.grid(row=6, column=0, sticky="ew", padx=12, pady=(12, 0))
        self.up_bar = ctk.CTkProgressBar(card, height=6, corner_radius=3, progress_color=ACCENT)
        self.up_bar.set(0)
        self.up_bar.grid(row=7, column=0, sticky="ew", padx=12, pady=(10, 0))
        self.up_msg = ctk.CTkLabel(card, text="Pripravené.", text_color=TEXT_SOFT, font=F(12), wraplength=236,
                                   justify="left", anchor="w")
        self.up_msg.grid(row=8, column=0, sticky="w", padx=12, pady=(4, 8))
        note = ctk.CTkFrame(card, corner_radius=6, fg_color="transparent", border_width=1, border_color=ACCENT)
        note.grid(row=9, column=0, sticky="ew", padx=8, pady=(4, 10))
        ctk.CTkLabel(note, text="Pri prvom použití sa model stiahne z internetu (Real-ESRGAN x4 Plus približne "
                                "64 MB, General približne 5 MB, Anime 6B približne 18 MB), preto musíš byť online. "
                                "Potom už funguje aj bez internetu.",
                     text_color=TEXT, font=F(12), wraplength=244, justify="left", anchor="w").pack(
            padx=10, pady=8, anchor="w")

    def _up_model_key(self):
        for k, m in AI_UPSCALE_MODELS.items():
            if m["label"] == self.up_model_var.get():
                return k
        return "x4plus"

    def _up_factor(self):
        for lab, k in UPSCALE_FACTORS:
            if lab == self.up_factor_var.get():
                return k
        return 2

    def up_set_busy(self, busy):
        self.up_running = busy
        self.up_run.configure(text="Zrušiť" if busy else "Zvýšiť rozlíšenie",
                              fg_color=BTN_HOVER if busy else ACCENT,
                              hover_color=BTN_BORDER if busy else ACCENT_HOVER,
                              text_color=TEXT if busy else ACCENT_TEXT)
        if busy:
            self.busy_show(self.up_msg, self.up_start)
            self.up_bar.configure(mode="indeterminate")
            self.up_bar.start()
        else:
            self.busy_hide()
            self.up_bar.stop()
            self.up_bar.configure(mode="determinate")
            self.up_bar.set(0)

    def up_start(self):
        if self.up_running:
            self.up_cancel.set()
            self.up_msg.configure(text="Ruším…")
            return
        if self.ai_running:
            self.up_msg.configure(text="Beží odstraňovanie pozadia – počkaj, kým skončí.")
            return
        if self.st_running:
            self.up_msg.configure(text="Beží zmena štýlu – počkaj, kým skončí.")
            return
        if self.stroke:
            return
        self.commit_pending()
        layer = self.layer
        if layer.img.getchannel("A").getbbox() is None:
            self.up_msg.configure(text="Aktívna vrstva je prázdna – nie je čo zväčšiť.")
            return
        k = self._up_factor()
        W, H = self.doc_size
        if W * k > UP_MAX_SIDE or H * k > UP_MAX_SIDE or W * k * H * k > UP_MAX_PIXELS:
            self.up_msg.configure(text="Výsledok by bol príliš veľký (najviac %d px na stranu a %d Mpx). "
                                       "Zvoľ menšie zväčšenie." % (UP_MAX_SIDE, UP_MAX_PIXELS // 1_000_000))
            return
        self.up_target = layer
        self.up_src_size = (W, H)
        params = {"model": self._up_model_key(), "device": self._ai_device_key(), "factor": k}
        self.up_queue = queue.Queue()
        self.up_cancel = threading.Event()
        self.up_set_busy(True)
        self.up_msg.configure(text="Začínam…")
        threading.Thread(target=self._up_worker,
                         args=(self.up_queue, self.up_cancel, params, layer.img.copy()), daemon=True).start()
        self.after(80, self._up_poll)

    def _up_worker(self, q, cancel, params, img):
        try:
            spec = AI_UPSCALE_MODELS[params["model"]]
            if not ai_model_ready(spec):
                q.put(("msg", "Pripravujem model %s… (pri prvom použití)" % spec["short"]))
                download_model(spec, lambda d, t: q.put(("dl", d, t)), cancel)
            if cancel.is_set():
                raise AICancelled()
            q.put(("msg", "Zväčšujem obrázok (%s)…" % spec["short"]))
            out = self.upscale_engine.upscale(params["model"], img, params["factor"], params["device"],
                                              lambda d, t: q.put(("prog", d, t)), cancel)
            q.put(("done", out, self.upscale_engine.summary()))
        except AICancelled:
            q.put(("cancel",))
        except AIError as ex:
            q.put(("error", str(ex)))
        except Exception as ex:
            q.put(("error", "Neočakávaná chyba: %s" % ex))

    def _up_poll(self):
        try:
            while True:
                m = self.up_queue.get_nowait()
                kind = m[0]
                if kind == "msg":
                    self.up_bar.configure(mode="indeterminate")
                    self.up_bar.start()
                    self.up_msg.configure(text=m[1])
                elif kind == "dl":
                    d, t = m[1], m[2]
                    if d < 0:
                        self.up_msg.configure(text="Overujem stiahnutý model…")
                    elif t > 0:
                        self.up_bar.stop()
                        self.up_bar.configure(mode="determinate")
                        self.up_bar.set(d / float(t))
                        self.up_msg.configure(text="Sťahujem model… %d / %d MB" % (d >> 20, t >> 20))
                elif kind == "prog":
                    d, t = m[1], m[2]
                    self.up_bar.stop()
                    self.up_bar.configure(mode="determinate")
                    self.up_bar.set(d / float(max(1, t)))
                    self.up_msg.configure(text="Zväčšujem… dlaždica %d / %d" % (d, t))
                elif kind == "done":
                    self.up_set_busy(False)
                    self._up_apply(m[1], m[2] if len(m) > 2 else "")
                    return
                elif kind == "cancel":
                    self.up_set_busy(False)
                    self.up_msg.configure(text="Zrušené.")
                    return
                elif kind == "error":
                    self.up_set_busy(False)
                    self.up_msg.configure(text=m[1])
                    return
        except queue.Empty:
            pass
        self.after(80, self._up_poll)

    def _up_apply(self, result, summary=""):
        layer = self.up_target
        if layer not in self.layers or self.doc_size != self.up_src_size:
            self.up_msg.configure(text="Vrstva sa medzitým zmenila, skús to znova.")
            return
        tw, th = result.size
        st = self.capture_state(heavy=True)
        for L in self.layers:
            if L is layer:
                L.img = result
            else:
                L.img = L.img.resize((tw, th), LANCZOS)
        self.push_entry(st)
        self.fit = True
        self.layout_view()
        self.redraw()
        self.rebuild_layers_ui()
        self.up_msg.configure(text="Hotovo (%s). Plátno má teraz %d × %d px." % (summary, tw, th))
        self.toast("Rozlíšenie zvýšené")

    MENU_ORDER = ("Súbor", "Úpravy", "Obrázok", "Vrstva", "AI Funkcie", "Zobraziť", "Pomocník")
    def _menu_items(self, label):
        n = len(self.layers)
        sel = bool(self.pend and self.pend.get("type") == "sel")
        if label == "Súbor":
            return [("cmd", "Nový", "Ctrl+N", self.new_drawing, True, "plus"),
                    ("cmd", "Otvoriť…", "Ctrl+O", self.open_file, True, None),
                    ("sub", "Otvoriť nedávne", lambda: self.recent_menu_items()[1:]),
                    ("sep",),
                    ("cmd", "Uložiť", "Ctrl+S", self.save, True, None),
                    ("cmd", "Uložiť ako…", "Ctrl+Shift+S", self.save_as, True, None),
                    ("sep",),
                    ("check", "Automatické ukladanie (každú minútu)", self.autosave_on, self.toggle_autosave),
                    ("sep",),
                    ("cmd", "Koniec", "Alt+F4", self.on_close, True, None)]
        if label == "Úpravy":
            return [("cmd", "Späť", "Ctrl+Z", self.do_undo, bool(self.undo_stack or self.pend), "undo"),
                    ("cmd", "Znova", "Ctrl+Y", self.do_redo, bool(self.redo_stack and not self.pend), "redo"),
                    ("sep",),
                    ("cmd", "Vystrihnúť", "Ctrl+X", lambda: self.do_copy(cut=True), sel, None),
                    ("cmd", "Kopírovať", "Ctrl+C", self.do_copy, True, None),
                    ("cmd", "Vložiť", "Ctrl+V", self.do_paste, True, None),
                    ("cmd", "Vložiť ako novú vrstvu", "Ctrl+Shift+V", lambda: self.do_paste(new_layer=True), True, None),
                    ("sep",),
                    ("cmd", "Vybrať všetko", "Ctrl+A", self.select_all, True, None),
                    ("cmd", "Invertovať výber", "Ctrl+Shift+M", self.invert_selection, sel, "invert"),
                    ("sep",),
                    ("cmd", "Potvrdiť tvar / výber / orezanie", "Enter", self.confirm_pending, bool(self.pend), None),
                    ("cmd", "Zrušiť úpravu", "Esc", self.cancel_pending, bool(self.pend), None),
                    ("cmd", "Vymazať výber", "Del", self.delete_selection, sel, "trash")]
        if label == "Obrázok":
            return [("cmd", "Veľkosť plátna…", "", self.resize_canvas, True, None),
                    ("cmd", "Orezať…", "", self.start_crop, True, "crop"),
                    ("sep",),
                    ("cmd", "Šablóny…", "", self.open_templates, True, None)]
        if label == "Vrstva":
            return [("cmd", "Nová vrstva", "", self.add_layer, True, "plus"),
                    ("cmd", "Duplikovať vrstvu", "Ctrl+J", self.duplicate_layer, True, "copy"),
                    ("cmd", "Premenovať vrstvu", "F2", self.rename_layer, True, None),
                    ("sep",),
                    ("cmd", "Posunúť vyššie", "", lambda: self.move_layer(1), self.active < n - 1, "up"),
                    ("cmd", "Posunúť nižšie", "", lambda: self.move_layer(-1), self.active > 0, "down"),
                    ("cmd", "Spojiť s nižšou", "", self.merge_down, self.active > 0, "merge"),
                    ("sep",),
                    ("cmd", "Zmazať vrstvu", "", self.delete_layer, n > 1, "trash")]
        if label == "AI Funkcie":
            return [("cmd", "Odstrániť pozadie…", "", lambda: self.show_ai_section("bg"), True, "sparkle"),
                    ("cmd", "Zmeniť štýl…", "", lambda: self.show_ai_section("style"), True, "brush"),
                    ("cmd", "Zvýšiť rozlíšenie…", "", lambda: self.show_ai_section("up"), True, "upscale"),
                    ("cmd", "Inteligentná guma…", "", lambda: self.show_ai_section("erase"), True, "eraser")]
        if label == "Zobraziť":
            dark = self.mode == "dark"
            return [("cmd", "Priblížiť", "Ctrl +", lambda: self.zoom_by(1.25), True, None),
                    ("cmd", "Oddialiť", "Ctrl −", lambda: self.zoom_by(0.8), True, None),
                    ("cmd", "Prispôsobiť oknu", "Ctrl 0", self.zoom_fit, True, None),
                    ("cmd", "Skutočná veľkosť (100 %)", "Ctrl 1", lambda: self.zoom_to(1.0), True, None),
                    ("check", "Mriežka pixelov", self.show_grid, self.toggle_grid),
                    ("sep",),
                    ("check", "Tmavý motív", dark, lambda: self.on_theme("Tmavý")),
                    ("check", "Svetlý motív", not dark, lambda: self.on_theme("Svetlý")),
                    ("sep",),
                    ("sub", "Jazyk", lambda: [
                        ("check", "Slovenčina", self.language == LANGUAGE_SK,
                         lambda: self.change_language(LANGUAGE_SK)),
                        ("check", "English", self.language == LANGUAGE_EN,
                         lambda: self.change_language(LANGUAGE_EN))])]
        if label == "Pomocník":
            return [("cmd", "O programe Crayon", "", self.show_about, True, None)]
        return []
    def _open_menu(self, label, btn):
        same = self._menu is not None and self._menu_label == label
        self._close_menu()
        if not same:
            self._show_menu(label)
    def _show_menu(self, label):
        btn = self.menu_btns[label]
        self._menu_label = label
        btn.configure(fg_color=BTN_SELECTED)
        self._menu = DropMenu(self, self._menu_items(label), btn, self.menubar,
                              on_close=lambda l=label: self._menu_closed(l))
    def _menu_closed(self, label):
        self.after(20, self._focus_if_lost)
        if self._menu_label == label:
            self._menu = None
            self._menu_label = None
        try:
            self.menu_btns[label].configure(fg_color="transparent")
        except tk.TclError:
            pass
    def _close_menu(self):
        if self._menu is not None:
            self._menu.close()
    def _menu_label_at(self, xr, yr):
        for lab, b in self.menu_btns.items():
            if (b.winfo_rootx() <= xr < b.winfo_rootx() + b.winfo_width() and
                    self.menubar.winfo_rooty() <= yr < self.menubar.winfo_rooty() + self.menubar.winfo_height()):
                return lab
        return None
    def _menu_outside_click(self, xr, yr):
        cur = self._menu_label
        self._close_menu()
        lab = self._menu_label_at(xr, yr)
        if lab and lab != cur:
            self.after(15, lambda: self._show_menu(lab))
    def _menu_hover(self, xr, yr):
        lab = self._menu_label_at(xr, yr)
        if lab and lab != self._menu_label and not self._menu_switching:
            self._menu_switching = True

            def go():
                self._menu_switching = False
                self._close_menu()
                self._show_menu(lab)
            self.after_idle(go)
    def _menu_step(self, d):
        if self._menu_label is None:
            return
        i = (self.MENU_ORDER.index(self._menu_label) + d) % len(self.MENU_ORDER)
        lab = self.MENU_ORDER[i]
        self._close_menu()
        self.after_idle(lambda: self._show_menu(lab))
    # ---------- kontextové menu (pravé tlačidlo myši na plátne) ----------
    def on_context(self, e):
        self.open_context(e.x, e.y, e.x_root, e.y_root)

    def _ctx_outside(self, xr, yr, num):
        """Pravý klik mimo otvoreného menu na plátne ho otvorí na novom mieste."""
        if num != 3:
            return
        try:
            w = self.winfo_containing(xr, yr)
        except Exception:
            return
        if w is self.canvas:
            self.open_context(xr - self.canvas.winfo_rootx(), yr - self.canvas.winfo_rooty(), xr, yr)

    def _ctx_closed(self):
        self._ctx = None
        try:
            self.canvas.focus_set()
        except tk.TclError:
            pass

    def open_context(self, cx, cy, xr, yr):
        if self.stroke or self.pdrag or self._pan:
            return
        self._close_menu()
        if self._ctx is not None:
            self._ctx.close()
        self.canvas.focus_set()
        self._ctx = DropMenu(self, self._context_items(cx, cy), None, None, on_close=self._ctx_closed,
                             pos=(xr, yr), nav=False, on_outside=self._ctx_outside)

    def _context_items(self, cx, cy):
        p = self.pend
        hit = bool(p and self.pend_hit(cx, cy))
        if p and p["type"] == "text" and hit:
            return self.text_context_items()
        if p and p["type"] == "sel" and hit:
            return [("cmd", "Vystrihnúť", "Ctrl+X", lambda: self.do_copy(cut=True), True, None),
                    ("cmd", "Kopírovať", "Ctrl+C", self.do_copy, True, None),
                    ("cmd", "Vložiť", "Ctrl+V", self.do_paste, True, None),
                    ("cmd", "Invertovať výber", "Ctrl+Shift+M", self.invert_selection, True, "invert"),
                    ("cmd", "Vymazať výber", "Del", self.delete_selection, True, "trash"),
                    ("cmd", "Inteligentná guma", "", self.erase_start, True, "eraser"),
                    ("sep",),
                    ("cmd", "Vybrať všetko", "Ctrl+A", self.select_all, True, None),
                    ("sep",),
                    ("cmd", "Potvrdiť výber", "Enter", self.commit_pending, True, None),
                    ("cmd", "Zrušiť úpravu", "Esc", self.cancel_pending, True, None)]
        if p and p["type"] == "shape" and hit:
            return [("cmd", "Kopírovať tvar", "Ctrl+C", self.do_copy, True, "copy"),
                    ("sep",),
                    ("cmd", "Potvrdiť tvar", "Enter", self.confirm_pending, True, None),
                    ("cmd", "Zrušiť úpravu", "Esc", self.cancel_pending, True, None)]
        items = []
        if p:
            what = translate({"sel": "výber", "text": "text", "crop": "orezanie"}.get(p["type"], "tvar"))
            items += [("cmd", translate("Potvrdiť ") + what, "Enter", self.confirm_pending, True, None),
                      ("cmd", "Zrušiť úpravu", "Esc", self.cancel_pending, True, None),
                      ("sep",)]
        items += [("cmd", "Vložiť", "Ctrl+V", self.do_paste, True, None),
                  ("cmd", "Vložiť ako novú vrstvu", "Ctrl+Shift+V", lambda: self.do_paste(new_layer=True), True, None),
                  ("cmd", "Vybrať všetko", "Ctrl+A", self.select_all, True, None),
                  ("sep",),
                  ("cmd", "Späť", "Ctrl+Z", self.do_undo, bool(self.undo_stack or self.pend), "undo"),
                  ("cmd", "Znova", "Ctrl+Y", self.do_redo, bool(self.redo_stack and not self.pend), "redo"),
                  ("sep",),
                  ("cmd", "Priblížiť", "Ctrl +", lambda: self.zoom_by(1.25, cx, cy), True, None),
                  ("cmd", "Oddialiť", "Ctrl −", lambda: self.zoom_by(0.8, cx, cy), True, None),
                  ("cmd", "Prispôsobiť oknu", "Ctrl 0", self.zoom_fit, True, None),
                  ("cmd", "Skutočná veľkosť (100 %)", "Ctrl 1", lambda: self.zoom_to(1.0, cx, cy), True, None),
                  ("check", "Mriežka pixelov", self.show_grid, self.toggle_grid)]
        return items


    def show_about(self):
        dlg = AboutDialog(self, self._logo_image(64))
        self.wait_window(dlg)
    def update_status_hint(self, text=None):
        if text is None:
            text = TOOL_HINTS.get(self.tool, "")
            if self.tool in SHAPES:
                text = text or "Ťahaním nakresli tvar. Potom ho môžeš presúvať a meniť; potvrdíš klikom mimo tvaru."
        self.status_tool.configure(text=text)
    def _typing(self):
        """True, ak sa práve píše do textového poľa (klávesové skratky vtedy nesmú zasahovať)."""
        try:
            return isinstance(self.focus_get(), tk.Entry)
        except Exception:
            return False
    def _key(self, fn):
        return lambda e: None if self._typing() else fn()
    def _bind_keys(self):
        self.bind("<Control-z>", lambda e: self.do_undo())
        self.bind("<Control-Z>", lambda e: self.do_undo())
        self.bind("<Control-y>", lambda e: self.do_redo())
        self.bind("<Control-Y>", lambda e: self.do_redo())
        self.bind("<Control-s>", lambda e: self.save())
        self.bind("<Control-S>", lambda e: self.save_as())
        self.bind("<Control-o>", lambda e: self.open_file())
        self.bind("<Control-n>", lambda e: self.new_drawing())
        self.bind("<Escape>", lambda e: self.cancel_pending())
        self.bind("<Return>", self._key(self.confirm_pending))
        self.bind("<KP_Enter>", self._key(self.confirm_pending))
        for k in ("j", "J"):
            self.bind("<Control-%s>" % k, self._key(self.duplicate_layer))
        self.bind("<Delete>", self._key(self.delete_selection))
        self.bind("<F2>", self._key(self.rename_layer))
        for tid, _lab, key in TOOLS:
            for k in (key.lower(), key.upper()):
                self.bind("<KeyPress-%s>" % k, self._key(lambda t=tid: self.set_tool(t)))
        for k in ("x", "X"):
            self.bind("<Control-%s>" % k, self._key(lambda: self.do_copy(cut=True)))
        for k in ("c", "C"):
            self.bind("<Control-%s>" % k, self._key(self.do_copy))
        for k in ("a", "A"):
            self.bind("<Control-%s>" % k, self._key(self.select_all))
        for k in ("m", "M"):
            self.bind("<Control-Shift-%s>" % k, self._key(self.invert_selection))
        self.bind("<Control-v>", self._key(self.do_paste))
        self.bind("<Control-V>", self._key(lambda: self.do_paste(new_layer=True)))
        self.bind("<Control-Key-0>", self._key(self.zoom_fit))
        self.bind("<Control-Key-1>", self._key(lambda: self.zoom_to(1.0)))
        for k in ("plus", "equal", "KP_Add"):
            self.bind("<Control-%s>" % k, self._key(lambda: self.zoom_by(1.25)))
        for k in ("minus", "KP_Subtract"):
            self.bind("<Control-%s>" % k, self._key(lambda: self.zoom_by(0.8)))
        self.bind("<KeyPress-space>", self._key(self._space_on))
        self.bind("<KeyRelease-space>", lambda e: self._space_off())
        self.bind("<bracketleft>", self._key(lambda: self.change_size(-self.size_step())))
        self.bind("<bracketright>", self._key(lambda: self.change_size(self.size_step())))
        self.canvas.bind("<Key>", self.text_key)          # písanie do textového rámčika (nástroj Text)
    def _apply_tool_cursor(self):
        try:
            self.canvas.configure(cursor="none" if self.tool in RING_TOOLS
                                  else ("xterm" if self.tool == "text" else "crosshair"))
        except tk.TclError:
            self.canvas.configure(cursor="crosshair")
        self._hover_cursor = None
    def set_tool(self, tool):
        if tool != self.tool:
            self.commit_pending()
        if tool != "picker":
            self.prev_tool = tool
        self.tool = tool
        for tid, b in self.tool_btns.items():
            b.configure(fg_color=BTN_SELECTED if tid == tool else "transparent")
        self._apply_tool_cursor()
        self.canvas.delete("ring")
        self.update_options_bar()
        self.update_status_hint()
        self.update_size_preview()
    def update_options_bar(self):
        info = {t[0]: t for t in TOOLS}[self.tool]
        self.opt_icon.configure(image=self.glyph(self.tool, 18))
        self.opt_name.configure(text=info[1])
        self.invert_btn.pack_forget()
        self.ratio_switch.pack_forget()
        pend = self.pend
        if pend and pend.get("type") == "sel":
            if not pend.get("paste"):
                self.invert_btn.pack(side="left", padx=(4, 8), pady=4, after=self.opt_name)
            self.ratio_switch.pack(side="left", padx=(8, 0))
        for w in (self.opt_sep, self.size_box, self.fill_box, self.text_opts):
            w.pack_forget()
        if self.tool in ("fill", "picker", "select", "rectsel"):
            return
        self.opt_sep.pack(side="left", padx=12)
        if self.tool == "text":
            self.text_opts.pack(side="left")
            return
        self.size_caption.configure(text="Hrúbka" if self.tool in SHAPES else "Veľkosť")
        self.size_box.pack(side="left")
        if self.tool in ("curve", "rect", "triangle", "ellipse", "star"):
            self.fill_box.pack(side="left", padx=(24, 0))
    def _save_keep_ratio(self):
        self.settings["pomer_stran"] = bool(self.keep_ratio.get())
        save_settings(self.settings)
        self.canvas.focus_set()
    def eff_width(self, tool=None):
        t = tool or self.tool
        s = self.size
        return {
            "pencil": max(1.5, s * 0.35),
            "brush": s * 1.2,
            "crayon": s * 1.3,
            "fixka": s * 0.8,
            "spray": s * 3.0,
            "marker": s * 2.0,
            "eraser": s * 1.8,
        }.get(t, max(2.0, s * 0.6))
    @staticmethod
    def size_to_t(size):
        return math.sqrt(max(0.0, (size - 1.0) / (MAX_SIZE - 1.0)))
    @staticmethod
    def t_to_size(t):
        return int(round(1 + (MAX_SIZE - 1) * t * t))
    def on_size_slider(self, value):
        self.set_size(self.t_to_size(value), from_slider=True)
    def set_size(self, value, from_slider=False):
        self.size = max(1, min(MAX_SIZE, int(value)))
        if not from_slider:
            self.size_slider.set(self.size_to_t(self.size))
        self.update_size_preview()
        self.refresh_pending()
    def _on_size_entry(self, e=None):
        try:
            v = int(float(self.size_var.get().strip().replace(",", ".")))
        except ValueError:
            v = self.size
        self.set_size(v)
        self.size_var.set(str(self.size))
        if e is not None and getattr(e, "keysym", "") == "Return":
            self.canvas.focus_set()
    def change_size(self, delta):
        self.set_size(self.size + delta)
    def size_step(self):
        return max(2, int(round(self.size * 0.12)))
    def update_size_preview(self):
        try:
            editing = self.focus_get() is getattr(self.size_entry, "_entry", None)
        except Exception:
            editing = False
        if not editing:
            self.size_var.set(str(self.size))
    def set_color(self, c, remember=True):
        self.color = tuple(int(v) for v in c[:3])
        h = hexc(self.color)
        for b in (self.cur_swatch, self.fg_btn):
            b.configure(fg_color=h, hover_color=h)
        self.hex_label.configure(text=h.upper())
        self.rgb_label.configure(text="RGB  %d, %d, %d" % self.color)
        for ph, b in self.swatch_btns.items():
            if ph == h:
                b.configure(border_width=2, border_color=TEXT)
            else:
                b.configure(border_width=1, border_color=("#b5b5b5", "#555555"))
        if remember:
            if h in self.recent:
                self.recent.remove(h)
            self.recent.insert(0, h)
            del self.recent[12:]
            self.refresh_recent()
        self.update_size_preview()
        self.refresh_pending()
    def on_swatch(self, h):
        self.set_color(rgb(h))
        if self.tool in ("eraser", "picker"):
            self.set_tool("brush")
    def pick_custom_color(self):
        dlg = ColorDialog(self, self.color, self.mode, self.recent)
        self.wait_window(dlg)
        if dlg.result:
            self.set_color(dlg.result)
            if self.tool in ("eraser", "picker"):
                self.set_tool("brush")
    def on_theme(self, value):
        self.mode = "dark" if value == "Tmavý" else "light"
        ctk.set_appearance_mode(self.mode)
        self.settings["rezim"] = self.mode
        save_settings(self.settings)
        self.apply_workspace_colors()
        self.redraw()
    def change_language(self, language):
        if language not in (LANGUAGE_EN, LANGUAGE_SK):
            return
        if language == current_language():
            return
        popup = getattr(self, "_popup", None)
        if popup is not None:
            popup.close()
        if self._ctx is not None:
            self._ctx.close()
        self.language = set_language(language)
        self.settings["language"] = self.language
        save_settings(self.settings)

        def update_tree(widget):
            try:
                old_text = widget.cget("text")
            except Exception:
                old_text = None
            if isinstance(old_text, str) and old_text:
                new_text = translate(old_text)
                if new_text != old_text:
                    try:
                        widget.configure(text=new_text)
                    except Exception:
                        pass
            for child in widget.winfo_children():
                update_tree(child)

        update_tree(self)
        self.update_title()
        self.update_status()
        self.update_status_hint()
        self.update_options_bar()
        self.rebuild_layers_ui()
        self.ai_refresh_status()
        self.canvas.delete("toast")
        self.toast("Jazyk zmenený na angličtinu" if language == LANGUAGE_EN else "Language changed to Slovak")
    def live_color(self, tool):
        if tool == "eraser":
            return "#ffffff"
        if tool == "marker":
            return hexc(blend(self.color, 0.45))
        if tool == "crayon":
            return hexc(blend(self.color, 0.92))
        return hexc(self.color)
    def on_move(self, e):
        self.update_ring(e)
        self.update_hover(e)
    def update_ring(self, e):
        self.canvas.delete("ring")
        if self.tool not in RING_TOOLS or self.space_down or self._pan:
            return
        r = max(2.0, self.eff_width() * self.scale / 2.0)
        self.canvas.create_oval(e.x - r, e.y - r, e.x + r, e.y + r,
                                outline="#ffffff", width=3, tags="ring")
        self.canvas.create_oval(e.x - r, e.y - r, e.x + r, e.y + r,
                                outline="#20222c", width=1, tags="ring")
        self.canvas.create_oval(e.x - 1.5, e.y - 1.5, e.x + 1.5, e.y + 1.5,
                                fill="#20222c", outline="", tags="ring")
    def ensure_active_visible(self):
        if not self.layer.visible:
            self.layer.visible = True
            self.update_eye(self.layer)
            self.redraw()
    def on_press(self, e):
        self.canvas.focus_set()
        if self.stroke or self.pdrag or self._pan:
            return
        if self.space_down:
            self.pan_start(e)
            return
        if self.adj is not None or self._adj_job is not None:
            self.adj_commit()
        if self.pend:
            hit = self.pend_hit(e.x, e.y)
            if hit:
                self.start_pend_drag(hit, e)
                return
            if self.pend["type"] == "crop":
                return                     # orezanie sa potvrdzuje Enterom, nie klikom vedľa
            self.commit_pending()          # klik vedľa = potvrdenie
        x, y = self.to_doc(e.x, e.y)
        t = self.tool

        if t == "picker":
            if self.inside(x, y):
                self.set_color(compose_layers(self.layers).getpixel((int(x), int(y))))
            self.set_tool(self.prev_tool if self.prev_tool != "eraser" else "brush")
            return

        self.ensure_active_visible()

        if t == "fill":
            if self.inside(x, y):
                self.canvas.configure(cursor="watch")
                self.update_idletasks()
                comp = compose_layers(self.layers)
                mask = None
                if tuple(comp.getpixel((int(x), int(y)))) != tuple(self.color):
                    mask = fill_region_mask(comp, int(x), int(y))
                self.canvas.configure(cursor="crosshair")
                if mask is not None:
                    bbox = mask.getbbox()
                    if bbox:
                        self.paint_mask(self.layer, mask.crop(bbox), (bbox[0], bbox[1]), self.color)
            return

        self.stroke = {"tool": t, "pts": [(x, y)], "dots": [], "start": (x, y), "pos": (x, y)}
        w = self.eff_width() * self.scale
        if t in FREEHAND:
            r = max(0.5, w / 2.0)
            self.canvas.create_oval(e.x - r, e.y - r, e.x + r, e.y + r, tags="live",
                                    fill=self.live_color(t), outline="")
        elif t == "spray":
            self.spray_at(x, y)
            self._spray_loop()
    def on_drag(self, e):
        if self._pan:
            self.pan_move(e)
            return
        self.update_ring(e)
        if self.pdrag:
            self.pend_drag_to(e)
            return
        s = self.stroke
        if not s:
            return
        x, y = self.to_doc(e.x, e.y)
        t = s["tool"]
        if t in FREEHAND:
            lx, ly = s["pts"][-1]
            if (x - lx) ** 2 + (y - ly) ** 2 < 1.0:
                return
            s["pts"].append((x, y))
            cx0, cy0 = self.to_canvas(lx, ly)
            self.canvas.create_line(
                cx0, cy0, e.x, e.y, fill=self.live_color(t),
                width=max(1.0, self.eff_width() * self.scale), capstyle="round",
                joinstyle="round", tags="live")
        elif t == "select":
            lx, ly = s["pts"][-1]
            if (x - lx) ** 2 + (y - ly) ** 2 < 1.0:
                return
            s["pts"].append((x, y))
            cx0, cy0 = self.to_canvas(lx, ly)
            self.canvas.create_line(cx0, cy0, e.x, e.y, fill=SEL_UNDER, width=SEL_UNDER_W,
                                    capstyle="round", tags="live")
            self.canvas.create_line(cx0, cy0, e.x, e.y, fill=SEL_DASH, width=SEL_DASH_W,
                                    capstyle="round", tags="live")
        elif t == "rectsel":
            self.rect_rubber(s["start"], (x, y))
        elif t == "spray":
            s["pos"] = (x, y)
            self.spray_at(x, y)
        elif t == "text":
            self.text_rubber(s["start"], (x, y))
        else:
            self.preview_shape(t, s["start"], (x, y))
    def draw_shape_items(self, kind, pts, tag):
        flat = []
        for p in pts:
            flat.extend(self.to_canvas(*p))
        w = max(1.0, self.eff_width(kind) * self.scale)
        col = hexc(self.color)
        if self.filled.get() and kind != "line" and len(flat) >= 6:
            self.canvas.create_polygon(flat, fill=col, outline=col, width=w,
                                       joinstyle="round", tags=tag)
        else:
            self.canvas.create_line(flat, fill=col, width=w, capstyle="round",
                                    joinstyle="round", tags=tag)
    def preview_shape(self, kind, p0, p1):
        self.canvas.delete("live")
        self.draw_shape_items(kind, shape_points(kind, p0, p1), "live")
    def spray_at(self, x, y):
        s = self.stroke
        if not s:
            return
        R = self.eff_width("spray") / 2.0
        n = min(140, int(R * 0.7) + 6)
        col = hexc(self.color)
        rr = max(1.0, DOT_R * max(1.0, R / 25.0) * self.scale)
        for _ in range(n):
            rad = R * math.sqrt(random.random())
            ang = random.random() * 2 * math.pi
            px, py = x + rad * math.cos(ang), y + rad * math.sin(ang)
            s["dots"].append((px, py))
            cx, cy = self.to_canvas(px, py)
            self.canvas.create_oval(cx - rr, cy - rr, cx + rr, cy + rr,
                                    fill=col, outline="", tags="live")
    def _spray_loop(self):
        if self.stroke and self.stroke["tool"] == "spray":
            self.spray_at(*self.stroke["pos"])
            self.spray_job = self.after(30, self._spray_loop)
    def on_release(self, e):
        if self._pan:
            self.pan_end(e)
            return
        if self.pdrag:
            self.pdrag = None
            self.update_hover(e)
            return
        s = self.stroke
        if not s:
            return
        self.stroke = None
        if self.spray_job:
            self.after_cancel(self.spray_job)
            self.spray_job = None
        x, y = self.to_doc(e.x, e.y)
        t = s["tool"]
        self.canvas.delete("live")
        w = self.eff_width(t)
        res = None

        if t in FREEHAND:
            pts = s["pts"]
            if len(pts) > 1:
                pts = smooth_points(pts, 2 if len(pts) < 2500 else 1)
            res = make_mask(self.doc_size, "line", pts, w)
        elif t == "spray":
            res = make_mask(self.doc_size, "dots", s["dots"], w)
        elif t == "select":
            if len(s["pts"]) >= 4:
                self.make_selection(s["pts"])
            return
        elif t == "rectsel":
            if abs(x - s["start"][0]) >= 2 and abs(y - s["start"][1]) >= 2:
                self.make_rect_selection(s["start"], (x, y))
            return
        elif t == "text":
            self.text_release(s, x, y)
            return
        elif t in SHAPES:
            if abs(x - s["start"][0]) < 2 and abs(y - s["start"][1]) < 2:
                return
            self.begin_pending_shape(t, s["start"], (x, y))
            return
        if res is None:
            return
        mask, origin = res
        self.apply_mask(t, mask, origin)
    def apply_mask(self, tool, mask, origin):
        w = self.eff_width(tool)
        if tool == "brush":
            mask = mask.filter(ImageFilter.GaussianBlur(max(0.6, w * 0.10)))
        elif tool == "crayon":
            mask = ImageChops.multiply(mask, crayon_grain(mask.size))
        elif tool == "marker":
            mask = mask.point([int(v * 0.42) for v in range(256)])
        color, erase = self.color, False
        if tool == "eraser":
            if self.active == 0 and self.layer_opaque(self.layer):
                color = (255, 255, 255)      # nepriehľadná spodná vrstva ostáva celá biela
            else:
                erase = True                 # vyššie vrstvy sa mažú do priehľadna
        self.paint_mask(self.layer, mask, origin, color, erase)
    def paint_mask(self, layer, mask, origin, color, erase=False):
        box, before = paint_on_layer(layer.img, origin, mask, color, erase)
        self.push_entry({"t": "px", "layer": layer, "box": box, "img": before})
        self.redraw()
        self.update_thumb(layer)
    _CUR_WIN = {"nw": "size_nw_se", "se": "size_nw_se", "ne": "size_ne_sw", "sw": "size_ne_sw",
                "n": "size_ns", "s": "size_ns", "e": "size_we", "w": "size_we"}
    _CUR_X11 = {"nw": "top_left_corner", "ne": "top_right_corner", "sw": "bottom_left_corner",
                "se": "bottom_right_corner", "n": "top_side", "s": "bottom_side",
                "e": "right_side", "w": "left_side"}
    def open_templates(self):
        if self.stroke:
            return
        self.commit_pending()
        dlg = TemplateDialog(self)
        self.wait_window(dlg)
        if not dlg.result:
            return
        if not self.confirm_discard():
            return
        W, H = self.doc_size
        label = [lab for k, lab, _f in TEMPLATES if k == dlg.result][0]
        lines = render_template(dlg.result, (W, H))
        layers = [blank_layer("Pozadie", (W, H), white=True),
                  blank_layer("Vyfarbenie", (W, H)),
                  Layer("Šablóna", lines)]
        self.reset_document(layers, None, "Šablóna – %s" % label, active=1)
        self.toast("Vyfarbuj – čiary ti nezmažeš")
    def toast(self, text, ms=2400):
        text = translate(text)
        c = self.canvas
        c.delete("toast")
        if self._toast_job:
            try:
                self.after_cancel(self._toast_job)
            except Exception:
                pass
        f = tkfont.Font(font=TKF(11))
        cw = max(200, c.winfo_width())
        hw = min(max(90, f.measure(text) / 2.0 + 24), cw / 2.0 - 12)
        hh = 17
        x = cw / 2.0
        y = c.winfo_height() - 30
        fill = "#242424"
        c.create_oval(x - hw, y - hh, x - hw + 2 * hh, y + hh, fill=fill, outline="", tags="toast")
        c.create_oval(x + hw - 2 * hh, y - hh, x + hw, y + hh, fill=fill, outline="", tags="toast")
        c.create_rectangle(x - hw + hh, y - hh, x + hw - hh, y + hh, fill=fill, outline="", tags="toast")
        c.create_text(x, y, text=text, fill="#f2f2f2", font=TKF(11), tags="toast",
                      width=max(100, int(2 * hw - 2 * hh)))
        self._toast_job = self.after(ms, lambda: c.delete("toast"))
