# Estilo de la serie

Se define **una vez por materia**, en `teach-me-output/<materia>/estilo.md`, antes de componer el primer reel. Todos los reels de todos los temas lo usan, así la materia se ve como una serie. Si el usuario pasa `--estilo`, esa dirección manda; si no, elegí una que le quede a la materia (una materia de matemática puede ir a pizarrón oscuro con tiza; una de bases de datos, a algo más limpio tipo diagrama técnico).

## Qué fija `estilo.md`

```markdown
# Estilo — Estructuras de Datos

## Dirección
Pizarrón oscuro, trazos de tiza limpios, acentos en amarillo. Serio pero cercano.

## Paleta
- Fondo: #14171C
- Tinta principal: #F2EFE6
- Tinta secundaria / atenuado: #8A8F98
- Acento (lo que se mira ahora): #FFC94A
- Error / no cumple: #FF6B6B
- Correcto / cumple: #6BD49A

## Tipografía (bundled en Hyperframes)
- Títulos: Outfit 700/900
- Texto y etiquetas: Inter 400/700
- Código y variables: JetBrains Mono

## Tamaños (1080×1920)
- Título de escena: 72–96 px
- Etiquetas: 40–48 px
- Texto mínimo legible: 32 px
- Fórmulas display: 64–80 px

## Estructura fija de cada reel
- Chip superior: "<Tema> · n/N" (y = 300, centrado, 32 px, tinta secundaria), visible todo el reel.
- Gancho: la pregunta del reel en grande desde el frame 0.
- Cierre: la idea en una línea + "Próximo: …" (o "Fin del tema" en el último).

## Voz
- kokoro · ef_dora · velocidad 1.0
  (o: elevenlabs · "<nombre de la voz>" · eleven_multilingual_v2 · velocidad 1.0)

## Música
- ninguna  |  <archivo> a 0.12 debajo de la voz

## Subtítulos
- Grupos de 3–4 palabras, Inter 700, 52 px, tinta principal sobre una banda semitransparente, abajo de la zona de contenido (borde inferior en y ≤ 1248).

## Pronunciación
- "árbol B" → "árbol be"
```

## `estilo.json`

Los tokens de arriba, para los scripts (`armar_reel.py` los usa en el chip, los subtítulos y los borradores de escena):

```json
{
  "fondo": "#14171C", "tinta": "#F2EFE6", "atenuado": "#8A8F98", "acento": "#FFC94A",
  "error": "#FF6B6B", "ok": "#6BD49A", "panel": "#1E232B",
  "fuente_titulos": "Outfit", "fuente_texto": "Inter", "fuente_mono": "JetBrains Mono",
  "subtitulos": { "tam": 50, "y_base": 1236, "banda": true },
  "chip": { "y": 296, "tam": 30 },
  "musica_volumen": 0.12
}
```

Fuentes: solo las que Hyperframes trae (Inter, Outfit, Montserrat, Poppins, Nunito, Roboto, Open Sans, Lato, Oswald, Playfair Display, EB Garamond, JetBrains Mono, IBM Plex Mono, Space Mono, Source Code Pro, …); cualquier otra necesita `@font-face` a un archivo en `assets/fonts/`.

## Zonas en 1080×1920

Las apps (Reels, TikTok, Shorts) tapan arriba, abajo y el costado derecho. Todo lo que se lee va dentro de la zona que controla `npx hyperframes check` (`outside_safe_zone`): de y = 288 a y = 1248, de x = 120 a x = 888 (más angosto, hasta x = 780, debajo de y = 840).

Reparto recomendado:

| Banda | y | Uso |
|---|---|---|
| Chip de serie | 288–340 | "Tema · n/N" |
| Contenido | 360–1080 | diagrama, fórmula, título de escena |
| Subtítulos | 1090–1248 | grupos de palabras |
| Fuera de zona | 0–288, 1248–1920 | solo fondo y textura |

Debajo de y = 840, lo que esté centrado en 768 px de ancho se pasa del borde derecho de TikTok: ahí usá 660 px (x 120–780). Los subtítulos ya vienen así.

Es un área chica: diagramas simples y grandes, pocos elementos a la vez. Si algo no entra, mostrá menos, no lo achiques por debajo de 32 px.

## Consistencia

- Mismos colores con el mismo significado en todos los reels.
- Mismas transiciones de apertura y cierre.
- Los objetos recurrentes de la materia (un nodo, una tabla, un grafo) se dibujan siempre igual: definilos en `estilo.md` la primera vez que aparecen ("Nodo de árbol: rectángulo redondeado 12 px, borde 3 px tinta, claves en JetBrains Mono 40 px separadas por divisores").
