# -*- coding: utf-8 -*-
"""Správa vrstiev a histórie zmien aplikácie Crayon 1.9.

LayerMixin sa pripája k hlavnej triede CrayonApp v module app.py.
"""

import tkinter as tk

import customtkinter as ctk
from PIL import Image

from config import (
    ACCENT, BTN, BTN_BORDER, BTN_HOVER, BTN_SELECTED, F, LANCZOS, TEXT,
)
from dialogs import FIELD_BG, ResizeDialog
from graphics import Layer, blank_layer, layer_thumb
from localization import translate


class LayerMixin:
    """Metódy pre vrstvy, ich panel a históriu krokov."""
    _rename = None          # (vrstva, pole, popisok, pôvodne zobrazený názov), kým sa premenúva
    NAME_MAX = 60

    @staticmethod
    def layer_opaque(layer):
        return layer.img.getchannel("A").getextrema()[0] == 255

    def capture_state(self, heavy=False):
        return {"t": "st", "heavy": heavy, "layers": list(self.layers), "active": self.active,
                "imgs": [L.img.copy() for L in self.layers] if heavy else None,
                "vis": [(L.visible, L.opacity) for L in self.layers]}

    def restore_state(self, st):
        self.layers = list(st["layers"])
        self.active = max(0, min(len(self.layers) - 1, st["active"]))
        if st["imgs"]:
            for L, im in zip(self.layers, st["imgs"]):
                L.img = im
        if st.get("vis"):
            for L, (v, o) in zip(self.layers, st["vis"]):
                L.visible, L.opacity = v, o

    @staticmethod
    def entry_bytes(e):
        if e["t"] == "px":
            return e["img"].width * e["img"].height * 4
        if e.get("imgs"):
            return sum(im.width * im.height * 4 for im in e["imgs"])
        return 2000

    def push_entry(self, entry):
        self.undo_stack.append(entry)
        self.redo_stack.clear()
        total = sum(self.entry_bytes(x) for x in self.undo_stack)
        while len(self.undo_stack) > 1 and (total > self.UNDO_BYTES or len(self.undo_stack) > self.UNDO_COUNT):
            total -= self.entry_bytes(self.undo_stack.pop(0))
        self.set_dirty(True)

    def _swap_entry(self, e):
        if e["t"] == "name":
            L = e["layer"]
            e["name"], L.name = L.name, e["name"]
        elif e["t"] == "px":
            L = e["layer"]
            cur = L.img.crop(e["box"])
            L.img.paste(e["img"], e["box"])
            e["img"] = cur
        else:
            cur = self.capture_state(e["heavy"])
            self.restore_state(e)
            e.clear()
            e.update(cur)

    def _after_history_change(self):
        self.layout_view()
        self.redraw()
        self.rebuild_layers_ui()
        self.set_dirty(True)

    def do_undo(self):
        self._finish_rename()
        if self.stroke or self.pdrag:
            return
        if self.pend:
            self.cancel_pending()          # späť = zahodiť rozpracovaný tvar / vrátiť výber
            return
        if not self.undo_stack:
            return
        e = self.undo_stack.pop()
        self._swap_entry(e)
        self.redo_stack.append(e)
        self._after_history_change()

    def do_redo(self):
        self._finish_rename()
        if self.stroke or self.pend or not self.redo_stack:
            return
        e = self.redo_stack.pop()
        self._swap_entry(e)
        self.undo_stack.append(e)
        self._after_history_change()

    def get_eye(self, visible):
        if visible not in self._eye:
            if visible:
                self._eye[visible] = self.glyph("eye", 18)
            else:
                self._eye[visible] = self.glyph("eye_off", 18, "#9a9a9a", "#6f6f6f")
        return self._eye[visible]

    def commit_pending(self):
        self._finish_rename()
        super().commit_pending()

    def rename_layer(self, i=None):
        """Premenovanie priamo v zozname: Enter alebo klik inam = potvrdiť, Esc = zrušiť."""
        if self.stroke or self.pdrag:
            return
        self.commit_pending()
        if i is not None:
            self.active = i
        self.show_tab("layers")
        self.refresh_layer_styles()
        layer = self.layer
        row, _thumb, label, _eye = self.row_widgets[id(layer)]
        shown = translate(layer.name)
        label.pack_forget()
        ent = ctk.CTkEntry(row, width=70, height=26, corner_radius=4, font=F(12, True), fg_color=FIELD_BG,
                           border_width=1, border_color=ACCENT, text_color=TEXT)
        ent.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ent.insert(0, shown)
        self._rename = (layer, ent, label, shown)
        for seq in ("<Return>", "<KP_Enter>"):
            ent.bind(seq, lambda e: self._end_rename_key())
        ent.bind("<Escape>", lambda e: self._end_rename_key(cancel=True))
        for seq in ("<Control-z>", "<Control-Z>", "<Control-y>", "<Control-Y>"):
            ent.bind(seq, lambda e: "break")
        ent.bind("<FocusOut>", lambda e: self._finish_rename())

        def focus():
            if self._rename and self._rename[1] is ent:
                ent.focus_set()
                ent.select_range(0, "end")
                ent.icursor("end")
        self.after(30, focus)

    def _end_rename_key(self, cancel=False):
        self._finish_rename(cancel)
        self.canvas.focus_set()
        return "break"                  # Enter / Esc nesmú zasiahnuť plátno

    def _finish_rename(self, cancel=False):
        if self._rename is None:
            return
        layer, ent, label, shown = self._rename
        self._rename = None
        try:
            new = ent.get().strip()[:self.NAME_MAX]
            ent.destroy()
            label.pack(side="left", fill="x", expand=True, padx=(0, 6))
        except tk.TclError:
            return
        if cancel or not new or new == shown or layer not in self.layers:
            return
        self.push_entry({"t": "name", "layer": layer, "name": layer.name})
        layer.name = new
        label.configure(text=new)

    def rebuild_layers_ui(self):
        self._finish_rename()
        for w in self.layer_list.winfo_children():
            w.destroy()
        self.row_widgets = {}
        for i in range(len(self.layers) - 1, -1, -1):
            L = self.layers[i]
            row = ctk.CTkFrame(self.layer_list, corner_radius=4, border_width=1)
            row.pack(fill="x", padx=2, pady=2)
            eye = ctk.CTkButton(row, text="", image=self.get_eye(L.visible), width=28, height=28,
                                corner_radius=4, fg_color="transparent", hover_color=BTN_HOVER,
                                border_width=0, command=lambda L=L: self.toggle_visible(L))
            eye.pack(side="left", padx=(4, 0), pady=5)
            thumb = ctk.CTkLabel(row, text="", width=64, height=40)
            thumb.pack(side="left", padx=6)
            name = ctk.CTkLabel(row, text=L.name, anchor="w", text_color=TEXT, width=70, font=F(12, True))
            name.pack(side="left", fill="x", expand=True, padx=(0, 6))
            for wdg in (row, thumb, name):
                wdg.bind("<Button-1>", lambda e, i=i: self.select_layer(i))
                wdg.bind("<Double-Button-1>", lambda e, i=i: self.rename_layer(i))
            self.row_widgets[id(L)] = (row, thumb, name, eye)
            self.update_thumb(L)
        self.refresh_layer_styles()

    def refresh_layer_styles(self):
        for i, L in enumerate(self.layers):
            wd = self.row_widgets.get(id(L))
            if not wd:
                continue
            if i == self.active:
                wd[0].configure(fg_color=BTN_SELECTED, border_color=ACCENT)
            else:
                wd[0].configure(fg_color=BTN, border_color=BTN_BORDER)
        p = int(round(self.layer.opacity * 100))
        self.opacity_slider.set(p)
        self.opacity_label.configure(text="%d %%" % p)

    def update_thumb(self, layer):
        wd = self.row_widgets.get(id(layer))
        if not wd:
            return
        im = layer_thumb(layer, self.doc_size)
        ci = ctk.CTkImage(light_image=im, dark_image=im, size=(64, 40))
        wd[1].configure(image=ci)
        wd[1]._thumb_ref = ci

    def update_eye(self, layer):
        wd = self.row_widgets.get(id(layer))
        if wd:
            wd[3].configure(image=self.get_eye(layer.visible))

    def select_layer(self, i):
        if self.stroke:
            return
        self.commit_pending()
        self.active = i
        self.refresh_layer_styles()

    def toggle_visible(self, layer):
        layer.visible = not layer.visible
        self.update_eye(layer)
        self.redraw()
        self.set_dirty(True)

    def on_opacity(self, value):
        p = int(round(value))
        self.layer.opacity = p / 100.0
        self.opacity_label.configure(text="%d %%" % p)
        self.redraw()
        self.set_dirty(True)

    def add_layer(self):
        if self.stroke:
            return
        self.commit_pending()
        st = self.capture_state()
        self.layer_counter += 1
        L = blank_layer("Vrstva %d" % self.layer_counter, self.doc_size)
        self.layers.insert(self.active + 1, L)
        self.active += 1
        self.push_entry(st)
        self.rebuild_layers_ui()

    def duplicate_layer(self):
        if self.stroke:
            return
        self.commit_pending()
        st = self.capture_state()
        src = self.layer
        self.layer_counter += 1
        L = Layer("%s – kópia" % src.name, src.img.copy(), src.visible, src.opacity)
        self.layers.insert(self.active + 1, L)
        self.active += 1
        self.push_entry(st)
        self.rebuild_layers_ui()
        self.redraw()

    def delete_layer(self):
        if self.stroke:
            return
        self.commit_pending()
        if len(self.layers) == 1:
            self.toast("Aspoň jedna vrstva musí ostať")
            return
        st = self.capture_state()
        del self.layers[self.active]
        self.active = max(0, self.active - 1)
        self.push_entry(st)
        self.rebuild_layers_ui()
        self.redraw()

    def move_layer(self, delta):
        if self.stroke:
            return
        self.commit_pending()
        j = self.active + delta
        if not (0 <= j < len(self.layers)):
            return
        st = self.capture_state()
        self.layers[self.active], self.layers[j] = self.layers[j], self.layers[self.active]
        self.active = j
        self.push_entry(st)
        self.rebuild_layers_ui()
        self.redraw()

    def merge_down(self):
        if self.stroke:
            return
        self.commit_pending()
        if self.active == 0:
            self.toast("Nižšie už nie je žiadna vrstva")
            return
        st = self.capture_state(heavy=True)
        upper = self.layers[self.active]
        lower = self.layers[self.active - 1]
        if upper.visible:
            im = upper.img
            if upper.opacity < 0.999:
                im = im.copy()
                im.putalpha(im.getchannel("A").point([int(v * upper.opacity) for v in range(256)]))
            lower.img = Image.alpha_composite(lower.img, im)
        del self.layers[self.active]
        self.active -= 1
        self.push_entry(st)
        self.rebuild_layers_ui()
        self.redraw()

    def resize_canvas(self):
        if self.stroke:
            return
        self.commit_pending()
        dlg = ResizeDialog(self, self.doc_size)
        self.wait_window(dlg)
        if not dlg.result:
            return
        w, h, stretch = dlg.result
        if (w, h) == self.doc_size:
            return
        st = self.capture_state(heavy=True)
        bg0 = self.layer_opaque(self.layers[0])
        for i, L in enumerate(self.layers):
            if stretch:
                L.img = L.img.resize((w, h), LANCZOS)
            else:
                new = Image.new("RGBA", (w, h), (255, 255, 255, 255) if (i == 0 and bg0) else (0, 0, 0, 0))
                new.paste(L.img, (0, 0))
                L.img = new
        self.push_entry(st)
        self.fit = True
        self.layout_view()
        self.redraw()
        self.rebuild_layers_ui()

