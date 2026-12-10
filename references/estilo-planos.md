# Estilo de los planos de urbanización del proyectista

Basado en `<carpeta de proyectos>\PLANIMETRIAS_D5`: Carmelitas (sep. 2019), Takoloma/Angostura ("PROYECTO ULTIMO CORREGIDO"), OTB 25 de Mayo (plano georreferenciado, nov. 2018) y Olimpo (perímetro sobre imagen).
En 2019 los dibujos se hacían en **Vectorworks** (.vwx/.mcd, bloques `VW_*`) y se exportaban a DWG/DXF. Ahora se trabaja en AutoCAD (MCP `autocad`).

## Datos fijos del lugar
- Departamento **Cochabamba**, provincia **Esteban Arce**, municipio **Arbieto**, **tercera** sección. Distrito 5 Angostura (también D4 Takoloma). Referencia: Represa de La Angostura.
- **UTM WGS84 Zona 19 Sur** (E ≈ 809 000–810 200, N ≈ 8 060 600–8 062 800). El terreno está al este del meridiano de corte de la zona 19, pero todos sus planos usan la Z19 extendida: **no cambiar a la zona 20**.
- Retícula con etiquetas `E-809600` (arriba y abajo) y `N-8060900` (vertical, en ambos lados), cada **50 m** a 1:1000 o cada 20 m a 1:700/1:2000.

## Lámina (Carmelitas, OTB 25 de Mayo)
- **A1 horizontal** (841 × 594 mm), con doble marco.
  - Izquierda, unos 60% del ancho: el plano con su retícula.
  - Derecha: el panel de rótulo.
  - Takoloma usa A1 o A0 vertical, con el rótulo en una franja a la derecha.
- El panel derecho lleva, de arriba abajo:
  1. "UBICACION NIVEL DEPARTAMENTAL – PROVINCIA ESTEBAN ARCE": mapa de Cochabamba por provincias, con Esteban Arce en rojo. Al lado, el recuadro DEPARTAMENTO / PROVINCIA / MUNICIPIO / SECCION / LUGAR.
  2. "UBICACION NIVEL PROVINCIAL – ARBIETO", en azul: mapa de la provincia con Arbieto marcado y líneas de llamada magenta.
  3. "IMAGEN DE UBICACION": imagen satelital con el polígono en rojo y un círculo rojo o blanco. Puede rotular "URBANIZACION" y "REPRESA DE LA ANGOSTURA".
  4. "Proyecto: **URBANIZACION <NOMBRE>**", en fuente decorativa azul con contorno (Vineta BT).
  5. "Propietario: <NOMBRE>".
  6. **DETALLE DE SUPERFICIES POR MANZANOS**: una tablita por manzana con los encabezados M-n, Lote, Superf m2 y Total.
  7. **RELACION DE AREAS**: tabla AREA / SUPERFICIE M2 / %, con estas filas: SUP. S/ESCRITURAS, SUP. S/MENSURA, SUP. RESIDENCIA, SUP. AREA VERDE Y EQUIPAMIENTO, SUP. VIAS y TOTAL URBANIZACION.
  8. **COORDENADA PROYECCION UTM WGS84 Z19**: tabla PUNTO / ESTE / NORTE, con los vértices P1…Pn y el cierre en P1.
  9. **PERFIL DE VIAS**: corte con espacio privado, jardín, acera, calzada, árboles y auto, acotado (p. ej. 0.75 / 6.00 / 0.75 = 9.00 m).
  10. TECNICO, SELLO DE COLEGIO DE ARQUITECTOS, **ESC. 1 : 1000** (letra grande decorativa) y FECHA (p. ej. Sept - 2019).
- La rosa de los vientos va grande, con N/S/E/O, sobre el plano y en un área libre.

## Dibujo del plano
- **Perímetro**: rojo, a trazos, con los vértices **P1…Pn** en negrita junto a cada esquina.
- **Colindantes** rotulados con texto grande paralelo al lindero, por ejemplo "HEREDERO JOVE", "COMUNIDAD TACOLOMA" u "O.T.B. ANGOSTURA".
- **Lotes**: líneas negras finas. Dentro de cada lote, el texto va girado a lo largo del fondo: "Lote N" en **rojo** y "Sup.= 250.00 m2" en **verde**. En Takoloma, el número va dentro de un círculo y "SUP. TOTAL 300.00 M2".
- **Cotas de lindero** en cada lado del lote (10.00, 25.00 o 13.66, 21.96), en texto chico.
- **Manzanas**: "M-1", "M-2"… en **azul** (o rojo grande, en Takoloma) en el centro de la manzana.
- **Calles**: texto negro grande a lo largo del eje, "Calle de 9 mts." o "CALLE DE 12.00 MTS.". Takoloma también lleva longitudes de tramo en azul (96.23m, 112.38m).
- **Áreas verdes y equipamiento**: relleno **verde sólido intenso**, con el texto "AREA VERDE" o "AREA EQUIPAMIENTO" y "SUP. TOTAL x M2".
- **Ríos**: línea azul con el rótulo "RIO". La franja de AV se pone entre el río y los lotes.
- Ochavos en las esquinas de las manzanas (Takoloma los marca con radios).

## Medidas reales, medidas en los DWG (2026-12-08, 17 de 18 archivos)
| Proyecto | Lotes | Lote dominante | Manzana | Vías |
|---|---|---|---|---|
| Los Tubos (47 ha) | ~720 | **12 × 25 = 300 m²** (489 lotes); esquinas 15 × 25 | 50 m × 84–140 m | 9 m, Av. 20 m |
| Tubusyan | ~690 | 12 × 25 (432) | 50 × 82 m (mediana) | 9 m, Av. 20 m |
| Jakarandá | ~490 | 12 × 25 (303); 12.5 × 25 | 50 × 84 m (14 lotes) | 9 m, 11 m, Av. 20 m |
| Mirador (13 ha) | ~230 | 12 × 25 (213) | 50 × 96 y 50 × 120 (16 y 20 lotes) | 9 m, pasaje 5 m |
| Urbanización A (2 ha) | 48 | 12 × 25; 11.6 × 25.6 | 50 × 106 m | 9 m |
| Zubieta "Los Ángeles" / Bombori | — | 300–500 m² ("SUP. TOTAL 300.00 M2.") | irregulares, siguen las curvas | 9, 10, 8, 7 m; Av. 12 y 15 m |
| Colinas del Paraíso | 44 | 10.5–12.7 × 35–46 (lotes profundos) | — | 9, 10, 12, 5 m ("CALLE INNOMINADA DE 9.00 MT.") |
| Urbanización B (3 ha) | — | — | — | calle 9 m, pasaje 6 m |

**Conclusiones**:
- El lote estándar del proyectista es **12 × 25 = 300 m²**.
- La manzana tiene **50 m de ancho** (dos filas de 25 m) y su largo es un múltiplo de 12: **72, 84, 96, 108 o 120 m**, es decir de 6 a 10 lotes por fila. Las filas son rectas, sin lotes de cabecera girados.
- La calle local es de **9 m**. Las avenidas son de 15 o 20 m; los pasajes, de 5–6 m.
- En los bordes del terreno quedan manzanas de una sola fila (25 m de ancho).
- Urbanización B: residencial 63.71%, área verde 14.99%, vías 16.30%, **equipamiento 5%**, cesión total 36.3% (densidad de 180 hab/ha).

## Láminas de 2019 (Mirador, Jakarandá, Los Tubos, Tubusyan, Zubieta)
- Mirador usa A3 o A1 **vertical**:
  - Título "PLANO DE LOTE URBANIZACION "MIRADOR"" y debajo "Sup. = 130.108,25 m2" en rojo.
  - Colindantes en los cuatro lados ("Jaime Mendoza Lopez", "Comunidad Tako Loma"…) y las distancias acotadas en cada lado del perímetro.
  - **PLANILLA DE COORDENADAS** con LADO (EST–PV), **RUMBO** (N 70°12'00.22" E), DISTANCIA, VÉRTICE, NORTE y ESTE, cerrada con "SUPERFICIE = … m2".
  - Es el mismo formato que genera `lotizar.py`; los rumbos se verificaron contra Mirador.
- Capas de esos DWG: `alotes jon` (lotes), `manzanos`, `AREAS VERDES`, `perimetrosss`, `CARIMBO` (rótulo), `MARGEN`, y `CVL_*` (curvas de nivel y cuadro de construcción, de Civil 3D).
  - Los números de manzana van en círculos magenta o rojos; el contorno de cada manzana, en rojo oscuro.
  - Áreas verdes en verde o cian, con canchas dibujadas.
- Zubieta "Los Ángeles" usa lámina vertical:
  - **PERFILES DE VIA** de 5, 9, 10 y 15 m.
  - "DATOS GEOREFERENCIALES", "RELACION DE SUPERFICIES" por fracción y curvas de nivel naranjas.
  - Calles con relleno gris, área verde en verde y lotes numerados en círculos.
- Bombori ("URBANIZACION ECOLOGICA SEÑOR DE BOMBORI"):
  - Calles curvas que siguen las curvas de nivel.
  - Área verde a lo largo de quebradas y laderas.
  - Varias fracciones, con su límite en rojo, azul o magenta.
  - Es el modelo para **terrenos con pendiente**.

## Patrones de diseño observados
- Manzanas rectangulares alargadas de **dos filas de lotes espalda con espalda**:
  - Takoloma: 9–14 lotes por fila. La manzana mide ~44 m de fondo (2 × 22) y ~120–140 m de largo.
  - Carmelitas: ~50 m de fondo (2 × 25).
- Los lotes de cabecera, en los extremos de la manzana, giran hacia la calle transversal. Por eso la numeración da la vuelta.
- **Numeración de lotes por manzana**: el 1 en una esquina y luego correlativa alrededor de la manzana en sentido antihorario (en Takoloma, el 1 abajo a la derecha). **Numeración de manzanas**: M-1 en el extremo sur o en el acceso, avanzando por filas.
- Calles locales de 9 m. Colectoras de 12 m en los bordes y ejes principales, y de 10 m como alternativa.
- El AV se coloca en terrenos residuales: triángulos de borde, la franja junto al río y zonas de pendiente. El equipamiento va en una manzana central o de borde accesible. En Carmelitas, el AV y el equipamiento están juntos en el centro.
- En terrenos estrechos y diagonales (Carmelitas), las manzanas siguen la dirección larga del terreno y en los bordes quedan **manzanas de una sola fila**.

## Errores vistos en planos antiguos (revisar siempre)
- En las tablas de coordenadas de OTB 25 de Mayo y de Olimpo, las columnas ESTE y NORTE están **intercambiadas**. El ESTE tiene 6 cifras (≈ 809 xxx) y el NORTE 7 (≈ 806 xxxx).
- Hay superficies con dos versiones: s/escrituras frente a s/mensura. Se reportan ambas.
- En la tabla de urbanizaciones de Angostura, varias aparecen como "no cumple / ajustar". Los motivos típicos son cesión insuficiente y lotes por debajo del mínimo.
