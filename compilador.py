"""Lógica de compilación LaTeX: directorio temporal, ejecución y parseo de errores."""

import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from dependencias import Compilador

TIMEOUT_SEGUNDOS = 120


@dataclass
class ResultadoCompilacion:
    exito: bool
    ruta_pdf: Path | None = None
    errores: list[str] = field(default_factory=list)
    log_completo: str = ""


def _extraer_errores(log: str) -> list[str]:
    """Extrae del log de LaTeX las líneas de error («! ...») con su contexto."""
    errores = []
    lineas = log.splitlines()
    for i, linea in enumerate(lineas):
        if linea.startswith("!"):
            bloque = [linea]
            # Las líneas siguientes suelen indicar dónde ocurrió el error (l.<num>)
            for siguiente in lineas[i + 1 : i + 6]:
                bloque.append(siguiente)
                if re.match(r"^l\.\d+", siguiente):
                    break
            errores.append("\n".join(bloque).strip())
    return errores


def compilar(codigo_latex: str, dir_salida: Path, compilador: Compilador) -> ResultadoCompilacion:
    dir_salida.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="lector-latex-") as tmp:
        dir_trabajo = Path(tmp)
        archivo_tex = dir_trabajo / "documento.tex"
        archivo_tex.write_text(codigo_latex, encoding="utf-8")

        if compilador.nombre == "pdflatex":
            comando = [
                compilador.ruta,
                "-interaction=nonstopmode",
                "-halt-on-error",
                "-output-directory", str(dir_trabajo),
                str(archivo_tex),
            ]
            pasadas = 2  # segunda pasada para referencias cruzadas e índices
        else:  # tectonic resuelve las pasadas por sí solo
            comando = [compilador.ruta, "--outdir", str(dir_trabajo), str(archivo_tex)]
            pasadas = 1

        log = ""
        for _ in range(pasadas):
            try:
                proceso = subprocess.run(
                    comando,
                    capture_output=True,
                    text=True,
                    timeout=TIMEOUT_SEGUNDOS,
                    cwd=dir_trabajo,
                )
            except subprocess.TimeoutExpired:
                return ResultadoCompilacion(
                    exito=False,
                    errores=[f"La compilación superó los {TIMEOUT_SEGUNDOS} segundos y fue cancelada."],
                    log_completo=log,
                )
            log = proceso.stdout + proceso.stderr
            if proceso.returncode != 0:
                errores = _extraer_errores(log)
                if not errores:
                    errores = [f"El compilador terminó con código {proceso.returncode}. Revisá el log completo."]
                return ResultadoCompilacion(exito=False, errores=errores, log_completo=log)

        pdf_temporal = dir_trabajo / "documento.pdf"
        if not pdf_temporal.exists():
            return ResultadoCompilacion(
                exito=False,
                errores=["La compilación terminó sin errores pero no se generó ningún PDF."],
                log_completo=log,
            )

        nombre_final = datetime.now().strftime("documento_%Y-%m-%d_%H-%M-%S.pdf")
        ruta_final = dir_salida / nombre_final
        shutil.copy2(pdf_temporal, ruta_final)
        # Al salir del with, el directorio temporal (con .aux, .log, etc.) se elimina solo

    return ResultadoCompilacion(exito=True, ruta_pdf=ruta_final, log_completo=log)
