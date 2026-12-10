# Graficación de una urbanización en ArcGIS Pro (video "FORMATO DE URBANIZACION")

Fuente: un video tutorial propio ("FORMATO DE URBANIZACION") (67 min, 16/04/2026, sin narración: todo se leyó de la pantalla).
Ejemplo: **URBANIZACION "LA FLORIDA"**, propietario de ejemplo, Cochabamba / Punata / Villa Rivero, cantón Villa Rivero, 2ª sección, zona Amarasi. Superficie 37 882.21 m², escala 1:800, fecha ABRIL 2026. Exportado a `<carpeta de salida>\PLANO GENERAL URBANIZACION LA FLORIDA.pdf`.

Es el método **manual** del proyectista, de principio a fin, para un terreno levantado con dron. Úsalo como formato de referencia cuando haga la lámina en ArcGIS (a mano o en vivo con el MCP `arcgis`).

## 1. Insumos
- **DTM.tif** (simbología con Shaded Relief, rampa verde-amarillo-rojo; 2760–2862 m) y **ORT.tif** (ortofoto RGB del dron). De ahí sale la capa **CURVAS DE NIVEL** (apagada en la lámina final).
- **PERIMETRO** digitalizado sobre la ortofoto (borde rojo).

## 2. Primero los números, en Excel
1. Exporta la tabla del PERIMETRO (Shape_Area = área total) a Excel.
2. Arma la **RELACION DE SUPERFICIES objetivo**: VIAS 20% · AREA DE EQUIPAMIENTO 5% · AREA VERDE 15% · AREA RESIDENCIAL 60% = 100%. El proyectista la rotula "ES LO QUE DEBEMOS CUMPLIR EN AREAS DE SESION" (coincide con la cesión estándar de SKILL.md).
3. Mientras dibuja, pega las áreas de los manzanos/lotes y compara: "LO PROYECTADO EN AREA RESIDENCIAL SE ACERCA AL PORCENTAJE QUE SE DEBE CUMPLIR" (60.36% frente a 60).
4. Al final recalcula con las áreas reales. La Florida quedó: vías 21.16%, residencial 60.36%, equipamiento **5.00%**, AV 13.47%. El proyectista lo acepta: "el porcentaje de área de cesión está en un rango" admisible (AV algo bajo, vías algo altas, equipamiento exacto).

## 3. Capas (feature classes) que crea
| Capa | Geometría | Campos | Simbología |
|---|---|---|---|
| PERIMETRO | polígono | — | borde rojo, sin relleno |
| PERIMETRO_FeatureVerticesToPoints (VERTICES PERIMETRO) | punto | PUNTO, ESTE, NORTE (Double) | círculo con punto, etiqueta = PUNTO |
| GUIA | línea | — | auxiliar de construcción, apagada |
| EJE_DE_VIA | línea | NOMBRE (texto) | línea a trazos fina |
| MANZANOS | polígono | MANZANO | contorno negro grueso, sin relleno |
| LOTES | polígono | Nº_DE_LOTE (Long), AREA (Double) | contorno azul petróleo fino |
| LOTES_SplitLine (ACOTACIONES LOTES) | línea | Shape_Length | invisible o muy fina, solo etiqueta |
| AREA_VERDE | polígono | — | relleno verde claro punteado |
| AREA_DE_EQUIPAMIENTO | polígono | — | rayado diagonal naranja/rojo |
| RADIO | línea | — | arco de la esquina, etiqueta "R=5m" |
| TRIANGULACION | línea | Shape_Length | diagonal a trazos grises que cruza la manzana, etiqueta con su longitud ("136.17 m") |

Orden de dibujo (arriba→abajo): VERTICES, TRIANGULACION, RADIO, LOTES_SplitLine, GUIA, MANZANOS, LOTES, EJE_DE_VIA, CURVAS DE NIVEL, AREA_DE_EQUIPAMIENTO, AREA_VERDE, PERIMETRO, DTM, ORT.

## 4. Diseño y lotización (herramientas de Edit)
1. Dibuja las **franjas de manzana** como polígonos dentro del perímetro (Create / Split), con calles de **10 m** entre ellas. Se va comprobando el % residencial en Excel.
2. **Divide** (Modify Features › Divide): método Proportional Area / Equal Area, "Number of parts" o área objetivo (p. ej. 600 m² → 2 × 300). Lotes **12 × 25 = 300 m²**; los de cabecera, girados hacia la calle transversal, de **~450 m²** (≈12 × 36–38 m). Los de borde irregular quedan con su área (287–533 m²).
3. AV y equipamiento al fondo del terreno, equipamiento en un solo predio de 5% exacto (1 895.76 m²), el resto AV.
4. **Calles**: EJE_DE_VIA por el centro. Calculate Field (Python 3) en NOMBRE:
   - Interiores: `"CALLE INNOMINADA DE 10.00 mts."`
   - En el lindero (mitad dentro, mitad del vecino): `"CALLE COMPARTIDA DE 10.00 mts."`
5. **Numeración**: Modify Features › **Sequential Numbering** sobre Nº_DE_LOTE, manzana por manzana (selecciona los lotes en orden, Start value, Increment 1). Lote 1 en una esquina y correlativo dando la vuelta a la manzana (antihorario).
6. **AREA** = Shape_Area redondeada a 2 decimales (Calculate Field).
7. **MANZANOS**: con **Fillet** (Modify Features, Fixed Radius **5 m**) redondea las cuatro esquinas de cada manzana. Dibuja los arcos en RADIO y la diagonal de cada manzana en TRIANGULACION (snapping a vértices/Midpoint).
8. **Acotaciones**: Polygon To Line / Split Line At Vertices de LOTES → LOTES_SplitLine; etiqueta = longitud con 2 decimales.
9. **Vértices**: Feature Vertices To Points del PERIMETRO (borra el punto de cierre duplicado), Add XY o Calculate Geometry → ESTE / NORTE, PUNTO = 1…n.

## 5. Etiquetas (Labeling, fuente Tahoma)
| Capa | Expresión | Estilo |
|---|---|---|
| LOTES | VBScript: `"LOTE Nº " & [Nº_DE_LOTE] & vbNewLine & [AREA] & " m²"` | Tahoma negrita ~5–6 pt, negro, girada a lo largo del fondo del lote (Regular placement dentro del polígono, rotación con la forma) |
| LOTES_SplitLine | `Round([Shape_Length],2)` con 2 decimales fijos | Tahoma 4–5 pt, paralela a cada lado (12.00 / 25.00) |
| MANZANOS | `"Mz-" & [MANZANO]` → "Mz-A", "Mz-B" | Tahoma negrita, **morado/magenta**, al centro |
| EJE_DE_VIA | Arcade `$feature.NOMBRE` | Tahoma 10 pt negro, paralela a la línea; en dos renglones en calles interiores ("CALLE INNOMINADA / DE 10.00 mts.") |
| RADIO | `"R=5m"` | Tahoma 5 pt, junto al arco |
| TRIANGULACION | longitud + " m" | chica, sobre la diagonal |
| AREA_DE_EQUIPAMIENTO | `"AREA DE EQUIPAMIENTO" & vbNewLine & "SUP.: " & Round([Shape_Area],2) & " m²"` | negrita, centrada |
| AREA_VERDE | `"AREA VERDE" & vbNewLine & "SUP.: " & …` | igual |
| VERTICES | `[PUNTO]` | negrita junto al vértice |

## 6. Lámina (Layout)
Hoja **horizontal** con doble marco; mapa a **1:800** con grilla "Black Vertical Label Grid" (coordenadas 809700, 809800… en los bordes, el Norte vertical).

- **Arriba al centro-izquierda**: título `URBANIZACION "LA FLORIDA"` y **North Arrow** sobre el mapa.
- **Izquierda, fuera del mapa**: tablitas de **DETALLE POR MANZANO** (columna Mz grande "A/B/C", Lote, Superficie, TOTAL). Son Table Frames o tablas de texto.
- **Centro**: Map Frame con la urbanización (sin ortofoto en la lámina final; DTM/ORT apagados).
- **Abajo izquierda**: **TABLA DE COORDENADAS – LIMITE** (Table Frame de VERTICES: PUNTO / ESTE / NORTE, ORIG_FID oculto).
- **Abajo centro-derecha**: **REFERENCIAS** (Legend): TRIANGULACION, RADIO, ACOTACIONES LOTES, MANZANOS, LOTES, EJE DE VIA, AREA DE EQUIPAMIENTO, AREA VERDE, PERIMETRO, VERTICES PERIMETRO.
- **Panel derecho, de arriba abajo**:
  1. **PERFILES DE VIA**: imágenes (Insert › Picture) del corte de calle acotado, con autos y árboles.
  2. **CROQUIS DE UBICACION**: segundo Map Frame (Map1) con World Imagery, el PERIMETRO relleno **rojo** y un **círculo amarillo** alrededor; escala ~1:9 000.
  3. SISTEMA DE REFERENCIA: WGS 1984 – UTM Zona … Sud / PROYECCION: Universal Transversal de Mercator.
  4. Recuadro DEPARTAMENTO / PROVINCIA / MUNICIPIO a la izquierda y CANTON / SECCION / ZONA a la derecha.
  5. PROYECTO: `URBANIZACION "<NOMBRE>"`.
  6. PROPIETARIO: nombre.
  7. **RELACION DE SUPERFICIES**: SUP. ESCRITURA, SUP. MENSURA (100.00% ambas), SUP. RESIDENCIAL, SUP. AREA VERDE, SUP. EQUIPAMIENTO, SUP. VIAS, TOTAL (100.00%), con m² y %. Los valores se copian de Excel a cajas de texto (en el video la tabla Excel se pega al lado como guía y luego se borra).
  8. A la izquierda de la relación: ARQUITECTO, SELLO COLEGIO DE ARQUITECTOS, ESCALA y FECHA (ABRIL 2026).
- Textos del rótulo en **Times New Roman** negrita, mayúsculas.

## 7. Exportar
Share › Export Layout › **PDF**, 300 dpi, "Output as image" con compresión JPEG, Compress vector graphics, **Export georeference information**, capas y atributos en el PDF. Nombre: `PLANO GENERAL URBANIZACION <NOMBRE>.pdf`.

## Diferencias con el generador `lotizar.py` / plantilla A0
- Aquí las calles son de **10 m** (no 9) y los lotes de cabecera son de 450 m²: si el proyectista dice "como La Florida", usa `--via 10` y esquinas de cabecera.
- Las manzanas llevan **esquinas redondeadas R = 5 m** y diagonal de triangulación: la plantilla aún no lo hace (ver "Aprendizajes pendientes" en SKILL.md). Hazlo con Fillet / arcpy o a mano.
- Calles del lindero = "CALLE COMPARTIDA"; interiores = "CALLE INNOMINADA".
- El rótulo del video dice "UTM Zona 20 Sud", pero las coordenadas (E ≈ 809 700) son de la **Zona 19 extendida**, como en todos sus planos. Pregunta antes de copiar "Zona 20"; por defecto, Z19S.
