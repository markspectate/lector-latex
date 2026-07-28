"""Detección de dependencias externas (compilador LaTeX, visor de PDF)."""

import os
import shutil
from dataclasses import dataclass

if os.name == "nt":
    COMANDO_INSTALACION = "winget install MiKTeX.MiKTeX"
    _NOTA_INSTALACION = (
        "Cuando termine, cerrá y volvé a abrir el programa para que encuentre pdflatex.\n"
        "(MiKTeX descarga los paquetes que falten la primera vez que compiles.)"
    )
else:
    COMANDO_INSTALACION = (
        "sudo apt install texlive-latex-base texlive-latex-recommended texlive-fonts-recommended"
    )
    _NOTA_INSTALACION = "Cuando termine la instalación, volvé a pulsar «Generar PDF»."


@dataclass
class Compilador:
    nombre: str      # "pdflatex" o "tectonic"
    ruta: str


def detectar_compilador() -> Compilador | None:
    for nombre in ("pdflatex", "tectonic"):
        ruta = shutil.which(nombre)
        if ruta:
            return Compilador(nombre=nombre, ruta=ruta)
    return None


def detectar_visor() -> str | None:
    """Comando para abrir el PDF con la app por defecto del sistema.

    En Windows no hace falta comando externo (se usa os.startfile);
    se devuelve un marcador para señalar que hay visor disponible.
    """
    if os.name == "nt":
        return "startfile"
    return shutil.which("xdg-open")


def mensaje_falta_compilador() -> str:
    return (
        "No se encontró ningún compilador LaTeX (pdflatex o tectonic).\n\n"
        "Para instalarlo, abrí una terminal y ejecutá:\n\n"
        f"    {COMANDO_INSTALACION}\n\n"
        f"{_NOTA_INSTALACION}"
    )
