# -*- coding: utf-8 -*-
"""Inteligentná guma (LaMa / MI-GAN) – používateľské rozhranie pre Crayon 1.9."""

import math
import threading
import tkinter as tk

import customtkinter as ctk
from PIL import Image

import localization
from ai_engine import (
    AI_ERASE_MODELS, AICancelled, AIError, EraseEngine, ai_model_ready, download_model,
)
from config import ACCENT, ACCENT_HOVER, ACCENT_TEXT, BICUBIC, F, LANCZOS, TEXT, TEXT_SOFT
from dialogs import Dropdown
from graphics import Layer
from localization import translate

_TR = {
    "Inteligentná guma": "Smart Eraser",
    "Inteligentná guma…": "Smart Eraser…",
    "Vyber oblasť nástrojom Výber (voľnou rukou alebo obdĺžnikovým) a lokálna AI ju vymaže a doplní "
    "podľa okolia. Obrázok sa nikam neodosiela.": (
        "Select an area with either selection tool and local AI will erase it and fill it from its "
        "surroundings. Your image is never uploaded."
    ),
    "LaMa – najkvalitnejší (≈ 200 MB)": "LaMa – Highest Quality (≈ 200 MB)",
    "MI-GAN – ľahší (≈ 28 MB)": "MI-GAN – Lightweight (≈ 28 MB)",
    "Vymazať vybranú oblasť": "Erase Selected Area",
    "Pri prvom použití sa model stiahne z internetu (LaMa približne 200 MB, MI-GAN približne 28 MB), "
    "preto musíš byť online. Potom už funguje aj bez internetu.": (
        "The model downloads on first use (LaMa is about 200 MB, MI-GAN about 28 MB), so an internet "
        "connection is required. After that, it works offline."
    ),
    "Guma: LaMa (Suvorov a kol., Apache-2.0; ONNX Carve) a MI-GAN (Picsart AI Research, MIT).": (
        "Eraser: LaMa (Suvorov et al., Apache-2.0; ONNX by Carve) and MI-GAN (Picsart AI Research, MIT)."
    ),
    "Najprv vyber oblasť nástrojom Výber.": "Select an area with a selection tool first.",
    "Vo výbere nie je z čoho dopĺňať – nevyberaj celé plátno.": (
        "Nothing to fill from – do not select the whole canvas."
    ),
    "Výber je mimo plátna.": "The selection is outside the canvas.",
    "Aktívna vrstva je prázdna – nie je čo vymazať.": "The active layer is empty – nothing to erase.",
    "Počkaj, kým skončí iná AI operácia.": "Wait for the other AI operation to finish.",
    "Dopĺňam vymazanú oblasť…": "Filling the erased area…",
    "Oblasť vymazaná": "Area Erased",
    "Vymazané": "Erased",
    "Otváram súbor…": "Opening file…",
    "Vykresľujem SVG…": "Rendering SVG…",
    "Ukladám…": "Saving…",
    "Aktuálny pomer RGB": "Current RGB Ratio",
}
localization._SK_EN.update(_TR)
localization._EN_SK.update({v: k for k, v in _TR.items()})


class EraseMixin:
    def _build_erase_card(self, sc, row):
        self.erase_engine = EraseEngine()
        card = self._make_ai_section(sc, row, "erase", "Inteligentná guma", "eraser")

        def text(master, value, soft=True):
            return ctk.CTkLabel(master, text=value, text_color=TEXT_SOFT if soft else TEXT, font=F(12),
                                wraplength=236, justify="left", anchor="w")

        text(card, "Vyber oblasť nástrojom Výber (voľnou rukou alebo obdĺžnikovým) a lokálna AI ju vymaže "
                   "a doplní podľa okolia. Obrázok sa nikam neodosiela.").grid(
            row=1, column=0, sticky="w", padx=12, pady=(2, 8))
        text(card, "Model").grid(row=2, column=0, sticky="w", padx=12)
        self.er_model_var = tk.StringVar(value=AI_ERASE_MODELS["lama"]["label"])
        Dropdown(card, self, [m["label"] for m in AI_ERASE_MODELS.values()], variable=self.er_model_var,
                 command=lambda _v: None).grid(row=3, column=0, sticky="ew", padx=12)
        ctk.CTkButton(card, text="Vymazať vybranú oblasť", height=34, corner_radius=4, font=F(13, True),
                      fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ACCENT_TEXT,
                      command=self.erase_start).grid(row=4, column=0, sticky="ew", padx=12, pady=(12, 0))
        self.er_bar = ctk.CTkProgressBar(card, height=6, corner_radius=3, progress_color=ACCENT)
        self.er_bar.set(0)
        self.er_bar.grid(row=5, column=0, sticky="ew", padx=12, pady=(10, 0))
        self.er_msg = text(card, "Pripravené.")
        self.er_msg.grid(row=6, column=0, sticky="w", padx=12, pady=(4, 8))
        note = ctk.CTkFrame(card, corner_radius=6, fg_color="transparent", border_width=1, border_color=ACCENT)
        note.grid(row=7, column=0, sticky="ew", padx=8, pady=(4, 10))
        text(note, "Pri prvom použití sa model stiahne z internetu (LaMa približne 200 MB, MI-GAN približne "
                   "28 MB), preto musíš byť online. Potom už funguje aj bez internetu.", soft=False).pack(
            padx=10, pady=8, anchor="w")

    def _er_say(self, message):
        self.er_msg.configure(text=message)
        self.toast(message, 3200)

    def _er_progress(self, state):
        """Počas behu gumy prenáša stav do pravého panela (text a ukazovateľ priebehu)."""
        frac = state["frac"]
        mode = "indeterminate" if frac is None else "determinate"
        if state["mode"] != mode:
            state["mode"] = mode
            self.er_bar.stop()
            self.er_bar.configure(mode=mode)
            if frac is None:
                self.er_bar.start()
        if frac is not None:
            self.er_bar.set(frac)
        self.er_msg.configure(text=state["text"])
        state["job"] = self.after(80, self._er_progress, state)

    def _er_progress_end(self, state):
        self.after_cancel(state["job"])
        self.er_bar.stop()
        self.er_bar.configure(mode="determinate")
        self.er_bar.set(0)

    def _selection_mask(self, p):
        """Maska výberu (L, veľkosť plátna) podľa jeho aktuálnej polohy, veľkosti a otočenia."""
        l, t, r, b = p["box"]
        mask = p["mask"].resize((max(1, int(round(r - l))), max(1, int(round(b - t)))), LANCZOS)
        x, y = int(round(l)), int(round(t))
        rot = self.pend_rot(p)
        if rot:
            mask = mask.rotate(-math.degrees(rot), BICUBIC, expand=True)
            x = int(round((l + r) / 2.0 - mask.width / 2.0))
            y = int(round((t + b) / 2.0 - mask.height / 2.0))
        full = Image.new("L", self.doc_size, 0)
        full.paste(mask, (x, y))
        return full.point(lambda v: 255 if v >= 8 else 0)

    def erase_start(self):
        if self.stroke or self.pdrag:
            return
        if self.ai_running or self.st_running or self.up_running:
            self._er_say("Počkaj, kým skončí iná AI operácia.")
            return
        p = self.pend
        if not p or p["type"] != "sel" or p.get("paste"):
            self._er_say("Najprv vyber oblasť nástrojom Výber.")
            return
        mask = self._selection_mask(p)
        if mask.getbbox() is None:
            self._er_say("Výber je mimo plátna.")
            return
        if mask.getextrema()[0] == 255:
            self._er_say("Vo výbere nie je z čoho dopĺňať – nevyberaj celé plátno.")
            return
        self.cancel_pending()                   # vráti vybraté pixely späť do vrstvy
        self.commit_pending()
        layer = self.layer
        if layer.img.getchannel("A").getbbox() is None:
            self._er_say("Aktívna vrstva je prázdna – nie je čo vymazať.")
            return
        key = next((k for k, m in AI_ERASE_MODELS.items() if m["label"] == self.er_model_var.get()), "lama")
        spec, device = AI_ERASE_MODELS[key], self._ai_device_key()
        source = layer.img.copy()
        cancel = threading.Event()
        state = {"text": translate("Dopĺňam vymazanú oblasť…"), "frac": None, "mode": None, "job": None}

        def progress(done, total):
            if done < 0:
                state["frac"] = None
                state["text"] = "Overujem stiahnutý model…"
            elif total > 0:
                state["frac"] = done / float(total)
                state["text"] = "Sťahujem model… %d / %d MB" % (done >> 20, total >> 20)

        def work():
            if not ai_model_ready(spec):
                state["text"] = "Pripravujem model %s… (pri prvom použití)" % spec["short"]
                download_model(spec, progress, cancel)
            if cancel.is_set():
                raise AICancelled()
            state["frac"] = None
            state["text"] = "Dopĺňam vymazanú oblasť…"
            return self.erase_engine.erase(key, source, mask, device)

        self._er_progress(state)
        try:
            box, filled, soft = self.run_busy(work, lambda: state["text"], cancel)
        except AICancelled:
            self._er_say("Zrušené.")
            return
        except AIError as ex:
            self._er_say(str(ex))
            return
        except Exception as ex:
            self._er_say("Neočakávaná chyba: %s" % ex)
            return
        finally:
            self._er_progress_end(state)
        if getattr(layer, "svg_source", None):   # vektorová vrstva sa kreslí zo SVG: záplata ide do novej vrstvy
            st = self.capture_state()
            patch = Image.new("RGBA", layer.img.size, (0, 0, 0, 0))
            filled.putalpha(soft)
            patch.paste(filled, box[:2])
            self.layer_counter += 1
            self.active = self.layers.index(layer) + 1
            self.layers.insert(self.active, Layer("Vymazané", patch))
            self.push_entry(st)
            self.rebuild_layers_ui()
        else:
            region = layer.img.crop(box)
            self.push_entry({"t": "px", "layer": layer, "box": box, "img": region})
            layer.img.paste(Image.composite(filled, region, soft), box)
            self.update_thumb(layer)
        self.redraw()
        self.er_msg.configure(text="Hotovo (%s)." % self.erase_engine.summary())
        self.toast("Oblasť vymazaná")
