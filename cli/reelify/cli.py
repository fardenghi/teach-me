"""Punto de entrada: `reelify <subcomando> ...`."""
from __future__ import annotations

import importlib
import shutil
import subprocess
import sys
from pathlib import Path

from . import __version__

SUBCOMANDOS = {
    "material": ("material", "pasa PDFs, PPTX, DOCX, MD y HTML a texto con marcas de página"),
    "cobertura": ("cobertura", "valida mapa de conceptos, plan de la serie y guiones"),
    "voz": ("voz", "voz en off frase por frase (Kokoro o ElevenLabs), tiempos y subtítulos"),
    "armar": ("armar", "arma el proyecto Hyperframes de un reel"),
    "formulas": (None, "prerenderiza fórmulas LaTeX con KaTeX (requiere Node)"),
    "elevenlabs": ("elevenlabs", "lista voces de ElevenLabs o genera una prueba"),
}


def ayuda() -> None:
    print(f"reelify {__version__}\n\nUso: reelify <subcomando> [opciones]   (reelify <subcomando> --help)\n")
    for k, (_, d) in SUBCOMANDOS.items():
        print(f"  {k:<11} {d}")


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help", "help"):
        ayuda()
        return 0
    if argv[0] in ("-V", "--version"):
        print(__version__)
        return 0
    sub, resto = argv[0], argv[1:]
    if sub not in SUBCOMANDOS:
        print(f"Subcomando desconocido: {sub}\n", file=sys.stderr)
        ayuda()
        return 2
    if sub == "formulas":
        if not shutil.which("node"):
            print("reelify formulas necesita Node 18+", file=sys.stderr)
            return 1
        script = Path(__file__).with_name("formulas.mjs")
        return subprocess.run(["node", str(script), *resto]).returncode
    mod = importlib.import_module(f".{SUBCOMANDOS[sub][0]}", __package__)
    sys.argv[0] = f"reelify {sub}"
    return int(mod.main(resto) or 0)


if __name__ == "__main__":
    sys.exit(main())
