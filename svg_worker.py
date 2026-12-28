# -*- coding: utf-8 -*-
"""Vykreslenie SVG v samostatnom procese, aby počas neho mohla bežať animácia (Crayon 1.8)."""


def svg_to_png(svg_text, width, height):
    import resvg_py

    try:
        data = resvg_py.svg_to_bytes(svg_string=svg_text, width=width, height=height)
    except TypeError:
        data = resvg_py.svg_to_bytes(svg_text, width=width, height=height)
    return bytes(data)
