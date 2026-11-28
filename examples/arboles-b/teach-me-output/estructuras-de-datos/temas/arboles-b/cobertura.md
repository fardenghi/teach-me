# Cobertura — arboles-b

- Detalles del tema: **24**
- Asignados a algún reel: **24**
- Duración estimada de la serie: **4.4 min** en 5 reels
- Errores: **0** · Avisos: **3**

## Reel 1: ¿Por qué existen los árboles B? · ~57 s

Puentes: bst-altura

| Detalle | Qué dice el material | Cómo lo dice el guion |
|---|---|---|
| `arbolb-motivacion.1` | Con datos en disco, el costo dominante es la cantidad de accesos a disco, no las comparaciones. | Ahora pensá en datos que no entran en memoria y viven en disco. / Entonces lo que cuesta no son las comparaciones: es cuántas veces vamos al disco. |
| `arbolb-motivacion.2` | Leer un bloque de disco es varios órdenes de magnitud más lento que acceder a memoria principal. | Leer un bloque de disco es varios órdenes de magnitud más lento que acceder a memoria. |
| `arbolb-motivacion.3` | En un BST guardado en disco, cada nivel recorrido es un acceso a disco. | Si guardamos un árbol binario en disco, cada nivel que bajamos es un acceso a disco. |
| `arbolb-motivacion.4` | Con un millón de claves, un BST balanceado tiene unos 20 niveles: 20 accesos por búsqueda. | Con un millón de claves, un árbol balanceado tiene unos veinte niveles: veinte accesos por cada búsqueda. |
| `arbolb-motivacion.5` | Idea del árbol B: cada nodo ocupa un bloque de disco completo y guarda muchas claves. | La idea del árbol B es que cada nodo ocupe un bloque de disco completo y guarde muchas claves. |
| `arbolb-motivacion.6` | Así el árbol es bajo y ancho, y una búsqueda hace muy pocos accesos. | Así el árbol queda bajo y ancho, y una búsqueda hace muy pocos accesos. |

## Reel 2: ¿Cuántas claves entran en un nodo? · ~52 s

| Detalle | Qué dice el material | Cómo lo dice el guion |
|---|---|---|
| `arbolb-claves.1` | Un árbol B tiene un grado mínimo t, con t ≥ 2. | Todo depende de un número que llamamos t: el grado mínimo del árbol. / Y t tiene que valer por lo menos dos. |
| `arbolb-claves.2` | Todo nodo distinto de la raíz tiene al menos t − 1 claves. | Cada nodo, salvo la raíz, tiene como mínimo t menos una claves. / Menos que eso no puede tener: el nodo quedaría demasiado vacío. / Por ejemplo, con t igual a tres, cada nodo tiene entre dos y cinco claves. |
| `arbolb-claves.3` | Todo nodo tiene a lo sumo 2t − 1 claves (también la raíz). | Y como máximo, cualquier nodo, incluida la raíz, tiene dos t menos una claves. / Ojo: el máximo es dos t menos una, no dos t. / Por ejemplo, con t igual a tres, cada nodo tiene entre dos y cinco claves. |
| `arbolb-claves.4` | La raíz de un árbol no vacío tiene al menos 1 clave. | La raíz es la excepción: si el árbol no está vacío, le alcanza con tener una sola clave. |
| `arbolb-claves.5` | Un nodo con 2t − 1 claves se dice lleno. | Cuando un nodo llega a dos t menos una claves, decimos que está lleno. |

## Reel 3: Las reglas que le dan forma al árbol · ~43 s

| Detalle | Qué dice el material | Cómo lo dice el guion |
|---|---|---|
| `arbolb-estructura.1` | Un nodo interno con k claves tiene exactamente k + 1 hijos. | Un nodo interno con k claves tiene exactamente k más un hijos. / Tres claves, cuatro hijos: uno por cada hueco entre claves, más los dos extremos. |
| `arbolb-estructura.2` | Las claves de cada nodo están ordenadas de menor a mayor. | Dentro de cada nodo, las claves están ordenadas de menor a mayor. |
| `arbolb-estructura.3` | Las claves de un nodo separan los rangos de sus hijos: las claves del hijo i están entre la clave i − 1 y la clave i del padre. | Además, las claves del padre separan los rangos de los hijos. / Todo lo que hay en un hijo está entre las dos claves del padre que lo rodean. Por ejemplo, este hijo va entre diez y veinte. |
| `arbolb-estructura.4` | Todas las hojas están en el mismo nivel. | Y la última regla: todas las hojas están en el mismo nivel. / No hay ramas más largas que otras: el árbol está perfectamente parejo. |

## Reel 4: ¿Qué tan alto puede ser un árbol B? · ~44 s

| Detalle | Qué dice el material | Cómo lo dice el guion |
|---|---|---|
| `arbolb-altura.1` | Con n ≥ 1 claves y t ≥ 2, la altura cumple h ≤ log_t((n + 1) / 2). | Para un árbol B con al menos una clave y grado mínimo t de al menos dos, la altura tiene un techo. / La altura es como mucho el logaritmo en base t de ene más uno, sobre dos. / Fijate que la base del logaritmo es t: cuanto más grande es t, más bajo queda el árbol. |
| `arbolb-altura.2` | Ejemplo: con t = 1001 y mil millones de claves, la altura es a lo sumo 3 (sin contar la raíz). | Ejemplo: con t igual a mil uno y mil millones de claves, la altura es como mucho tres, sin contar la raíz. |
| `arbolb-altura.3` | En ese ejemplo una búsqueda hace como máximo 4 accesos a disco. | La raíz más tres niveles: una búsqueda hace como máximo cuatro accesos a disco. / Y eso con mil millones de claves. |

## Reel 5: Buscar una clave, paso a paso · ~71 s

| Detalle | Qué dice el material | Cómo lo dice el guion |
|---|---|---|
| `arbolb-busqueda.1` | Paso 1: recorrer las claves del nodo x hasta la primera mayor o igual que k. | Paso uno: en el nodo actual, recorremos las claves hasta la primera que sea mayor o igual a la que buscamos. / En la raíz, veinte es menor; cuarenta es la primera mayor o igual que treinta y uno. / En el hijo, veinticinco es menor y el siguiente es treinta y uno: igual. Encontrada. |
| `arbolb-busqueda.2` | Paso 2: si esa clave es igual a k, se encontró. | Paso dos: si esa clave es igual a la buscada, la encontramos. / Acá cuarenta no es treinta y uno, y la raíz no es hoja. Seguimos. / En el hijo, veinticinco es menor y el siguiente es treinta y uno: igual. Encontrada. |
| `arbolb-busqueda.3` | Paso 3: si no, y x es hoja, k no está en el árbol. | Paso tres: si no es igual y el nodo es una hoja, la clave no está en el árbol. / Acá cuarenta no es treinta y uno, y la raíz no es hoja. Seguimos. |
| `arbolb-busqueda.4` | Paso 4: si no, bajar al hijo a la izquierda de esa clave (o al último hijo si todas son menores que k) y repetir. | Paso cuatro: bajamos al hijo que está a la izquierda de esa clave, y repetimos. / Si todas las claves del nodo fueran menores, bajaríamos al último hijo. |
| `arbolb-busqueda.5` | Cada nivel cuesta un acceso a disco: la búsqueda hace O(h) = O(log_t n) accesos. | Cada nivel que bajamos es un acceso a disco, así que la búsqueda hace del orden de la altura: o de logaritmo en base t de ene accesos. |
| `arbolb-busqueda.6` | Dentro de cada nodo se hacen O(t) comparaciones, u O(log t) con búsqueda binaria; son baratas porque el nodo ya está en memoria. | Adentro de cada nodo hacemos del orden de t comparaciones, o logaritmo de t si usamos búsqueda binaria. / Y son baratas, porque el nodo ya está en memoria. |

## Avisos

- Reel 1/disco: 43 palabras; partila en dos escenas (máx ~40)
- Reel 4/cota: 56 palabras; partila en dos escenas (máx ~40)
- Reel 5/paso2-3: 45 palabras; partila en dos escenas (máx ~40)
