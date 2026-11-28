# apunte-arboles-b.md  (f1)

# Árboles B (apunte de ejemplo)

> Material de ejemplo para probar /reelify-class. Resumen de cátedra ficticio.

## Repaso: altura de un árbol binario de búsqueda

En un árbol binario de búsqueda (BST) buscar una clave cuesta O(h), donde h es la altura del árbol. Un BST balanceado con n claves tiene altura aproximadamente log2 n. Un BST degenerado puede tener altura n.

## Motivación

Cuando los datos no entran en memoria y viven en disco, el costo dominante de una operación es la cantidad de accesos a disco, no las comparaciones. Leer un bloque de disco es varios órdenes de magnitud más lento que acceder a memoria principal.

Si guardamos un BST en disco, cada nivel recorrido es un acceso a disco. Con un millón de claves, un BST balanceado tiene unos 20 niveles: 20 accesos por búsqueda.

La idea del árbol B es que cada nodo ocupe un bloque de disco completo y guarde muchas claves. Así el árbol es bajo y ancho, y una búsqueda hace muy pocos accesos.

## Definición

Un árbol B de grado mínimo t (con t ≥ 2) cumple:

1. Todo nodo distinto de la raíz tiene al menos t − 1 claves y a lo sumo 2t − 1 claves.
2. La raíz, si el árbol no está vacío, tiene al menos 1 clave (y a lo sumo 2t − 1).
3. Un nodo interno con k claves tiene exactamente k + 1 hijos.
4. Las claves de cada nodo están ordenadas de menor a mayor, y separan los rangos de sus hijos: todas las claves del hijo i están entre la clave i − 1 y la clave i del padre.
5. Todas las hojas están en el mismo nivel.

Un nodo con 2t − 1 claves se dice **lleno**.

## Altura

Para un árbol B con n ≥ 1 claves y grado mínimo t ≥ 2, la altura h cumple:

h ≤ log_t((n + 1) / 2)

Ejemplo: con t = 1001 y mil millones de claves, la altura es a lo sumo 3 (sin contar la raíz). Una búsqueda hace como máximo 4 accesos a disco.

## Búsqueda

Buscar la clave k empezando por la raíz x:

1. Recorrer las claves de x hasta encontrar la primera clave mayor o igual que k.
2. Si esa clave es igual a k, la encontramos.
3. Si no, y x es hoja, k no está en el árbol.
4. Si no, bajar al hijo correspondiente (el que está a la izquierda de esa clave, o el último hijo si todas las claves son menores que k) y repetir.

Cada nivel cuesta un acceso a disco, así que la búsqueda hace O(h) = O(log_t n) accesos. Dentro de cada nodo se hacen O(t) comparaciones (o O(log t) con búsqueda binaria), que son baratas porque el nodo ya está en memoria.
