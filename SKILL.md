---
name: urbanizaciones
description: Diseño, revisión y graficación de urbanizaciones, fraccionamientos y lotizaciones (Arbieto / Distrito 5 Angostura, Cochabamba, Bolivia; UTM WGS84 Z19S). Úsala SIEMPRE que se hable de urbanizar, lotizar, fraccionar, parcelar o subdividir un terreno; de manzanas, lotes, calles, áreas verdes, equipamiento o cesiones; de planimetrías, relación de áreas o planos de urbanización; o de revisar si una urbanización "cumple" la norma (OM 1061/91), aunque no se nombre la skill. Genera el anteproyecto en DXF desde el perímetro (CSV, DXF o KML) con scripts propios y lo lleva a AutoCAD (DXF, LISP urb_tools) o a ArcGIS Pro (geodatabase + lámina A0 con relación de superficies y PDF). Sirve para cualquier planimetría, cuadro de áreas o lotización en ArcGIS Pro o AutoCAD, también EN VIVO en ArcGIS Pro (MCP arcgis): franja de 15 m de vías férreas, carreteras o quebradas, frente de lotes, AV al fondo, sin calles muertas.
---

# Urbanizaciones (fraccionamientos) para el proyectista

El proyectista trabaja con urbanizaciones del municipio de **Arbieto** (provincia Esteban Arce, Cochabamba): Distrito 5 Angostura y D4 Takoloma. Diseña algunas y revisa otras ("cumple / no cumple / ajustar").
Sus proyectos anteriores están en `<carpeta de proyectos>\PLANIMETRIAS_D5`, y la norma en `<carpeta de proyectos>\OM_1061_REGLAMENTO_GENERAL_urbanizmo.pdf`.

Trabaja en **dos programas**:
- **AutoCAD**: proyectos hasta 2025, DWG en `PLANIMETRIAS_D5`.
- **ArcGIS Pro**: planimetrías de 2026 (Vía Oceánica III, Carmelitas, Porvenir, Tubusyan), en `<carpeta de planimetrías>`.

El diseño sale del mismo generador; la entrega va en el programa que pida. Si no lo dice, pregunta: "¿AutoCAD o ArcGIS Pro?".

Lee antes de diseñar:
- `references/reglamento.md`: cesiones por densidad, perfiles de vía, lote mínimo, relación frente/fondo, nomenclatura y contenido exigido del proyecto.
- `references/estilo-planos.md`: cómo se ven sus láminas (A1, panel de ubicación, tablas, colores, rótulos) y sus patrones de diseño.
- `references/arcgis-pro.md`: el modelo de datos de su geodatabase (Predio, Manzano, Area_Verde…), las etiquetas Arcade y la lámina A0. También la relación de superficies sobre el área útil, la franja de seguridad de 15 m y la lotización manual en ArcGIS.
- `references/graficacion-arcgis-video.md`: **formato de graficación en ArcGIS Pro** sacado del video "FORMATO DE URBANIZACION" (La Florida, abril 2026). Cubre el Excel de cesiones 20/5/15/60, las capas (MANZANOS, LOTES, EJE_DE_VIA, RADIO, TRIANGULACION, LOTES_SplitLine, vértices), Divide y Sequential Numbering, esquinas Fillet R=5 m, etiquetas ("LOTE Nº n / 300.00 m²", "Mz-A", "CALLE INNOMINADA/COMPARTIDA DE 10.00 mts."), la lámina con croquis de ubicación, relación de superficies, tabla de coordenadas, referencias y la exportación a PDF. Léela antes de graficar o armar cualquier lámina en ArcGIS.
- `references/edicion-vivo-autocad.md`: correcciones en vivo en AutoCAD a partir de capturas marcadas (plano TREN, 2026-12-14). Cubre los criterios aprendidos, la librería `scripts/urb_vivo.lsp` y la regeneración de las tablas.
- `references/lotizacion-manual-autocad.md`: el método manual en AutoCAD, tomado de un video de lotización. Cubre manzana módulo, ALIGN a la calle existente, ajuste al lindero, BOUNDARY, numeración y cuadros. También explica las herramientas `scripts/urb_tools.lsp` (MODLOTE, NUMLOTES, CUADROMZ, CUADROCOORD) y cómo llamarlas desde el MCP.

## 1. Datos que hay que pedir (solo los que falten)
1. **Perímetro**: CSV de vértices (P,E,N o P,N,E,Z,D; el Norte se reconoce solo por magnitud), DXF con la polilínea o KML (convertir con `leer_kml` del MCP google-earth). También sirve desde TBC o Infinity: `exportar_puntos_csv`.
2. **Nombre** de la urbanización, **propietario** y lugar (OTB, comunidad), además de la superficie según escrituras si es distinta de la mensura.
3. **Lote tipo**: por defecto **12 × 25 = 300 m²**, su estándar medido en más de 1 500 lotes. La manzana resultante mide 50 m de ancho por 96 m de largo, con 8 lotes por fila. Alternativas: 10 × 25 = 250 m² (Carmelitas) o esquinas de 15 m (`--frente-esquina 15`). Mínimo 200 m².
4. **Vías**: local de 9 m (1.5 + 6 + 1.5) y colectora de 12 m. Preguntar si hay un camino, río o torrentera que respetar, o una calle de urbanización vecina con la que empalmar (Art. 92).
5. **Cesión**: no hace falta preguntarla. Ver el recuadro de abajo.
6. **Quebradas, ríos, vía férrea o carreteras**: franja de seguridad de 15 m a cada lado. Se resta de la mensura para obtener la SUP. TOTAL ÚTIL, y los porcentajes se calculan sobre el útil.
7. **Programa de entrega**: AutoCAD o ArcGIS Pro.

> **Cesión estándar para TODOS los trabajos (decisión del proyectista, 2026-12-08)**: **40% de cesión = 15% área verde + 5% equipamiento + 20% vías**, sobre la superficie total útil (mensura − franja de seguridad).
> - **El equipamiento es SIEMPRE 5.00% exacto, en un solo predio** (el proyectista, 2026-12-08: "si o si 5%"). `lotizar.py` lo toma de una sola manzana y, si falta, lo completa cortando el área verde contigua (o lotes vecinos), con `partir_area`.
> - **El área verde puede quedar algo menos del 15%** por acomodo de lotes u otra razón. Las **vías pueden quedar algo más o algo menos del 20%**. Diseña hacia esos números y repórtalos con su desvío.
> - El Cuadro 1 de la OM 1061/91 (44% a 270 hab/ha) solo se usa si el proyectista lo pide o si el municipio lo exige (`--norma --densidad 270`).
> - Si las vías salen por encima de 22%, revisa el trazado (otra orientación, manzanas más largas) antes de recortar el área verde por debajo de 13%.

> **Reglas de diseño del proyectista (correcciones del 2026-12-08 sobre el ejemplo LOTE)**:
> 1. **Restricciones lineales** (vía férrea, carretera, quebrada, ducto): buffer de **15 m a cada lado del eje**. La parte del buffer dentro del terreno es la Franja_de_Seguridad. **El perímetro de la urbanización es el terreno menos el buffer** (respeta la franja), y sobre ese perímetro útil se lotiza.
> 2. **El frente va con lotes, nunca con área verde.** El lado que da a la carretera, al tren o a la calle existente lleva lotes mirando a esa vía. El AV y el equipamiento van **al fondo**.
> 3. **Sin calles muertas**: al fondo, las calles que solo dan a AV o equipamiento se eliminan y pasan a AV. Así se ganan lotes.
> 4. **Sin manzanas sueltas**: una manzana triangular de 1–2 lotes en una esquina se une a la vecina y desaparece la calle entre ambas. Los lotes pueden pasar de 300 m² o quedar algo por debajo, pero **nunca menos de 200 m²**.
> 5. Si estas reglas bajan la cesión por debajo de 38%, díselo con los números (en el ejemplo quedó en 35.18%) y ofrece la corrección, por ejemplo pasar 1–2 lotes al equipamiento.
>
> **Más reglas del proyectista (urbanización TREN V5, 2026-12-13)**:
> 6. **Entrada principal de 12 m**: la calle perpendicular al frente (tren/carretera) más central sale con 12 m y va del frente al fondo (`--entrada-principal --colectora 12`). Las demás calles son de 9 m.
> 7. **Ochaves (R=5 m) SOLO en cruces de dos vías.** Las esquinas de manzana que chocan con el lindero del predio quedan vivas, en ángulo recto. `lotizar.py` ya lo hace solo.
> 8. **Lotes**: 300 m² por defecto; mínimo 200 y máximo 399.99 (`--lote-min 200 --lote-max 399.99`); los de esquina con al menos 250 m².
> 9. **Retoques típicos que pide después** (se hacen en vivo en la gdb, ver `references/arcgis-pro.md` § "Ediciones en vivo"):
>    - Área verde suelta al costado de un lote de fin de fila: fusionarla con ese lote, sin ochave, y partir el conjunto en 2 lotes de igual área (corte paralelo a los linderos de los lotes); luego renumerar el manzano.
>    - Calle lateral que solo sirve a la cabecera de un manzano contra el lindero: eliminarla. Su franja (más la AV suelta del otro lado) se reparte entre los dos lotes de cabecera, cortando en línea con el fondo común de esos lotes; si una mitad queda bajo 200 m², preguntar (la opción que eligió el proyectista fue agrandar el lote vecino aunque pase de 399.99 y hacer un lote nuevo con la otra mitad).
>    - Muescas o escalones que quedan en un lote: cortarlos prolongando en línea recta el borde de la calle (buffer del eje extendido) hasta el lindero, para que el lote sea regular.
>
> **Reglas del plano TREN en AutoCAD (2026-12-14, detalle en `references/edicion-vivo-autocad.md`)**:
> 10. **Ninguna calle entre la cabecera de una manzana y el lindero**: se elimina, la manzana llega al lindero y los lotes de cabecera absorben la franja (prolonga en línea recta los bordes de calle y las divisiones hasta el lindero).
> 11. **Toda AV suelta junto a un lote se vuelve lote**: se fusiona con el lote, sin ochave, se parte en 2 lotes iguales y se renumera la manzana.
> 12. **Cabeceras grandes (400–525 m²)**: se juntan los 2 lotes de cabecera y se sacan **3 lotes iguales**. El proyectista acepta lotes de ~240 m² en cabecera.
> 13. **Ochaves R=5**: los 4 en cada cruce (revisa que no falte ninguno) y también donde una calle llega a la **franja de seguridad** del tren. Se quitan si la calle desaparece y la esquina queda contra el lindero.
> 14. **Cesiones juntas al fondo**: AV y equipamiento en una sola zona. El **equipamiento va pegado al lindero, 5.00 % exacto, como franja a lo largo de la calle**, y el AV detrás. Puede eliminarse una manzana chica del fondo para lograrlo.
> 15. **La cesión total puede quedar en ~37 %** si las vías bajan al quitar calles muertas, siempre que AV ≥ 15 % y equipamiento = 5 %. Repórtalo.
> 16. Después de cada cambio, actualiza la **relación de superficies** de la lámina (tablas de lotes por manzana, totales, cesión y relación). Usa la suma de los lotes.
>
> Comando típico con todas las reglas (1–14): `lotizar.py util.csv --geojson --alinear-con <lado del tren/carretera> --ancho-calle-existente 15 --todas-las-reglas`
> `--todas-las-reglas` equivale a `--av-al-fondo --fusionar-chicas 2 --cerrar-vias-muertas --entrada-principal --absorber-cabeceras --av-sueltas-a-lotes --eq-franja --ochave-franja --lote-max 399.99`.

Si el proyectista dice "como siempre" o "rápido", usa los valores por defecto y dilo en una línea.

## 2. Generar el anteproyecto (scripts, sin AutoCAD)
```
python -I "%USERPROFILE%\.claude\skills\urbanizaciones\scripts\lotizar.py" PERIMETRO.csv --nombre "URBANIZACION X" --salida <carpeta de proyectos>\<carpeta>\urb_x [--geojson --codigo-manzana letra|numero --frente 12 --fondo 25 --lotes-fila 8 --frente-esquina 15 --via 9 --colectora 12 --colectora-cada 3 --angulo <grados> --lote-min 200 --sup-escrituras <m2> --cesion 40 --av 15 --eq 5 --vias-obj 20 --tolerancia 2 --alinear-con U2-U3 --ancho-calle-existente 15 --av-al-fondo --fusionar-chicas 2 --cerrar-vias-muertas --sin-optimizar --norma --densidad 270 --radio 5 --sin-triangulacion --estilo florida|clasico]
```
- **Formato La Florida (por defecto desde 2026-12-10)**: esquinas de manzana redondeadas con R = 5 m (`--radio`, 0 = esquinas vivas), arcos en la capa RADIO con "R=5m", diagonal de cada manzana en TRIANGULACION con su longitud, rótulos "LOTE Nº n / 300.00 m²", "Mz-A" y "CALLE INNOMINADA DE x mts." (o "CALLE COMPARTIDA" si el eje corre por el lindero). Los lotes de esquina se recortan al radio (300 → ~294.6 m²) y ese pedazo pasa a vías. `--estilo clasico` vuelve a "Lote n / Sup.=" y "Calle de 9 mts.". Si el proyectista pide "como La Florida", agrega `--via 10`.
- Con un DXF de perímetro, usar `PLANO.dxf --capa <capa>`: toma la polilínea más grande de esa capa.
- **Si un lindero es una calle existente** (camino, avenida o calle de la urbanización vecina), usar `--alinear-con P3-P4 [--ancho-calle-existente 12]`. Es el ALIGN del video: las manzanas quedan paralelas a esa calle, la rejilla arranca desde ella y los lotes de esa orilla dan frente a la calle. Pregunta siempre si hay una.
- **Validado el 2026-12-08** con el perímetro real de Mirador (130 108.25 m²):
  - El generador dio 236–241 lotes de 12 × 25 frente a unos 230 del proyectista, con 55.6% residencial y 44.4% de cesión.
  - La superficie y los rumbos de la planilla coincidieron exactamente con el plano original.
  - El DXF abre en AutoCAD 2021 con todas las capas.
- Produce `urb_x.dxf` en coordenadas UTM reales, `urb_x_lotes.csv` (manzana, lote, superficie, frente) y `urb_x_resumen.json`. El resumen trae los porcentajes, `objetivo_pct`, `desvio_pct` y `dentro_de_tolerancia` frente al 40/15/5/20.
- Opciones de las reglas de diseño:
  - `--av-al-fondo`: el AV y el equipamiento van a las manzanas más alejadas de la calle de `--alinear-con`. Los sobrantes del frente se convierten en lotes o se suman al lote vecino.
  - `--fusionar-chicas N`: une las manzanas de N lotes o menos a la vecina de su fila, sin la calle intermedia. Reparte el terreno en lotes de igual área, sin bajar de `--lote-min`.
  - `--absorber-cabeceras` (regla 10/12): si al otro lado de la calle de cabecera no hay lotes, la calle desaparece. La franja hasta el lindero se reparte entre 1 o 2 lotes de cabecera por fila, eligiendo el reparto más cercano a 300 m². Así 2 lotes grandes pasan a 3.
  - `--av-sueltas-a-lotes` (regla 11): todo remanente pegado al costado de un lote se fusiona con ese lote (o con el lote y su vecino) y se parte en lotes iguales con frente ≥ 8 m. Además, las astillas de AV menores de 200 m² que quedan tras cerrar las calles muertas se pegan al lote vecino.
  - `--eq-franja` (regla 14): junta AV y equipamiento en la zona de cesión del fondo. El equipamiento es la franja de abajo de esa zona, pegada al lindero, con área exacta.
  - `--ochave-franja` (regla 13): pone ochave R=5 también donde una calle llega a la franja del tren o a la calle de `--alinear-con`.
  - El stderr informa cuántas veces actuó cada regla (`Regla cabeceras_sin_calle: 4`…).
  - `--cerrar-vias-muertas`: divide las calles en celdas de la grilla. Un tramo se queda si da frente a lotes; un cruce, si une al menos dos tramos que se quedan. El resto pasa a AV. Una segunda pasada aprovecha esa AV para liberar manzanas y ganar lotes.
- **Optimiza solo** salvo que se den `--angulo` o `--sin-optimizar`. Con `--alinear-con`, el ángulo queda fijo y solo prueba desfases de la rejilla:
  - Prueba unas 60 variantes: el lado largo, la dirección de cada lado del perímetro, ángulos cada 15° y desfases de la rejilla.
  - Elige la que queda dentro del 40 ± 2% con más lotes.
  - Ejemplo (2026-12-08, terreno de prueba de 5.4 ha): el lado largo daba 92 lotes y 47% de cesión; la variante elegida dio 104 lotes y 41.5% (AV 15.1, equipamiento 5.5, vías 20.9). Tarda unos 10 s.
- Capas del DXF: PERIMETRO, MANZANAS, LOTES, RADIO, TRIANGULACION, EJES_VIA, AREA_VERDE, EQUIPAMIENTO, TXT_MANZANA, TXT_LOTE, TXT_SUP, TXT_VIAS, COTAS_LOTES, VERTICES, RETICULA y CUADROS.
- Los cuadros (relación de áreas, coordenadas, detalle por manzanos) se dibujan a la derecha del plano, en el modelo.
- Cómo funciona el algoritmo:
  - Arma una rejilla de manzanas de 2 filas, orientada al lado largo del terreno, y la recorta con el perímetro.
  - En los bordes deja manzanas de una sola fila.
  - Fusiona los lotes recortados que no cumplen; los que siguen sin cumplir pasan a remanente y se suman al área verde.
  - Pone el equipamiento en la manzana más central y completa el área verde con las manzanas de menor rendimiento.
  - Nombra las manzanas A, B, C… por filas desde el sur, como en 2026 (con `--codigo-manzana numero` quedan M-1, M-2, como en 2019), y los lotes en sentido antihorario desde la esquina sureste de cada manzana.
- **Itera**: prueba 2–4 variantes (`--angulo`, `--desfase-x/-y`, `--lotes-fila`, `--frente`) y compara lotes, % residencial y cumplimiento. Muestra la mejor. Para ver una variante:
  `python -I scripts\vista_previa.py urb_x.dxf urb_x.png` (con zoom: agregar `130 x0,y0,x1,y1 z`). Mira la imagen antes de mostrarla.
- Es un **anteproyecto**: no conoce ríos, pendientes, construcciones existentes ni calles vecinas. Si los hay, recorta el perímetro útil (faja de río, Art. 47/51) antes de lotizar, o ajusta en AutoCAD después.

## 3. Revisar una urbanización ajena ("¿cumple?")
```
python -I scripts\revisar.py PLANO.dxf --capa-lotes <capa> --capa-perimetro <capa> --capa-av "<capa AV>,<capa EQ>" --lote-min 200 --densidad 270
```
**DWG a DXF sin abrir AutoCAD** (rápido y en lote; trabaja sobre una copia para no tocar el original):
```powershell
$core = "C:\Program Files\Autodesk\AutoCAD 2021\accoreconsole.exe"
"FILEDIA 0`n_.DXFOUT `"C:\ruta\salida.dxf`" _V 2013 16`n_.QUIT _Y" | Set-Content -Encoding ASCII conv.scr
& $core /i "C:\copia\plano.dwg" /s conv.scr /l es-ES
```
- Falla si la ruta tiene tildes (Bonbori "PRINCIPÁL"): copia el archivo con un nombre sin tildes.
- Archivos muy pesados (Olimpo, 46 MB) pueden salir truncados: ábrelos con el MCP `autocad`.
- Para medir lotes de un DXF: polilíneas cerradas de 100 a 700 m², de las que sale el rectángulo mínimo (frente × fondo). Para medir manzanas: une los lotes con un buffer de 0.3 m.
Además, revisar a mano:
- Cesión frente al estándar del proyectista: **40% (AV 15 + equipamiento 5 + vías 20, ±2)**. Si el municipio lo pide, compara también con el Cuadro 1 de la OM 1061/91 (44% a 270 hab/ha).
- Lotes ≥ mínimo, con frente ≥ 8 m y fondo entre 1.5 y 3.5 veces el frente.
- Esquinas ≥ 200 m².
- Pasajes sin salida ≤ 80 m con cul-de-sac de 12 m.
- Fajas de río o torrentera fuera del cómputo.
- Tabla de coordenadas con E/N no intercambiados.
- Suma de los lotes por manzana igual al total residencial.

Entrega la lista de observaciones con la manzana, el lote y la corrección propuesta.

## 4. Llevarlo a AutoCAD y armar la lámina
- MCP `autocad`: `estado_autocad`, después `abrir_dibujo` del DXF y `captura_dibujo` para verificarlo.
- En esta PC está AutoCAD 2021 (`C:\Program Files\Autodesk\AutoCAD 2021`). Si `iniciar_autocad` responde "No hay una version compatible" (pasó el 2026-12-07, antes de reinstalarlo), entrega el DXF con su vista previa PNG y dilo claramente.
- Lámina: **Layout** A1 horizontal. El plano en una ventana a 1:1000 (o 1:500). Todos los textos del panel derecho van en espacio papel, según `references/estilo-planos.md`:
  - Mapas de ubicación departamental y provincial.
  - Imagen de ubicación (Esri World Imagery en UTM 19S).
  - Título, propietario, detalle por manzanos, relación de áreas, coordenadas, perfil de vía, técnico, sello, escala y fecha.
- Imprimir a PDF con `-PLOT` por LISP. Ver la memoria de planos en Layout: `exportar_pdf` del MCP dio PDF en blanco en Layout.
- **Correcciones en vivo sobre un plano abierto** (el proyectista manda una captura marcada): carga `scripts/urb_vivo.lsp` y sigue `references/edicion-vivo-autocad.md`. Ahí están cómo leer sus marcas, las funciones (`urbv:partir`, `urbv:unir-mz`, `urbv:renumerar`, `urbv:dibujar-lotes`, `urbv:ochave`, `urbv:sombrear`, `urbv:imagenes`), cómo regenerar las tablas del Layout y las trampas: mayúsculas en AutoLISP, `entmake` que cae en el Layout y PEDIT que se cuelga.
- Para corregir o renumerar en AutoCAD después de ajustes manuales, carga `scripts/urb_tools.lsp` y usa sus funciones `urb:*` con `ejecutar_lisp`, según `references/lotizacion-manual-autocad.md`.
- Antes de sobrescribir un DWG o PDF existente, pregunta.

## 4b. Llevarlo a ArcGIS Pro y armar la planimetría
1. Genera el anteproyecto con `--geojson` (sección 2).
2. Ejecuta el script con el **Python de ArcGIS Pro**, no con el Python normal:
```
"C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" "%USERPROFILE%\.claude\skills\urbanizaciones\scripts\planimetria_arcgis.py" <carpeta de proyectos>\<carpeta>\urb_x_geojson --salida <carpeta de proyectos>\<carpeta>\arcgis --nombre "X" [--titulo 'OTB. "X"' --zona ANGOSTURA --distrito "N°5" --fecha "ENERO 2027" --quebrada q.geojson --franja 15 --bms bms.csv --escala 750 --sin-perfiles]
```
   - Crea `X.gdb` y `X.aprx` a partir de `assets/arcgis/`: una plantilla vacía con la simbología, las etiquetas y la lámina A0 de Vía Oceánica III.
   - Carga las capas y calcula SUPERFICIE, las cotas de los lotes y la relación de superficies.
   - Dibuja los cuadros del panel derecho, elige una escala redonda, centra el croquis y exporta el **PDF**.
   - No sobrescribe nada sin `--sobrescribir`. Pregunta al proyectista antes de usar esa opción en una carpeta suya.
3. Mira el PDF antes de entregarlo (renderízalo a PNG con pymupdf).
4. Queda para hacer a mano en ArcGIS Pro:
   - Colindantes (los textos quedan en blanco).
   - Nombres de calle (campo NOMBRE_Y_PERFIL).
   - Perfiles de vía que correspondan y radios R=5.
   - Mover las etiquetas que se pisan.

   Si ArcGIS Pro está abierto, hazlo en vivo con el MCP `arcgis`, según la sección 4c.
- En `references/arcgis-pro.md` están la lotización manual en ArcGIS (Buffer/Erase, Divide, Subdivide Polygon, Calculate Geometry…), la regularización (superficie de escrituras frente a la calculada) y el seguimiento catastral.

## 4c. Trabajar EN VIVO en la sesión abierta de ArcGIS Pro (MCP `arcgis`)
Cuando el proyectista dice "en vivo" o "en la sesión abierta", o quiere ver cómo se mueve el mapa:
- Conecta con `ping` del MCP **`arcgis`** (add-in en `http://127.0.0.1:6520/mcp`).
  - El MCP antiguo `arcgis-pro` (`mcp__arcgis-pro__ping`) se colgó el 2026-12-08: no lo uses.
  - Si `ping` no responde, pide al proyectista que reinicie el servidor MCP o abra ArcGIS Pro.
- Luego `get_layers`. Todo lo demás se hace con `execute_arcpy_code` y el módulo `scripts/arcgis_vivo.py`:
```python
import os, sys, importlib
sys.path.insert(0, os.path.expanduser(r"~\.claude\skills\urbanizaciones\scripts"))
import arcgis_vivo as av; importlib.reload(av)
```
1. **Lámina en el proyecto abierto**:
   - Genera con `planimetria_arcgis.py` (sección 4b) en una carpeta nueva junto al proyecto, por ejemplo `<carpeta de ArcGIS>\<proy>\urbanizacion\arcgis`.
   - Después ejecuta `av.importar_lamina(aprx, "PLANO URB X")`, que importa vía `.pagx` la lámina y los mapas "MAPA URB X" y "CROQUIS URB X".
   - Y `av.copiar_capas("MAPA URB X", "<mapa de trabajo>")`, que copia las capas con su simbología al mapa donde está el terreno.
2. **Franja y perímetro útil**:
   - `r = av.franja_restriccion(mapa, "LOTE", "tren", gdb, 15, csv_util)` carga Franja, Franja_de_Seguridad y Perimetro_Util, y escribe el CSV.
   - `r["lado_frente"]` es el lado que da a la línea, para `--alinear-con`.
3. **Lotizar** en Bash con `lotizar.py csv_util --geojson --alinear-con <lado_frente> --ancho-calle-existente 15 --todas-las-reglas`. Mira la vista previa. Trabaja en una carpeta nueva por versión (`urbanizacion_vN`) para no pisar las anteriores.
4. **Recargar**: `av.recargar(mapa, gdb, carpeta_geojson, ubic)` vacía la gdb y carga capa por capa, con pausas. El Perímetro queda como el polígono útil.
   - `ubic` = dict(DEPARTAMENTO, PROVINCIA, SECCION, MUNICIPIO, DISTRITO, ZONA, OTB, FUNCION="RESIDENCIAL", PROPIETARIO).
   - `recargar` **no** recarga Radio ni Triangulacion: vacíalas y cárgalas aparte con `planimetria_arcgis.cargar_geojson`.
   - Franja_de_Seguridad puede quedar vacía: insértale la intersección buffer ∩ terreno.
   - `pa.cotas_predio(gdb)` **duplica** si no vacías antes `Cota_Predio` (TruncateTable).
   - Para cargar las capas con simbología en el mapa del proyectista sin tocar sus capas: `layer.saveACopy(x.lyrx)` desde el .aprx generado y `mapa.addLayer(LayerFile)`. La lámina: `av.importar_lamina(aprx, "PLANO URB X")`.
5. **Lámina**: `av.actualizar_lamina("PLANO URB X", gdb, r["mensura"], r["franja"], png, pdf)`.
   - Llena la relación de superficies (mensura 100.00% y el resto sobre el útil) y los cuadros.
   - Elige la escala y anima el marco del mapa.
   - `av.rotulo_en_linea(...)` pone "LINEA FERREA - FRANJA DE SEGURIDAD 15 m" paralelo a la vía.
- **Muéstralo paso a paso**:
  - Antes de cada paso, una línea de lo que vas a hacer.
  - Mueve la cámara con `av.volar(camara, x, y, [escalas])`: es `mapView.camera` en el mapa o `mapFrame.camera` en la lámina.
  - Verifica con `activeView.exportToPNG(...)` o `layout.exportToPNG(...)` y mira la imagen. Si sale vacía, vuelve a exportar tras un pequeño cambio de escala (`camera.scale *= 1.0001`): la vista no había terminado de dibujar.
- Las capas del proyectista en ese proyecto, como LOTE, tren o las de Map4, **no se tocan**: todo se escribe en la gdb de la urbanización.
- No guardes el `.aprx` del proyectista sin preguntar.

## 5. Antes de entregar, verifica
- Que la suma lotes + AV + equipamiento + vías dé el total (el resumen JSON lo calcula).
- Que el **equipamiento sea 5.00% exacto y una sola pieza** (`Area_de_Equipamiento` con 1 entidad). Esto no admite tolerancia.
- Que la cesión quede cerca del **40% (15/5/20)**: el AV puede bajar algo y las vías moverse algo. Si no:
  - Con el AV alto (por remanentes de borde), prueba otra variante o `--lotes-fila`.
  - Con las vías altas, usa manzanas más largas o menos colectoras.
  - Con la cesión baja, sube el AV.
- Que no queden lotes sin acceso a calle, lotes bajo el mínimo ni astillas de AV ilegibles (menos de 30 m²): fusiónalas a un lote o a una manzana.
- Que la tabla de coordenadas use ESTE de 6 cifras y NORTE de 7.
- Reglas del proyectista:
  - Ningún lote bajo 200 m².
  - El frente a la vía, al tren o a la carretera, todo de lotes y sin AV.
  - AV y equipamiento al fondo.
  - Ninguna calle que solo lleve a AV o equipamiento.
  - Ninguna manzana suelta de 1–2 lotes.
  - Ninguna AV suelta junto a un lote y ninguna calle entre la cabecera y el lindero.
  - Los 4 ochaves en cada cruce y en la llegada a la franja del tren, y ningún ochave contra el lindero.
  - Equipamiento pegado al lindero y junto al AV, en una sola zona al fondo.
  - El perímetro respeta la franja de 15 m.

## Aprendizajes pendientes
- El 2026-12-08 se analizaron 17 de los 18 DWG de `PLANIMETRIAS_D5`: medidas y láminas en `estilo-planos.md`. Faltan Olimpo I y II (salieron truncados) y Bonbori Fracción 9 (por la tilde en el nombre).
- El generador no hace ochavos ni calles curvas por pendiente (estilo Bombori). En terrenos con pendiente, recorta antes las zonas con más de 30° y las quebradas.
- Desde el 2026-12-10 el generador crea Radio y Triangulacion (GeoJSON + gdb, rotulados por la plantilla); aún no crea Esquina ni los lotes de cabecera de ~450 m² girados a la calle transversal. Cómo los hace el proyectista a mano (Fillet de 5 m en MANZANOS, arco en RADIO, diagonal en TRIANGULACION): `references/graficacion-arcgis-video.md`.
- Los perfiles de vía de la plantilla son los de Vía Oceánica (6, 9, 10 y 20 m). Ocúltalos con `--sin-perfiles` si no corresponden.
- Las reglas de diseño del recuadro de la sección 1 y el trabajo en vivo (4c) salen del ejemplo LOTE del 2026-12-08, en el proyecto <proyecto ArcGIS de prueba> (polígono LOTE y capa tren). Versiones:
  - v2: 102 lotes (franja recortada).
  - v3: 101 lotes, frente al tren y AV al fondo.
  - v4: 107 lotes, sin calles muertas y con la manzana C unida a la B.
- `--cerrar-vias-muertas` puede dejar una calle que corre entre dos AV si en un extremo da frente a algún lote: revísalo en la vista previa.
- Con `--alinear-con`, el equipamiento puede quedar bajo el 5% (3.5% en el ejemplo), porque `tomar` pasa lotes enteros: revísalo.
- **Exportar la lámina tras recargar sale en blanco** si se exporta enseguida: cambia `mapFrame.camera.scale *= 1.0001`, espera 3–4 s y repite hasta que el PNG pese lo normal (~1 MB a 60 dpi). `actualizar_lamina(..., pdf=...)` exporta antes de que dibuje: vuelve a exportar el PDF al final.
- `actualizar_lamina` necesita la mensura y la franja reales (`terreno.area`, `franja.area`); si no, la relación pone mensura = útil y franja 0.
- Con `--alinear-con` y la entrada de 12 m el AV tiende a quedar en 12.5–13% (TREN V5: 104–106 lotes, cesión 36.7–38.3%). Avísalo y ofrece pasar lotes del fondo a AV.
- Desde el 2026-12-14 `lotizar.py --todas-las-reglas` aplica las reglas 10–14. Prueba sobre el perímetro TREN (`urb_tren_v1/util.csv`, `--alinear-con U3-U4`):
  - Antes: 104 lotes, AV 13.1 %, 7 AV sueltas.
  - Después: 104–105 lotes, AV 15.1–15.5 %, equipamiento 5.00 % pegado al lindero, vías 18.1 %, cesión 38.2–38.6 %, sin AV sueltas.
  - Con las opciones viejas el resultado no cambia.
  - Lo que aún no hace:
    - Eliminar una manzana chica rodeada de cesión (la Mz-H que quitó el proyectista).
    - Las cuñas de borde de 200–260 m² cuya punta da a la calle: el corte deja frentes de menos de 8 m y se quedan como AV.
    - Sin `--alinear-con` el diseño no tiene frente, y las reglas 13–14 rinden menos.
  - Los retoques finales van en vivo con `urb_vivo.lsp`.
- Anota aquí cada corrección que haga el proyectista en un proyecto real.
