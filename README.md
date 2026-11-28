# /reelify-class

Le pasás el material de una materia (apuntes, PDFs, diapositivas) y los temas que querés. Te devuelve, **por cada tema, una serie de reels verticales** que lo explican completo: con animaciones, voz en off en español y subtítulos.

```
/reelify-class "Árboles B" "Hashing" material=./apuntes
```

No hace un resumen: arma un mapa de **todos** los conceptos del material, cada uno bajado a afirmaciones atómicas, y un control de cobertura no deja avanzar si algún detalle no quedó explicado en algún reel. Si un tema usa conceptos de otro, el reel hace un puente explícito y la serie respeta el orden de los prerrequisitos.

Es una [Agent Skill](https://agentskills.io) que separa el trabajo en dos: **/reelify-class decide qué se enseña y cómo** (mapa de conceptos, plan de la serie, guiones, dirección visual) y **[Hyperframes](https://hyperframes.heygen.com/) construye y renderiza** el video.

## Cómo funciona

| Paso | Qué hace | Gate |
|---|---|---|
| 1. Material | Extrae el texto con marcas de página y arma `conceptos.json`: temas, conceptos, detalles atómicos con su fuente, y relaciones `requiere` (también entre temas) | `cobertura.py --solo-mapa` |
| 2. Serie | Divide cada tema en reels de 45–90 s, uno por pregunta, ordenados por prerrequisitos y con puentes a otros temas | `cobertura.py --tema`: ningún detalle sin asignar |
| 3. Guiones | Escenas con dirección visual y frases de voz; cada frase declara qué detalle explica | `cobertura.py --guiones` + revisión de la tabla material ↔ guion |
| 4. Composición | Voz frase por frase con tiempos exactos (Kokoro), esqueleto Hyperframes, fórmulas con KaTeX, una escena por escena del guion | `hyperframes check` |
| 5. Entrega | Render 1080×1920, verificación de duración/audio/frame 0, índice del tema | todos los `reel.mp4` |

Salida:

```
reelify-output/<materia>/
  conceptos.json            mapa de toda la materia (crece tema a tema)
  estilo.md  estilo.json    identidad visual de la serie
  temas/<tema>/
    serie.md  cobertura.md  indice.md
    reels/01-<slug>/reel.mp4
    reels/02-<slug>/reel.mp4
    …
```

## Instalación

Requisitos: Node 22+, FFmpeg, Python 3.10+ y [uv](https://docs.astral.sh/uv/) (o pipx).

**1. El plugin** (las instrucciones para el agente), en Claude Code:

```
/plugin marketplace add fardenghi/teach-me
/plugin install reelify-class@reelify-class
```

En Codex: `codex plugin marketplace add fardenghi/teach-me`.

**2. La CLI `reelify`** (las herramientas que usa el plugin: extraer texto, cobertura, voz, armado del reel, fórmulas). Si no la instalás, el agente te la ofrece la primera vez:

```bash
uv tool install "reelify[material] @ git+https://github.com/fardenghi/teach-me@67df583ef7a43f9d4400dfcc0ebb77bfe02b1c17#subdirectory=cli"
```

**3. Hyperframes y la voz:**

```bash
npx hyperframes skills          # skills de Hyperframes para tu agente
npx hyperframes doctor          # chequea Chrome, FFmpeg y TTS
pip install kokoro-onnx soundfile   # voz local con Kokoro (por defecto, gratis)
```

**Voz con ElevenLabs** (opcional, más natural, paga por caracteres): cargá la key en tu terminal antes de abrir Claude Code, nunca en el chat:

```bash
export ELEVENLABS_API_KEY=YOUR_API_KEY
reelify elevenlabs --listar-voces        # elegí una voz
```

y pedí los reels con `--motor elevenlabs --voz "<nombre>"`.

## Estructura del repo

```
.claude-plugin/marketplace.json   marketplace (apunta a ./plugin)
plugin/                           el plugin: solo Markdown, JSON y el ícono
  .claude-plugin/plugin.json      manifiesto
  skills/reelify-class/           SKILL.md y references/
cli/                              la CLI reelify (Python), se instala aparte
examples/                         ejemplo con un reel renderizado
tests/                            tests de la CLI
```

## Uso

```
/reelify-class "Normalización"                          # un tema, material del directorio actual
/reelify-class "Árboles B" "Hashing" material=./apuntes  # varios temas
/reelify-class todos los temas --voz em_alex             # voz masculina de Kokoro
/reelify-class "Hashing" --motor elevenlabs --voz "Valentina"   # voz de ElevenLabs
/reelify-class "Hashing" --solo-plan                     # ver el plan antes de renderizar
/reelify-class "Hashing" --reel 3                        # rehacer un reel
```

| Opción | Valores | Por defecto |
|---|---|---|
| `--motor` | `kokoro`, `elevenlabs` | `kokoro` |
| `--voz` | Kokoro: `ef_dora`, `em_alex`, `em_santa` · ElevenLabs: nombre o `voice_id` | `ef_dora` |
| `--modelo` | modelo de ElevenLabs | `eleven_multilingual_v2` |
| `--velocidad` | 0.8–1.3 | 1.0 |
| `--musica <archivo>` | cama musical propia | sin música |
| `--estilo "<dirección>"` | "pizarrón", "minimalista claro", "cuaderno"… | según la materia |
| `--duracion` | segundos por reel, 45–90 | 60–80 |
| `--solo-plan` | frena antes de componer | — |
| `--reel N` | rehace un reel | — |

Correr de nuevo sobre la misma materia reusa el mapa y el estilo: los temas nuevos pueden hacer puentes a los ya hechos.

## Ejemplo

[`examples/arboles-b/`](examples/arboles-b/): un apunte corto de árboles B convertido en una serie de 5 reels (mapa de 27 detalles, plan, 5 guiones, reporte de cobertura) y el reel 2 renderizado: [`reel.mp4`](examples/arboles-b/reelify-output/estructuras-de-datos/temas/arboles-b/reels/02-claves-por-nodo/reel.mp4).

## CLI `reelify`

Vive en [`cli/`](cli/) y solo usa la biblioteca estándar de Python (más extras opcionales):

- `reelify material`: PDF/PPTX/DOCX/MD/HTML a texto con marcas de página; marca las páginas que hay que mirar como imagen (`pdftotext` o el extra `[material]`).
- `reelify cobertura`: valida el mapa, el plan y los guiones; escribe `cobertura.md`.
- `reelify voz`: voz frase por frase (Kokoro vía `hyperframes tts`, o ElevenLabs), tiempos exactos, subtítulos y normalización a −16 LUFS.
- `reelify armar`: proyecto Hyperframes del reel (escenas en su tiempo, voz, subtítulos con la palabra activa resaltada, chip "Tema · n/N"). Copia GSAP al proyecto (instalado con npm en `~/.cache/reelify`), así el render no depende de un CDN.
- `reelify formulas`: LaTeX a HTML con KaTeX (Node; se instala solo en `~/.cache/reelify`).
- `reelify elevenlabs`: lista voces de tu cuenta y genera pruebas.

Tests: `python3 -m pytest tests -q`.

## Licencia

MIT. Voz: Kokoro-82M (Apache 2.0), vía Hyperframes, o ElevenLabs (según los términos de tu cuenta). Fórmulas: KaTeX (MIT). Animación: GSAP (licencia estándar de GSAP, se instala desde npm al usarse).
