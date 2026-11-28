# Paso 3 — Guiones

Un `guion.json` por reel. Es el contrato entre lo que se enseña y lo que se ve: la composición se arma escena por escena desde acá, y `voz.py` genera la voz desde acá.

## Estructura de un reel

| Momento | Duración | Qué pasa |
|---|---|---|
| Gancho | 0–3 s | La pregunta del reel, o la situación concreta que la provoca, ya en pantalla desde el frame 0. Nunca "Hola, hoy vamos a ver…". |
| Puente | 0–8 s | Solo si el reel tiene `puentes`: el repaso mínimo del concepto previo. |
| Desarrollo | el grueso | Intuición → definición o regla formal → ejemplo trabajado sobre un caso concreto. Un concepto a la vez. |
| Cierre | 3–6 s | La idea en una línea, y qué viene ("En el próximo: qué pasa cuando el nodo se llena"). El último reel de la serie cierra el tema. |

Escenas de 4–15 s, unas 10–35 palabras cada una (más de 40 se parte en dos). Un reel de 70 s tiene ~7–10 escenas.

## `guion.json`

```json
{
  "tema": "arboles-b",
  "reel": 2,
  "de": 6,
  "titulo": "¿Cuántas claves entran en un nodo?",
  "voz": "ef_dora",
  "escenas": [
    {
      "id": "gancho",
      "visual": "Un nodo enorme como un bloque de disco, lleno de casilleros vacíos. Título: '¿Cuántas claves entran en un nodo?'. Chip 'Árboles B · 2/6'.",
      "en_pantalla": ["¿Cuántas claves entran en un nodo?"],
      "frases": [
        { "texto": "Un nodo de un árbol B no guarda una clave: guarda muchas. ¿Pero cuántas exactamente?", "cubre": [] }
      ]
    },
    {
      "id": "grado",
      "visual": "Aparece la letra t grande con la etiqueta 'grado mínimo'. Debajo, la condición t ≥ 2 se escribe al nombrarla.",
      "en_pantalla": ["t = grado mínimo", "t ≥ 2"],
      "formulas": { "t-min": "t \\ge 2" },
      "frases": [
        { "texto": "Todo depende de un número que llamamos t, el grado mínimo del árbol.", "cubre": ["arbolb-orden.1"] },
        { "texto": "Y t tiene que ser por lo menos dos.", "cubre": ["arbolb-orden.1"] }
      ]
    },
    {
      "id": "rango",
      "visual": "El nodo-bloque muestra una regla con la marca mínima en t−1 y la máxima en 2t−1. Con t = 3 los casilleros se llenan: 2 claves (mínimo) y 5 (máximo).",
      "en_pantalla": ["t − 1 ≤ claves ≤ 2t − 1", "t = 3 → entre 2 y 5"],
      "formulas": { "rango": "t-1 \\le k \\le 2t-1" },
      "frases": [
        { "texto": "Cada nodo, salvo la raíz, tiene como mínimo t menos una claves, y como máximo dos t menos una.", "cubre": ["arbolb-orden.2"] },
        { "texto": "Por ejemplo, con t igual a tres, cada nodo tiene entre dos y cinco claves.", "cubre": ["arbolb-orden.2"], "subtitulo": "Con t = 3: entre 2 y 5 claves." }
      ]
    }
  ],
  "cierre": "En el próximo: qué pasa cuando querés insertar en un nodo que ya tiene 2t − 1 claves."
}
```

Campos:

- `visual` (obligatorio): qué se ve y qué se anima, con suficiente precisión para que alguien que no leyó el material pueda construirlo. Nombrá la técnica de `didactica.md` que corresponde al tipo de concepto.
- `en_pantalla`: los textos que aparecen (títulos, etiquetas, fórmulas en forma legible). Son la versión simbólica; la voz no los lee palabra por palabra.
- `formulas`: LaTeX para `scripts/formulas.mjs`, si la escena muestra fórmulas.
- `frases`: lo que dice la voz, en orden. Cada frase es un punto de sincronización: lo que la frase nombra aparece en pantalla cuando empieza esa frase. `cubre` lista los detalles que la frase **explica**. Una frase de puente lleva `"puente": "<id-del-concepto>"`. `subtitulo` (opcional) reemplaza el texto en los subtítulos cuando conviene la forma simbólica.
- `de`: cantidad total de reels de la serie (para el chip "2/6").

## Escribir para la voz (Kokoro)

El TTS lee literal. Escribí `texto` como se dice:

- Números en palabras cuando son cortos o importa cómo se leen: "dos t menos una", "o de log de ene", "diez a la menos seis".
- Nada de símbolos (`=`, `≤`, `^`, `O(`, `→`, `∑`, `/`) ni paréntesis explicativos: van en `en_pantalla`. `cobertura.py` avisa si se escapan.
- Siglas: como se pronuncian ("be ese te" no, mejor "árbol binario de búsqueda"; "SQL" → "ese cu ele" o "sequel" según la cátedra).
- Variables de una letra: "la clave k", "el nodo x".
- Frases cortas, de 6–20 palabras, con una idea cada una. La coma es una pausa; el punto, una pausa larga.
- Tono: claro y cercano, como un buen ayudante explicando en una consulta. Mantené la misma persona gramatical en toda la serie (tú, vos o impersonal); si el usuario no dice nada, usá construcciones impersonales y algún "fijate" ocasional.
- Antes de generar todos los reels, escuchá (o transcribí) una frase de prueba con la voz elegida: si un término de la materia suena mal, escribilo como se pronuncia y anotalo en `estilo.md` (sección "Pronunciación") para toda la serie.

## Didáctica de cada frase

- La primera vez que aparece un término técnico, se define en la misma frase o la siguiente.
- Concreto antes que abstracto: el caso con números, después la regla general (o al revés si el material lo plantea así, pero siempre los dos).
- Cada detalle del reel se **explica**: qué dice, y por qué o para qué cuando el material lo da. Nombrar un detalle no es cubrirlo.
- Las condiciones y excepciones se dicen explícitamente ("salvo la raíz").
- Anticipá el error típico cuando sea natural ("ojo: el máximo es dos t menos una, no dos t").

## Gate

```bash
python3 <skill-dir>/scripts/cobertura.py teach-me-output/<materia> --tema <tema> --guiones \
  --reporte teach-me-output/<materia>/temas/<tema>/cobertura.md
```

1. Cero errores (cada detalle del reel tiene al menos una frase, los puentes tienen su frase, ningún reel pasa los 95 s estimados).
2. Leé `cobertura.md`: en cada fila, ¿la frase del guion explica lo que dice el material, con todas sus condiciones? Si una frase solo menciona el detalle, reescribila.
3. Leé cada guion de corrido como si fueras el estudiante: ¿se entiende sin el apunte?, ¿hay saltos?
