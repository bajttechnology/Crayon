# -*- coding: utf-8 -*-
"""Prevod váh SANet (PyTorch .pth) na model ONNX pre aplikáciu Crayon 1.5.

Váhy sa prečítajú priamo zo súborov .pth (starý formát PyTorch 1.3) bez knižnice PyTorch
a z nich sa zloží ONNX graf, ktorý zodpovedá Eval.py z GitHub - GlebSBrykin/SANET:
VGG encoder (do relu4_1 a relu5_1) -> 2 × SANet -> merge_conv -> decoder.

Model má dva vstupy s dynamickou veľkosťou (NCHW, RGB, hodnoty 0–1):
    content [1, 3, ch, cw], style [1, 3, sh, sw]  (rozmery musia byť násobky 16)
a jeden výstup: output [1, 3, ch, cw].

Potrebuje iba numpy a onnx (onnx sa v Crayone používa aj na prevod RMBG-2.0 na FP16).
"""

import collections
import io
import os
import pickle
import struct
import zipfile

import numpy as np


class SanetBuildError(Exception):
    """Chyba, ktorej text je určený rovno používateľovi."""


# ---------------------------------------------------------------------------
#  Čítanie .pth (legacy formát PyTorch ≤ 1.5) bez knižnice torch
# ---------------------------------------------------------------------------

_MAGIC = 0x1950a86a20f9469cfc6c               # magické číslo súborov PyTorch
_DTYPES = {"FloatStorage": np.float32, "DoubleStorage": np.float64, "HalfStorage": np.float16,
           "LongStorage": np.int64, "IntStorage": np.int32}


class _StorageRef:
    def __init__(self, key, dtype, offset):
        self.key, self.dtype, self.offset = key, dtype, offset


class _TensorRef:
    def __init__(self, storage, offset, size, stride):
        self.storage, self.offset, self.size, self.stride = storage, offset, size, stride


def _rebuild_tensor(storage, offset, size, stride, *_rest):
    return _TensorRef(storage, int(offset), tuple(int(v) for v in size), tuple(int(v) for v in stride))


class _Unpickler(pickle.Unpickler):
    def __init__(self, f):
        super().__init__(f)
        self.dtypes = {}

    def find_class(self, module, name):
        if name in ("_rebuild_tensor_v2", "_rebuild_tensor"):
            return _rebuild_tensor
        if module == "torch" and name.endswith("Storage"):
            return name
        if module == "collections" and name == "OrderedDict":
            return collections.OrderedDict
        return super().find_class(module, name)

    def persistent_load(self, pid):
        # ('storage', typ, root_key, location, size, view_metadata)
        if not isinstance(pid, tuple) or not pid or pid[0] != "storage":
            raise SanetBuildError("Súbor s váhami má neznámy formát.")
        dtype = _DTYPES.get(pid[1])
        if dtype is None:
            raise SanetBuildError("Súbor s váhami obsahuje nepodporovaný typ dát (%s)." % (pid[1],))
        root_key = str(pid[2])
        self.dtypes[root_key] = dtype
        view = pid[5] if len(pid) > 5 else None
        offset = int(view[1]) if view is not None else 0
        return _StorageRef(root_key, dtype, offset)


def load_state_dict(raw):
    """Vráti slovník {názov: numpy float32} z obsahu súboru .pth (bytes)."""
    f = io.BytesIO(raw)
    try:
        if pickle.load(f) != _MAGIC:
            raise SanetBuildError("Súbor s váhami nie je platný súbor PyTorch (.pth).")
        pickle.load(f)                                   # verzia protokolu
        pickle.load(f)                                   # systémové informácie
        un = _Unpickler(f)
        obj = un.load()
        keys = pickle.load(f)
        storages = {}
        for key in keys:
            key = str(key)
            (n,) = struct.unpack("<q", f.read(8))
            dt = np.dtype(un.dtypes[key])
            storages[key] = np.frombuffer(f.read(n * dt.itemsize), dtype=dt)
    except SanetBuildError:
        raise
    except Exception as ex:
        raise SanetBuildError("Súbor s váhami sa nepodarilo prečítať: %s" % ex)
    out = {}
    for name, ref in obj.items():
        if not isinstance(ref, _TensorRef):
            continue
        st = storages[ref.storage.key]
        base = st[ref.storage.offset + ref.offset:]
        item = st.itemsize
        arr = np.lib.stride_tricks.as_strided(base, shape=ref.size, strides=tuple(s * item for s in ref.stride))
        key = name[7:] if name.startswith("module.") else name
        out[key] = np.array(arr, dtype=np.float32)
    return out


# ---------------------------------------------------------------------------
#  Zloženie ONNX grafu
# ---------------------------------------------------------------------------

# Vrstvy VGG do relu5_1 (rovnaké poradie ako nn.Sequential v Eval.py):
#   1 = Conv 1×1, p = ReflectionPad, c = Conv 3×3, r = ReLU, m = MaxPool (ceil_mode)
_VGG = "1" + "pcr" + "pcrm" + "pcr" + "pcrm" + "pcr" + "pcr" + "pcr" + "pcrm" + "pcr" + "pcr" + "pcr" + "pcrm" + "pcr"
# Dekodér: u = Upsample ×2 (nearest)
_DEC = "pcr" + "u" + "pcr" * 4 + "u" + "pcr" * 2 + "u" + "pcr" + "pc"
_TAP4, _TAP5 = 30, 43                                   # relu4_1 a relu5_1


class _Graph:
    def __init__(self, helper):
        self.h = helper
        self.nodes = []
        self.inits = {}
        self.n = 0

    def const(self, name, arr):
        if name not in self.inits:
            self.inits[name] = arr
        return name

    def node(self, op, inputs, out=None, **attrs):
        self.n += 1
        out = out or "%s_%d" % (op.lower(), self.n)
        self.nodes.append(self.h.make_node(op, list(inputs), [out], name="n%d_%s" % (self.n, op), **attrs))
        return out


def _need(w, key):
    if key not in w:
        sample = ", ".join(sorted(w)[:6])
        raise SanetBuildError("V súbore s váhami chýba „%s“. Nájdené názvy: %s …" % (key, sample))
    return w[key]


def _conv(g, x, w, prefix):
    wt = _need(w, prefix + ".weight")
    bs = _need(w, prefix + ".bias")
    k = int(wt.shape[2])
    wn = g.const("W_" + prefix, wt)
    bn = g.const("B_" + prefix, bs)
    return g.node("Conv", [x, wn, bn], kernel_shape=[k, k], pads=[0, 0, 0, 0])


def _pad(g, x):
    return g.node("Pad", [x, "pads_reflect"], mode="reflect")


def _run_seq(g, x, spec, w, wprefix, taps=()):
    """Vykoná postupnosť vrstiev podľa reťazca spec; vráti (výstup, {index: tensor})."""
    got = {}
    for i, tok in enumerate(spec):
        if tok in ("c", "1"):
            x = _conv(g, x, w, "%s%d" % (wprefix, i))
        elif tok == "p":
            x = _pad(g, x)
        elif tok == "r":
            x = g.node("Relu", [x])
        elif tok == "m":
            x = g.node("MaxPool", [x], kernel_shape=[2, 2], strides=[2, 2], ceil_mode=1)
        elif tok == "u":
            x = g.node("Resize", [x, "", "scales2"], mode="nearest",
                       coordinate_transformation_mode="asymmetric", nearest_mode="floor")
        if i in taps:
            got[i] = x
    return x, got


def _encode(g, x, w):
    """Vráti (relu4_1, relu5_1) pre jeden obrázok."""
    out, taps = _run_seq(g, x, _VGG, w, "vgg.", taps=(_TAP4, _TAP5))
    return taps[_TAP4], taps[_TAP5]


def _mvn(g, x):
    """mean_variance_norm z Eval.py (nevychýlený rozptyl + eps = 1e-5)."""
    mean = g.node("ReduceMean", [x], axes=[2, 3], keepdims=1)
    diff = g.node("Sub", [x, mean])
    sq = g.node("Mul", [diff, diff])
    varb = g.node("ReduceMean", [sq], axes=[2, 3], keepdims=1)
    shp = g.node("Shape", [x])
    hw = g.node("Gather", [shp, "idx23"], axis=0)
    n = g.node("ReduceProd", [hw], keepdims=0)
    nf = g.node("Cast", [n], to=1)
    nm1 = g.node("Sub", [nf, "one"])
    fac = g.node("Div", [nf, nm1])
    var = g.node("Mul", [varb, fac])
    var = g.node("Add", [var, "eps"])
    std = g.node("Sqrt", [var])
    return g.node("Div", [diff, std])


def _sanet(g, c, s, w, pref):
    nc, ns = _mvn(g, c), _mvn(g, s)
    F = _conv(g, nc, w, pref + ".f")
    G = _conv(g, ns, w, pref + ".g")
    H = _conv(g, s, w, pref + ".h")
    F = g.node("Transpose", [g.node("Reshape", [F, "shape_flat"])], perm=[0, 2, 1])   # [1, Nc, C]
    G = g.node("Reshape", [G, "shape_flat"])                                            # [1, C, Ns]
    S = g.node("Softmax", [g.node("MatMul", [F, G])], axis=-1)                          # [1, Nc, Ns]
    H = g.node("Reshape", [H, "shape_flat"])                                            # [1, C, Ns]
    O = g.node("MatMul", [H, g.node("Transpose", [S], perm=[0, 2, 1])])                 # [1, C, Nc]
    O = g.node("Reshape", [O, g.node("Shape", [c])])
    O = _conv(g, O, w, pref + ".out_conv")
    return g.node("Add", [O, c])


def build_graph(w):
    from onnx import TensorProto, helper, numpy_helper
    g = _Graph(helper)
    g.const("pads_reflect", np.array([0, 0, 1, 1, 0, 0, 1, 1], dtype=np.int64))
    g.const("scales2", np.array([1, 1, 2, 2], dtype=np.float32))
    g.const("idx23", np.array([2, 3], dtype=np.int64))
    g.const("shape_flat", np.array([1, 512, -1], dtype=np.int64))
    g.const("one", np.array(1.0, dtype=np.float32))
    g.const("eps", np.array(1e-5, dtype=np.float32))

    c4, c5 = _encode(g, "content", w)
    s4, s5 = _encode(g, "style", w)
    a = _sanet(g, c4, s4, w, "tr.sanet4_1")
    b = _sanet(g, c5, s5, w, "tr.sanet5_1")
    b = g.node("Resize", [b, "", "scales2"], mode="nearest",
               coordinate_transformation_mode="asymmetric", nearest_mode="floor")
    t = g.node("Add", [a, b])
    t = _conv(g, _pad(g, t), w, "tr.merge_conv")
    y, _ = _run_seq(g, t, _DEC, w, "dec.")
    g.node("Identity", [y], out="output")

    f32 = TensorProto.FLOAT
    inputs = [helper.make_tensor_value_info("content", f32, [1, 3, "ch", "cw"]),
              helper.make_tensor_value_info("style", f32, [1, 3, "sh", "sw"])]
    outputs = [helper.make_tensor_value_info("output", f32, [1, 3, "ch", "cw"])]
    inits = [numpy_helper.from_array(np.asarray(a_), name=n_) for n_, a_ in g.inits.items()]
    graph = helper.make_graph(g.nodes, "sanet", inputs, outputs, initializer=inits)
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)], producer_name="crayon")
    model.ir_version = 8
    return model


def _find(z, suffix):
    for n in z.namelist():
        if n.endswith(suffix):
            return n
    raise SanetBuildError("V stiahnutom balíku chýba súbor %s." % suffix)


def build_sanet_onnx(zip_path, dest):
    """Z balíka vydania SANet (zip s .pth váhami) vytvorí ONNX model na ceste dest."""
    try:
        import onnx
    except Exception as ex:
        raise SanetBuildError("Chýba knižnica na prevod modelu (balík onnx): %s. "
                              "Pri zostavení .exe ju pridaj do inštalácie (pip install onnx)." % ex)
    with zipfile.ZipFile(zip_path) as z:
        vgg = load_state_dict(z.read(_find(z, "vgg_normalised.pth")))
        dec = load_state_dict(z.read(_find(z, "decoder_iter_500000.pth")))
        tr = load_state_dict(z.read(_find(z, "transformer_iter_500000.pth")))
    w = {}
    w.update({"vgg." + k: v for k, v in vgg.items()})
    w.update({"dec." + k: v for k, v in dec.items()})
    w.update({"tr." + k: v for k, v in tr.items()})
    model = build_graph(w)
    tmp = dest + ".part"
    try:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        onnx.save(model, tmp)
        if os.path.getsize(tmp) < 20_000_000:
            raise SanetBuildError("Prevod modelu SANet sa nepodaril (výsledný súbor je príliš malý).")
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    return dest
