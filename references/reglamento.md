# Normativa de urbanizaciones (Cochabamba / Arbieto)

Fuente en la PC: `<carpeta de proyectos>\OM_1061_REGLAMENTO_GENERAL_urbanizmo.pdf`
(Reglamento General de Urbanizaciones y Subdivisiones de Propiedades Urbanas, OM 1061/91, con modificaciones OM 2236/98, 3011/03, 3285/04, 4100/10).
Es el reglamento del Cercado de Cochabamba, que Arbieto usa como referencia. **Siempre confirmar con el GAM Arbieto si hay parámetros propios**: lote mínimo, cesión y perfiles.
El texto completo extraído se puede regenerar con PyMuPDF. Las páginas 1–40 son el reglamento y los anexos 1–7; después vienen el Reglamento de Edificaciones y el del Centro Histórico.

## Cesiones (Art. 48–59, Cuadro N.1 del Art. 53)
| Densidad hab/ha | Cesión total % | Vías % (máx) | Equipamiento % | Áreas verdes % (mín) |
|---|---|---|---|---|
| 50  | 32 | 18 | 1.7 | 12.3 |
| 180 | 37 | 18 | 1.7 | 17.3 |
| 200 | 39 | 18 | 1.9 | 19.1 |
| 225 | 41 | 18 | 2.1 | 20.9 |
| 270 | 44 | 18 | 2.4 | 23.6 |

- Zona de forestación (cota 2750–2900), Cuadro N.2: con 180/225/270 hab/ha la cesión total es 60/65/70%, con vías 18%, equipamiento 2.4% y AV 39.6/44.6/49.6%.
- La cesión total es un **mínimo invariable** (Art. 56) y se calcula sobre **todo** el terreno del título (Art. 57: no se puede urbanizar solo una parte).
- Si las vías y los parques no alcanzan el porcentaje, se completa con **lotes de compensación** (Art. 54). Si lo exceden, el excedente se cede gratis (Art. 55).
- **Práctica observada en Arbieto**: Carmelitas fue aprobado con AV+equipamiento 18.49% y vías 25.59%, es decir 44.08% de cesión total. Se controla el **total ≥ 44%**, aunque las vías pasen del 18% y el AV quede bajo el 23.6% literal. Advertir siempre de ambas lecturas.
- **ESTÁNDAR DE TRABAJO (decidido por el proyectista el 2026-12-08, para todos los proyectos)**: cesión del **40%**, repartida en **15% de área verde, 5% de equipamiento y 20% de vías**, sobre la superficie útil.
  - **El equipamiento es SIEMPRE 5% exacto** y en un solo predio. El área verde puede quedar algo por debajo del 15% (acomodo de lotes u otra razón), y las vías algo por encima o por debajo del 20%.
  - Este estándar manda sobre el Cuadro 1. El Cuadro 1 queda como referencia normativa, solo si se pide.
- **Franjas de seguridad (práctica del proyectista)**: 15 m a cada lado del eje de una vía férrea, carretera o quebrada. El perímetro a lotizar es el terreno menos esa franja, y la franja no cuenta como cesión (Art. 47).
- **Planimetrías de 2026 (ArcGIS Pro)**: los porcentajes se calculan sobre la **SUP. TOTAL ÚTIL**, que es la mensura menos la franja de seguridad.
  - Vía Oceánica III: cesión 45.50% (AV 13.81, equipamiento 5.00, vías 26.69).
  - Carmelitas (versión de octubre de 2026): cesión **35.75%** (AV 9.73, equipamiento 4.51, vías 21.51), por debajo del 44%.
  - Si una propuesta queda bajo el 44%, señálalo y cita estos antecedentes. Que lo decida el proyectista con el GAM.
- No son urbanizables ni cuentan como cesión (Art. 51): torrenteras con su faja de seguridad, terrenos inundables, ríos, riachuelos, superficies deslizables, depresiones, zonas agrícolas o forestales, remanentes menores al mínimo y **pendientes mayores a 30°**. Las fajas de seguridad de ríos y torrenteras van **aparte** de los porcentajes de cesión (Art. 47).
- Escala por tamaño de terreno (Art. 58):
  - Hasta 1 300 m²: la cesión se paga en efectivo.
  - De 1 301 a 2 500 m²: 50% en efectivo y 50% en terreno.
  - De 2 501 a 5 000 m²: 32% en terreno.
  - Más de 5 000 m²: se aplica el Cuadro N.1.
- En una **regularización** se descuenta el 18% de vías y se cobra en dinero la cesión no efectuada (Art. 97a–c).

## Vías (Art. 68–74)
| Tipo | Perfil (ancho total) |
|---|---|
| Autopista / gran tráfico | 40–100 m |
| Principal estructurante | 25–60 m |
| Colectora | 15–30 m |
| Secundaria de servicio (local) | 9–15 m |
| Peatonal / pasaje | 3 m (acceso a 1 lote, solo en subdivisión), 5 m (2 lotes), 6–9 m (más de 2 lotes) |

- Un pasaje sin salida que sirve a más de 2 lotes lleva un **cul-de-sac de 12 m de diámetro** y no puede medir más de **80 m**.
- No se permite estacionar en perfiles menores a 5 m.
- Una urbanización en el borde del límite urbanizable debe ser "cerrada": el borde lo forman áreas construidas (Art. 68).
- **Perfiles que usa el proyectista en Arbieto** (de sus planos):
  - 9 m: acera 1.50 + calzada 6.00 + acera 1.50. En Carmelitas: jardín 0.75 + acera 0.75 + calzada 6.00 + acera 0.75 + jardín 0.75.
  - 10 m: 1.50 + 7.00 + 1.50.
  - 12 m: colectora o avenida de borde.
  - 8 m: calle corta o de borde.

## Lotes (Art. 86–91, Cuadros 6 y 8; OM 3011/03 y 4100/10)
- Lote mínimo general **120 m²** con frente de 6 m. En esquina, 200 m² con frente de 12 m y una relación de frentes de 1½. En zonas de menor densidad: 180 m² (250 en esquina, frente 9 / 15), 195, 230 o 330 m².
- **Práctica en Arbieto D5**: el estándar es **300 m² (12 × 25)**: Los Tubos, Tubusyan, Jakarandá, Mirador y Urbanización A, con más de 1 500 lotes medidos. También aparecen 250 m² (10 × 25, Carmelitas) y 300 m² en 13.66 × 22 (Takoloma). El mínimo aceptado ronda 200 m².
- Fondo de un lote regular: entre **1.5 y 3.5 veces el frente** (Art. 87). En un lote irregular, el fondo no supera 3 veces el promedio de frente y contrafrente (Art. 88).
- Remanentes de menos de 120 m² solo se admiten con frente ≥ 5 m, superficie útil ≥ 50 m² y fondo neto ≥ 5 m. Si no cumplen, quedan como no edificables y solo pueden anexarse al vecino (Art. 62–63).
- Retiro frontal de **5 m frente a áreas verdes** y en colectoras internas (Art. 89–90). Retiros laterales según el frente:
  - De 8 a 10 m: vivienda en banda.
  - De 10 a 13 m: semiaislada, con 3 m de retiro.
  - Más de 13 m: aislada, con 3 y 2 m.

## Nomenclatura (Art. 94–95)
- La urbanización toma el nombre del lugar en su idioma original.
- Las **manzanas llevan código** y los **lotes números correlativos**. El reglamento dice "letras para manzanas", y el proyectista lo sigue desde 2026: manzanas **A, B, C…**, que es la opción por defecto de `lotizar.py`. Hasta 2019 usaba M-1, M-2… (`--codigo-manzana numero`).
- Los nombres de calles y áreas verdes los pone la municipalidad.

## Qué debe contener el proyecto (Anexo 1)
- Plano de ubicación a 1:5000, con un radio de 300 m alrededor del terreno.
- Estado actual a 1:1000: curvas cada 5 m, o cada 1 m si la pendiente pasa del 5%; cursos de agua, arboledas, construcciones e infraestructura.
- **Proyecto a 1:1000 o 1:500**, con:
  - Superficie mínima de lote y orientación.
  - Relación de superficies: total, por lote, cesión de vías y cesión de AV y equipamiento.
  - Dimensiones de AV, equipamiento y fajas de seguridad.
  - Numeración de vías, lotes y manzanas, y vías acotadas con sus radios de curvatura.
  - Escala, número de lámina, sello del Colegio de Arquitectos, firma y sello del proyectista.
- Plano de cesiones con **las áreas cedidas marcadas en color**.
- Plano de áreas verdes con curvas cada 1 m.
- Plano de infraestructura (normas SEMAPA).
- Grosor de líneas: límite propietario 0.1–0.2, rasante municipal 0.3 y 0.8.

## Densidad y coeficiente de utilización (Art. 78–85, Anexos 2–4)
- Superficie neta = total − cesiones. Superficie habitable = superficie neta × CU (CU 0.5 para 180–225 hab/ha, 0.8 para 270).
- Viviendas = densidad / miembros por familia. Con 5.4 miembros: 180 hab/ha da 33 viviendas/ha, 200 da 36 y 270 da 49.
- En planta baja se puede edificar como máximo el 50% del lote (Art. 84).
