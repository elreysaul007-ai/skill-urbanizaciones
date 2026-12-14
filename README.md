# Skill "urbanizaciones" para Claude

Skill para **diseñar, revisar y graficar urbanizaciones** (fraccionamientos, lotizaciones) con Claude, (Cochabamba, Bolivia) y la **OM 1061/91**.

## Qué hace
- **Anteproyecto automático** a partir del perímetro (CSV, DXF o KML): manzanas, lotes de 12 × 25 = 300 m², calles, área verde y equipamiento. Genera un DXF en coordenadas UTM reales, el cuadro de áreas y un resumen.
- **Cesión estándar del 40%**: área verde 15%, equipamiento 5% y vías 20%.
- **Formato de graficación "La Florida"**:
  - Esquinas de manzana redondeadas con R = 5 m y diagonal de triangulación.
  - Rótulos "LOTE Nº n / 300.00 m²", "Mz-A" y "CALLE INNOMINADA DE 10.00 mts.".
- **Revisión** de urbanizaciones ajenas ("¿cumple la norma?").
- **Lámina** en AutoCAD o en ArcGIS Pro, con:
  - Relación de superficies.
  - Tabla de coordenadas.
  - Detalle por manzanos.
  - Croquis de ubicación.

## Dónde funciona
| Función | claude.ai (web/app) | Claude Code |
|---|---|---|
| Conocimiento: norma, estilo de planos, método paso a paso | ✅ | ✅ |
| `lotizar.py`: DXF, vista previa PNG, cuadro de áreas | ✅ si el entorno tiene las librerías | ✅ |
| `revisar.py`: revisar un DXF | ✅ si el entorno tiene las librerías | ✅ |
| AutoCAD en vivo (`urb_tools.lsp`, `urb_vivo.lsp`, MCP de AutoCAD) | ❌ | ✅ con AutoCAD 2021+ |
| ArcGIS Pro (`planimetria_arcgis.py`, `arcgis_vivo.py`) | ❌ | ✅ con ArcGIS Pro |

## Instalación

### En claude.ai
1. Descarga el ZIP de la skill desde **Releases**, o desde **Code → Download ZIP**.
   - Si usas Download ZIP, descomprímelo y vuelve a comprimir **solo** la carpeta que contiene `SKILL.md`.
2. En claude.ai, ve a **Settings → Capabilities → Skills → Upload skill** y sube el ZIP.
3. Pídele algo como: *"Lotiza este perímetro"* y adjunta el CSV.

> Las skills personalizadas pueden no estar disponibles en todos los planes. Revisa la sección Capabilities de tu cuenta.

### En Claude Code
```powershell
git clone https://github.com/elreysaul007-ai/skill-urbanizaciones.git "$env:USERPROFILE\.claude\skills\urbanizaciones"
```
```powershell
pip install ezdxf shapely matplotlib
```

## Uso rápido (sin Claude)
```powershell
python scripts\lotizar.py perimetro.csv --nombre "URBANIZACION X" --salida salida\urb_x --via 10
```
```powershell
python scripts\vista_previa.py salida\urb_x.dxf salida\urb_x.png
```
El CSV lleva una fila por vértice: `P,E,N`, con coordenadas UTM WGS84 de la zona 19 Sur.

Opciones útiles:
- `--frente 12 --fondo 25`: medidas del lote.
- `--via 9`: ancho de calle.
- `--radio 5`: radio de las esquinas de manzana.
- `--estilo clasico`: rótulos del estilo anterior.
- `--alinear-con P3-P4`: alinea las manzanas con una calle existente.
- `--av-al-fondo --cerrar-vias-muertas --fusionar-chicas 2`: reglas de diseño.
- `--todas-las-reglas`: activa todas las reglas de diseño. Además de las anteriores:
  - Sin calles entre la cabecera de una manzana y el lindero.
  - El AV suelta junto a un lote se vuelve lote.
  - Las cabeceras grandes se parten en lotes iguales.
  - Ochaves R = 5 donde una calle llega a la franja de seguridad.
  - Equipamiento del 5% exacto en franja, pegado al lindero, junto al área verde del fondo.
- `--geojson`: genera capas para ArcGIS Pro.

Para ver todas las opciones: `python scripts\lotizar.py -h`.

## Estructura
```
SKILL.md                 instrucciones para Claude
references/              norma, estilo de planos, métodos manuales en AutoCAD y ArcGIS, formato La Florida
scripts/                 lotizar.py, revisar.py, vista_previa.py, planimetria_arcgis.py, arcgis_vivo.py, urb_tools.lsp
assets/arcgis/           plantilla .aprx y .gdb para la lámina A0 de ArcGIS Pro
```

## Aviso
El resultado es un **anteproyecto**: no conoce ríos, pendientes, construcciones existentes ni calles vecinas, salvo que se los indiques. Un profesional habilitado debe revisar todo plano antes de presentarlo al municipio.

## Licencia
MIT. Consulta el archivo `LICENSE`.
