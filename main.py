# -*- coding: utf-8 -*-
"""Spúšťací bod aplikácie Crayon 1.9.

Spustenie:
    python main.py

Voliteľne možno odovzdať cestu k obrázku alebo projektu .crn:
    python main.py "cesta\\k\\projektu.crn"
"""

import multiprocessing
import os
import sys

from app import CrayonApp


def main():
    """Vytvorí hlavné okno a otvorí prípadný súbor odovzdaný pri spustení."""
    app = CrayonApp()

    # Podpora otvorenia súboru cez dvojklik / "Otvoriť v programe".
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    path = None
    if args:
        path = args[0] if os.path.isfile(args[0]) else " ".join(args)
        if not os.path.isfile(path):
            path = None

    if path:
        absolute_path = os.path.abspath(path)
        app.after(500, lambda: app.load_path(absolute_path))

    app.mainloop()


if __name__ == "__main__":
    multiprocessing.freeze_support()     # nutné pre .exe: pomocný proces na SVG
    main()
