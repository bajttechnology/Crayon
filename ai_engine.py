# -*- coding: utf-8 -*-
"""Lokálne AI funkcie aplikácie Crayon: odstraňovanie pozadia a zmena štýlu (SANet / AdaIN).

Obsahuje definície podporovaných modelov, ich sťahovanie a kontrolu,
zisťovanie dostupnosti DirectML/CPU, načítanie ONNX modelu a tvorbu masky.
GUI zostáva mimo tohto modulu.

Použitie v aplikácii:
    from ai_engine import AIEngine, AIError, AICancelled, AI_MODELS, AI_DEVICES, apply_cutout
"""

import gc
import hashlib
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

from PIL import Image, ImageChops, ImageFilter

from config import APP_VERSION, LANCZOS
from localization import translate


# ---------------------------------------------------------------------------
#  AI funkcie: lokálne odstránenie pozadia (onnxruntime; grafická karta cez DirectML, inak CPU)
#  Model sa pri prvom použití stiahne do priečinka ~/.u2net (rovnaký ako používa rembg).
# ---------------------------------------------------------------------------

AI_MODELS = {
    # RMBG-2.0 beží v pôvodnej presnosti FP32 (bez prevodu). Model sa stiahne z GitHubu (bez účtu, s kontrolou
    # sha256). Súbor "bria-rmbg.onnx" po starších verziách Crayonu sa použije znova, takže sa nesťahuje druhýkrát.
    "rmbg2": {
        "label": "RMBG-2.0 – najpresnejší (≈ 1 GB)", "short": "RMBG-2.0", "file": "bria-rmbg.onnx",
        "url": "https://github.com/danielgatis/rembg/releases/download/v0.0.0/bria-rmbg-2.0.onnx",
        "sha256": "5b486f08200f513f460da46dd701db5fbb47d79b4be4b708a19444bcd4e79958",
        "size": 1024331469,
        "mean": (0.485, 0.456, 0.406), "std": (0.229, 0.224, 0.225), "res": 1024,
    },
    "isnet": {
        "label": "ISNet – rýchly (≈ 170 MB)", "short": "ISNet", "file": "isnet-general-use.onnx",
        "url": "https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx",
        "sha256": "60920e99c45464f2ba57bee2ad08c919a52bbf852739e96947fbb4358c0d964a",
        "size": 178648008, "mean": (0.485, 0.456, 0.406), "std": (1.0, 1.0, 1.0), "res": 1024,
    },
    "rmbg14": {
        "label": "RMBG-1.4 – ľahší (≈ 175 MB)", "short": "RMBG-1.4", "file": "rmbg-1.4.onnx",
        "url": "https://huggingface.co/briaai/RMBG-1.4/resolve/main/onnx/model.onnx",
        "sha256": None, "size": None, "mean": (0.5, 0.5, 0.5), "std": (1.0, 1.0, 1.0), "res": 1024,
    },
}
AI_DEVICES = [("auto", "Automaticky (GPU, ak je dostupná)"), ("dml", "Grafická karta (DirectML)"),
              ("cpu", "Procesor (CPU)")]


class AIError(Exception):
    """Chyba, ktorej text je určený rovno používateľovi."""


class AICancelled(Exception):
    pass


def ai_model_dir():
    return os.path.expanduser(os.getenv("U2NET_HOME", os.path.join(os.getenv("XDG_DATA_HOME", "~"), ".u2net")))


def ai_model_path(spec):
    return os.path.join(ai_model_dir(), spec["file"])


def ai_model_ready(spec):
    p = ai_model_path(spec)
    if not os.path.isfile(p):
        return False
    if spec["size"]:
        return os.path.getsize(p) == spec["size"]
    return os.path.getsize(p) > 20_000_000


def _fetch_file(spec, progress=None, cancel=None):
    """Stiahne súbor podľa spec (s pokračovaním prerušeného sťahovania a kontrolou sha256). Vráti cestu."""
    dest = ai_model_path(spec)
    if ai_model_ready(spec):
        return dest
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    done = os.path.getsize(part) if os.path.exists(part) else 0
    headers = {"User-Agent": "Crayon/%s" % APP_VERSION}
    if done:
        headers["Range"] = "bytes=%d-" % done
    try:
        try:
            resp = urllib.request.urlopen(urllib.request.Request(spec["url"], headers=headers), timeout=30)
        except urllib.error.HTTPError as e:
            if e.code == 416 and done:               # súbor už bol stiahnutý celý
                resp = None
            else:
                raise
        if resp is not None:
            if getattr(resp, "status", 200) != 206:
                done = 0                              # server nepodporuje pokračovanie – od začiatku
            total = done + int(resp.headers.get("Content-Length") or 0)
            with open(part, "ab" if done else "wb") as f:
                while True:
                    if cancel is not None and cancel.is_set():
                        raise AICancelled()
                    chunk = resp.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
                    if progress:
                        progress(done, total)
            resp.close()
    except (AICancelled, AIError):
        raise
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise AIError("Tento model vyžaduje prihlásenie na Hugging Face, preto sa nedá stiahnuť. "
                          "Použi model RMBG-2.0.")
        raise AIError("Model sa nepodarilo stiahnuť (chyba servera %d)." % e.code)
    except (urllib.error.URLError, OSError, TimeoutError):
        raise AIError("Model sa nepodarilo stiahnuť. Skontroluj internetové pripojenie – "
                      "pri prvom použití musíš byť online. Sťahovanie môžeš zopakovať, pokračuje tam, kde skončilo.")
    if spec["sha256"]:
        if progress:
            progress(-1, -1)                           # „overujem“
        h = hashlib.sha256()
        with open(part, "rb") as f:
            for blk in iter(lambda: f.read(1 << 22), b""):
                h.update(blk)
        if h.hexdigest() != spec["sha256"]:
            try:
                os.remove(part)
            except OSError:
                pass
            raise AIError("Stiahnutý model je poškodený (nesedí kontrolný súčet). Skús to prosím znova.")
    os.replace(part, dest)
    return dest


def download_model(spec, progress=None, cancel=None):
    """Zabezpečí model na disku (stiahne ho, ak chýba). Vráti cestu k súboru."""
    return _fetch_file(spec, progress, cancel)


def nvidia_gpu_name():
    """Názov NVIDIA karty (cez nvidia-smi) alebo None."""
    try:
        kw = {}
        if sys.platform == "win32":
            kw["creationflags"] = 0x08000000           # bez blikajúceho okna konzoly
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=5, **kw)
        line = (out.stdout or "").strip().splitlines()[0] if out.returncode == 0 and out.stdout.strip() else ""
        if not line:
            return None
        name, _, mem = line.partition(",")
        mem = mem.strip()
        return "%s (%s GB)" % (name.strip(), int(round(int(mem) / 1024.0))) if mem.isdigit() else name.strip()
    except Exception:
        return None


def ai_probe():
    """Zistí, čo je k dispozícii (nič nesťahuje, nič nespúšťa)."""
    info = {"ort": None, "dml": False, "nvidia": nvidia_gpu_name(), "error": None,
            "python": sys.executable, "frozen": bool(getattr(sys, "frozen", False)), "providers": []}
    try:
        import onnxruntime as ort
        info["ort"] = ort.__version__
        prov = ort.get_available_providers()
        info["providers"] = list(prov)
        info["dml"] = "DmlExecutionProvider" in prov
    except Exception as ex:
        info["error"] = str(ex)
    return info


# Stupne spúšťania na grafickej karte (DirectML). Ak zlyhá jeden, skúsi sa ďalší, nakoniec CPU.
#   0: štandardný režim, vyberie sa najvýkonnejšia grafická karta
#   1: bezpečnejší režim – bez metapríkazov ovládača a s ľahšou optimalizáciou grafu
DML_STAGES = (
    ({"performance_preference": "high_performance"}, False),
    ({"performance_preference": "high_performance", "disable_metacommands": "true"}, True),
)
CPU_STAGE = len(DML_STAGES)


class AIEngine:
    """Drží načítaný model, aby sa druhé a ďalšie použitie už nezdržovalo načítaním."""

    def __init__(self):
        self.sess = None
        self.req = None                                # (model, zariadenie), pre ktoré je sess načítaná
        self.stage = CPU_STAGE
        self.providers = []
        self.note = ""                                 # vysvetlenie, ak sa muselo prejsť na bezpečnejší režim / CPU
        self.last_seconds = None

    @property
    def key(self):
        return self.req

    def _make_session(self, spec, stage):
        import onnxruntime as ort
        so = ort.SessionOptions()
        so.log_severity_level = 3
        so.enable_mem_pattern = False                  # vyžaduje DirectML; šetrí aj pamäť pri veľkom modeli
        so.enable_cpu_mem_arena = False
        so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL   # DirectML nepodporuje paralelné vykonávanie
        res = int(spec["res"])
        # Pevný tvar vstupu: DirectML s dynamickými rozmermi (height/width) zle rozdeľuje prácu
        # medzi GPU a CPU. S pevným tvarom sa prepočty tvarov vyhodnotia vopred.
        for dim in ("height", "width"):
            so.add_free_dimension_override_by_name(dim, res)
        path = ai_model_path(spec)
        if stage >= CPU_STAGE:
            return ort.InferenceSession(path, sess_options=so, providers=["CPUExecutionProvider"])
        opts, basic = DML_STAGES[stage]
        if basic:
            so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
        try:
            sess = ort.InferenceSession(path, sess_options=so,
                                        providers=[("DmlExecutionProvider", dict(opts)), "CPUExecutionProvider"])
        except MemoryError:
            raise
        except Exception:
            # niektoré verzie onnxruntime nepoznajú dodatočné voľby – skúsi sa bez nich
            sess = ort.InferenceSession(path, sess_options=so,
                                        providers=["DmlExecutionProvider", "CPUExecutionProvider"])
        if "DmlExecutionProvider" not in sess.get_providers():
            raise RuntimeError("DirectML sa nepodarilo spustiť")
        return sess

    def _escalate(self):
        self.stage += 1
        if self.stage < CPU_STAGE:
            self.note = "Grafická karta pri prvom pokuse zlyhala, preto sa zapol bezpečnejší režim."
        else:
            self.note = "Grafická karta (DirectML) pri tomto modeli zlyhala – výpočet prebehol na procesore (CPU)."

    def _open(self, spec):
        self.sess = None
        gc.collect()                                   # uvoľní starú (prípadne zaseknutú) reláciu
        while True:
            try:
                self.sess = self._make_session(spec, self.stage)
                break
            except MemoryError:
                raise AIError("Na načítanie modelu nestačí pamäť. Skús menší model (ISNet alebo RMBG-1.4).")
            except Exception as ex:
                if self.stage >= CPU_STAGE:
                    raise AIError("Model sa nepodarilo načítať: %s" % ex)
                self._escalate()
        self.providers = list(self.sess.get_providers())

    def load(self, model_key, device):
        spec = AI_MODELS[model_key]
        req = (model_key, device)
        if self.sess is not None and self.req == req:
            return self.providers
        try:
            import onnxruntime as ort
            import numpy  # noqa: F401
        except Exception:
            raise AIError("Chýba knižnica onnxruntime. Nainštaluj ju príkazom:  "
                          "python -m pip install onnxruntime-directml")
        dml_ok = "DmlExecutionProvider" in ort.get_available_providers()
        if device == "dml" and not dml_ok:
            raise AIError("DirectML nie je dostupné. Nainštaluj ho príkazom  "
                          "python -m pip uninstall onnxruntime onnxruntime-gpu -y  a potom  "
                          "python -m pip install onnxruntime-directml  "
                          "(alebo prepni zariadenie na „Automaticky“).")
        self.stage = 0 if (device in ("auto", "dml") and dml_ok) else CPU_STAGE
        self.note = ""
        self._open(spec)
        self.req = req
        return self.providers

    def unload(self):
        """Uvoľní model z RAM / VRAM. Pri ďalšom použití sa načíta znova (lazy loading)."""
        self.sess = None
        self.req = None
        gc.collect()

    @property
    def on_gpu(self):
        return "DmlExecutionProvider" in self.providers

    @property
    def device_label(self):
        return "GPU (DirectML)" if self.on_gpu else "CPU"

    def summary(self):
        """Krátky popis posledného výpočtu: zariadenie, čas a prípadná poznámka."""
        txt = self.device_label
        if self.last_seconds is not None:
            txt += ", %.1f s" % self.last_seconds
        return txt + ((" – " + translate(self.note)) if self.note else "")

    def _run(self, spec, inp):
        """Spustí model; pri zlyhaní grafickej karty prejde na bezpečnejší režim, potom na CPU."""
        import numpy as np
        out = None
        while out is None:
            try:
                feed = self.sess.get_inputs()[0]
                data = inp.astype(np.float16) if "float16" in feed.type else inp   # model s FP16 vstupom
                out = self.sess.run(None, {feed.name: data})[0]
            except MemoryError:
                raise AIError("Na spracovanie nestačí pamäť. Skús menší model (ISNet alebo RMBG-1.4).")
            except Exception as ex:
                msg = str(ex)
                if "allocate" in msg.lower() or "out of memory" in msg.lower():
                    raise AIError("Na spracovanie nestačí pamäť (RAM/VRAM). Skús menší model (ISNet alebo RMBG-1.4).")
                if self.stage >= CPU_STAGE:
                    raise AIError("Spracovanie zlyhalo: %s" % msg)
                # zlyhala grafická karta: skúsi sa bezpečnejší režim, potom CPU
                self._escalate()
                self._open(spec)
        return out

    def matte(self, model_key, img_rgb):
        """Vráti masku (L, rovnako veľká ako obrázok): 255 = predmet, 0 = pozadie."""
        import numpy as np
        spec = AI_MODELS[model_key]
        res = spec["res"]
        im = img_rgb.convert("RGB").resize((res, res), LANCZOS)    # model dostane pevných res × res px
        arr = np.asarray(im, dtype=np.float32)
        arr = arr / max(float(arr.max()), 1e-6)
        arr = (arr - np.array(spec["mean"], dtype=np.float32)) / np.array(spec["std"], dtype=np.float32)
        inp = np.ascontiguousarray(arr.transpose(2, 0, 1)[None]).astype(np.float32)
        t0 = time.time()
        out = self._run(spec, inp)
        pred = (out[0, 0] if out.ndim == 4 else np.squeeze(out)).astype(np.float32)
        if not np.isfinite(pred).all():
            raise AIError("Model vrátil neplatný výsledok. Skús iný model alebo zariadenie (CPU).")
        self.last_seconds = time.time() - t0
        mx, mn = float(pred.max()), float(pred.min())
        pred = (pred - mn) / (mx - mn) if mx > mn else np.zeros_like(pred)
        mask = Image.fromarray((pred * 255.0).astype("uint8"), "L")
        return mask.resize(img_rgb.size, LANCZOS)


def apply_cutout(layer_img, mask, feather=1.0):
    """Priehľadnosť (alfa) vrstvy vynásobí maskou; voliteľne zjemní okraj."""
    # čistenie masky: takmer istý predmet = plne viditeľný, takmer isté pozadie = plne priehľadné
    m = mask.point(lambda v: 0 if v < 8 else (255 if v > 247 else int((v - 8) * 255 / 239.0)))
    if feather > 0.05:
        m = m.filter(ImageFilter.GaussianBlur(feather))
    out = layer_img.copy()
    out.putalpha(ImageChops.multiply(layer_img.getchannel("A"), m))
    return out


# ---------------------------------------------------------------------------
#  AI funkcie: zmena štýlu (SANet – hlavný model, AdaIN – ľahší)
#  SANet: váhy sa stiahnu z vydania GitHub - GlebSBrykin/SANET (bez účtu) a jednorazovo sa prevedú na ONNX
#  (modul sanet_builder.py, bez knižnice PyTorch). AdaIN: hotový ONNX z GitHub - pnltoen/Unity_Sentis_AdaIN.
# ---------------------------------------------------------------------------

AI_STYLE_MODELS = {
    "sanet": {
        "label": "SANet – najkvalitnejší (≈ 110 MB)", "short": "SANet", "file": "sanet-style.onnx",
        "url": None, "sha256": None, "size": None,
        "build_from": {
            "file": "sanet-weights-r16.10.2019.zip",
            "url": "https://github.com/GlebSBrykin/SANET/releases/download/r16.10.2019/16.10.1019.zip",
            "sha256": "f538b6cb18e6fe27285adb1f7097c177c78510a061dc8551f14f968f1b8441e9",
            "size": 107009095,
        },
    },
    "adain": {
        "label": "AdaIN – ľahší (≈ 28 MB)", "short": "AdaIN", "file": "adain-style.onnx",
        "url": "https://github.com/pnltoen/Unity_Sentis_AdaIN/raw/master/Assets/adain.onnx",
        "sha256": "decef6314468530afe5d4917e2d77d40edb91b0daa637918bf884d2a22c13611",
        "size": 28066127, "res": 512,
    },
}
STYLE_RESOLUTIONS = [("Rýchle (512 px)", 512), ("Štandard (768 px)", 768), ("Vysoké (1024 px)", 1024)]


def style_model_ready(spec):
    return ai_model_ready(spec)


def download_style_model(spec, progress=None, cancel=None):
    """Zabezpečí model zmeny štýlu na disku. Pri SANet stiahne váhy a prevedie ich na ONNX (-3 = „prevádzam“)."""
    if ai_model_ready(spec):
        return ai_model_path(spec)
    src = spec.get("build_from")
    if not src:
        return _fetch_file(spec, progress, cancel)
    zip_path = _fetch_file(src, progress, cancel)
    if cancel is not None and cancel.is_set():
        raise AICancelled()
    if progress:
        progress(-3, -3)
    try:
        from sanet_builder import SanetBuildError, build_sanet_onnx
    except Exception as ex:
        raise AIError("Chýba modul na prevod modelu SANet (sanet_builder.py): %s" % ex)
    dest = ai_model_path(spec)
    try:
        build_sanet_onnx(zip_path, dest)
    except SanetBuildError as ex:
        raise AIError(str(ex))
    except MemoryError:
        raise AIError("Na prevod modelu SANet nestačí pamäť. Zavri iné programy a skús to znova.")
    except Exception as ex:
        raise AIError("Prevod modelu SANet zlyhal: %s" % ex)
    try:
        os.remove(zip_path)                            # zdrojové váhy už netreba
    except OSError:
        pass
    return dest


def _mult16(v):
    return max(16, int(round(v / 16.0)) * 16)


class StyleEngine:
    """Spustí SANet / AdaIN. Relácia sa vytvára pre každý výpočet zvlášť (rozmery sa dosadia pevné) a po ňom sa uvoľní."""

    def __init__(self):
        self.on_gpu = False
        self.note = ""
        self.last_seconds = None

    def summary(self):
        txt = "GPU (DirectML)" if self.on_gpu else "CPU"
        if self.last_seconds is not None:
            txt += ", %.1f s" % self.last_seconds
        return txt + ((" – " + translate(self.note)) if self.note else "")

    @staticmethod
    def _session(spec, overrides, use_dml):
        import onnxruntime as ort
        so = ort.SessionOptions()
        so.log_severity_level = 3
        so.enable_mem_pattern = False
        so.enable_cpu_mem_arena = False
        so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        for name, value in overrides.items():
            so.add_free_dimension_override_by_name(name, int(value))
        path = ai_model_path(spec)
        if use_dml:
            sess = ort.InferenceSession(path, sess_options=so, providers=[
                ("DmlExecutionProvider", {"performance_preference": "high_performance"}), "CPUExecutionProvider"])
            if "DmlExecutionProvider" not in sess.get_providers():
                raise RuntimeError("DirectML sa nepodarilo spustiť")
            return sess
        return ort.InferenceSession(path, sess_options=so, providers=["CPUExecutionProvider"])

    def stylize(self, model_key, content, style, device="auto", max_side=768):
        """Vráti RGB obrázok rovnako veľký ako content, ktorý má štýl obrázka style."""
        import numpy as np
        try:
            import onnxruntime as ort
        except Exception:
            raise AIError("Chýba knižnica onnxruntime. Nainštaluj ju príkazom:  "
                          "python -m pip install onnxruntime-directml")
        spec = AI_STYLE_MODELS[model_key]
        W, H = content.size
        if model_key == "adain":
            res = int(spec["res"])
            csz = ssz = (res, res)                      # model AdaIN má pevný vstup 512 × 512
            over = {}
        else:
            k = min(1.0, float(max_side) / max(W, H))
            csz = (_mult16(W * k), _mult16(H * k))
            ks = 512.0 / max(style.size)
            ssz = (_mult16(style.width * ks), _mult16(style.height * ks))
            over = {"cw": csz[0], "ch": csz[1], "sw": ssz[0], "sh": ssz[1]}

        def prep(img, size):
            a = np.asarray(img.convert("RGB").resize(size, LANCZOS), dtype=np.float32) / 255.0
            return np.ascontiguousarray(a.transpose(2, 0, 1)[None])

        c_arr, s_arr = prep(content, csz), prep(style, ssz)
        dml_ok = "DmlExecutionProvider" in ort.get_available_providers()
        if device == "dml" and not dml_ok:
            raise AIError("DirectML nie je dostupné. Prepni zariadenie na „Automaticky“ alebo „Procesor (CPU)“.")
        order = (True, False) if (device in ("auto", "dml") and dml_ok) else (False,)
        self.note = ""
        t0 = time.time()
        out = None
        for use_dml in order:
            sess = None
            try:
                sess = self._session(spec, over, use_dml)
                names = [i.name for i in sess.get_inputs()]
                out = sess.run(None, {names[0]: c_arr, names[1]: s_arr})[0]
                self.on_gpu = use_dml
                break
            except MemoryError:
                raise AIError("Na spracovanie nestačí pamäť. Skús nižšie rozlíšenie alebo model AdaIN.")
            except Exception as ex:
                msg = str(ex)
                if not use_dml:
                    if "allocate" in msg.lower() or "out of memory" in msg.lower():
                        raise AIError("Na spracovanie nestačí pamäť. Skús nižšie rozlíšenie alebo model AdaIN.")
                    raise AIError("Spracovanie zlyhalo: %s" % msg)
                self.note = "Grafická karta (DirectML) zlyhala – výpočet prebehol na procesore (CPU)."
            finally:
                sess = None
                gc.collect()
        if out is None:
            raise AIError("Spracovanie zlyhalo.")
        self.last_seconds = time.time() - t0
        arr = np.asarray(out, dtype=np.float32)[0]
        if not np.isfinite(arr).all():
            raise AIError("Model vrátil neplatný výsledok. Skús iný model alebo zariadenie (CPU).")
        arr = np.clip(arr, 0.0, 1.0).transpose(1, 2, 0)
        img = Image.fromarray((arr * 255.0 + 0.5).astype("uint8"), "RGB")
        return img.resize((W, H), LANCZOS) if img.size != (W, H) else img
