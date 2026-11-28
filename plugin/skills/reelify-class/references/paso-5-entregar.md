# Paso 5 — Render y entrega

## Render

```bash
cd <reel-dir>/composition
npx hyperframes render --output ../reel.mp4
```

- Render local. Nada de render en la nube ni publicación sin un pedido explícito del usuario.
- Velocidad: con `chrome-headless-shell` Hyperframes captura por BeginFrame (≈ tiempo real en una máquina común). Con Chrome normal cae a capturas de pantalla, varias veces más lento. Si `render` avisa "BeginFrame did not run", corré `npx hyperframes browser ensure`, o apuntá `HYPERFRAMES_BROWSER_PATH` a un `chrome-headless-shell` instalado (por ejemplo, el de Playwright).
- En máquinas con menos de 8 GB, Hyperframes usa un perfil de poca memoria (1 worker). Con memoria de sobra, `--no-low-memory-mode` acelera.
- Varios reels: renderizalos en secuencia (cada render ya usa varios núcleos), o de a dos si sobra CPU.

## Verificación de cada reel

```bash
ffprobe -v error -show_entries format=duration:stream=codec_type,width,height,nb_frames -of compact reel.mp4
ffmpeg -nostats -i reel.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E " I:|Peak:"
```

- 1080×1920, duración = `duracion_total` de `tiempos.json` (±0.2 s), frames = duración × 30.
- Hay pista de audio y la loudness integrada está entre −18 y −13 LUFS.
- Un frame en el medio de una escena muestra lo que el guion dice para ese momento (comparalo con `tiempos.json`).
- Póster: `ffmpeg -i reel.mp4 -frames:v 1 reel.jpg`. El frame 0 ya es el gancho (lo exige el paso 4), así que la miniatura sale bien sin tocar el video.

La loudness y la sincronía se midieron, no se escucharon: decíselo al usuario.

## `indice.md` del tema

```markdown
# Árboles B — 5 reels · 5 min 20 s

| # | Reel | Duración | Cubre |
|---|---|---|---|
| 1 | ¿Por qué existen los árboles B? | 1:04 | motivación (6 detalles) · puente: altura de un BST |
| 2 | ¿Cuántas claves entran en un nodo? | 0:52 | grado mínimo, rango de claves, raíz, nodo lleno |
...

Cobertura: 24/24 detalles del material (ver cobertura.md).
```

## Avisarle al usuario

- Dónde están los reels (`reelify-output/<materia>/temas/<tema>/reels/*/reel.mp4`) y el `indice.md`.
- Cuántos reels por tema y la duración total.
- Lo que te pareció erróneo o ambiguo en el material (de `serie.md`).
- Ofrecé: rehacer un reel (`/reelify-class "<tema>" --reel N`), cambiar voz o estilo, o seguir con el próximo tema (el mapa de conceptos ya queda armado para hacer puentes).

Si tenés una herramienta para mandar archivos, mandá el primer reel apenas esté, antes de renderizar el resto, para que el usuario pueda corregir el estilo temprano.
