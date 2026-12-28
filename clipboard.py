# -*- coding: utf-8 -*-
"""Schránka obrázkov aplikácie Crayon 1.3.

Obsahuje prenos obrázkov do a zo systémovej schránky Windows, porovnávanie
obrázkov a mixin s príkazmi Kopírovať, Vystrihnúť a Vložiť.

Trieda ClipboardMixin sa pripája ku CrayonApp v app.py.
"""

import io
import sys

from PIL import Image, ImageChops

from config import IMAGE_EXTS, LANCZOS, RAW_EXTS
from graphics import load_raw, make_mask


def flat_white(img):
    """RGBA obrázok vyrovnaný na bielom podklade (RGB)."""
    rgba = img.convert("RGBA")
    out = Image.new("RGB", rgba.size, (255, 255, 255))
    out.paste(rgba, mask=rgba.getchannel("A"))
    return out


def same_image(a, b):
    """Vráti True, ak majú obrázky rovnaký viditeľný obsah (s malou toleranciou)."""
    if a.size != b.size:
        return False
    diff = ImageChops.difference(flat_white(a), flat_white(b)).convert("L")
    diff = diff.point(lambda value: 255 if value > 3 else 0)
    return diff.getbbox() is None


def clipboard_set_image(img):
    """Vloží obrázok do systémovej schránky Windows (PNG s alfou aj DIB).

    Na iných platformách systémovú schránku nemení a vráti False.
    """
    if sys.platform != "win32":
        return False

    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
        kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
        kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
        kernel32.GlobalLock.restype = ctypes.c_void_p
        kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
        user32.OpenClipboard.argtypes = [wintypes.HWND]
        user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
        user32.SetClipboardData.restype = wintypes.HANDLE
        user32.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
        user32.RegisterClipboardFormatW.restype = wintypes.UINT

        png_buffer = io.BytesIO()
        img.convert("RGBA").save(png_buffer, "PNG")
        png_data = png_buffer.getvalue()

        bmp_buffer = io.BytesIO()
        flat_white(img).save(bmp_buffer, "BMP")
        dib_data = bmp_buffer.getvalue()[14:]  # DIB bez hlavičky súboru BMP

        if not user32.OpenClipboard(None):
            return False
        try:
            user32.EmptyClipboard()
            formats = (
                (user32.RegisterClipboardFormatW("PNG"), png_data),
                (8, dib_data),  # 8 = CF_DIB
            )
            for fmt, data in formats:
                handle = kernel32.GlobalAlloc(0x0002, len(data))  # GMEM_MOVEABLE
                if not handle:
                    continue
                pointer = kernel32.GlobalLock(handle)
                if not pointer:
                    continue
                try:
                    ctypes.memmove(pointer, data, len(data))
                finally:
                    kernel32.GlobalUnlock(handle)
                user32.SetClipboardData(fmt, handle)
        finally:
            user32.CloseClipboard()
        return True
    except Exception:
        return False


def clipboard_get_image():
    """Načíta obrázok zo systémovej schránky alebo súbor skopírovaný v Prieskumníkovi."""
    try:
        from PIL import ImageGrab
        image = ImageGrab.grabclipboard()
    except Exception:
        return None

    try:
        if isinstance(image, Image.Image):
            return image.convert("RGBA")
        if isinstance(image, (list, tuple)):
            for filename in image:
                if str(filename).lower().endswith(RAW_EXTS):
                    return load_raw(filename)
                if str(filename).lower().endswith(IMAGE_EXTS):
                    with Image.open(filename) as opened:
                        opened.load()
                        return opened.convert("RGBA")
    except Exception:
        pass
    return None


class ClipboardMixin:
    """Operácie schránky používané hlavnou triedou CrayonApp."""

    def do_copy(self, cut=False):
        if self.stroke or self.pdrag:
            return
        if self.pend and self.pend["type"] == "text":        # kopírovanie / vystrihnutie textu v rámčeku
            self._text_do("cut" if cut else "copy")
            return
        pending = self.pend
        if pending and pending["type"] == "shape" and not cut:
            pts = self.pend_points(pending)
            filled = self.filled.get() and pending["kind"] != "line"
            if filled and pending["kind"] == "curve":
                pts = pts + [pts[0]]
            res = make_mask(self.doc_size, "line", pts, self.eff_width(pending["kind"]), filled)
            if res is None:
                return
            mask, _origin = res
            bbox = mask.getbbox()
            if not bbox:
                return
            image = Image.new("RGBA", mask.size, (*tuple(self.color), 0))
            image.putalpha(mask)
            image = image.crop(bbox)
            self.clip = image
            clipboard_set_image(image)
            self.toast("Tvar skopírovaný  (%d × %d px)" % (image.width, image.height))
            return
        if pending and pending["type"] != "sel":
            self.commit_pending()
            pending = None

        if pending:
            left, top, right, bottom = pending["box"]
            width = max(1, int(round(right - left)))
            height = max(1, int(round(bottom - top)))
            image = (
                pending["img"]
                if pending["img"].size == (width, height)
                else pending["img"].resize((width, height), LANCZOS)
            ).copy()
        else:
            if cut:
                self.toast("Najprv vyber oblasť nástrojom Výber")
                return
            bbox = self.layer.img.getchannel("A").getbbox()
            if not bbox:
                self.toast("Vrstva je prázdna – nie je čo kopírovať")
                return
            image = self.layer.img.crop(bbox)

        self.clip = image
        clipboard_set_image(image)
        if cut:
            self.delete_selection()
        self.toast(
            "%s  (%d × %d px)"
            % ("Vystrihnuté" if cut else "Skopírované", image.width, image.height)
        )

    def _clipboard_image(self):
        system_image = clipboard_get_image()
        if self.clip is not None and (system_image is None or same_image(system_image, self.clip)):
            return self.clip.copy()  # interná kópia zachová priehľadnosť
        return system_image

    def do_paste(self, new_layer=False):
        if self.stroke or self.pdrag:
            return
        if not new_layer and self.pend and self.pend["type"] == "text" and self._text_do("paste"):
            return                                           # vložený text do rámčeka
        image = self._clipboard_image()
        if image is None:
            self.toast("Schránka neobsahuje obrázok")
            return

        self.commit_pending()
        if new_layer:
            self.add_layer()

        width_doc, height_doc = self.doc_size
        note = ""
        if image.width > width_doc or image.height > height_doc:
            scale = min(width_doc / float(image.width), height_doc / float(image.height))
            image = image.resize(
                (max(1, int(image.width * scale)), max(1, int(image.height * scale))),
                LANCZOS,
            )
            note = " – zmenšené, aby sa zmestilo"

        width, height = image.size
        canvas_width, canvas_height = self._canvas_size()
        view_x0, view_y0 = self.to_doc(0, 0)
        view_x1, view_y1 = self.to_doc(canvas_width, canvas_height)
        center_x = (max(0.0, view_x0) + min(float(width_doc), view_x1)) / 2.0
        center_y = (max(0.0, view_y0) + min(float(height_doc), view_y1)) / 2.0
        x = max(0, min(width_doc - width, int(round(center_x - width / 2.0))))
        y = max(0, min(height_doc - height, int(round(center_y - height / 2.0))))

        self.set_tool("select")
        self.ensure_active_visible()
        layer = self.layer
        box = (x, y, x + width, y + height)
        self.pend = {
            "type": "sel",
            "layer": layer,
            "img": image,
            "src": layer.img.crop(box),
            "box0": box,
            "box": [float(x), float(y), float(x + width), float(y + height)],
            "poly": [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            "paste": True,
        }
        self.update_options_bar()
        self.redraw()
        self.update_status_hint(
            "Vložený obrázok môžeš presúvať a meniť mu veľkosť. "
            "Potvrdenie: klik mimo alebo Enter · Zrušiť: Esc."
        )
        self.toast("Vložené  (%d × %d px)%s" % (width, height, note))
