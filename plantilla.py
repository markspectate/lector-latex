"""Plantilla LaTeX por defecto que se carga al abrir la aplicación."""

PLANTILLA_DEFECTO = r"""\documentclass[12pt]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{amsmath, amssymb}
\usepackage{graphicx}
\usepackage[margin=2.5cm]{geometry}

\title{Documento de prueba}
\author{}
\date{\today}

\begin{document}

\maketitle

\section{Ejemplo}

Una fórmula en línea: $e^{i\pi} + 1 = 0$, y una en bloque:

\begin{equation}
    \int_{-\infty}^{\infty} e^{-x^2}\,dx = \sqrt{\pi}
\end{equation}

Reemplazá este contenido por tu propio código \LaTeX.

\end{document}
"""
