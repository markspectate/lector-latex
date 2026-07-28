#!/usr/bin/env python3
"""
Lector de LaTeX — punto de entrada.

Instalación de dependencias (Ubuntu 24.04):
    sudo apt install texlive-latex-base texlive-latex-recommended texlive-fonts-recommended
    sudo apt install python3-tk        # solo si tkinter no estuviera instalado

Ejecución:
    python3 main.py

Los PDF generados se guardan en ./salida/ y se abren automáticamente.
"""

import sys
from pathlib import Path

DIR_SALIDA = Path(__file__).resolve().parent / "salida"


def main():
    try:
        import tkinter  # noqa: F401
    except ImportError:
        print("Falta tkinter. Instalalo con:\n    sudo apt install python3-tk")
        sys.exit(1)

    from gui import VentanaPrincipal

    VentanaPrincipal(DIR_SALIDA).ejecutar()


if __name__ == "__main__":
    main()
