# -*- coding: utf-8 -*-
"""Urbanizacion EN VIVO dentro de la sesion abierta de ArcGIS Pro (MCP `arcgis`, execute_arcpy_code).

Uso desde execute_arcpy_code:
    import os, sys, importlib
    sys.path.insert(0, os.path.expanduser(r"~\\.claude\\skills\\urbanizaciones\\scripts"))
    import arcgis_vivo as av; importlib.reload(av)

Flujo probado el 2026-12-08 con el poligono LOTE + capa "tren" (proyecto borrar1.aprx):
  1. av.importar_lamina(aprx_generado, "PLANO URB X")   # lamina + mapas MAPA/CROQUIS de planimetria_arcgis.py
     av.copiar_capas("MAPA URB X", "Map5")              # capas con simbologia al mapa de trabajo
  2. r = av.franja_restriccion("Map5", "LOTE", "tren", gdb, 15, csv_util)   # buffer, franja, perimetro util
  3. (Bash) lotizar.py csv_util --geojson --alinear-con U1-U2 --av-al-fondo --fusionar-chicas 2 --cerrar-vias-muertas
  4. av.recargar("Map5", gdb, carpeta_geojson, ubic)    # vacia y carga Perimetro util, Predio, Manzano...
  5. av.actualizar_lamina("PLANO URB X", gdb, r["mensura"], r["franja"], png_cuadros)
Cada paso mueve la camara (av.volar) para que el proyectista vea el avance.
"""
import math, os, sys, time

import arcpy

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)
import planimetria_arcgis as pa  # noqa: E402

CAPAS_URB = [("Perimetro", "Perimetro"), ("Vertice_Perimetro", "Vertice Perimetro"), ("Manzano", "Manzano"),
             ("Eje_de_Via", "Eje de Via"), ("Predio", "Predio"), ("Area_Verde", "Area Verde"),
             ("Area_de_Equipamiento", "Area de Equipamiento")]


def proyecto():
    return arcpy.mp.ArcGISProject("CURRENT")


def volar(camara, x, y, escalas, pausa=1.0):
    """Mueve la camara (vista de mapa o marco del layout) por varias escalas, para que se vea el movimiento."""
    for s in escalas:
        camara.X, camara.Y, camara.scale = x, y, s
        time.sleep(pausa)


def vista_mapa(nombre_mapa):
    p = proyecto()
    m = p.listMaps(nombre_mapa)[0]
    m.openView()
    return m, p.activeView


def importar_lamina(aprx_generado, nombre_layout):
    """Importa en el proyecto abierto la lamina de un .aprx generado por planimetria_arcgis.py
    (via .pagx, que arrastra los mapas MAPA y CROQUIS). Renombra mapas: 'MAPA <nombre>' y 'CROQUIS <nombre>'."""
    src = arcpy.mp.ArcGISProject(aprx_generado)
    pagx = os.path.splitext(aprx_generado)[0] + "_lamina.pagx"
    src.listLayouts()[0].exportToPAGX(pagx)
    del src
    p = proyecto()
    lo = p.importDocument(pagx)
    lo.name = nombre_layout
    suf = nombre_layout.replace("PLANO ", "")
    for mf in lo.listElements("MAPFRAME_ELEMENT"):
        mf.map.name = "%s %s" % (mf.name, suf)
    lo.openView()
    return lo


def copiar_capas(mapa_origen, mapa_destino):
    """Copia las capas (con simbologia y etiquetas) de un mapa a otro, conservando el orden de dibujo."""
    p = proyecto()
    src, dst = p.listMaps(mapa_origen)[0], p.listMaps(mapa_destino)[0]
    capas = [l for l in src.listLayers() if l.isFeatureLayer and not l.isBroken]
    for l in reversed(capas):
        dst.addLayer(l, "TOP")
    return [l.name for l in capas]


def franja_restriccion(mapa, capa_terreno, capa_linea, gdb, dist=15.0, csv_util=None, prefijo="U"):
    """Buffer de `dist` m a cada lado de una linea (tren, carretera, quebrada) -> Franja;
    su parte dentro del terreno -> Franja_de_Seguridad; terreno - buffer -> Perimetro_Util (y CSV para lotizar.py)."""
    p = proyecto()
    m = p.listMaps(mapa)[0]
    terreno = [r[0] for r in arcpy.da.SearchCursor(m.listLayers(capa_terreno)[0], ["SHAPE@"])][0]
    linea = m.listLayers(capa_linea)[0]
    buf = r"memory\franja_buf"
    if arcpy.Exists(buf):
        arcpy.management.Delete(buf)
    arcpy.analysis.Buffer(linea, buf, "%s Meters" % dist, "FULL", "ROUND", "ALL")
    bg = [r[0] for r in arcpy.da.SearchCursor(buf, ["SHAPE@"])][0]
    fr = os.path.join(gdb, "Franja")
    arcpy.management.TruncateTable(fr)
    campos = [f.name for f in arcpy.ListFields(fr)]
    with arcpy.da.InsertCursor(fr, ["SHAPE@"] + (["BUFF_DIST"] if "BUFF_DIST" in campos else [])) as cur:
        cur.insertRow([bg] + ([dist] if "BUFF_DIST" in campos else []))
    fs = bg.intersect(terreno, 4)
    fsfc = os.path.join(gdb, "Franja_de_Seguridad")
    arcpy.management.TruncateTable(fsfc)
    with arcpy.da.InsertCursor(fsfc, ["SHAPE@", "SUPERFICIE"]) as cur:
        cur.insertRow([fs, round(fs.area, 2)])
    util = terreno.difference(bg)
    uf = os.path.join(gdb, "Perimetro_Util")
    if arcpy.Exists(uf):
        arcpy.management.Delete(uf)
    arcpy.management.CopyFeatures([util], uf)
    pts = [(pt.X, pt.Y) for pt in util.getPart(0) if pt]
    if pts and pts[0] == pts[-1]:
        pts = pts[:-1]
    if csv_util:
        with open(csv_util, "w", encoding="utf-8") as f:
            f.write("PUNTO,ESTE,NORTE\n")
            for i, (x, y) in enumerate(pts, 1):
                f.write("%s%d,%.3f,%.3f\n" % (prefijo, i, x, y))
    # lado del util que da a la linea (para --alinear-con)
    lados = []
    for i in range(len(pts)):
        a_, b_ = pts[i], pts[(i + 1) % len(pts)]
        mid = arcpy.PointGeometry(arcpy.Point((a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2), terreno.spatialReference)
        lados.append((mid.distanceTo(bg.boundary()), "%s%d-%s%d" % (prefijo, i + 1, prefijo, (i + 1) % len(pts) + 1)))
    return {"mensura": terreno.area, "franja": fs.area, "util": util.area, "partes_util": util.partCount,
            "vertices": pts, "lado_frente": min(lados)[1], "csv": csv_util}


def recargar(mapa, gdb, carpeta_geojson, ubic, pausa=1.2, perimetro_util=True):
    """Vacia las capas de la urbanizacion en la gdb y carga la nueva lotizacion (GeoJSON de lotizar.py),
    capa por capa y con pausas, para que se vea en el mapa. Perimetro = poligono util (respeta la franja)."""
    m, mv = vista_mapa(mapa)
    cuenta = {}
    capas = CAPAS_URB if perimetro_util else CAPAS_URB[2:]
    for fc, nombre in capas + [("Cota_Predio", "Cota Predio")]:
        arcpy.management.TruncateTable(os.path.join(gdb, fc))
    for fc, nombre in capas:
        cuenta[fc] = pa.cargar_geojson(os.path.join(carpeta_geojson, fc + ".geojson"), os.path.join(gdb, fc),
                                       ubic if fc == "Predio" else None)
        pa.calc_superficie(os.path.join(gdb, fc))
        if fc == "Vertice_Perimetro":  # vertices 1..n
            with arcpy.da.UpdateCursor(os.path.join(gdb, fc), ["PUNTO"]) as cur:
                for i, r in enumerate(cur, 1):
                    cur.updateRow([str(i) if isinstance(r[0], str) else i])
        if m.listLayers(nombre):
            m.listLayers(nombre)[0].visible = True
        mv.camera.scale = mv.camera.scale * 1.0001  # fuerza el redibujo
        time.sleep(pausa)
    cuenta["Cota_Predio"] = pa.cotas_predio(gdb)
    if m.listLayers("Cota Predio"):
        m.listLayers("Cota Predio")[0].visible = True
    return cuenta


def superficies(gdb, mensura, franja):
    s = dict(mensura=mensura, franja=franja, res=pa.suma_area(os.path.join(gdb, "Predio")),
             av=pa.suma_area(os.path.join(gdb, "Area_Verde")),
             eq=pa.suma_area(os.path.join(gdb, "Area_de_Equipamiento")))
    s["util"] = mensura - franja
    s["vias"] = s["util"] - s["res"] - s["av"] - s["eq"]
    return s


def actualizar_lamina(nombre_layout, gdb, mensura, franja, png_cuadros, pdf=None, escala=None, animar=True):
    """Relacion de superficies (mensura 100 %, resto sobre el util), cuadros del panel derecho y encuadre."""
    p = proyecto()
    lo = p.listLayouts(nombre_layout)[0]
    lo.openView()
    el = {e.name: e for e in lo.listElements()}
    s = superficies(gdb, mensura, franja)
    u, f2 = s["util"], pa.f2
    txt = {"Text 99": f2(s["mensura"]) + " m²", "Text 77": "100.00 %",
           "Text 100": f2(s["franja"]) + " m²", "Text 78": f2(s["franja"] / u * 100) + " %",
           "Text 101": f2(u) + " m²", "Text 79": "100.00 %",
           "Text 108": f2(s["res"]) + " m²", "Text 81": f2(s["res"] / u * 100) + " %",
           "Text 109": f2(s["av"]) + " m²", "Text 86": f2(s["av"] / u * 100) + " %",
           "Text 110": f2(s["eq"]) + " m²", "Text 91": f2(s["eq"] / u * 100) + " %",
           "Text 111": f2(s["vias"]) + " m²", "Text 93": f2(s["vias"] / u * 100) + " %"}
    for k, v in txt.items():
        if k in el:
            el[k].text = v
    h = pa.png_cuadros(gdb, s, png_cuadros)
    host = el["Picture 4"]
    host.sourceImage = png_cuadros
    host.elementWidth, host.elementHeight = 199.0, h
    host.elementPositionX, host.elementPositionY = 1067.5, 818.0 - h / 2
    for n in ("Franja", "Franja de Seguridad"):
        lyr = el["MAPA"].map.listLayers(n)
        if lyr:
            lyr[0].visible = franja > 0
    ext = arcpy.Describe(os.path.join(gdb, "Perimetro")).extent
    cx, cy = (ext.XMin + ext.XMax) / 2, (ext.YMin + ext.YMax) / 2
    mf = el["MAPA"]
    req = max(ext.width / (mf.elementWidth / 1000 * 0.92), ext.height / (mf.elementHeight / 1000 * 0.92))
    esc = escala or next((e for e in pa.ESCALAS if e >= req), int(req) + 1)
    volar(mf.camera, cx, cy, [esc * 4, esc * 2, esc * 1.3, esc] if animar else [esc], 1.2 if animar else 0)
    if pdf:
        lo.exportToPDF(pdf, resolution=200)
    s["pct"] = {k: round(s[k] / u * 100, 2) for k in ("res", "av", "eq", "vias")}
    s["cesion_pct"] = round((u - s["res"]) / u * 100, 2)
    s["escala"] = esc
    return s


def rotulo_en_linea(nombre_layout, elemento, texto, capa_linea_geom, offset=22.0, mapa_frame="MAPA"):
    """Coloca un texto del layout paralelo a una linea (p. ej. 'LINEA FERREA - FRANJA DE SEGURIDAD 15 m'),
    desplazado `offset` m hacia un lado, convirtiendo coordenadas UTM a mm de pagina."""
    p = proyecto()
    lo = p.listLayouts(nombre_layout)[0]
    el = {e.name: e for e in lo.listElements()}
    pts = [pt for pt in capa_linea_geom.getPart(0) if pt]
    (x1, y1), (x2, y2) = (pts[0].X, pts[0].Y), (pts[-1].X, pts[-1].Y)
    L = math.hypot(x2 - x1, y2 - y1)
    dx, dy = (x2 - x1) / L, (y2 - y1) / L
    mx, my = (x1 + x2) / 2 + offset * dy, (y1 + y2) / 2 - offset * dx
    mf = el[mapa_frame]
    cam = mf.camera
    t = el[elemento]
    t.text = texto
    t.elementPositionX = mf.elementPositionX + (mx - cam.X) / cam.scale * 1000
    t.elementPositionY = mf.elementPositionY + (my - cam.Y) / cam.scale * 1000
    t.elementRotation = math.degrees(math.atan2(dy, dx))
    return t
