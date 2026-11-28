# Didáctica visual

Cómo se muestra cada tipo de concepto. El principio general, sacado de la guía de explainers de Hyperframes: **un diagrama que crece**. Se arranca de la imagen más simple que sea verdadera y se le agrega una parte por frase, cuando la voz la nombra. Nunca un diagrama terminado que cae de golpe, nunca viñetas.

## Por tipo de concepto

| Tipo | Cómo se muestra |
|---|---|
| `definicion` | El objeto definido dibujado (un nodo, una tabla, un grafo), y el término aparece pegado a él con una línea guía. Cada condición de la definición se marca sobre el dibujo cuando se nombra. Después, un contraejemplo tachado si el material da uno. |
| `propiedad` / `teorema` | El enunciado como una línea grande con la palabra clave en color de acento; debajo, un caso concreto donde se ve que se cumple. Si hay intuición de por qué, se anima esa intuición (no la prueba completa). |
| `demostracion` | Paso por paso, cada paso una transformación del anterior (la expresión se reescribe en el lugar, los términos que cambian se resaltan). El paso clave se marca. |
| `formula` | Se arma término por término mientras se nombra cada uno; cada término se resalta y se etiqueta con su significado. Después, un cálculo con números reales del material que se resuelve en pantalla. Usá `scripts/formulas.mjs` con `\htmlId{}` para animar términos. |
| `algoritmo` | **El ejemplo trabajado.** Una entrada concreta recorre el algoritmo: el estado (arreglo, árbol, tabla, punteros) siempre visible, cada paso del algoritmo una transición de ese estado, el paso actual nombrado en un rótulo chico. El pseudocódigo, si aparece, va con la línea actual resaltada y no ocupa más de un tercio del cuadro. |
| `procedimiento` | Pasos numerados que aparecen de a uno sobre un caso concreto que se transforma; el número de paso queda fijo arriba. |
| `ejemplo` (del material) | Se resuelve completo, con los mismos números del material, sin saltear pasos. Es el corazón del reel que lo contiene. |
| `comparacion` | En vertical no hay columnas lado a lado: se apilan arriba/abajo, o se alterna (A, luego B se transforma desde A marcando lo que cambia). Una tabla comparativa se construye fila por fila. |
| `clasificacion` | Un árbol o mapa que crece rama por rama; la rama que se explica se agranda y las demás se atenúan. |
| `causa-efecto` | La cadena se arma de izquierda a derecha o de arriba a abajo, cada eslabón aparece con su frase; el efecto final se destaca. |
| `dato` | El número aterriza grande (conteo de 1.2–1.6 s y queda quieto), con su unidad y contexto en una línea. |
| `codigo` | Bloques `code-*` del registry de Hyperframes (`npx hyperframes catalog --query code --json`), escalados a vertical, con la línea que se explica resaltada. Fuente monoespaciada ≥ 30 px: si no entra, mostrá menos líneas. |

## Reglas generales

- **Un foco por momento.** Lo que la voz nombra está resaltado; lo demás, atenuado o fuera.
- **Continuidad.** Cada escena sale de la anterior cuando se puede (el nodo de la escena 2 es el mismo que se parte en la 3). Las transiciones tienen causa: algo de la pantalla se transforma, crece o se mueve hacia la escena siguiente.
- **Etiquetas sobre la cosa**, con línea guía si hace falta. Nada de leyendas aparte.
- **Texto en pantalla**: títulos de 5–8 palabras como máximo por línea, nada de párrafos. Lo que se lee, se sostiene 0.5 s + 0.3 s por palabra.
- **El color significa algo.** Un acento para "lo que estamos mirando", un segundo color para errores o casos que no cumplen, y nada más. Mantené los significados en toda la serie (`estilo.md`).
- **Números reales.** Los ejemplos usan los valores del material cuando los hay. Los ejemplos inventados se presentan como tales.
- **Errores típicos:** cuando el guion advierte un error común, mostralo tachado y corregido.
- **Prohibido:** viñetas, íconos dentro de círculos, tres tarjetas en fila, el diagrama completo de entrada, el narrador leyendo el texto de pantalla, elementos que flotan o "respiran" sin motivo.
