# -*- coding: utf-8 -*-
"""Animácia počas prebiehajúcich operácií (crayon_animation.svg) pre Crayon 1.8.

Tkinter nevie prehrávať CSS animácie v SVG, preto sa zo SVG vyberie vložený obrázok a kľúčové
snímky (scale, trvanie, cubic-bezier) a animácia sa prehrá cez Pillow.
"""

import base64
import io
import re
import threading
import tkinter as tk

from PIL import Image, ImageTk

from config import ACCENT, BTN_BORDER, BTN_HOVER, PANEL, TEXT, TKF, resource_path
from localization import translate

ANIM_SIZE = 112
FRAME_MS = 33
_FRAMES = None


def _bezier(u, x1, y1, x2, y2):
    lo, hi = 0.0, 1.0
    for _ in range(20):
        t = (lo + hi) / 2.0
        if 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t * t * x2 + t ** 3 < u:
            lo = t
        else:
            hi = t
    return 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t * t * y2 + t ** 3


def animation_frames():
    """Zoznam snímok RGBA; prázdny, ak sa SVG nedá načítať."""
    global _FRAMES
    if _FRAMES is not None:
        return _FRAMES
    _FRAMES = []
    try:
        with open(resource_path("crayon_animation.svg"), "r", encoding="utf-8") as f:
            svg = f.read()
        data = re.search(r"data:image/png;base64,([^\"']+)", svg).group(1)
        src = Image.open(io.BytesIO(base64.b64decode(data))).convert("RGBA")
        src = src.resize((ANIM_SIZE * 2, ANIM_SIZE * 2), Image.LANCZOS)
        keys = {float(p): (float(x), float(y)) for p, x, y in re.findall(
            r"([\d.]+)%\s*\{[^}]*?scale\(\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\)", svg)}
        keys = sorted(keys.items())
        m = re.search(r"animation:\s*[\w-]+\s+([\d.]+)s\s+cubic-bezier\(([^)]+)\)", svg)
        duration = float(m.group(1)) if m else 2.0
        curve = [float(v) for v in m.group(2).split(",")] if m else [0.25, 0.1, 0.25, 1.0]
        count = max(2, int(duration * 1000 / FRAME_MS))
        for i in range(count):
            pct = 100.0 * i / count
            (p0, a), (p1, b) = keys[0], keys[-1]
            for first, second in zip(keys, keys[1:]):
                if first[0] <= pct <= second[0]:
                    (p0, a), (p1, b) = first, second
                    break
            e = _bezier((pct - p0) / (p1 - p0), *curve) if p1 > p0 else 0.0
            sx, sy = a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e
            w = max(1, int(round(abs(sx) * ANIM_SIZE)))
            h = max(1, int(round(abs(sy) * ANIM_SIZE)))
            im = src.resize((w, h), Image.LANCZOS)
            if sx < 0:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            frame = Image.new("RGBA", (ANIM_SIZE, ANIM_SIZE), (0, 0, 0, 0))
            frame.paste(im, ((ANIM_SIZE - w) // 2, (ANIM_SIZE - h) // 2))
            _FRAMES.append(frame)
    except Exception:
        _FRAMES = []
    return _FRAMES


class BusyMixin:
    """Karta s animáciou: modálna (run_busy) alebo nad plátnom (busy_show / busy_hide)."""

    _busy_modal = False
    _busy_card = None

    def _make_busy_card(self, parent, text, cancel=None):
        bg = self.c(PANEL)
        card = tk.Frame(parent, bg=bg, highlightthickness=1, highlightbackground=self.c(BTN_BORDER))
        pic = tk.Label(card, bg=bg, bd=0)
        lbl = tk.Label(card, bg=bg, fg=self.c(TEXT), font=TKF(10), wraplength=260, width=32, height=2)
        frames = [ImageTk.PhotoImage(f) for f in animation_frames()]
        if frames:
            pic.pack(padx=20, pady=(16, 4))
        lbl.pack(padx=16, pady=(8, 8))
        if cancel:
            tk.Button(card, text=translate("Zrušiť"), command=cancel, bd=0, padx=16, pady=3, font=TKF(10),
                      bg=self.c(BTN_HOVER), fg=self.c(TEXT), activebackground=self.c(ACCENT),
                      cursor="hand2").pack(pady=(0, 14))

        def tick(i=0):
            if not card.winfo_exists():
                return
            if frames:
                pic.configure(image=frames[i % len(frames)])
            lbl.configure(text=text() if callable(text) else text)
            card.after(FRAME_MS, tick, i + 1)

        card._frames = frames
        tick()
        return card

    def busy_show(self, label, cancel=None):
        """Nemodálna karta v strede plátna; text preberá zo stavového popisku AI sekcie."""
        self.busy_hide()
        self._busy_card = self._make_busy_card(self.canvas, lambda: label.cget("text"), cancel)
        self._busy_card.place(relx=0.5, rely=0.5, anchor="center")

    def busy_hide(self):
        if self._busy_card is not None:
            self._busy_card.destroy()
            self._busy_card = None

    def run_busy(self, fn, text, cancel=None):
        """Spustí fn vo vlákne, kým beží ukazuje animáciu. Vráti výsledok / vyhodí výnimku.

        fn nesmie pracovať s Tk. cancel = threading.Event pre tlačidlo Zrušiť."""
        box = {}

        def work():
            try:
                box["ok"] = fn()
            except BaseException as ex:
                box["err"] = ex

        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        thread.join(0.2)                        # krátke operácie nech neblikajú
        if thread.is_alive():
            self._busy_modal = True
            win = tk.Toplevel(self)
            win.withdraw()
            win.overrideredirect(True)
            win.transient(self)
            self._make_busy_card(win, text, cancel.set if cancel else None).pack()
            win.update_idletasks()
            w, h = win.winfo_reqwidth(), win.winfo_reqheight()
            x = self.canvas.winfo_rootx() + (self.canvas.winfo_width() - w) // 2
            y = self.canvas.winfo_rooty() + (self.canvas.winfo_height() - h) // 2
            win.geometry("+%d+%d" % (max(0, x), max(0, y)))
            win.deiconify()
            done = tk.BooleanVar(self, False)

            def poll():
                if thread.is_alive():
                    self.after(50, poll)
                else:
                    done.set(True)

            try:
                win.update()
                try:
                    win.grab_set()
                    win.focus_force()
                except tk.TclError:
                    pass
                poll()
                self.wait_variable(done)
            finally:
                self._busy_modal = False
                win.destroy()
                self.focus_force()              # Windows nevráti fokus sám a skratky (Ctrl+Z) by nešli
                self.canvas.focus_set()
        if "err" in box:
            raise box["err"]
        return box.get("ok")
