# -*- coding: utf-8 -*-
"""Planimetria de urbanizacion en ArcGIS Pro, con la plantilla del proyectista (Via Oceanica III, A0).

Ejecutar con el Python de ArcGIS Pro:
  "C:\\Program Files\\ArcGIS\\Pro\\bin\\Python\\envs\\arcgispro-py3\\python.exe" planimetria_arcgis.py
      CARPETA_GEOJSON --salida <carpeta>\\arcgis --nombre "LAS FLORES"
      [--titulo 'URB. "LAS FLORES"'] [--zona ANGOSTURA] [--distrito "N°5"] [--otb ...]
      [--fecha "OCTUBRE 2026"] [--quebrada quebrada.geojson --franja 15] [--bms bms.csv]
      [--escala 750] [--sin-perfiles] [--sin-pdf] [--sobrescribir]

CARPETA_GEOJSON es la que crea `lotizar.py --geojson` (Perimetro, Vertice_Perimetro, Manzano,
Predio, Area_Verde, Area_de_Equipamiento, Eje_de_Via). Tambien sirve cualquier carpeta con esos
nombres de archivo y campos (por ejemplo, exportada desde AutoCAD tras ajustes manuales).

Crea <salida>/<NOMBRE>.gdb y <NOMBRE>.aprx (copias de la plantilla), carga las capas, calcula
SUPERFICIE, cotas de lotes y la relacion de superficies, dibuja los cuadros de la derecha
(relacion por manzano, totales, AV, equipamiento, cesion) y exporta el PDF.
"""
import argparse, csv, datetime, json, os, shutil, sys

import arcpy

AQUI = os.path.dirname(os.path.abspath(__file__))
PLANT = os.path.join(os.path.dirname(AQUI), "assets", "arcgis")
PLANT_GDB = os.path.join(PLANT, "plantilla.gdb")
PLANT_APRX = os.path.join(PLANT, "plantilla_planimetria.aprx")
SR = arcpy.SpatialReference(32719)
MESES = ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO",
         "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"]
ESCALAS = [250, 300, 400, 500, 600, 750, 1000, 1250, 1500, 2000, 2500, 3000, 4000, 5000]
# textos de colindantes de la plantilla: se vacian (se rotulan a mano en cada proyecto)
COLINDANTES = ["Text 3", "Text 5", "Text 6", "Text 9", "Text 10", "Text 11", "Text 12",
               "Text 13", "Text 14", "Text 15", "Text 16"]
TABLAS_PLANTILLA = ["Picture 13", "Picture 11", "Picture 5", "Picture", "Picture 6",
                    "Picture 12", "Picture 4"]
PERFILES = ["Picture 7", "Picture 8", "Picture 9", "Picture 10"]


def f2(x):
    return "{:.2f}".format(x)


def coaccionar(campo, v):
    if v is None:
        return None
    t = campo.type
    try:
        if t in ("Double", "Single"):
            return float(v)
        if t in ("Integer", "SmallInteger", "BigInteger"):
            return int(float(v))
        if t == "String":
            return str(v)[: campo.length]
    except (TypeError, ValueError):
        return None
    return v


def cargar_geojson(ruta, fc, extra=None):
    """Inserta las entidades de un GeoJSON (EPSG:32719) en fc. extra: valores fijos por campo."""
    if not os.path.exists(ruta):
        return 0
    with open(ruta, encoding="utf-8") as f:
        gj = json.load(f)
    campos = {c.name.upper(): c for c in arcpy.ListFields(fc)
              if c.type not in ("OID", "Geometry", "GlobalID") and c.editable}
    n = 0
    feats = gj.get("features", [])
    if not feats:
        return 0
    nombres = sorted(set(k.upper() for ft in feats for k in (ft.get("properties") or {}))
                     | set(k.upper() for k in (extra or {})))
    nombres = [k for k in nombres if k in campos and not k.startswith("SHAPE")]
    with arcpy.da.InsertCursor(fc, ["SHAPE@"] + [campos[k].name for k in nombres]) as cur:
        for ft in feats:
            g = arcpy.AsShape(ft["geometry"])
            if g.type == "point":
                g = arcpy.PointGeometry(g.firstPoint, SR)
            else:
                g = type(g)(g.getPart(), SR)
            props = {k.upper(): v for k, v in (ft.get("properties") or {}).items()}
            for k, v in (extra or {}).items():
                props.setdefault(k.upper(), v)
            cur.insertRow([g] + [coaccionar(campos[k], props.get(k)) for k in nombres])
            n += 1
    return n


def calc_superficie(fc):
    if "SUPERFICIE" not in [c.name.upper() for c in arcpy.ListFields(fc)]:
        return
    with arcpy.da.UpdateCursor(fc, ["SHAPE@AREA", "SUPERFICIE"]) as cur:
        for a, _ in cur:
            cur.updateRow([a, round(a, 2) if _tipo(fc, "SUPERFICIE") != "String" else f2(a)])


def _tipo(fc, campo):
    return [c.type for c in arcpy.ListFields(fc) if c.name.upper() == campo][0]


def suma_area(fc):
    return sum(r[0] for r in arcpy.da.SearchCursor(fc, ["SHAPE@AREA"]))


def cotas_predio(gdb):
    """Cota_Predio: cada lado de lote como linea propia (se etiqueta con Shape_Length)."""
    tmp_l = "memory\\pred_lin"
    tmp_s = "memory\\pred_seg"
    for t in (tmp_l, tmp_s):
        if arcpy.Exists(t):
            arcpy.management.Delete(t)
    arcpy.management.PolygonToLine(os.path.join(gdb, "Predio"), tmp_l, "IDENTIFY_NEIGHBORS")
    arcpy.management.SplitLine(tmp_l, tmp_s)
    n = 0
    with arcpy.da.InsertCursor(os.path.join(gdb, "Cota_Predio"), ["SHAPE@"]) as cur:
        for (g,) in arcpy.da.SearchCursor(tmp_s, ["SHAPE@"]):
            if g.length >= 0.5:
                cur.insertRow([g]); n += 1
    return n


def franja_seguridad(gdb, quebrada, dist):
    """Quebrada (lineas) + Franja (buffer) + Franja_de_Seguridad (buffer dentro del perimetro)."""
    q = os.path.join(gdb, "Quebrada")
    if quebrada.lower().endswith((".geojson", ".json")):
        cargar_geojson(quebrada, q)
    else:
        arcpy.management.Append(quebrada, q, "NO_TEST")
    buf = "memory\\franja_buf"
    if arcpy.Exists(buf):
        arcpy.management.Delete(buf)
    arcpy.analysis.Buffer(q, buf, "{} Meters".format(dist), dissolve_option="ALL")
    geoms = [r[0] for r in arcpy.da.SearchCursor(buf, ["SHAPE@"])]
    peri = [r[0] for r in arcpy.da.SearchCursor(os.path.join(gdb, "Perimetro"), ["SHAPE@"])]
    with arcpy.da.InsertCursor(os.path.join(gdb, "Franja"), ["SHAPE@"]) as cur:
        for g in geoms:
            cur.insertRow([g])
    with arcpy.da.InsertCursor(os.path.join(gdb, "Franja_de_Seguridad"), ["SHAPE@"]) as cur:
        for g in geoms:
            for p in peri:
                i = g.intersect(p, 4)
                if i and i.area > 0.01:
                    cur.insertRow([i])
    calc_superficie(os.path.join(gdb, "Franja_de_Seguridad"))


def cargar_bms(gdb, ruta):
    """CSV P,E,N,Z,CODIGO (o P,N,E,Z,D: el Norte se reconoce por magnitud)."""
    fc = os.path.join(gdb, "BMs")
    campos = [c.name.upper() for c in arcpy.ListFields(fc)]
    with open(ruta, encoding="utf-8-sig") as f, \
            arcpy.da.InsertCursor(fc, ["SHAPE@XY", "PUNTO", "ESTE", "NORTE", "ALTURA", "CODIGO"]) as cur:
        for i, fila in enumerate(csv.reader(f)):
            try:
                nums = [float(x) for x in fila[1:4]]
            except (ValueError, IndexError):
                continue
            e, n = (nums[0], nums[1]) if nums[1] > 1e6 else (nums[1], nums[0])
            z = nums[2]
            cod = fila[4] if len(fila) > 4 else fila[0]
            cur.insertRow([(e, n), i + 1 if "PUNTO" in campos else None, round(e, 3), round(n, 3),
                           round(z, 3), str(cod)])


# ---------------------------------------------------------------- cuadros (PNG)
def png_cuadros(gdb, sup, ruta, ancho_mm=199.0, alto_mm=480.0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    def clave_mz(m):
        return (len(str(m)), str(m))

    lotes = {}
    for mz, nl, a in arcpy.da.SearchCursor(os.path.join(gdb, "Predio"),
                                           ["N_MANZANO", "N_LOTE", "SHAPE@AREA"]):
        lotes.setdefault(str(mz), []).append((int(float(nl)) if nl not in (None, "") else 0, a))
    mzs = sorted(lotes, key=clave_mz)
    av = sorted([(r[0], r[1]) for r in arcpy.da.SearchCursor(
        os.path.join(gdb, "Area_Verde"), ["NRO", "SHAPE@AREA"])], key=lambda r: int(float(r[0] or 0)))
    eq = sorted([(r[0], r[1]) for r in arcpy.da.SearchCursor(
        os.path.join(gdb, "Area_de_Equipamiento"), ["NRO", "SHAPE@AREA"])],
        key=lambda r: int(float(r[0] or 0)))

    fig = plt.figure(figsize=(ancho_mm / 25.4, alto_mm / 25.4), dpi=220)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, ancho_mm); ax.set_ylim(alto_mm, 0); ax.axis("off")
    lw = 0.35

    def celda(x, y, w, h, txt="", bold=False, fs=None, fondo=None, ha="center"):
        ax.add_patch(plt.Rectangle((x, y), w, h, fill=fondo is not None,
                                   facecolor=fondo or "none", edgecolor="black", lw=lw))
        if txt != "":
            tx = x + w / 2 if ha == "center" else x + 0.8
            ax.text(tx, y + h / 2, txt, ha=ha, va="center", fontsize=fs or fs_base,
                    fontweight="bold" if bold else "normal", family="Arial")

    # 1) relacion de areas por manzano, en 3 columnas equilibradas
    ncol = 3
    bloques = [len(lotes[m]) + 3 for m in mzs]
    meta = max(max(bloques), -(-sum(bloques) // ncol))
    rh = min(3.6, max(1.5, alto_mm * 0.68 / meta))
    fs_base = max(3.0, min(5.5, rh * 1.45))
    cw = ancho_mm / ncol
    wm, wl, ws = cw * 0.30, cw * 0.30, cw * 0.40
    col, y, y_max = 0, 0.0, 0.0
    for m, nb in zip(mzs, bloques):
        ls = sorted(lotes[m])
        if (y / rh) + nb > meta * 1.06 and y > 0 and col < ncol - 1:
            col += 1; y = 0.0
        x = col * cw
        celda(x, y, cw, rh, "RELACION DE AREAS", True, fondo="#d9d9d9"); y += rh
        celda(x, y, wm, rh, "MANZANO", True); celda(x + wm, y, wl, rh, "N° LOTE", True)
        celda(x + wm + wl, y, ws, rh, "SUP. (m²)", True); y += rh
        celda(x, y, wm, rh * len(ls), m, True, fs=min(fs_base * 2.6, len(ls) * rh * 2.4))
        for nl, a in ls:
            celda(x + wm, y, wl, rh, str(nl)); celda(x + wm + wl, y, ws, rh, f2(a)); y += rh
        celda(x, y, wm, rh, "TOTAL", True); celda(x + wm, y, wl, rh, "")
        celda(x + wm + wl, y, ws, rh, f2(sum(a for _, a in ls)), True); y += rh
        y_max = max(y_max, y)
    # 2) totales por manzano | AV | equipamiento
    y0 = y_max + 6
    rh2 = 3.4
    fs_base = 4.6
    x, y = 4, y0
    celda(x, y, 56, rh2, "SUP. TOTALES DE MANZANO", True, fondo="#d9d9d9"); y += rh2
    celda(x, y, 22, rh2, "N° DE MZ", True); celda(x + 22, y, 34, rh2, "SUP. MZ (m²)", True); y += rh2
    for m in mzs:
        celda(x, y, 22, rh2, m); celda(x + 22, y, 34, rh2, f2(sum(a for _, a in lotes[m]))); y += rh2
    celda(x, y, 22, rh2, "TOTAL", True); celda(x + 22, y, 34, rh2, f2(sup["res"]), True)
    y_fin = y + rh2
    y = y0
    for tit, lst in (("AREA VERDE (m²)", av), ("AREA DE EQUIPAMIENTO (m²)", eq)):
        x = 72
        celda(x, y, 56, rh2, tit, True, fondo="#d9d9d9"); y += rh2
        for nro, a in lst:
            celda(x, y, 22, rh2, "N°{}".format(int(float(nro or 0)))); celda(x + 22, y, 34, rh2, f2(a)); y += rh2
        celda(x, y, 22, rh2, "TOTAL", True); celda(x + 22, y, 34, rh2, f2(sum(a for _, a in lst)), True)
        y += rh2 * 2.5
    y_fin = max(y_fin, y)
    # 3) cesion de areas
    u = sup["util"]
    filas_c = [("SUPERFICIE TOTAL SEGUN MENSURA", sup["mensura"], 100.0, False),
               ("SUPERFICIE FRANJA DE SEGURIDAD", sup["franja"], sup["franja"] / u * 100, False),
               ("SUPERFICIE TOTAL UTIL", u, 100.0, True),
               ("SUPERFICIE DE AREA RESIDENCIAL", sup["res"], sup["res"] / u * 100, False),
               ("SUPERFICIE TOTAL DE CESION", u - sup["res"], (u - sup["res"]) / u * 100, False),
               ("SUPERFICIE AREA VERDE", sup["av"], sup["av"] / u * 100, False),
               ("SUPERFICIE AREA DE EQUIPAMIENTO", sup["eq"], sup["eq"] / u * 100, False),
               ("SUPERFICIE AREA DE VIAS", sup["vias"], sup["vias"] / u * 100, False)]
    rh3 = 3.4; fs_base = 4.6
    x, y = 4, y_fin + 4
    celda(x, y, 140, rh3, "CESION DE AREAS", True, fondo="#d9d9d9"); y += rh3
    for t, v, p, neg in filas_c:
        fondo = "black" if neg else None
        celda(x, y, 82, rh3, t, neg, fondo=fondo, ha="left"); celda(x + 82, y, 28, rh3, f2(v), neg, fondo=fondo)
        celda(x + 110, y, 8, rh3, "m²", fondo=fondo); celda(x + 118, y, 14, rh3, f2(p), neg, fondo=fondo)
        celda(x + 132, y, 8, rh3, "%", fondo=fondo)
        if neg:
            for tt in ax.texts[-5:]:
                tt.set_color("white")
        y += rh3
    h = min(alto_mm, y + 1.0)
    fig.set_size_inches(ancho_mm / 25.4, h / 25.4)
    ax.set_ylim(h, 0)
    fig.savefig(ruta, dpi=220, facecolor="white")
    plt.close(fig)
    return h


# ---------------------------------------------------------------- principal
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("geojson")
    ap.add_argument("--salida", required=True)
    ap.add_argument("--nombre", required=True)
    ap.add_argument("--titulo")
    ap.add_argument("--zona", default="ANGOSTURA")
    ap.add_argument("--distrito", default="N°5")
    ap.add_argument("--otb", default="")
    ap.add_argument("--departamento", default="COCHABAMBA")
    ap.add_argument("--provincia", default="ESTEBAN ARZE")
    ap.add_argument("--seccion", default="TERCERA")
    ap.add_argument("--municipio", default="ARBIETO")
    ap.add_argument("--propietario", default="")
    ap.add_argument("--fecha")
    ap.add_argument("--quebrada")
    ap.add_argument("--franja", type=float, default=15.0)
    ap.add_argument("--bms")
    ap.add_argument("--escala", type=int)
    ap.add_argument("--sin-perfiles", action="store_true")
    ap.add_argument("--sin-pdf", action="store_true")
    ap.add_argument("--sobrescribir", action="store_true")
    a = ap.parse_args()

    base = "".join(c if c.isalnum() else "_" for c in a.nombre.upper()).strip("_")
    os.makedirs(a.salida, exist_ok=True)
    gdb = os.path.join(a.salida, base + ".gdb")
    aprx = os.path.join(a.salida, base + ".aprx")
    if (arcpy.Exists(gdb) or os.path.exists(aprx)) and not a.sobrescribir:
        sys.exit("Ya existe {} o {}: usa --sobrescribir si de verdad quieres reemplazarlos.".format(gdb, aprx))
    if arcpy.Exists(gdb):
        arcpy.management.Delete(gdb)
    arcpy.management.Copy(PLANT_GDB, gdb)
    arcpy.env.workspace = gdb

    ubic = dict(DEPARTAMENTO=a.departamento, PROVINCIA=a.provincia, SECCION=a.seccion,
                MUNICIPIO=a.municipio, DISTRITO=a.distrito, ZONA=a.zona, OTB=a.otb or a.nombre,
                FUNCION="RESIDENCIAL", PROPIETARIO=a.propietario)
    cuenta = {}
    for capa in ["Perimetro", "Vertice_Perimetro", "Manzano", "Predio", "Area_Verde",
                 "Area_de_Equipamiento", "Eje_de_Via", "Radio", "Triangulacion"]:
        cuenta[capa] = cargar_geojson(os.path.join(a.geojson, capa + ".geojson"), os.path.join(gdb, capa),
                                      ubic if capa == "Predio" else None)
    if not cuenta["Perimetro"] or not cuenta["Predio"]:
        sys.exit("Faltan Perimetro.geojson o Predio.geojson en " + a.geojson)
    for capa in ["Perimetro", "Predio", "Area_Verde", "Area_de_Equipamiento"]:
        calc_superficie(os.path.join(gdb, capa))
    if a.quebrada:
        franja_seguridad(gdb, a.quebrada, a.franja)
    if a.bms:
        cargar_bms(gdb, a.bms)
    cuenta["Cota_Predio"] = cotas_predio(gdb)

    sup = dict(mensura=suma_area(os.path.join(gdb, "Perimetro")),
               franja=suma_area(os.path.join(gdb, "Franja_de_Seguridad")),
               res=suma_area(os.path.join(gdb, "Predio")),
               av=suma_area(os.path.join(gdb, "Area_Verde")),
               eq=suma_area(os.path.join(gdb, "Area_de_Equipamiento")))
    sup["util"] = sup["mensura"] - sup["franja"]
    sup["vias"] = sup["util"] - sup["res"] - sup["av"] - sup["eq"]

    # ---- proyecto
    p = arcpy.mp.ArcGISProject(PLANT_APRX)
    dbs = set()
    for m in p.listMaps():
        for l in m.listLayers():
            if l.supports("CONNECTIONPROPERTIES") and l.connectionProperties:
                d = l.connectionProperties.get("connection_info", {}).get("database")
                if d:
                    dbs.add(d)
    for d in dbs:  # sea cual sea la ruta guardada en la plantilla
        p.updateConnectionProperties(d, os.path.normpath(gdb), validate=False)
    lo = p.listLayouts()[0]
    el = {e.name: e for e in lo.listElements()}
    titulo = a.titulo or 'URB. "{}"'.format(a.nombre.upper())
    fecha = a.fecha or "{} {}".format(MESES[datetime.date.today().month - 1], datetime.date.today().year)
    u = sup["util"]
    textos = {
        "Text": titulo,
        "Text 106": "PLANIMETRIA - " + titulo.replace('"', ""),
        "Text 99": f2(sup["mensura"]) + " m²", "Text 77": "100.00 %",
        "Text 100": f2(sup["franja"]) + " m²", "Text 78": f2(sup["franja"] / u * 100) + " %",
        "Text 101": f2(u) + " m²", "Text 79": "100.00 %",
        "Text 108": f2(sup["res"]) + " m²", "Text 81": f2(sup["res"] / u * 100) + " %",
        "Text 109": f2(sup["av"]) + " m²", "Text 86": f2(sup["av"] / u * 100) + " %",
        "Text 110": f2(sup["eq"]) + " m²", "Text 91": f2(sup["eq"] / u * 100) + " %",
        "Text 111": f2(sup["vias"]) + " m²", "Text 93": f2(sup["vias"] / u * 100) + " %",
        "Text 80": fecha, "Text 98": a.distrito, "Text 72": a.zona,
        "Text 53": a.departamento, "Text 54": a.provincia, "Text 66": a.seccion, "Text 55": a.municipio,
    }
    for k, v in textos.items():
        if k in el:
            el[k].text = v
    for k in COLINDANTES:
        if k in el:
            el[k].text = " "
    # cuadros: un solo PNG en lugar de las imagenes pegadas de la plantilla
    png = os.path.join(a.salida, base + "_cuadros.png")
    h_png = png_cuadros(gdb, sup, png)
    for k in TABLAS_PLANTILLA:
        if k in el:
            el[k].visible = False
    if "Group Element 1" in el:
        el["Group Element 1"].visible = False
    host = el["Picture 4"]
    host.sourceImage = png
    host.elementWidth, host.elementHeight = 199.0, h_png
    # ancla al centro; panel derecho de la plantilla: x 966-1169, y 335-821 mm
    host.elementPositionX, host.elementPositionY = 1067.5, 818.0 - h_png / 2
    host.visible = True
    if a.sin_perfiles:
        for k in PERFILES:
            if k in el:
                el[k].visible = False
    if not a.bms:
        for k in ("BMs", "Text 7", "Rectangle 26"):
            if k in el:
                el[k].visible = False

    # ---- encuadre: escala "redonda" que entre en el marco del MAPA
    mf = el["MAPA"]
    ext = arcpy.Describe(os.path.join(gdb, "Perimetro")).extent
    w_m, h_m = mf.elementWidth / 1000.0, mf.elementHeight / 1000.0
    req = max(ext.width / (w_m * 0.92), ext.height / (h_m * 0.92))
    escala = a.escala or next((s for s in ESCALAS if s >= req), int(req) + 1)
    cx, cy = (ext.XMin + ext.XMax) / 2, (ext.YMin + ext.YMax) / 2
    mf.camera.setExtent(arcpy.Extent(cx - 1, cy - 1, cx + 1, cy + 1, spatial_reference=SR))
    mf.camera.X, mf.camera.Y, mf.camera.scale = cx, cy, escala
    cq = el["CROQUIS"]
    cq.camera.X, cq.camera.Y = cx, cy

    if os.path.exists(aprx):
        os.remove(aprx)
    p.saveACopy(aprx)
    pdf = None
    if not a.sin_pdf:
        p2 = arcpy.mp.ArcGISProject(aprx)
        pdf = os.path.join(a.salida, base + ".pdf")
        p2.listLayouts()[0].exportToPDF(pdf, resolution=200)
    res = dict(gdb=gdb, aprx=aprx, pdf=pdf, escala=escala, capas=cuenta,
               superficies={k: round(v, 2) for k, v in sup.items()},
               porcentajes_sobre_util={k: round(sup[k] / u * 100, 2) for k in ("res", "av", "eq", "vias")},
               cesion_total_pct=round((u - sup["res"]) / u * 100, 2))
    # estandar del proyectista: cesion 40% = AV 15 + equipamiento 5 + vias 20 (variacion aceptada +/-2 puntos)
    obj = {"av": 15.0, "eq": 5.0, "vias": 20.0}
    res["desvio_vs_40_15_5_20"] = {k: round(sup[k] / u * 100 - v, 2) for k, v in obj.items()}
    res["desvio_vs_40_15_5_20"]["cesion"] = round(res["cesion_total_pct"] - 40.0, 2)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
