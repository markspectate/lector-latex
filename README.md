# Lector de LaTeX

Pegá código LaTeX (o importá un `.tex` descargado), pulsá «Generar PDF» y el documento compilado se abre solo. Si la compilación falla, la terminal integrada muestra los errores y el botón «Copiar errores para LLM» copia al portapapeles el código + los errores, listos para pegárselos a un LLM y traer la corrección.

## Instalación (Ubuntu 24.04)

```bash
sudo apt install texlive-latex-base texlive-latex-recommended texlive-fonts-recommended
```

(tkinter ya viene con Python en Ubuntu; si faltara: `sudo apt install python3-tk`)

## Ejecución

```bash
cd ~/lector-latex
python3 main.py
```

## Estructura

| Archivo | Responsabilidad |
|---|---|
| `main.py` | Punto de entrada |
| `gui.py` | Interfaz gráfica (tkinter) |
| `compilador.py` | Compilación, parseo de errores y limpieza de temporales |
| `dependencias.py` | Detección de pdflatex/tectonic y mensajes de instalación |
| `plantilla.py` | Preámbulo + documento de ejemplo por defecto |
| `salida/` | PDFs generados (con fecha y hora en el nombre) |
