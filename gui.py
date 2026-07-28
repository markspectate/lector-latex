"""Interfaz gráfica (tkinter): editor, botones, importación de .tex y terminal de errores."""

import os
import queue
import subprocess
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, scrolledtext, ttk

import compilador
import dependencias
from plantilla import PLANTILLA_DEFECTO

LINEAS_LOG_EN_TERMINAL = 30


class VentanaPrincipal:
    def __init__(self, dir_salida: Path):
        self.dir_salida = dir_salida
        self.cola_resultados: queue.Queue = queue.Queue()
        self.ultimo_fallo: compilador.ResultadoCompilacion | None = None

        self.raiz = tk.Tk()
        self.raiz.title("Lector de LaTeX")
        self.raiz.geometry("950x750")
        self._armar_widgets()
        self._revisar_cola()

    def _armar_widgets(self):
        contenedor = ttk.Frame(self.raiz, padding=10)
        contenedor.pack(fill=tk.BOTH, expand=True)

        ttk.Label(contenedor, text="Pegá tu código LaTeX o importá un archivo .tex:").pack(anchor=tk.W)

        self.editor = scrolledtext.ScrolledText(
            contenedor, wrap=tk.WORD, font=("Monospace", 11), undo=True
        )
        self.editor.pack(fill=tk.BOTH, expand=True, pady=(5, 10))
        self.editor.insert("1.0", PLANTILLA_DEFECTO)

        barra_botones = ttk.Frame(contenedor)
        barra_botones.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(
            barra_botones, text="Importar .tex", command=self._importar_tex
        ).pack(side=tk.LEFT)

        self.boton_generar = ttk.Button(
            barra_botones, text="Generar PDF", command=self._generar_pdf
        )
        self.boton_generar.pack(side=tk.LEFT, padx=10)

        self.boton_copiar = ttk.Button(
            barra_botones,
            text="Copiar errores para LLM",
            command=self._copiar_para_llm,
            state=tk.DISABLED,
        )
        self.boton_copiar.pack(side=tk.LEFT)

        ttk.Button(
            barra_botones, text="Abrir carpeta de salida", command=self._abrir_carpeta
        ).pack(side=tk.LEFT, padx=10)

        ttk.Button(
            barra_botones, text="Restablecer plantilla", command=self._restablecer
        ).pack(side=tk.LEFT)

        ttk.Label(contenedor, text="Terminal:").pack(anchor=tk.W)
        self.terminal = scrolledtext.ScrolledText(
            contenedor,
            wrap=tk.WORD,
            height=12,
            font=("Monospace", 10),
            state=tk.DISABLED,
            bg="#1e1e1e",
            fg="#d4d4d4",
            insertbackground="#d4d4d4",
        )
        self.terminal.pack(fill=tk.X)
        self.terminal.tag_config("error", foreground="#f48771")
        self.terminal.tag_config("ok", foreground="#89d185")

    # --- Acciones de los botones ---

    def _importar_tex(self):
        ruta = filedialog.askopenfilename(
            title="Importar archivo .tex",
            filetypes=[("Archivos LaTeX", "*.tex"), ("Todos los archivos", "*")],
        )
        if not ruta:
            return
        contenido = self._leer_archivo(Path(ruta))
        if contenido is None:
            return
        self.editor.delete("1.0", tk.END)
        self.editor.insert("1.0", contenido)
        self._terminal_escribir(f"Importado: {ruta}", "ok")

    def _leer_archivo(self, ruta: Path) -> str | None:
        # Los .tex descargados no siempre vienen en UTF-8
        for codificacion in ("utf-8", "latin-1"):
            try:
                return ruta.read_text(encoding=codificacion)
            except UnicodeDecodeError:
                continue
            except OSError as e:
                self._terminal_escribir(f"No se pudo leer el archivo: {e}", "error")
                return None
        self._terminal_escribir(f"No se pudo decodificar {ruta.name} (¿codificación rara?).", "error")
        return None

    def _generar_pdf(self):
        codigo = self.editor.get("1.0", tk.END).strip()
        if not codigo:
            self._terminal_escribir("El editor está vacío: pegá código LaTeX antes de compilar.", "error")
            return

        comp = dependencias.detectar_compilador()
        if comp is None:
            self._terminal_escribir(dependencias.mensaje_falta_compilador(), "error")
            return

        self.boton_generar.config(state=tk.DISABLED)
        self._terminal_escribir(f"Compilando con {comp.nombre}…")

        hilo = threading.Thread(
            target=self._compilar_en_hilo, args=(codigo, comp), daemon=True
        )
        hilo.start()

    def _compilar_en_hilo(self, codigo: str, comp):
        try:
            resultado = compilador.compilar(codigo, self.dir_salida, comp)
        except Exception as e:
            resultado = compilador.ResultadoCompilacion(
                exito=False, errores=[f"Error inesperado: {e}"]
            )
        self.cola_resultados.put(resultado)

    def _copiar_para_llm(self):
        if self.ultimo_fallo is None:
            return
        codigo = self.editor.get("1.0", tk.END).strip()
        errores = "\n\n".join(self.ultimo_fallo.errores)
        mensaje = (
            "Este código LaTeX no compila. Corregilo y devolveme el documento completo.\n\n"
            "=== CÓDIGO ===\n"
            f"{codigo}\n\n"
            "=== ERRORES DEL COMPILADOR ===\n"
            f"{errores}\n"
        )
        cola_log = self._cola_del_log(self.ultimo_fallo.log_completo)
        if cola_log:
            mensaje += f"\n=== ÚLTIMAS LÍNEAS DEL LOG ===\n{cola_log}\n"

        self.raiz.clipboard_clear()
        self.raiz.clipboard_append(mensaje)
        self._terminal_escribir(
            "Copiado al portapapeles (código + errores). Pegáselo a tu LLM y traé la corrección.", "ok"
        )

    def _abrir_carpeta(self):
        self.dir_salida.mkdir(parents=True, exist_ok=True)
        self._abrir_con_visor(self.dir_salida)

    def _restablecer(self):
        self.editor.delete("1.0", tk.END)
        self.editor.insert("1.0", PLANTILLA_DEFECTO)
        self._terminal_escribir("Plantilla restablecida.", "ok")

    # --- Resultados de la compilación (el hilo no toca tkinter directamente) ---

    def _revisar_cola(self):
        try:
            resultado = self.cola_resultados.get_nowait()
        except queue.Empty:
            pass
        else:
            self._procesar_resultado(resultado)
        self.raiz.after(150, self._revisar_cola)

    def _procesar_resultado(self, resultado):
        self.boton_generar.config(state=tk.NORMAL)
        if resultado.exito:
            self.ultimo_fallo = None
            self.boton_copiar.config(state=tk.DISABLED)
            self._terminal_escribir(f"✔ PDF generado: {resultado.ruta_pdf} — abriendo…", "ok")
            self._abrir_con_visor(resultado.ruta_pdf)
        else:
            self.ultimo_fallo = resultado
            self.boton_copiar.config(state=tk.NORMAL)
            self._terminal_escribir("✘ La compilación falló:", "error")
            for err in resultado.errores:
                self._terminal_escribir(err, "error")
            cola_log = self._cola_del_log(resultado.log_completo)
            if cola_log:
                self._terminal_escribir(f"--- últimas líneas del log ---\n{cola_log}")
            self._terminal_escribir(
                "Podés usar «Copiar errores para LLM» para llevarte código + errores al portapapeles.", "ok"
            )

    # --- Utilidades ---

    @staticmethod
    def _cola_del_log(log: str) -> str:
        lineas = [l for l in log.splitlines() if l.strip()]
        return "\n".join(lineas[-LINEAS_LOG_EN_TERMINAL:])

    def _abrir_con_visor(self, ruta: Path):
        visor = dependencias.detectar_visor()
        if visor is None:
            self._terminal_escribir(f"No se encontró un visor de PDF. Abrí manualmente: {ruta}", "error")
            return
        if visor == "startfile":  # Windows: app por defecto del sistema
            os.startfile(str(ruta))
            return
        subprocess.Popen(
            [visor, str(ruta)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def _terminal_escribir(self, texto: str, etiqueta: str | None = None):
        hora = datetime.now().strftime("%H:%M:%S")
        self.terminal.config(state=tk.NORMAL)
        self.terminal.insert(tk.END, f"[{hora}] {texto}\n", etiqueta or ())
        self.terminal.see(tk.END)
        self.terminal.config(state=tk.DISABLED)

    def ejecutar(self):
        # Aviso temprano si falta el compilador, sin bloquear el uso de la app
        if dependencias.detectar_compilador() is None:
            self._terminal_escribir(dependencias.mensaje_falta_compilador(), "error")
        self.raiz.mainloop()
