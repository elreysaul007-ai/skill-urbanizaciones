# Lotización manual en AutoCAD (método del video)

Fuente: "TRAZADO Y LOTIZACION USANDO LISP AUTOCAD 2022 | FÁCIL y RÁPIDO", de Royer Edson Taipe (Perú, 12:33 min).
https://www.youtube.com/watch?v=nKWuMqT2Sic
El video usa LISP de **COFOPRI** descargados de Mediafire, y el autor dice que son versiones crackeadas: **no descargarlos ni usarlos**.
Sus funciones están reimplementadas en `scripts/urb_tools.lsp`, probadas en AutoCAD 2021 el 2026-12-08.

## El método, paso a paso
1. **Perímetro del terreno**: polilínea cerrada, a partir del levantamiento en UTM.
2. **Lote modelo**: un rectángulo con `PL` sobre la capa de vivienda o lotes.
   - El video usa 10 × 20; **el proyectista usa 12 × 25**.
   - Lo copia hacia arriba (espalda con espalda) y luego hacia el costado: de 6 a 8 lotes por fila, es decir una **manzana módulo de 2 filas**.
   - Con `urb_tools`: comando `MODLOTE` (pide frente, fondo, lotes por fila y esquina).
3. **Calle**: copia la manzana dejando el ancho de la calle (10 o 12 m en el video; 9 m es lo local del proyectista) y obtiene dos o más manzanas.
4. **Llevar las manzanas al terreno con `ALIGN` (AL)**:
   - Primer par de puntos: una esquina de la manzana y el vértice del terreno.
   - Segundo par: otro punto de la manzana y un punto del lindero, que suele ser una **calle existente** (en el video, una de 12 m).
   - Sin escalar. Así las manzanas quedan paralelas a la calle existente.
   - En `lotizar.py` es la opción `--alinear-con P3-P4` (más `--ancho-calle-existente 12`).
5. **Ajustar al lindero irregular**:
   - Mover los vértices de los lotes del borde con grips hasta el perímetro.
   - Si hace falta un vértice, usar Modify > *Add vertex* o `PEDIT` > Editar vértice > Insertar.
   - Borrar los lotes que quedan fuera.
   - Lo que sobra (triángulos, puntas) se convierte en **área verde**.
6. **Cortar o subdividir manzanas**: el LISP del video divide una franja en lotes a partir de los puntos de inicio y fin, la altura de texto y el "espesor" (fondo) de la manzana.
   - Equivalente nativo: `DIVIDE` o `MEASURE` sobre el borde y líneas perpendiculares. Equivalente en esta skill: `lotizar.py`.
7. **Polilíneas cerradas de cada lote**: `BOUNDARY` (`BO`), con objeto polilínea, haciendo clic dentro de cada lote. Hacen falta para medir áreas.
8. **Numerar**: el lote 1 en una esquina y luego correlativo. "No importa dónde empieces", pero **el proyectista empieza en la esquina SE**: fila sur de este a oeste y fila norte de oeste a este. La manzana se rotula en el centro y **dentro de un círculo**.
   - El video usa letras mayúsculas (A, B…) para las manzanas, que es lo que pide el Art. 95 de la OM 1061. El proyectista usa M-1, M-2.
   - Con `urb_tools`: `NUMLOTES`, en modo **Auto** (aplica la regla del proyectista) o **Manual** (clic dentro de cada lote, en orden).
9. **Cuadro de áreas por manzana**: dibujar la polilínea del contorno de la manzana y ejecutar `REPORT`, que da el número de lotes y el área de cada uno.
   - **El LISP del video duplica las filas** (lo reconoce el autor).
   - `CUADROMZ` de `urb_tools` lee los textos "Lote n" y "Sup.= x m2" dentro del contorno, **no duplica** y suma el total.
10. **Cuadro de coordenadas del perímetro**: vértices numerados en **sentido horario** desde el vértice 1, con su altura de texto.
    - `CUADROCOORD` hace LADO / RUMBO / DISTANCIA / VÉRTICE / ESTE / NORTE + SUPERFICIE, con vértice inicial y sentido a elegir.

## Cuándo usar este método manual en lugar del generador
- El terreno tiene **calles existentes o consolidadas** que mandan el trazado. Alinea con `--alinear-con`, o hazlo a mano con ALIGN.
- Hay construcciones que respetar, o lotes ya vendidos (regularización).
- Hay que corregir un anteproyecto generado: mover vértices, fusionar lotes y renumerar con `NUMLOTES` y `CUADROMZ`.

## Cargar y usar `urb_tools.lsp`
```lisp
(load "C:/Users/<tu_usuario>/.claude/skills/urbanizaciones/scripts/urb_tools.lsp")
```
- Comandos para el proyectista en AutoCAD: `MODLOTE`, `NUMLOTES`, `CUADROMZ`, `CUADROCOORD`.
- **Desde Claude, por el MCP `autocad`**, encadenar respuestas por `ejecutar_comando` no es fiable (`getstring` y `ssget` se cortan). Llama a las funciones internas con `ejecutar_lisp`:
  - `(urb:lotes-dibujo)`: lista de lotes cerrados de la capa LOTES.
  - `(urb:orden-auto ents)`: lotes ordenados según la regla del proyectista.
  - `(urb:rotular ent n h)`: escribe "Lote n" y "Sup.= x m2", alineados al fondo del lote.
  - `(urb:cuadro-mz pts "M-1" 1.6 '(x y))`: cuadro de la manzana. Devuelve `(n_lotes total)`.
  - `(urb:cuadro-coord pts 1 T 2.0 '(x y))`: planilla de coordenadas (vértice inicial, horario). Devuelve la superficie.
- No uses `(command ...)` dentro de `ejecutar_lisp`: se cuelga. Para el zoom, usa `vla-ZoomExtents`.
