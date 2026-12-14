# Correcciones en vivo en AutoCAD (plano TREN, 2026-12-14)

Fuente: sesión con el proyectista sobre `<carpeta del proyecto>\Datos\2_Urbanizacion\ENTREGA_PLANO\PLANO GENERAL URBANIZACION VIA TREN.dwg`.
El proyectista marca la corrección en una captura con trazos rojos o azules y escribe una frase corta ("vuélvelo lotes", "saca 3 lotes", "aquí faltan ochaves"). Todo se hizo con el MCP `autocad` y `ejecutar_lisp`, usando `scripts/urb_vivo.lsp`.
Resultado final: 107 lotes en 7 manzanas, AV 15.10 %, equipamiento 5.00 %, vías 17.14 %, cesión 37.24 %. El proyectista lo aceptó y pidió guardar.

## Criterios que pidió (aplícalos desde el diseño)
1. **Sin calles que solo bordean la cabecera contra el lindero.** Si entre la punta de una manzana y el lindero queda una franja de calle que no sirve a otros lotes, se elimina. La manzana se extiende hasta el lindero y los lotes de cabecera absorben la franja.
   - Nuevos vértices: prolonga en línea recta los bordes de calle y las divisiones de lote hasta cortar el lindero (`inters ... nil`).
   - Borra el eje, el texto de la calle, el triángulo de AV que hubiera en la punta y los ochaves de esa esquina.
2. **Toda AV suelta al costado de un lote se vuelve lote.** Se fusiona el AV con el lote de al lado, sin ochave, y el conjunto se parte en **2 lotes de igual área**, con corte paralelo a los costados de los lotes. Luego se renumera el resto de la manzana (+1).
   - La unión se arma con `urbv:hull` (lote + AV): el arco del ochave queda dentro y desaparece.
   - Se aplicó en Mz-C (2 × 256.16), Mz-D (2 × 254.96), Mz-E (2 × 232.58) y Mz-F/Mz-H.
3. **Lotes de cabecera grandes se parten.** Cuando la extensión deja lotes de 400–525 m², el proyectista pide juntar los dos lotes de cabecera y sacar **3 lotes iguales** (quedaron de 275.15 y 239.42 m²). Acepta lotes de ~240 m² en cabeceras. Numera desde el lado de la manzana hacia el lindero.
4. **Ochaves R=5 m:**
   - En **todo cruce de calles van los 4 ochaves.** Revisa que no falte ninguno: en TREN faltaba uno en la Mz-A, lote 12.
   - También en la esquina donde una calle **llega a la franja de seguridad** de la vía férrea: la franja cuenta como si fuera una vía.
   - **Se quitan** cuando la calle desaparece y la esquina queda contra el lindero.
   - Un lote de 300 m² con ochave queda en 294.64 m².
5. **Cesiones en un solo bloque al fondo.**
   - El **equipamiento va pegado al lindero** y con **5.00 % exacto** (2 523.36 m² sobre 50 467.24). Se ajusta corriendo un lado paralelo hasta clavar el área (bisección).
   - El proyectista llegó a eliminar una manzana entera (Mz-H, con 9 lotes) y la calle entre ella y el AV para juntar AV y equipamiento en una sola zona al fondo.
   - Posición final del equipamiento: **franja a lo largo de la calle de abajo**, desde la calle lateral hasta el lindero (33.83 m de fondo). Antes probó una franja paralela al lindero derecho y la cambió.
   - El resto de esa zona es AV (7 619.67 m², 15.10 %). Si una AV interior grande sobra, su parte de abajo junto a la calle puede volverse una fila de lotes de 12 × 25 (lo pidió primero y luego prefirió todo como cesión).
6. **La cesión total puede quedar bajo el 40 %** si las vías bajan por eliminar calles muertas (aquí 37.24 %, con vías en 17.14 %). AV ≥ 15 % y equipamiento = 5 % sí deben cumplirse. Repórtalo con los números.
7. **Relación de superficies:** después de cada cambio, regenera las tablas de lotes por manzana en el Layout y actualiza los totales por manzana, el cuadro de AV y equipamiento, la "CESION DE AREAS" y la "RELACION DE SUPERFICIES". Usa como total la **suma de lotes**, no el contorno de la manzana (difieren unas décimas).

## Cómo interpretar sus capturas
- Un contorno que encierra **lote + AV** significa fusionar y partir en 2.
- Un contorno que encierra **dos lotes con una o dos rayas adentro** significa juntarlos y sacar tantos lotes como piezas.
- Un **trazo corto en una esquina** significa que falta el ochave.
- Un contorno **azul dentro de una zona roja** indica dónde va el equipamiento; el resto de lo rojo es AV.
- Si la marca admite dos lecturas, haz la más probable y nómbrala en el cierre con la otra opción ("si querías partir solo el 9…").
- Si choca con una regla fija (equipamiento 5 %), pregunta con AskUserQuestion antes de cortar.

## Procedimiento en AutoCAD (MCP)
1. `estado_autocad` y luego carga la librería: `(load "C:/Users/<tu_usuario>/.claude/skills/urbanizaciones/scripts/urb_vivo.lsp")`.
2. Ubica las entidades por texto, no por coordenadas de pantalla: `urbv:mz "G"`, `urbv:lote mz 9`.
3. **Para ver**: la imagen satelital tapa las líneas en `captura_dibujo`. Usa `(urbv:imagenes nil)`, captura y `(urbv:imagenes T)`.
4. Calcula, imprime áreas y **recién después** borra y crea. Si el cálculo no cuadra, aborta antes de borrar.
5. Usa `urbv:partir U d n ref`, `urbv:unir-mz`, `urbv:renumerar`, `urbv:dibujar-lotes` y `urbv:ochave`. Para AV y equipamiento, `urbv:sombrear` y luego `urbv:alfrente` sobre sus textos.
6. Verifica con una captura sin imagen, actualiza las tablas y guarda con `(vla-Save doc)` **solo cuando el proyectista lo pida**.

## Trampas que costaron tiempo
- **AutoLISP no distingue mayúsculas.** `l16`/`L16`, `r`/`R`, `res`/`RES` y `tot`/`TOT` son el mismo símbolo. `T` no se puede usar como variable. Esto rompió cálculos tres veces (porcentajes negativos en la tabla). Usa nombres únicos y vuelve a fijar `TOT` antes de calcular porcentajes.
- **`entmake` con la pestaña Layout activa crea en el Layout**: los lotes no aparecían en el Modelo. Pon siempre `(67 . 0) (410 . "Model")` (`urbv:mkpl` ya lo hace).
- **`PEDIT` desde `ejecutar_lisp` se queda esperando** y el MCP cancela a medias. Para unir manzanas usa regiones + `urbv:chain` (`urbv:unir-mz`).
- Si algo se cortó a medias: `entdel` sobre un ename borrado lo **restaura**. Restaura lo borrado (lotes, AV, textos por handle) y borra las LINE sueltas en MANZANAS.
- `ssget "_C"` falla si la zona no está en pantalla o se está en el Layout. Filtra recorriendo ModelSpace con `GetBoundingBox`.
- `DRAWORDER` por `command` no siempre funciona. Para traer textos encima del sombreado, vuelve a crearlos (`urbv:alfrente`).
- Las variables `defun` locales se pierden si la función falla. Guarda en globales los resultados que necesites para reintentar.

## Tablas del Layout (lámina TREN)
- Cada manzana es un bloque de 63.5 de ancho:
  - Título "RELACION DE AREAS" con relleno SOLID (h 3.9).
  - Encabezado MANZANO / N° LOTE / SUP. (m²), con columnas de 17 / 19 / 27.5.
  - Una fila por lote (3.9).
  - La letra de la manzana en una celda que ocupa todas las filas.
  - Fila TOTAL.
- Columnas en x = 972, 1035.5 y 1099, desde y = 816 hacia abajo, con 1.5 entre bloques.
- Textos ARIALT de 1.5 centrados (la letra, de 6).
- Capas LAMINA_TABLA, LAMINA_RELLENO y LAMINA_TEXTO.
- Para regenerar: guarda como plantillas el título, los encabezados, el número, la superficie, la letra, TOTAL y el valor total, y el rectángulo y el SOLID. Borra todo lo que esté en x 965–1165, y 495–820 y redibuja.
