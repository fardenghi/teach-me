"""Arma el esqueleto Hyperframes de un reel a partir del guion y los tiempos de la voz.

Genera (y regenera en cada corrida) lo que es mecánico:

  composition/assets/vendor/gsap.min.js GSAP local (npm, cacheado en ~/.cache/reelify-class)
  composition/index.html                1080×1920, una escena por escena del guion,
                                        cada una con su inicio y duración exactos;
                                        pista de voz; música opcional; tiempos de
                                        cada frase en window.REELIFY_T
  composition/compositions/chip.html    "<Tema> · n/N" arriba, todo el reel
  composition/compositions/subtitulos.html  subtítulos quemados, palabra activa resaltada

y crea UNA SOLA VEZ (nunca pisa) los archivos donde va el trabajo creativo:

  composition/compositions/<escena>.html  borrador de cada escena, con la dirección
                                          visual y las frases como comentario
  composition/compositions/fondo.html     fondo persistente de todo el reel

Las escenas leen los tiempos de sus frases desde window.REELIFY_T["<escena>"]
(segundos desde el inicio de la escena), así que si se regenera la voz basta con
volver a correr este script: las animaciones se re-sincronizan solas.

Uso:
  python3 armar_reel.py <reel-dir> --estilo reelify-output/<materia>/estilo.json [--musica pista.mp3]

<reel-dir> contiene guion.json y composition/assets/voz/{voz.wav,tiempos.json,subtitulos.json}
(generados por voz.py). El título del tema sale de ../../serie.json.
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

GSAP_VERSION = "3.15.0"
GSAP_LOCAL = "assets/vendor/gsap.min.js"  # copia local: el render no depende de ningún CDN
CACHE = Path.home() / ".cache" / "reelify-class"
W, H = 1080, 1920
ESTILO_DEFECTO = {
    "fondo": "#14171C", "tinta": "#F2EFE6", "atenuado": "#8A8F98", "acento": "#FFC94A",
    "error": "#FF6B6B", "ok": "#6BD49A", "panel": "#1E232B",
    "fuente_titulos": "Outfit", "fuente_texto": "Inter", "fuente_mono": "JetBrains Mono",
    "subtitulos": {"tam": 50, "y_base": 1236, "banda": True},
    "chip": {"y": 296, "tam": 30},
    "musica_volumen": 0.12,
}


def sid(escena_id: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", escena_id.lower()).strip("-")
    return "esc-" + (s or "x")


def esc(t: str) -> str:
    return html.escape(t, quote=True)


def asegurar_gsap(comp: Path, origen: Path | None = None) -> None:
    """Copia gsap.min.js a composition/assets/vendor/. Lo instala con npm en la caché la primera vez."""
    destino = comp / GSAP_LOCAL
    if destino.exists():
        return
    if origen is None:
        origen = CACHE / "node_modules" / "gsap" / "dist" / "gsap.min.js"
        if not origen.exists():
            if not shutil.which("npm"):
                raise SystemExit("Hace falta npm para instalar GSAP (o pasá --gsap <ruta a gsap.min.js>)")
            print(f"Instalando gsap@{GSAP_VERSION} en {CACHE} (una sola vez)…", file=sys.stderr)
            CACHE.mkdir(parents=True, exist_ok=True)
            r = subprocess.run(["npm", "install", "--silent", "--no-audit", "--no-fund", "--prefix", str(CACHE),
                                f"gsap@{GSAP_VERSION}"], capture_output=True, text=True)
            if r.returncode != 0 or not origen.exists():
                sys.stderr.write(r.stdout + r.stderr)
                raise SystemExit("No se pudo instalar GSAP con npm (o pasá --gsap <ruta a gsap.min.js>)")
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(origen, destino)


def css_vars(e: dict) -> str:
    return (f"--fondo:{e['fondo']};--tinta:{e['tinta']};--atenuado:{e['atenuado']};--acento:{e['acento']};"
            f"--error:{e['error']};--ok:{e['ok']};--panel:{e['panel']};"
            f"--f-titulos:'{e['fuente_titulos']}';--f-texto:'{e['fuente_texto']}';--f-mono:'{e['fuente_mono']}';")


def index_html(g, t, e, escenas, musica: str | None) -> str:
    total = t["duracion_total"]
    cues = {}
    for es in t["escenas"]:
        d = {}
        for i, f in enumerate(es["frases"], 1):
            d[f"f{i}"] = round(f["inicio"] - es["inicio"], 3)
            d[f"f{i}_fin"] = round(f["fin"] - es["inicio"], 3)
        d["dur"] = es["duracion"]
        cues[sid(es["id"])] = d
    hosts = []
    for es in t["escenas"]:
        s = sid(es["id"])
        hosts.append(
            f'      <div id="{s}" data-composition-id="{s}" data-composition-src="compositions/{s}.html"\n'
            f'        data-start="{es["inicio"]}" data-duration="{es["duracion"]}" data-track-index="1"\n'
            f'        data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index:2"></div>'
        )
    mus = ""
    if musica:
        mus = (f'\n      <audio id="musica" src="assets/{musica}" data-start="0" data-duration="{total}" '
               f'data-track-index="6" data-volume="{e["musica_volumen"]}" data-fade-in="0.4" data-fade-out="1.5"></audio>')
    return f"""<!doctype html>
<!-- GENERADO por /reelify-class (armar_reel.py). No editar a mano: se regenera con cada corrida.
     El trabajo creativo va en compositions/<escena>.html y compositions/fondo.html. -->
<html lang="es">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <title>{esc(g.get('titulo', 'reel'))}</title>
    <script>
      // Tiempos de cada frase, en segundos desde el inicio de su escena (de voz.py).
      window.REELIFY_T = {json.dumps(cues, ensure_ascii=False)};
    </script>
    <script src="{GSAP_LOCAL}"></script>
    <style>
      :root {{ {css_vars(e)} }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: var(--fondo); }}
      #root {{ position: relative; width: 100%; height: 100%; font-family: var(--f-texto); color: var(--tinta); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}"
      data-width="{W}" data-height="{H}">
      <div id="fondo" data-composition-id="fondo" data-composition-src="compositions/fondo.html"
        data-start="0" data-duration="{total}" data-track-index="0" data-track-kind="graphics"
        data-width="{W}" data-height="{H}" style="z-index:1"></div>
{chr(10).join(hosts)}
      <div id="chip" data-composition-id="chip" data-composition-src="compositions/chip.html"
        data-start="0" data-duration="{total}" data-track-index="2" data-track-kind="graphics"
        data-width="{W}" data-height="{H}" style="z-index:3"></div>
      <div id="subtitulos" data-composition-id="subtitulos" data-composition-src="compositions/subtitulos.html"
        data-start="0" data-duration="{total}" data-track-index="3" data-track-kind="captions"
        data-width="{W}" data-height="{H}" style="z-index:4"></div>
      <audio id="voz" src="assets/voz/voz.wav" data-start="0" data-duration="{total}" data-track-index="5" data-volume="1"></audio>{mus}
    </div>
    <script>
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""


def chip_html(texto: str, total: float, e: dict) -> str:
    c = e["chip"]
    return f"""<!-- GENERADO por /reelify-class (armar_reel.py) -->
<template>
  <style>
    #root {{ position: absolute; inset: 0; {css_vars(e)} }}
    #chip-caja {{ position: absolute; top: {c['y']}px; left: 0; width: 100%; display: flex; justify-content: center; }}
    #chip-texto {{
      font-family: var(--f-texto); font-weight: 700; font-size: {c['tam']}px; letter-spacing: 0.02em;
      color: var(--atenuado); padding: 10px 26px; border: 2px solid color-mix(in srgb, var(--atenuado) 45%, transparent);
      border-radius: 999px;
    }}
  </style>
  <div id="root" data-composition-id="chip" data-width="{W}" data-height="{H}">
    <div id="chip-caja"><div id="chip-texto">{esc(texto)}</div></div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.set("#chip-texto", {{ opacity: 1 }}, 0);
    window.__timelines["chip"] = tl;
  </script>
</template>
"""


def subtitulos_html(subs: list[dict], total: float, e: dict) -> str:
    s = e["subtitulos"]
    grupos, tweens = [], []
    for i, gr in enumerate(subs):
        ini = round(max(0.0, gr["inicio"] - 0.05), 3)
        fin = gr["fin"]
        # el grupo dura hasta que empieza el siguiente si están pegados (evita parpadeo)
        if i + 1 < len(subs) and subs[i + 1]["inicio"] - fin < 0.35:
            fin = subs[i + 1]["inicio"] - 0.05
        dur = round(max(0.2, fin - ini), 3)
        palabras = []
        for j, p in enumerate(gr["palabras"]):
            wid = f"sw-{i}-{j}"
            palabras.append(f'<span id="{wid}" class="sw">{esc(p["texto"])}</span>')
            tweens.append(f'tl.set("#{wid}", {{ color: "{e['acento']}" }}, {p["inicio"]});')
            tweens.append(f'tl.set("#{wid}", {{ color: "{e['tinta']}" }}, {p["fin"]});')
        grupos.append(
            f'    <div id="sg-{i}" class="sg clip" data-start="{ini}" data-duration="{dur}">'
            f'<div class="st" id="st-{i}">{" ".join(palabras)}</div></div>'
        )
        tweens.append(f'tl.fromTo("#st-{i}", {{ opacity: 0, y: 8 }}, {{ opacity: 1, y: 0, duration: 0.12, ease: "power2.out" }}, {ini});')
    banda = ("background: color-mix(in srgb, var(--fondo) 72%, transparent); padding: 10px 22px; border-radius: 14px;"
             if s.get("banda", True) else "")
    return f"""<!-- GENERADO por /reelify-class (armar_reel.py) desde assets/voz/subtitulos.json -->
<template>
  <style>
    #root {{ position: absolute; inset: 0; {css_vars(e)} }}
    .sg {{ position: absolute; left: 120px; width: 660px; bottom: {H - s['y_base']}px; display: flex; justify-content: center; }}
    .st {{
      max-width: 660px; text-align: center; font-family: var(--f-texto); font-weight: 700;
      font-size: {s['tam']}px; line-height: 1.18; color: var(--tinta); {banda}
    }}
    .sw {{ color: var(--tinta); }}
  </style>
  <div id="root" data-composition-id="subtitulos" data-width="{W}" data-height="{H}" data-layout-allow-caption-zone>
{chr(10).join(grupos)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {chr(10).join('    ' + x for x in tweens).strip()}
    window.__timelines["subtitulos"] = tl;
  </script>
</template>
"""


def fondo_html(e: dict) -> str:
    return f"""<!-- Fondo persistente de todo el reel (lo escribe el agente; armar_reel.py no lo pisa). -->
<template>
  <style>
    #root {{ position: absolute; inset: 0; {css_vars(e)} }}
    #fondo-base {{ position: absolute; inset: 0; background: var(--fondo); }}
  </style>
  <div id="root" data-composition-id="fondo" data-width="{W}" data-height="{H}" data-layout-ignore>
    <div id="fondo-base"></div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    window.__timelines["fondo"] = tl;
  </script>
</template>
"""


def escena_stub(es_guion: dict, es_t: dict, e: dict, primera: bool = False) -> str:
    s = sid(es_guion["id"])
    lineas = [f"//   f{i} {round(f['inicio'] - es_t['inicio'], 2):>6} s  {f['texto']}"
              for i, f in enumerate(es_t["frases"], 1)]
    titulo = (es_guion.get("en_pantalla") or [es_guion.get("id")])[0]
    if primera:  # el frame 0 es la miniatura: el gancho ya está en pantalla
        entrada = f'tl.set("#{s}-titulo", {{ opacity: 1 }}, 0);'
    else:
        entrada = (f'tl.fromTo("#{s}-titulo", {{ opacity: 0, filter: "blur(8px)" }}, '
                   f'{{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }}, T.f1);')
    visual = re.sub(r"\s+", " ", es_guion.get("visual", "")).replace("*/", "")
    return f"""<!-- Escena "{es_guion['id']}" — BORRADOR generado por armar_reel.py. Reemplazalo por la escena real.
     VISUAL: {esc(visual)}
     EN PANTALLA: {esc(' | '.join(es_guion.get('en_pantalla') or []))}
-->
<template>
  <style>
    #root {{ position: absolute; inset: 0; {css_vars(e)} font-family: var(--f-texto); color: var(--tinta); }}
    /* Zona de contenido: y 360–1080, x 120–888 (ver references/estilo.md). */
    #{s}-titulo {{
      position: absolute; left: 120px; width: 768px; top: 520px; text-align: center;
      font-family: var(--f-titulos); font-weight: 800; font-size: 76px; line-height: 1.08;
    }}
  </style>
  <div id="root" data-composition-id="{s}" data-width="{W}" data-height="{H}">
    <h2 id="{s}-titulo">{esc(titulo)}</h2>
  </div>
  <script>
    // Tiempos de la voz (s desde el inicio de esta escena). Revelá cada cosa cuando la frase la nombra.
{chr(10).join('    ' + l for l in lineas)}
    const T = window.REELIFY_T["{s}"];
    const tl = gsap.timeline({{ paused: true }});
    {entrada}
    window.__timelines["{s}"] = tl;
  </script>
</template>
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reel_dir", type=Path)
    ap.add_argument("--estilo", type=Path, help="estilo.json con los tokens de la serie")
    ap.add_argument("--musica", type=Path, help="pista de música (se copia a assets/)")
    ap.add_argument("--titulo-tema", help="por defecto, 'titulo' de ../../serie.json")
    ap.add_argument("--gsap", type=Path, help="gsap.min.js local (por defecto se instala con npm en ~/.cache/reelify-class)")
    a = ap.parse_args(argv)

    rd = a.reel_dir
    g = json.loads((rd / "guion.json").read_text(encoding="utf-8"))
    comp = rd / "composition"
    vozdir = comp / "assets" / "voz"
    if not (vozdir / "tiempos.json").exists():
        raise SystemExit(f"Falta {vozdir / 'tiempos.json'}: corré primero voz.py")
    t = json.loads((vozdir / "tiempos.json").read_text(encoding="utf-8"))
    subs = json.loads((vozdir / "subtitulos.json").read_text(encoding="utf-8"))

    e = json.loads(json.dumps(ESTILO_DEFECTO))
    if a.estilo:
        user = json.loads(a.estilo.read_text(encoding="utf-8"))
        for k, v in user.items():
            if isinstance(v, dict) and isinstance(e.get(k), dict):
                e[k].update(v)
            else:
                e[k] = v

    titulo_tema = a.titulo_tema
    if not titulo_tema:
        serie = rd.parent.parent / "serie.json"
        if serie.exists():
            titulo_tema = json.loads(serie.read_text(encoding="utf-8")).get("titulo")
    titulo_tema = titulo_tema or g.get("tema", "")
    chip = f"{titulo_tema} · {g.get('reel', '?')}/{g.get('de', '?')}"

    por_id = {x["id"]: x for x in g.get("escenas", [])}
    faltan = [x["id"] for x in t["escenas"] if x["id"] not in por_id]
    if faltan:
        raise SystemExit(f"tiempos.json tiene escenas que no están en el guion: {faltan}. Regenerá la voz.")

    (comp / "compositions").mkdir(parents=True, exist_ok=True)
    musica = None
    if a.musica:
        musica = "musica" + a.musica.suffix.lower()
        shutil.copyfile(a.musica, comp / "assets" / musica)

    asegurar_gsap(comp, a.gsap)
    (comp / "index.html").write_text(index_html(g, t, e, t["escenas"], musica), encoding="utf-8")
    (comp / "compositions" / "chip.html").write_text(chip_html(chip, t["duracion_total"], e), encoding="utf-8")
    (comp / "compositions" / "subtitulos.html").write_text(subtitulos_html(subs, t["duracion_total"], e), encoding="utf-8")
    nuevos = []
    f = comp / "compositions" / "fondo.html"
    if not f.exists():
        f.write_text(fondo_html(e), encoding="utf-8")
        nuevos.append(f.name)
    for i, es in enumerate(t["escenas"]):
        f = comp / "compositions" / f"{sid(es['id'])}.html"
        if not f.exists():
            f.write_text(escena_stub(por_id[es["id"]], es, e, primera=(i == 0)), encoding="utf-8")
            nuevos.append(f.name)
    hf = comp / "hyperframes.json"
    if not hf.exists():  # lo mismo que escribe `hyperframes init`
        hf.write_text(json.dumps({
            "$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
            "registry": "https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry",
            "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
            "media": {"autoProxy": True},
            "authoringSkill": "hyperframes",
        }, indent=2), encoding="utf-8")
    meta = comp / "meta.json"
    if not meta.exists():
        nombre = f"{g.get('tema', 'reelify-class')}-{int(g.get('reel', 0)):02d}"
        meta.write_text(json.dumps({"id": nombre, "name": nombre}, indent=2), encoding="utf-8")

    print(f"{comp}/index.html · {len(t['escenas'])} escenas · {t['duracion_total']:.2f} s · chip '{chip}'")
    if nuevos:
        print("borradores nuevos (para completar): " + ", ".join(nuevos))
    return 0


if __name__ == "__main__":
    sys.exit(main())
