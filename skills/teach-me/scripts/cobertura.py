#!/usr/bin/env python3
"""Control de cobertura de /teach-me.

Valida que una serie de reels cubra TODO el contenido de un tema, sin
inventar ids y respetando el orden de prerrequisitos. Es el gate que evita
que los videos se conviertan en un resumen genérico.

Uso:
  python3 cobertura.py <materia-dir> --tema <tema-id> [--guiones] [--reporte cobertura.md]
  python3 cobertura.py <materia-dir> --solo-mapa

<materia-dir> es teach-me-output/<materia>/ y contiene:
  conceptos.json                      mapa de conceptos de toda la materia
  temas/<tema>/serie.json             plan de la serie de reels
  temas/<tema>/reels/NN-*/guion.json  guiones (con --guiones)

Sale con código 0 si no hay errores, 1 si hay errores (las advertencias no
bloquean). Solo usa la biblioteca estándar.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PALABRAS_POR_SEGUNDO = 3.1  # Kokoro en español a velocidad 1.0, con pausas: medido
DUR_MIN, DUR_MAX = 30, 95  # segundos por reel
MAX_PALABRAS_ESCENA = 40
TIPOS = {
    "definicion", "propiedad", "teorema", "demostracion", "formula",
    "algoritmo", "procedimiento", "ejemplo", "comparacion", "clasificacion",
    "dato", "causa-efecto", "codigo", "otro",
}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


class Informe:
    def __init__(self) -> None:
        self.errores: list[str] = []
        self.avisos: list[str] = []

    def error(self, msg: str) -> None:
        self.errores.append(msg)

    def aviso(self, msg: str) -> None:
        self.avisos.append(msg)


def cargar(path: Path, inf: Informe):
    if not path.exists():
        inf.error(f"No existe {path}")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        inf.error(f"{path}: JSON inválido ({e})")
        return None


# ---------------------------------------------------------------- mapa

def validar_mapa(mapa: dict, inf: Informe):
    """Devuelve (conceptos_por_id, detalles_por_id, temas_por_id)."""
    conceptos: dict[str, dict] = {}
    detalles: dict[str, dict] = {}
    temas: dict[str, dict] = {}

    for t in mapa.get("temas", []):
        tid = t.get("id")
        if not tid or not ID_RE.match(tid):
            inf.error(f"Tema con id inválido: {tid!r}")
            continue
        if tid in temas:
            inf.error(f"Tema duplicado: {tid}")
        temas[tid] = t

    fuentes = {f.get("id") for f in mapa.get("fuentes", [])}

    for c in mapa.get("conceptos", []):
        cid = c.get("id")
        if not cid or not ID_RE.match(cid):
            inf.error(f"Concepto con id inválido: {cid!r} (usar minúsculas, números y guiones)")
            continue
        if cid in conceptos:
            inf.error(f"Concepto duplicado: {cid}")
        conceptos[cid] = c
        if c.get("tema") not in temas:
            inf.error(f"{cid}: tema {c.get('tema')!r} no está en 'temas'")
        if c.get("tipo") not in TIPOS:
            inf.aviso(f"{cid}: tipo {c.get('tipo')!r} no es uno de {sorted(TIPOS)}")
        dets = c.get("detalles") or []
        if not dets:
            inf.error(f"{cid}: no tiene detalles. Cada concepto se baja a afirmaciones atómicas.")
        for d in dets:
            did = d.get("id", "")
            if not did.startswith(cid + "."):
                inf.error(f"Detalle {did!r} debe empezar con '{cid}.'")
            if did in detalles:
                inf.error(f"Detalle duplicado: {did}")
            if not (d.get("texto") or "").strip():
                inf.error(f"Detalle {did} sin texto")
            src = (d.get("fuente") or "").split("#")[0]
            if fuentes and src and src not in fuentes:
                inf.aviso(f"Detalle {did}: fuente {src!r} no declarada en 'fuentes'")
            if not d.get("fuente"):
                inf.aviso(f"Detalle {did}: sin 'fuente' (dónde está en el material)")
            detalles[did] = {**d, "concepto": cid}

    for cid, c in conceptos.items():
        for r in c.get("requiere", []) or []:
            if r not in conceptos:
                inf.error(f"{cid}: requiere {r!r}, que no existe")
            elif r == cid:
                inf.error(f"{cid}: se requiere a sí mismo")

    # ciclos en requiere
    estado: dict[str, int] = {}

    def dfs(n: str, pila: list[str]) -> None:
        estado[n] = 1
        for r in conceptos[n].get("requiere", []) or []:
            if r not in conceptos:
                continue
            if estado.get(r) == 1:
                ciclo = pila[pila.index(r):] + [r] if r in pila else [n, r]
                inf.error("Ciclo de prerrequisitos: " + " -> ".join(ciclo))
            elif estado.get(r) is None:
                dfs(r, pila + [r])
        estado[n] = 2

    for cid in conceptos:
        if estado.get(cid) is None:
            dfs(cid, [cid])

    for tid, t in temas.items():
        if not any(c.get("tema") == tid for c in conceptos.values()):
            inf.aviso(f"Tema {tid} no tiene conceptos todavía")

    return conceptos, detalles, temas


# ---------------------------------------------------------------- serie

def validar_serie(serie: dict, tema: str, conceptos, detalles, inf: Informe):
    """Devuelve dict n_reel -> set(detalles cubiertos)."""
    if serie.get("tema") != tema:
        inf.error(f"serie.json: 'tema' es {serie.get('tema')!r}, se esperaba {tema!r}")

    reels = serie.get("reels") or []
    if not reels:
        inf.error("serie.json no tiene reels")
        return {}

    del_tema = {did for did, d in detalles.items() if conceptos[d["concepto"]].get("tema") == tema}
    cubre_por_reel: dict[int, set[str]] = {}
    primera_vez: dict[str, int] = {}  # detalle -> primer reel que lo cubre
    ns = []
    for r in reels:
        n = r.get("n")
        ns.append(n)
        if not r.get("slug") or not ID_RE.match(r.get("slug", "")):
            inf.error(f"Reel {n}: slug inválido {r.get('slug')!r}")
        cubre = r.get("cubre") or []
        if not cubre:
            inf.error(f"Reel {n}: 'cubre' vacío")
        s = set()
        for did in cubre:
            if did not in detalles:
                inf.error(f"Reel {n}: cubre {did!r}, que no existe en conceptos.json")
                continue
            if did not in del_tema:
                inf.error(f"Reel {n}: {did} pertenece a otro tema; contenido de otro tema va en 'puentes'")
                continue
            s.add(did)
            primera_vez.setdefault(did, n)
        if len(s) > 14:
            inf.aviso(f"Reel {n}: cubre {len(s)} detalles; arriba de ~12 un reel de 90 s queda apurado")
        cubre_por_reel[n] = s
        for p in r.get("puentes") or []:
            if p not in conceptos:
                inf.error(f"Reel {n}: puente {p!r} no es un concepto")
    if ns != list(range(1, len(reels) + 1)):
        inf.error(f"Los reels deben numerarse 1..{len(reels)} en orden; están {ns}")

    faltan = sorted(del_tema - set(primera_vez))
    for did in faltan:
        inf.error(f"SIN CUBRIR: {did} — {detalles[did]['texto']}")

    # orden de prerrequisitos
    primer_reel_concepto: dict[str, int] = {}
    for did, n in primera_vez.items():
        cid = detalles[did]["concepto"]
        primer_reel_concepto[cid] = min(n, primer_reel_concepto.get(cid, n))

    puentes_por_reel = {r.get("n"): set(r.get("puentes") or []) for r in reels}
    for cid, n in primer_reel_concepto.items():
        for req in conceptos[cid].get("requiere", []) or []:
            if req not in conceptos:
                continue
            if conceptos[req].get("tema") == tema:
                m = primer_reel_concepto.get(req)
                if m is not None and m > n:
                    inf.error(
                        f"Orden: {cid} (reel {n}) requiere {req}, que recién aparece en el reel {m}"
                    )
            else:
                # prerrequisito de otro tema: tiene que haber un puente antes o en ese reel
                if not any(req in puentes_por_reel.get(k, set()) for k in range(1, n + 1)):
                    inf.error(
                        f"Relación entre temas: {cid} (reel {n}) requiere {req} "
                        f"(tema {conceptos[req].get('tema')}); agregalo a 'puentes' del reel {n} o anterior"
                    )
    return cubre_por_reel


# ---------------------------------------------------------------- guiones

def palabras(texto: str) -> int:
    return len(re.findall(r"\w+", texto, flags=re.UNICODE))


def validar_guiones(tema_dir: Path, serie: dict, cubre_por_reel, detalles, conceptos, inf: Informe):
    filas = []  # para el reporte: (reel, detalle, frase)
    duraciones = {}
    for r in serie.get("reels") or []:
        n = r.get("n")
        carpeta = tema_dir / "reels" / f"{n:02d}-{r.get('slug')}"
        g = cargar(carpeta / "guion.json", inf)
        if g is None:
            continue
        if g.get("reel") != n:
            inf.error(f"{carpeta.name}/guion.json: 'reel' es {g.get('reel')!r}, se esperaba {n}")
        escenas = g.get("escenas") or []
        if not escenas:
            inf.error(f"Reel {n}: guion sin escenas")
            continue
        total_pal = 0
        cubiertos: set[str] = set()
        puentes_hechos: set[str] = set()
        ids = set()
        for e in escenas:
            eid = e.get("id")
            if eid in ids:
                inf.error(f"Reel {n}: escena duplicada {eid}")
            ids.add(eid)
            if not (e.get("visual") or "").strip():
                inf.error(f"Reel {n}/{eid}: falta 'visual' (qué se anima)")
            frases = e.get("frases") or []
            if not frases:
                inf.error(f"Reel {n}/{eid}: escena sin frases")
            pal_esc = 0
            for f in frases:
                t = f.get("texto") or ""
                pal_esc += palabras(t)
                for did in f.get("cubre") or []:
                    if did not in detalles:
                        inf.error(f"Reel {n}/{eid}: frase cubre {did!r}, que no existe")
                        continue
                    cubiertos.add(did)
                    filas.append((n, did, t))
                if f.get("puente"):
                    puentes_hechos.add(f["puente"])
                if re.search(r"[=<>^∑∫√≤≥≠±→]|O\(", t):
                    inf.aviso(
                        f"Reel {n}/{eid}: la frase tiene símbolos que la voz lee mal; "
                        f"escribí la versión hablada en 'texto' y la simbólica en 'en_pantalla': {t[:60]!r}"
                    )
            if pal_esc > MAX_PALABRAS_ESCENA:
                inf.aviso(f"Reel {n}/{eid}: {pal_esc} palabras; partila en dos escenas (máx ~{MAX_PALABRAS_ESCENA})")
            total_pal += pal_esc
        esperado = cubre_por_reel.get(n, set())
        for did in sorted(esperado - cubiertos):
            inf.error(f"Reel {n}: el guion no explica {did} — {detalles[did]['texto']}")
        for did in sorted(cubiertos - esperado):
            if did in detalles and conceptos[detalles[did]["concepto"]].get("tema") == serie.get("tema"):
                inf.aviso(f"Reel {n}: el guion cubre {did}, que la serie asigna a otro reel (repaso está bien)")
        for p in r.get("puentes") or []:
            if p not in puentes_hechos:
                inf.error(f"Reel {n}: falta la frase puente hacia {p} (frase con \"puente\": \"{p}\")")
        dur = total_pal / PALABRAS_POR_SEGUNDO
        duraciones[n] = dur
        if dur < DUR_MIN:
            inf.aviso(f"Reel {n}: ~{dur:.0f} s de voz; corto para un reel ({DUR_MIN}-{DUR_MAX} s)")
        if dur > DUR_MAX:
            inf.error(f"Reel {n}: ~{dur:.0f} s de voz ({total_pal} palabras); máximo {DUR_MAX} s. Partí el reel.")
    return filas, duraciones


# ---------------------------------------------------------------- reporte

def escribir_reporte(path: Path, tema: str, serie, detalles, conceptos, cubre_por_reel, filas, duraciones, inf):
    lin = [f"# Cobertura — {tema}", ""]
    del_tema = [d for d, x in detalles.items() if conceptos[x["concepto"]].get("tema") == tema]
    cubiertos = set().union(*cubre_por_reel.values()) if cubre_por_reel else set()
    lin.append(f"- Detalles del tema: **{len(del_tema)}**")
    lin.append(f"- Asignados a algún reel: **{len(cubiertos & set(del_tema))}**")
    if duraciones:
        tot = sum(duraciones.values())
        lin.append(f"- Duración estimada de la serie: **{tot/60:.1f} min** en {len(duraciones)} reels")
    lin.append(f"- Errores: **{len(inf.errores)}** · Avisos: **{len(inf.avisos)}**")
    lin.append("")
    for r in serie.get("reels") or []:
        n = r["n"]
        d = f" · ~{duraciones[n]:.0f} s" if n in duraciones else ""
        lin.append(f"## Reel {n}: {r.get('titulo', r.get('slug'))}{d}")
        lin.append("")
        if r.get("puentes"):
            lin.append("Puentes: " + ", ".join(r["puentes"]))
            lin.append("")
        lin.append("| Detalle | Qué dice el material | Cómo lo dice el guion |")
        lin.append("|---|---|---|")
        frases = {}
        for (rn, did, t) in filas:
            if rn == n:
                frases.setdefault(did, []).append(t)
        for did in r.get("cubre") or []:
            mat = detalles.get(did, {}).get("texto", "¿?").replace("|", "\\|")
            gui = " / ".join(frases.get(did, [])) or ("—" if filas else "(sin guion todavía)")
            lin.append(f"| `{did}` | {mat} | {gui.replace('|', chr(92) + '|')} |")
        lin.append("")
    if inf.errores:
        lin += ["## Errores", ""] + [f"- {e}" for e in inf.errores] + [""]
    if inf.avisos:
        lin += ["## Avisos", ""] + [f"- {a}" for a in inf.avisos] + [""]
    path.write_text("\n".join(lin), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("materia_dir", type=Path)
    ap.add_argument("--tema")
    ap.add_argument("--guiones", action="store_true", help="validar también los guion.json")
    ap.add_argument("--solo-mapa", action="store_true")
    ap.add_argument("--reporte", type=Path, help="escribir reporte markdown")
    ap.add_argument("--json", action="store_true", help="salida JSON")
    a = ap.parse_args(argv)

    inf = Informe()
    mapa = cargar(a.materia_dir / "conceptos.json", inf)
    if mapa is None:
        return salir(inf, a.json)
    conceptos, detalles, temas = validar_mapa(mapa, inf)

    if a.solo_mapa or not a.tema:
        if not a.solo_mapa:
            inf.aviso("Sin --tema: solo se validó el mapa")
        return salir(inf, a.json, extra={"conceptos": len(conceptos), "detalles": len(detalles)})

    if a.tema not in temas:
        inf.error(f"El tema {a.tema!r} no está en conceptos.json (temas: {sorted(temas)})")
        return salir(inf, a.json)

    tema_dir = a.materia_dir / "temas" / a.tema
    serie = cargar(tema_dir / "serie.json", inf)
    if serie is None:
        return salir(inf, a.json)
    cubre = validar_serie(serie, a.tema, conceptos, detalles, inf)
    filas, dur = ([], {})
    if a.guiones:
        filas, dur = validar_guiones(tema_dir, serie, cubre, detalles, conceptos, inf)
    if a.reporte:
        escribir_reporte(a.reporte, a.tema, serie, detalles, conceptos, cubre, filas, dur, inf)
    return salir(inf, a.json, extra={"duracion_estimada_s": {str(k): round(v) for k, v in dur.items()}})


def salir(inf: Informe, como_json: bool, extra=None) -> int:
    if como_json:
        print(json.dumps({"ok": not inf.errores, "errores": inf.errores, "avisos": inf.avisos, **(extra or {})},
                         ensure_ascii=False, indent=2))
    else:
        for e in inf.errores:
            print(f"ERROR  {e}")
        for w in inf.avisos:
            print(f"aviso  {w}")
        if extra:
            for k, v in extra.items():
                print(f"{k}: {v}")
        print("OK" if not inf.errores else f"{len(inf.errores)} error(es)")
    return 0 if not inf.errores else 1


if __name__ == "__main__":
    sys.exit(main())
