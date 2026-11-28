# Ejemplo: Árboles B

Material: [`material/apunte-arboles-b.md`](material/apunte-arboles-b.md), un apunte de cátedra ficticio y corto.

Lo que generó `/reelify-class "Árboles B"`:

- [`conceptos.json`](reelify-output/estructuras-de-datos/conceptos.json): 6 conceptos, 27 detalles atómicos, con un concepto de otro tema (altura de un BST) como prerrequisito.
- [`serie.md`](reelify-output/estructuras-de-datos/temas/arboles-b/serie.md): 5 reels.
- [`cobertura.md`](reelify-output/estructuras-de-datos/temas/arboles-b/cobertura.md): cada detalle del material al lado de la frase del guion que lo explica.
- Los 5 `guion.json` en `temas/arboles-b/reels/`.
- El reel 2 renderizado, con su composición Hyperframes: [`reel.mp4`](reelify-output/estructuras-de-datos/temas/arboles-b/reels/02-claves-por-nodo/reel.mp4).

Para renderizar otro reel del ejemplo (desde esta carpeta):

```bash
S=../../plugin/skills/reelify-class/scripts
R=reelify-output/estructuras-de-datos/temas/arboles-b/reels/04-que-tan-alto
python3 $S/voz.py $R/guion.json --out $R/composition/assets/voz
python3 $S/armar_reel.py $R --estilo reelify-output/estructuras-de-datos/estilo.json
node $S/formulas.mjs $R/composition $R/guion.json
# …escribir las escenas en $R/composition/compositions/esc-*.html…
cd $R/composition && npx hyperframes check && npx hyperframes render --output ../reel.mp4
```
