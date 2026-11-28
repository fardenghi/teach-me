# Paso 2 — Plan de la serie

Un tema se convierte en una serie de reels. El plan decide cuántos, en qué orden y qué detalles explica cada uno.

## Cómo dividir

- **Un reel = una pregunta.** "¿Por qué existen los árboles B?", "¿Cómo se inserta una clave cuando el nodo está lleno?". La pregunta es el gancho del reel y su título.
- **Tamaño:** 5–12 detalles por reel, según su densidad. Un algoritmo con caso trabajado puede ocupar un reel entero con 6 detalles; varias definiciones cortas entran 10–12. Pensalo en tiempo: ~3 palabras por segundo de voz (con pausas), 45–90 s por reel, o sea 140–280 palabras.
- **Orden por prerrequisitos:** si X `requiere` Y del mismo tema, Y aparece en un reel anterior o en el mismo (antes). `cobertura.py` lo controla.
- **Arco de la serie:**
  1. El primer reel ubica el tema: qué problema resuelve, dónde se usa, y los puentes a temas anteriores.
  2. Los del medio desarrollan definiciones → propiedades → operaciones/algoritmos → casos especiales.
  3. El último cierra con complejidad, comparación con alternativas o el ejemplo integrador del material, si lo hay.
- **Ejemplos del material** van en el reel del concepto que ejemplifican, o en un reel propio si son largos ("Ejercicio resuelto: insertar 10, 20, 5, 6, 12…").
- No hay reel de "resumen" ni de "repaso general": no agregan contenido. Un repaso breve dentro de un reel, cuando sirve de puente, sí.

## Puentes entre temas

Por cada concepto con un `requiere` de otro tema, el primer reel que lo usa (o uno anterior) lista ese concepto en `puentes`. En el guion, el puente es una o dos frases de repaso ("Acordate de los BST: cada nivel es un acceso…") con una imagen que reutiliza el estilo de ese otro tema si ya tiene serie. Si el otro tema tiene reels hechos, nombralos ("lo vimos en Árboles BST, reel 2").

## `serie.json`

```json
{
  "tema": "arboles-b",
  "titulo": "Árboles B",
  "reels": [
    {
      "n": 1,
      "slug": "por-que-arboles-b",
      "titulo": "¿Por qué existen los árboles B?",
      "pregunta": "Si ya tenemos BST balanceados, ¿para qué otro árbol?",
      "objetivo": "Entender que el costo dominante es el acceso a disco y que un árbol bajo y ancho lo minimiza.",
      "cubre": ["arbolb-motivacion.1", "arbolb-motivacion.2", "arbolb-motivacion.3"],
      "puentes": ["bst-altura"],
      "duracion_objetivo": 60
    }
  ]
}
```

- `n` de 1 a N, en orden. `slug` define la carpeta `reels/NN-<slug>/`.
- `cubre` usa ids de detalle, no de concepto: así la cobertura es exacta. Un detalle puede repetirse en otro reel como repaso, pero cada uno tiene un reel "dueño" donde se explica de verdad.

## `serie.md`

La versión legible, para que el usuario apruebe o corrija:

```markdown
# Árboles B — 6 reels · ~7 min

1. ¿Por qué existen los árboles B? (~60 s) — acceso a disco, árbol bajo y ancho. Puente: altura de un BST.
2. ...

## Notas sobre el material
- En f1#p14 el apunte dice "2t claves" y en f1#p13 "2t−1"; usé 2t−1 (coincide con la definición). Revisalo.
```

## Gate

```bash
python3 <skill-dir>/scripts/cobertura.py teach-me-output/<materia> --tema <tema> --reporte teach-me-output/<materia>/temas/<tema>/cobertura.md
```

Cero errores: ningún detalle `SIN CUBRIR`, ningún id inventado, orden de prerrequisitos correcto y puentes declarados.

Con `--solo-plan`, pará acá y mostrale `serie.md` al usuario.
