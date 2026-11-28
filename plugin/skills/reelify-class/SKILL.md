---
name: reelify-class
description: Convierte el material de una materia (apuntes, PDFs, diapositivas) en series de reels educativos verticales, animados y narrados en español, uno o varios por tema, cubriendo TODO el contenido sin resumir y teniendo en cuenta la relación entre temas. Usala cuando digan "/reelify-class", "haceme videos de este tema", "convertí este apunte en reels", "videos para estudiar", o pidan videos educativos a partir de material de estudio.
---

# /reelify-class

Le pasás el material de una materia y los temas que querés; te devuelve, por cada tema, una serie de reels 9:16 que lo explican **completo**: cada definición, propiedad, fórmula, paso y ejemplo del material aparece en algún reel, en orden, con animaciones y voz en off.

/reelify-class separa el trabajo en dos: **/reelify-class decide qué se enseña y cómo** (mapa de conceptos, cobertura, orden, guion, dirección visual). **Hyperframes construye y renderiza** cada reel.

## Invocación

```
/reelify-class "Árboles B" "Hashing" material=./apuntes
/reelify-class todos los temas de la unidad 3 --voz em_alex
/reelify-class "Normalización" --solo-plan
/reelify-class "Hashing" --reel 3          # rehacer un reel puntual
```

| Opción | Valores | Por defecto |
|---|---|---|
| temas | nombres libres; `todos` = todos los del material | se preguntan si no hay ninguno |
| `material=` | archivos o carpetas | el directorio actual |
| `--motor` | `kokoro` (local, gratis) o `elevenlabs` (API paga, más natural) | `kokoro` |
| `--voz` | Kokoro: `ef_dora`, `em_alex`, `em_santa`. ElevenLabs: nombre o `voice_id` de una voz de la cuenta | `ef_dora` |
| `--modelo` | modelo de ElevenLabs | `eleven_multilingual_v2` |
| `--velocidad` | 0.8–1.3 | 1.0 |
| `--musica <archivo>` | un mp3/wav propio para la cama musical | sin música |
| `--estilo "<dirección>"` | dirección visual libre ("pizarrón", "minimalista oscuro", "cuaderno") | se infiere de la materia |
| `--duracion` | segundos objetivo por reel, 45–90 | 60–80 |
| `--sin-subtitulos` | flag | subtítulos activados |
| `--solo-plan` | frena después del paso 2 y muestra el plan | render completo |
| `--reel N` | rehace solo ese reel del tema | todos |

## Leyes (valen para todos los reels)

1. **Completo.** Cada detalle del material de ese tema queda en algún reel. Si no entra, se agrega un reel; nunca se recorta contenido para que entre. `reelify cobertura` es el juez.
2. **Fiel.** Toda afirmación, número, fórmula, nombre y paso sale del material. Los ejemplos, analogías y ganchos los podés inventar, y se notan como ejemplos ("supongamos…"). Si el material tiene un error evidente, no lo corrijas en silencio: anotalo en `serie.md` para el usuario.
3. **Didáctico, no resumen.** Cada reel responde una pregunta concreta y la desarrolla: intuición → definición formal → ejemplo trabajado → para qué sirve o cómo se conecta. Un reel que enumera sin explicar está mal aunque cubra los ids.
4. **Conectado.** Si un concepto usa otro (del mismo tema o de otro), el reel lo dice explícitamente: un puente breve de repaso, y el orden de la serie respeta los prerrequisitos.
5. **Mostrado, no leído.** La voz explica, la imagen muestra: un diagrama que crece a medida que se nombra cada parte, el algoritmo corriendo sobre un caso, la fórmula armándose término por término. Nada de diapositivas con viñetas ni narrador que lee el texto de pantalla. Ver [references/didactica.md](references/didactica.md).
6. **Formato reel.** 1080×1920, 30 fps, 45–90 s por reel, el gancho en el primer segundo, todo lo legible dentro de la zona segura de las apps, subtítulos quemados (mucha gente mira sin sonido).
7. **Serie coherente.** Todos los reels de una materia comparten la identidad visual (`estilo.md`), la voz y la estructura de apertura y cierre, y muestran su lugar en la serie ("Árboles B · 3/7").

## Directorio de salida

```
reelify-output/<materia>/
  material/                 texto extraído + fuentes.json
  conceptos.json            mapa de conceptos de TODA la materia (crece tema a tema)
  estilo.md  estilo.json    identidad visual de la serie (se define una vez)
  temas/<tema>/
    serie.json  serie.md    plan de la serie
    cobertura.md            reporte de cobertura (detalle del material ↔ frase del guion)
    reels/01-<slug>/
      guion.json
      brief.md              brief, si delegás la composición a un subagente
      composition/          proyecto Hyperframes del reel
      reel.mp4  reel.jpg
    indice.md               orden de los reels y qué cubre cada uno
```

`<materia>` es un slug del nombre de la materia. Si `reelify-output/<materia>/` ya existe, **reusalo**: el mapa de conceptos, el estilo y los temas ya hechos son la memoria de la serie (así un tema nuevo puede hacer puentes a los anteriores). Nunca pises un reel renderizado sin que lo pidan; para rehacer, usá `--reel N`.

Las tareas mecánicas (extraer texto, controlar cobertura, generar la voz, armar el proyecto, prerenderizar fórmulas) las hace la CLI `reelify`, que se instala aparte del plugin (ver Requisitos).

## Requisitos

Node 22+, FFmpeg, Python 3.10+, la CLI de Hyperframes (`npx hyperframes`) con sus skills, la CLI `reelify` y un motor de voz.

**CLI `reelify`.** Primero fijate si ya está: `reelify --version`. Si no está, pedile permiso al usuario para instalarla (es código que se baja de GitHub) y usá esta versión fija (un commit exacto del repo, para que no cambie sin aviso):

```bash
uv tool install "reelify[material] @ git+https://github.com/fardenghi/teach-me@67df583ef7a43f9d4400dfcc0ebb77bfe02b1c17#subdirectory=cli"
# sin uv:  pipx install "reelify[material] @ git+https://github.com/fardenghi/teach-me@67df583ef7a43f9d4400dfcc0ebb77bfe02b1c17#subdirectory=cli"
```

Si el usuario no quiere instalar nada global, cada comando se puede correr como `uvx --from "reelify[material] @ git+https://github.com/fardenghi/teach-me@67df583ef7a43f9d4400dfcc0ebb77bfe02b1c17#subdirectory=cli" reelify …`. En este archivo y en las referencias, `reelify …` significa cualquiera de las dos formas.

Motor de voz:

- **Kokoro** (por defecto, local): `pip install kokoro-onnx soundfile` (o el extra `[kokoro]` de la CLI).
- **ElevenLabs** (opcional): el usuario carga su key en su propia terminal antes de abrir la sesión (`export ELEVENLABS_API_KEY=YOUR_API_KEY`, o el archivo que indica `reelify elevenlabs --help`). Nunca le pidas la key en el chat, no la escribas en ningún archivo ni la pases como argumento; si falta, decile cómo cargarla y seguí con Kokoro si lo prefiere. `reelify elevenlabs --listar-voces` muestra las voces de su cuenta.

Antes de empezar corré `npx hyperframes doctor` y probá la voz con una frase corta (con ElevenLabs: `reelify elevenlabs --probar "…" --voz <voz>`). Si falta algo, pedí permiso antes de instalar y preferí opciones que no toquen el sistema (`uv run --with …`, `npx -y …`).

---

## Paso 1 — Material y mapa de conceptos

**Leé:** [references/paso-1-material.md](references/paso-1-material.md)

Extraé el material con `reelify material`, leelo entero (incluidas las páginas marcadas `revisar_visual`, mirándolas como imagen) y escribí o ampliá `conceptos.json`: temas, conceptos, cada concepto bajado a **detalles atómicos** con su fuente, y las relaciones `requiere` entre conceptos, también entre temas distintos.

**Gate:** `reelify cobertura reelify-output/<materia> --solo-mapa` sale sin errores, y cada tema pedido existe en el mapa. Si un tema pedido no está en el material, decíselo al usuario y no lo inventes.

## Paso 2 — Plan de la serie

**Leé:** [references/paso-2-serie.md](references/paso-2-serie.md)

Por cada tema, dividí su contenido en reels: escribí `serie.json` (qué detalles cubre cada reel y qué puentes hace a otros temas) y `serie.md` (el plan legible). Si `estilo.md` y `estilo.json` no existen todavía, definilos ahora ([references/estilo.md](references/estilo.md)).

**Gate:** `reelify cobertura <materia-dir> --tema <tema>` sin errores: ningún detalle sin asignar, ids válidos, prerrequisitos en orden, puentes declarados. Con `--solo-plan`, pará acá: mostrale al usuario `serie.md` y la cantidad de reels y la duración estimada.

## Paso 3 — Guiones

**Leé:** [references/paso-3-guion.md](references/paso-3-guion.md) y [references/didactica.md](references/didactica.md)

Escribí `guion.json` por reel: escenas con su dirección visual y frases de voz, cada frase marcando qué detalles explica. El texto se escribe para ser **hablado** por un TTS (números y símbolos en palabras); lo simbólico va en pantalla.

**Gate:** `reelify cobertura <materia-dir> --tema <tema> --guiones --reporte <tema-dir>/cobertura.md` sin errores. Después leé la tabla de `cobertura.md` fila por fila: cada frase tiene que **explicar** el detalle que dice cubrir, no solo nombrarlo. Corregí las que no.

## Paso 4 — Voz y composición

**Leé:** [references/paso-4-componer.md](references/paso-4-componer.md)
**Leé:** las skills de Hyperframes: `hyperframes` (contrato, `references/format.md`, `references/motion.md`, `references/captions.md`, `references/types/vertical.md`, `references/types/explainer.md`), `hyperframes-cli`, `hyperframes-registry` y `media-use` si hay música. /reelify-class es su propio flujo: **salteá** el paso de storylines de `hyperframes` (no leas `references/story.md`, no propongas storylines, no escribas `SPEC.md`): el guion y el brief los reemplazan. Salteá también `usage`, `history`, `feedback` y `REVIEW.md`; `check` es el gate.

Por cada reel:
1. `reelify voz`: la voz, con los tiempos exactos de cada escena y frase, y los subtítulos.
2. `reelify armar`: el proyecto Hyperframes con las escenas montadas en su tiempo, la voz, los subtítulos quemados y el chip de serie, más un borrador por escena.
3. `reelify formulas`: las fórmulas del guion, prerenderizadas con KaTeX.
4. Vos: cada escena (`compositions/esc-<id>.html`), revelando cada elemento cuando la voz lo nombra.

**Gate:** `npx hyperframes check --json` sin errores dentro de cada `composition/`, y stills revisados de cada escena.

## Paso 5 — Render y entrega

**Leé:** [references/paso-5-entregar.md](references/paso-5-entregar.md)

Renderizá cada reel a `reel.mp4`, verificá duración, audio y frame 0, escribí `indice.md` del tema y avisale al usuario.

**Gate:** todos los `reel.mp4` del tema existen, duran lo que dice `tiempos.json` (±0.2 s) y tienen voz.

---

## Cómo repartir el trabajo

Un tema típico son 4–10 reels. Los pasos 1 y 2 hacelos vos, en un solo contexto: el mapa y el plan tienen que ser coherentes. Los guiones también, de corrido, para que la serie tenga continuidad. Para componer y renderizar, si tu entorno tiene subagentes, repartí 2–3 reels por subagente y lanzalos todos a la vez; pasale a cada uno `estilo.md`, el `guion.json`, `tiempos.json`, `brief.md` y la ruta de esta skill. Si no hay subagentes, hacelos en secuencia y mostrá el primer reel terminado al usuario antes de seguir con el resto, para que pueda corregir el estilo temprano.

## Al terminar

Decile al usuario dónde quedaron los reels, cuántos son por tema, la duración total y cualquier cosa del material que te pareció errónea o ambigua. Ofrecé rehacer un reel (`--reel N`) o cambiar voz o estilo.
