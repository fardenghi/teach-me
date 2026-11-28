#!/usr/bin/env python3
"""Pasa el material de la materia a texto con marcas de página.

Recorre los archivos de entrada (o carpetas) y escribe, por cada uno,
un .md en <out>/ con marcas `<!-- p:N -->` (PDF/DOCX) o `<!-- s:N -->`
(diapositivas), más un índice <out>/fuentes.json que asigna un id (f1,
f2…) a cada archivo. En conceptos.json cada detalle cita su origen como
"f1#p12" o "f2#s4".

Formatos: .pdf (pdftotext o pypdf), .pptx (python-pptx, con notas del
orador), .docx (python-docx), .md, .txt, .html.

Las páginas con poco texto (escaneos, diapositivas que son una imagen,
fórmulas como imagen) se listan en fuentes.json como "revisar_visual":
el agente tiene que mirarlas como imagen para no perder contenido.

Uso:
  python3 extraer_material.py <archivo-o-carpeta>... --out teach-me-output/<materia>/material
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

EXT = {".pdf", ".pptx", ".docx", ".md", ".markdown", ".txt", ".html", ".htm"}
POCO_TEXTO = 80  # caracteres; menos que esto en una página = revisar como imagen


def falta(lib: str, pip: str) -> None:
    raise SystemExit(f"Falta {lib}. Instalalo con: pip install {pip}  "
                     f"(o corré este script con: uv run --with {pip} python3 extraer_material.py …)")


def pdf_paginas(p: Path) -> list[str]:
    if shutil.which("pdftotext"):
        r = subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True)
        if r.returncode == 0:
            pags = r.stdout.split("\f")
            if pags and not pags[-1].strip():
                pags = pags[:-1]
            return pags
    try:
        from pypdf import PdfReader
    except ImportError:
        falta("pypdf (o pdftotext de poppler)", "pypdf")
    return [(pg.extract_text() or "") for pg in PdfReader(str(p)).pages]


def pptx_diapos(p: Path) -> list[str]:
    try:
        from pptx import Presentation
    except ImportError:
        falta("python-pptx", "python-pptx")
    out = []
    for s in Presentation(str(p)).slides:
        partes = []
        for sh in s.shapes:
            if sh.has_text_frame:
                t = "\n".join(par.text for par in sh.text_frame.paragraphs if par.text.strip())
                if t:
                    partes.append(t)
            if getattr(sh, "has_table", False) and sh.has_table:
                for row in sh.table.rows:
                    partes.append(" | ".join(c.text for c in row.cells))
        if s.has_notes_slide:
            n = s.notes_slide.notes_text_frame.text.strip()
            if n:
                partes.append(f"[Notas del orador] {n}")
        out.append("\n\n".join(partes))
    return out


def docx_texto(p: Path) -> list[str]:
    try:
        import docx
    except ImportError:
        falta("python-docx", "python-docx")
    d = docx.Document(str(p))
    lineas = []
    for par in d.paragraphs:
        if not par.text.strip():
            continue
        est = (par.style.name or "").lower()
        if est.startswith("heading") or est.startswith("título") or est.startswith("titulo"):
            nivel = re.findall(r"\d", est)
            lineas.append("#" * (int(nivel[0]) if nivel else 2) + " " + par.text)
        else:
            lineas.append(par.text)
    for t in d.tables:
        for row in t.rows:
            lineas.append(" | ".join(c.text for c in row.cells))
    return ["\n\n".join(lineas)]


def html_texto(p: Path) -> list[str]:
    s = p.read_text(encoding="utf-8", errors="replace")
    s = re.sub(r"(?is)<(script|style).*?</\1>", "", s)
    s = re.sub(r"(?i)<br\s*/?>|</p>|</h\d>|</li>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    return [html.unescape(s)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entradas", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    archivos: list[Path] = []
    for e in a.entradas:
        if e.is_dir():
            archivos += sorted(x for x in e.rglob("*") if x.suffix.lower() in EXT and not x.name.startswith("."))
        elif e.suffix.lower() in EXT:
            archivos.append(e)
        else:
            print(f"aviso: se ignora {e} (formato no soportado; si es imagen, el agente la lee directamente)",
                  file=sys.stderr)
    if not archivos:
        raise SystemExit("No hay archivos de material soportados")

    a.out.mkdir(parents=True, exist_ok=True)
    indice_path = a.out / "fuentes.json"
    previas = json.loads(indice_path.read_text(encoding="utf-8")) if indice_path.exists() else []
    por_origen = {f["origen"]: f for f in previas}
    sig = max([int(f["id"][1:]) for f in previas] or [0]) + 1

    for arch in archivos:
        origen = str(arch)
        if origen in por_origen:
            fid = por_origen[origen]["id"]
        else:
            fid = f"f{sig}"
            sig += 1
        ext = arch.suffix.lower()
        marca = "p"
        if ext == ".pdf":
            partes = pdf_paginas(arch)
        elif ext == ".pptx":
            partes, marca = pptx_diapos(arch), "s"
        elif ext == ".docx":
            partes = docx_texto(arch)
        elif ext in (".html", ".htm"):
            partes = html_texto(arch)
        else:
            partes = [arch.read_text(encoding="utf-8", errors="replace")]

        revisar = [i + 1 for i, t in enumerate(partes) if len(t.strip()) < POCO_TEXTO] if len(partes) > 1 else []
        cuerpo = [f"# {arch.name}  ({fid})", ""]
        for i, t in enumerate(partes, 1):
            if len(partes) > 1:
                cuerpo.append(f"<!-- {marca}:{i} -->")
            cuerpo.append(re.sub(r"\n{3,}", "\n\n", t.strip()))
            cuerpo.append("")
        salida = a.out / f"{fid}-{re.sub(r'[^a-zA-Z0-9]+', '-', arch.stem).strip('-').lower()}.md"
        salida.write_text("\n".join(cuerpo), encoding="utf-8")
        entrada = {"id": fid, "origen": origen, "archivo": salida.name, "unidad": marca,
                   "partes": len(partes), "caracteres": sum(len(t) for t in partes),
                   "revisar_visual": revisar}
        por_origen[origen] = entrada
        aviso = f" · revisar como imagen: {marca}{revisar}" if revisar else ""
        print(f"{fid}  {arch.name} → {salida.name}  ({len(partes)} {'diapos' if marca == 's' else 'págs'}){aviso}")

    indice = sorted(por_origen.values(), key=lambda f: int(f["id"][1:]))
    indice_path.write_text(json.dumps(indice, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
