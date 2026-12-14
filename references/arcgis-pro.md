# Urbanizaciones en ArcGIS Pro (cómo las hace el proyectista desde 2026)

Fuente: los proyectos de `<carpeta de planimetrías>`, analizados el 2026-12-08.
- Paquetes `.ppkx`: OTB Vía Oceánica III (planimetría nueva), Porvenir 2 (regularización) y Tubusyan (seguimiento catastral).
- Más el PDF de Carmelitas (octubre de 2026).
- Un `.ppkx` es un 7z: contiene `p30\*.aprx` y `commondata\default.gdb`. Para mirarlo sin abrir ArcGIS, extráelo con `py7zr` a una carpeta de trabajo.
- ArcGIS Pro 3.7 (licencia ArcInfo) está instalado. Su Python: `C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe`.

## Modelo de datos (una geodatabase por urbanización, UTM WGS84 19S, EPSG 32719)
| Feature class | Geometría | Campos clave | Simbología / etiqueta |
|---|---|---|---|
| Perimetro | polígono | SUPERFICIE | Borde rojo 168,0,0 de 2.5 pt, raya-punto |
| Vertice_Perimetro | punto | PUNTO, ESTE, NORTE | Etiqueta `$feature.PUNTO`. Alimenta la tabla de coordenadas |
| BMs | punto | PUNTO, ESTE, NORTE, ALTURA, CODIGO | Alimenta la tabla de BMs |
| Manzano | polígono | N_MANZANO (letra) | Borde negro de 2 pt. Letra dentro de un círculo |
| Predio | polígono | N_MANZANO, N_LOTE, SUPERFICIE, FUNCION, DEPARTAMENTO, PROVINCIA, SECCION, MUNICIPIO, DISTRITO, ZONA, OTB, PROPIETARIO | Etiqueta `"<CLR BLUE='200'>LOTE N°"&[N_LOTE]&"</CLR>"&VBNEWLINE&"S="&[SUPERFICIE]&" m²"` |
| Area_Verde | polígono | NRO, SUPERFICIE | Verde 112,168,0 con trama. `"AREA VERDE N°"&[NRO]&VBNEWLINE&"S="&[SUPERFICIE]&" m²"` |
| Area_de_Equipamiento | polígono | NRO, SUPERFICIE | Naranja 230,76,0 rayado. Etiqueta análoga |
| Eje_de_Via | línea | NOMBRE_Y_PERFIL | Raya-punto. Etiqueta, p. ej., "Calle Ucrania de 9.00 m." |
| Cota_Predio | línea | — | Lados de lote en azul discontinuo, etiquetados con Shape_Length |
| Quebrada | línea | — | Cian, 10 pt |
| Franja | polígono | BUFF_DIST | Buffer de 15 m de la quebrada (trama) |
| Franja_de_Seguridad | polígono | SUPERFICIE | Amarillo: la parte de la franja que cae dentro del perímetro |
| Radio, Esquina, Vertice, Triangulacion | línea/punto | — | Radio de esquina "R=5" y triangulación de los lotes irregulares |
| Construccion | polígono | — | Construcciones existentes en rojo |
| Ducto_de_Gas | línea | — | Naranja |
| Colindante_Linea / Colindante_Poligono | — | — | Linderos vecinos |

## Lámina (layout "PLANO", A0 horizontal de 1189 × 841 mm)
- **Mapa "MAPA"**: marco de 931 × 767 mm, a escala 1:500 a 1:1000 (Vía Oceánica a 1:600, Carmelitas a 1:750). Lleva grilla de coordenadas, norte y barra de escala.
- **Mapa "CROQUIS"**: croquis de ubicación a 1:16 000, con teselas de Google satélite (`https://mt1.google.com/vt/lyrs=s&x={col}&y={row}&z={level}`) y el perímetro relleno de rojo al 50%.
- **Abajo a la izquierda**: tablas de coordenadas del perímetro y de los BMs. Son *table frames* enlazados a Vertice_Perimetro y BMs, y se actualizan solos. Encima van las referencias (leyenda).
- **Perfiles de vía**: dibujos pegados de 6, 9, 10 y 20 m. En Carmelitas también aparecen 12, 9.5 y 4.5 m.
- **Panel derecho, de arriba abajo**:
  - Relación de áreas por manzano (tablas por manzana en columnas).
  - Totales por manzano, área verde y equipamiento.
  - Cuadro de cesión.
  - Croquis.
  - Sistema de referencia y ubicación (departamento Cochabamba, provincia Esteban Arze, sección Tercera, municipio Arbieto, distrito N°5, zona).
  - Título "PLANIMETRIA - OTB. X".
  - Sellos de aprobación del GAMA, arquitecto, relación de superficies, escala dinámica y fecha ("SEPTIEMBRE 2026").
- El proyectista pegaba las tablas del panel derecho como imágenes (EMF desde Excel). `planimetria_arcgis.py` las reemplaza por una sola imagen generada con los datos de la gdb.
- Los colindantes van como textos sueltos en el layout ("COMUNIDAD TAKCOLOMA", "QUEBRADA UCUMARI", "URBANIZACION ..."), rotados a lo largo del lindero.

## Relación de superficies (como la calcula el proyectista en 2026)
- **SUP. TOTAL ÚTIL = mensura − franja de seguridad**. Todos los porcentajes se calculan **sobre el útil**: residencial, AV, equipamiento y vías. La franja también se expresa en % del útil.
- Vías = útil − residencial − AV − equipamiento (por diferencia).

| Proyecto | Mensura (m²) | Franja | Residencial | AV | Equip. | Vías | Cesión |
|---|---|---|---|---|---|---|---|
| **Estándar desde 2026-12-08** | — | — | resto | **15%** | **5%** | **20%** | **40% (±2)** |
| Vía Oceánica III (sep-2026, 1:600) | 67 619.93 | 509.60 (0.76%) | 54.50% | 13.81% | 5.00% | 26.69% | 45.50% |
| Carmelitas (oct-2026, 1:750, A1) | 73 617.07 | quebrada Kogamarka | 64.25% | 9.73% | 4.51% | 21.51% | 35.75% |

- En 2026 la cesión aprobada fue de **35.75 a 45.5%**. Las vías pasan del 18% y el AV queda bajo el 23.6% literal (ver `reglamento.md`). Advierte siempre cuánto falta para el 44%.
- Lotes de Vía Oceánica: de 145 a 377 m², mediana 262. Porvenir y Tubusyan: mediana de 300 m².

## Flujo automático (lo que hace la skill)
1. `lotizar.py ... --geojson` genera la carpeta `<salida>_geojson`, con las capas y campos de arriba en EPSG 32719 y manzanas con letra.
2. Con el Python de ArcGIS Pro:
   ```
   "C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" scripts\planimetria_arcgis.py <salida>_geojson --salida <carpeta de proyectos>\X\arcgis --nombre "LAS FLORES" [--titulo 'OTB. "LAS FLORES"'] [--zona ANGOSTURA] [--distrito "N°5"] [--fecha "OCTUBRE 2026"] [--quebrada quebrada.geojson --franja 15] [--bms bms.csv] [--escala 750] [--sin-perfiles] [--sin-pdf] [--sobrescribir]
   ```
   - Copia `assets/arcgis/plantilla.gdb` (vacía) y `plantilla_planimetria.aprx` (lámina de Vía Oceánica III, ya sin datos ni nombres de colindantes) como `<NOMBRE>.gdb` y `<NOMBRE>.aprx`.
   - Carga las capas y llena los campos de ubicación del Predio.
   - Calcula SUPERFICIE y genera Cota_Predio (PolygonToLine + SplitLine).
   - Opcionalmente, crea la Quebrada, la Franja de 15 m y la Franja_de_Seguridad, y carga los BMs.
   - Escribe el título, la relación de superficies, la fecha, la zona y el distrito. Los colindantes quedan en blanco, para rotularlos a mano.
   - Dibuja el PNG de cuadros del panel derecho y elige una escala redonda que entre en el marco (500, 600, 750, 1000…). Centra el croquis.
   - Guarda el aprx y exporta el PDF. Devuelve un JSON con las superficies y los porcentajes.
   - Probado el 2026-12-08 con ArcGIS Pro 3.7: 96 lotes y 302 cotas, PDF A0 correcto.
3. El proyectista abre el `.aprx` para el acabado:
   - Colindantes y nombres de calles (editar NOMBRE_Y_PERFIL en Eje_de_Via).
   - Perfiles de vía que correspondan, radios R=5 y construcciones.
   - Mover etiquetas que se pisan.
- Si el diseño se ajustó a mano en AutoCAD, exporta las capas a GeoJSON o shapefile con los mismos nombres y campos, o impórtalas con *Export Features* desde el DWG: la plantilla y el script siguen sirviendo.
- Con el MCP `arcgis-pro`, que conecta con la sesión abierta de ArcGIS Pro: `ping`, `execute_python` (arcpy, con `proj` como proyecto abierto) y `export_layout` permiten hacer los ajustes en vivo.

## Lotizar a mano en ArcGIS Pro (herramientas equivalentes)
| Paso | AutoCAD | ArcGIS Pro |
|---|---|---|
| Perímetro desde puntos | PL por coordenadas | *XY Table To Point* → *Points To Line* → *Feature To Polygon*, o crear el polígono con *Absolute XY* (F6) |
| Vértices y tabla | CUADROCOORD | *Feature Vertices To Points* + *Add XY Coordinates* → Vertice_Perimetro, y un table frame en el layout |
| Franja de quebrada | OFFSET | *Buffer* de 15 m (Franja) → *Clip* con el Perímetro (Franja_de_Seguridad) → *Erase* para el área útil |
| Manzanas y calles | Rejilla, ALIGN | Ejes de vía + *Buffer* (ancho/2) → *Erase* del perímetro útil = manzanas. O la herramienta *Copy Parallel* / *Align Features* |
| Lotes | DIVIDE y líneas | Edición > *Divide* (por número de partes o área), *Split* con línea, *Subdivide Polygon* (área igual o ancho igual) |
| Esquinas | FILLET R5 | *Fillet* en la edición, o radio con curva tangente |
| Numerar | NUMLOTES | Calcular N_LOTE con Arcade/Python según el orden: desde la esquina SE, fila sur E→O y fila norte O→E |
| Superficies | LIST/AREA | *Calculate Geometry Attributes* (Área, m², 2 decimales) en SUPERFICIE |
| Cotas de lados | DIM | *Polygon To Line* + *Split Line At Vertices* → Cota_Predio, etiquetada con `Round($feature.Shape_Length,2)` |
| Cuadros | Tabla | *Summary Statistics* por N_MANZANO → Excel, o table frame |

## Otros dos tipos de trabajo en sus proyectos ArcGIS
- **Regularización (Porvenir 2)**: el Predio lleva SUP_ESCRITURA y DIFERENCIA. La etiqueta Arcade muestra la SUP. CALCULADA (`Shape_Area`), la SUP. ESCRITURA y la VARIACIÓN en colores. Sirve para comparar lo medido con los títulos. La lámina es un A0 vertical.
- **Seguimiento catastral (Tubusyan)**:
  - El Predio lleva CODIGO "manzano-lote", SUP_TOTAL_UTIL, PROPIETARIO, CI, FECHA y un estado CONSTRUCCION, con simbología por valores únicos: CONSTRUCCION verde, LIMPIO amarillo, MATERIAL azul.
  - **Contiene datos personales**: nunca copiarlos a la skill ni a archivos compartidos.

## Trabajo en vivo en la sesión abierta (2026-12-08)
- Con el MCP `arcgis` (`execute_arcpy_code`) y `scripts/arcgis_vivo.py`: `importar_lamina`, `copiar_capas`, `franja_restriccion`, `recargar`, `actualizar_lamina`, `rotulo_en_linea` y `volar`. Ver la sección 4c de SKILL.md.
- Importar una lámina de otro .aprx al proyecto abierto: `layout.exportToPAGX` + `ArcGISProject('CURRENT').importDocument(pagx)`. Trae también los mapas de sus marcos.
- Restricción lineal (tren, carretera, quebrada):
  - Buffer FULL/ROUND/dissolve de 15 m a cada lado, que va a **Franja**.
  - Su intersección con el terreno va a **Franja_de_Seguridad**.
  - Terreno − buffer = **Perimetro** (perímetro útil) y sus vértices.
  - La relación de superficies pone la mensura (terreno completo) en 100.00%, y la franja y el resto en % del útil.


## Ediciones en vivo sobre la gdb (TREN V5, 2026-12-13)
Todo con `execute_arcpy_code` del MCP `arcgis`, en la gdb de la urbanización (nunca en las capas del proyectista). Después de cada edición: `TruncateTable(Cota_Predio)` + `pa.cotas_predio(gdb)`, `av.actualizar_lamina(...)` y revisar un recorte del PNG.
- **Fusionar AV + lote y partir en 2**: rectángulo del lote sin ochave = `MinimumBoundingGeometry(lote, RECTANGLE_BY_AREA)`; unión con la AV; dirección del frente = lado corto del rectángulo; bisección de una línea perpendicular al frente hasta tener dos mitades de igual área. La mitad que toca al lote anterior conserva el número; la otra entra con el siguiente y los demás números del manzano suben en 1. Borrar la AV y renumerar `Area_Verde.NRO` de 1 a n; borrar el arco de `Radio` que tocaba el lote; unir la superficie al polígono de `Manzano`.
- **Eliminar una calle lateral**: franja = Buffer FLAT de medio ancho del eje ∩ Perímetro, más la AV suelta del otro lado y el hueco del ochave del lote de cabecera. Se corta con la prolongación del lindero común (fondo) de los dos lotes de cabecera (`geometry.cut`). Borrar el eje de `Eje_de_Via`, la AV y los radios que tocan la franja.
- **Quitar una muesca**: buffer FLAT de medio ancho del eje de la calle **prolongado 60 m** por ambos extremos y restarlo del lote y del manzano.
- Los cuadros, las cotas y la relación de superficies se recalculan solas con `actualizar_lamina`; las vías salen por diferencia.
