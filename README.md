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

Requisitos: Node 22+, FFmpeg, Python 3.10+, y un motor de voz.

```bash
npx hyperframes skills          # instala las skills de Hyperframes para tu agente
npx hyperframes doctor          # chequea Chrome, FFmpeg y TTS
```

**Voz con Kokoro** (por defecto, local y gratis): `pip install kokoro-onnx soundfile`.

El plugin, en Claude Code:

```
/plugin marketplace add fardenghi/teach-me
/plugin install reelify-class@reelify-class
```

En Codex: `codex plugin marketplace add fardenghi/teach-me`.

**Voz con ElevenLabs** (opcional, más natural, paga por caracteres): al instalar el plugin, Claude Code pide la opción **ElevenLabs API key**. Se guarda en el almacén seguro del sistema, no en archivos. Para cargarla o cambiarla después: `/plugin` → `reelify-class` → configurar, y abrí una sesión nueva. Después pedile al agente que liste las voces de tu cuenta y usá una con `--motor elevenlabs --voz "<nombre>"`.

Sin el plugin (copiando la skill a mano), la key se pasa como variable de entorno: `export REELIFY_ELEVENLABS_API_KEY=YOUR_API_KEY`.

## Estructura del repo

```
.claude-plugin/marketplace.json   marketplace (apunta a ./plugin)
plugin/                           el plugin: lo único que se instala
  .claude-plugin/plugin.json      manifiesto, ícono y opción de la API key
  hooks/hooks.json                expone la API key a la sesión
  skills/reelify-class/           SKILL.md, references/, scripts/
examples/                         ejemplo con un reel renderizado (no se instala)
tests/                            tests de los scripts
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

## Scripts

Todos en `plugin/skills/reelify-class/scripts/`, sin dependencias fuera de la biblioteca estándar salvo las indicadas:

- `extraer_material.py`: PDF/PPTX/DOCX/MD/HTML a texto con marcas de página; marca las páginas que hay que mirar como imagen (`pdftotext` o `pypdf`, `python-pptx`, `python-docx`).
- `cobertura.py`: valida el mapa, el plan y los guiones; escribe `cobertura.md`.
- `voz.py`: voz frase por frase (Kokoro vía `hyperframes tts`, o ElevenLabs), tiempos exactos, subtítulos y normalización a −16 LUFS.
- `tts_elevenlabs.py`: cliente de ElevenLabs (carga de la API key, voces, contexto entre frases, reintentos); también lista voces y hace pruebas.
- `armar_reel.py`: proyecto Hyperframes del reel (escenas en su tiempo, voz, subtítulos con la palabra activa resaltada, chip "Tema · n/N"). Copia GSAP al proyecto (instalado con npm en `~/.cache/reelify-class`), así el render no depende de un CDN.
- `formulas.mjs`: LaTeX a HTML con KaTeX (se instala solo en `~/.cache/reelify-class`).

Tests: `python3 -m pytest tests -q`.

## Licencia

MIT. Voz: Kokoro-82M (Apache 2.0), vía Hyperframes, o ElevenLabs (según los términos de tu cuenta). Fórmulas: KaTeX (MIT). Animación: GSAP (licencia estándar de GSAP, se instala desde npm al usarse).
