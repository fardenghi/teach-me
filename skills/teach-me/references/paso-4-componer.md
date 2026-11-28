# Paso 4 — Voz y composición

Por cada reel, en este orden: voz → esqueleto → fórmulas → escenas → check. Los scripts hacen lo mecánico (tiempos, subtítulos, chip de serie, montaje de escenas); vos hacés las escenas.

## 1. Voz

```bash
python3 <skill-dir>/scripts/voz.py <reel-dir>/guion.json --out <reel-dir>/composition/assets/voz [--voz ef_dora] [--velocidad 1.0]
# con ElevenLabs:
python3 <skill-dir>/scripts/voz.py <reel-dir>/guion.json --out <reel-dir>/composition/assets/voz --motor elevenlabs --voz "<nombre-o-id>"
```

- Sintetiza **cada frase por separado** con Kokoro (`hyperframes tts`) o ElevenLabs, recorta el silencio, las une con pausas fijas (0.22 s entre frases, 0.5 s entre escenas) y normaliza a −16 LUFS.
- Escribe `voz.wav`, `tiempos.json` (inicio y fin exactos de cada escena y frase) y `subtitulos.json` (grupos de 2–4 palabras).
- Cachea por frase: si cambiás una frase del guion, solo se regenera esa.
- Kokoro, voces en español: `ef_dora` (femenina), `em_alex`, `em_santa` (masculinas).
- ElevenLabs: cualquier voz de la cuenta (nombre o `voice_id`), modelo `eleven_multilingual_v2` por defecto (`--modelo` para otro). A cada frase le pasa la anterior y la siguiente como contexto, así la entonación queda continua aunque se generen por separado, y usa una semilla fija. Antes de sintetizar imprime cuántos caracteres va a gastar (lo que está en caché no se vuelve a pedir). Cambiar una frase regenera también sus dos vecinas, porque su contexto cambió.
- Usá el mismo motor y la misma voz en toda la serie (`estilo.md`). `motor`, `voz` y `modelo` también se pueden fijar en el `guion.json`.
- Si el reel supera los 95 s, partilo en el plan (paso 2): no aceleres la voz por encima de 1.15.

## 2. Esqueleto

```bash
python3 <skill-dir>/scripts/armar_reel.py <reel-dir> --estilo teach-me-output/<materia>/estilo.json [--musica pista.mp3]
```

`estilo.json` son los tokens de `estilo.md` (fondo, tinta, atenuado, acento, error, ok, panel, fuentes, subtítulos, chip). Genera en `composition/`:

| Archivo | Quién lo escribe |
|---|---|
| `index.html` | el script, siempre (no editar): una escena por escena del guion con su `data-start`/`data-duration`, pista de voz, música, y `window.TEACHME_T` con los tiempos de cada frase |
| `compositions/chip.html`, `compositions/subtitulos.html` | el script, siempre |
| `compositions/fondo.html` | borrador del script, una vez; después es tuyo (fondo persistente: textura de pizarrón, grilla, etc.) |
| `compositions/esc-<id>.html` | borrador del script, una vez; **acá va el trabajo**: reemplazalo por la escena real |

Si regenerás la voz, volvé a correr `armar_reel.py`: actualiza tiempos y subtítulos sin tocar tus escenas, y como las escenas leen sus tiempos de `window.TEACHME_T`, se re-sincronizan solas.

## 3. Fórmulas

```bash
node <skill-dir>/scripts/formulas.mjs <reel-dir>/composition <reel-dir>/guion.json
```

Prerenderiza a HTML con KaTeX los campos `formulas` del guion (sin red ni JS en el render) y copia CSS y fuentes a `assets/katex/`. En la escena: `<link rel="stylesheet" href="assets/katex/katex.min.css" />` dentro del `<template>` y el HTML de `assets/katex/formulas.json` pegado en el elemento. Para resaltar una parte cuando la voz la nombra, envolvela en el LaTeX con `\htmlId{nombre}{...}` y animá `#nombre`.

## 4. Escenas

Cada `esc-<id>.html` sigue el contrato de Hyperframes (`<template>`, `#root`, un timeline pausado registrado como `window.__timelines["esc-<id>"]`). El patrón que funciona:

```html
<template>
  <link rel="stylesheet" href="assets/katex/katex.min.css" />  <!-- solo si usa fórmulas -->
  <style>
    #root { position: absolute; inset: 0; --fondo:#14171C; --tinta:#F2EFE6; /* …tokens de estilo… */ }
    #esc-rango-st { position: absolute; inset: 0; }
    /* posiciones absolutas dentro de la zona de contenido */
  </style>
  <div id="root" data-composition-id="esc-rango" data-width="1080" data-height="1920">
    <div id="esc-rango-st">
      <!-- elementos SIN class="clip": la escena entera ya está acotada por su host -->
    </div>
  </div>
  <script>
    const T = window.TEACHME_T["esc-rango"];                       // { f1, f1_fin, f2, f2_fin, …, dur }
    const at = (k, p) => T[k] + p * (T[k + "_fin"] - T[k]);     // punto p (0–1) dentro de la frase k
    const tl = gsap.timeline({ paused: true });
    tl.fromTo("#esc-rango-nodo", { opacity: 0, filter: "blur(8px)" },
      { opacity: 1, filter: "blur(0px)", duration: 0.22, ease: "power4.out" }, T.f1);
    tl.fromTo("#rmax", { color: "#F2EFE6" }, { color: "#FFC94A", duration: 0.2 }, at("f1", 0.8)); // cuando dice "dos t menos una"
    tl.to("#esc-rango-st", { opacity: 0, filter: "blur(8px)", duration: 0.16, ease: "power2.in" }, T.dur - 0.2); // salida
    window.__timelines["esc-rango"] = tl;
  </script>
</template>
```

Reglas aprendidas:

- **Sincronía con la voz:** cada elemento entra en `T.fN` (inicio de la frase que lo nombra) o en `at("fN", p)`, la fracción de la frase donde aparece la palabra (las palabras se reparten de forma pareja; estimá `p` por la posición de la palabra en la frase).
- **Frame 0 = miniatura:** la primera escena tiene el gancho ya visible en t = 0 (`tl.set(..., { opacity: 1 }, 0)` o sin animación de entrada). `check` avisa `first_frame_empty`.
- **Estados iniciales ocultos por CSS** (`opacity: 0` en la hoja de estilo), no con `tl.set` en 0 (`gsap_timeline_set_initial_hide`).
- **Ids únicos en toda la página:** prefijá todo con el id de la escena; no uses el id de la escena para un elemento interno (ya lo usa el host).
- **Colores en GSAP como hex**, no `var(--x)` (lint `gsap_undefined_css_variable`). En CSS, definí los tokens en `#root` de cada escena.
- **Zona segura:** contenido entre y 360 y 1080; x de 120 a 888, y debajo de y 840 hasta x 780 (TikTok). Lo que esté abajo de 840 y centrado en 768 px de ancho se pasa del borde derecho: usá 660 px de ancho ahí.
- **Tiempo de lectura:** cada texto queda en pantalla 0.5 s + 0.3 s por palabra antes de que la escena termine (`line_unread`). Si no da, revelalo antes.
- **Salida:** todas las escenas menos la última salen con un blur-out de 0.16 s que termina 0.04 s antes del corte, así el corte entre escenas no salta.
- **Objetos recurrentes** (nodos, tablas, grafos) se dibujan igual en todos los reels: copiá su CSS de `estilo.md`.
- Usá los bloques del registry cuando existan (`npx hyperframes catalog --tag transition --json`, `--query code`), escalados a 1080 de ancho.

## 5. Check y revisión

```bash
cd <reel-dir>/composition
npx hyperframes check --json        # gate: cero errores
npx hyperframes snapshot --at <un tiempo en el medio de cada escena>
```

Mirá el contact sheet: textos que se pisan, cosas fuera de zona, fórmulas cortadas, una escena que muestra algo distinto de lo que dice la voz en ese momento. Los avisos `composition_file_too_large` y `timeline_track_too_dense` en `subtitulos.html` son esperables (un elemento por grupo de palabras) y se pueden ignorar.

## Brief (`brief.md`)

Si delegás la composición a un subagente, escribile `<reel-dir>/brief.md` con: rutas (guion, tiempos, estilo, composición), la dirección visual de cada escena copiada del guion, los objetos recurrentes de `estilo.md`, las reglas de este archivo y el gate. El subagente no inventa contenido: todo texto en pantalla sale de `en_pantalla` o del material.
