# -*- coding: utf-8 -*-
"""
Revisa una urbanizacion existente (DXF) contra la norma.
  python -I revisar.py PLANO.dxf --capa-lotes LOTES [--capa-perimetro PERIMETRO]
        [--capa-av "AREA_VERDE,EQUIPAMIENTO"] [--lote-min 200] [--frente-min 8] [--densidad 270]
Lotes = polilineas cerradas de la capa indicada. Calcula area, frente aprox. (lado corto del
rectangulo minimo), relacion fondo/frente (1.5-3.5) y porcentajes de cesion si hay perimetro.
"""
import argparse, math, sys, json
import ezdxf
from shapely.geometry import Polygon
CUADRO1 = {50: 32, 180: 37, 200: 39, 225: 41, 270: 44}

def polis(msp, capas):
    capas = {c.strip().upper() for c in capas.split(",")}
    out = []
    for e in msp.query("LWPOLYLINE POLYLINE"):
        if e.dxf.layer.upper() not in capas:
            continue
        pts = [tuple(p[:2]) for p in (e.get_points("xy") if e.dxftype() == "LWPOLYLINE" else [v.dxf.location for v in e.vertices])]
        if len(pts) >= 3:
            p = Polygon(pts)
            out.append(p if p.is_valid else p.buffer(0))
    return out

ap = argparse.ArgumentParser()
ap.add_argument("dxf"); ap.add_argument("--capa-lotes", required=True)
ap.add_argument("--capa-perimetro"); ap.add_argument("--capa-av")
ap.add_argument("--lote-min", type=float, default=200); ap.add_argument("--frente-min", type=float, default=8)
ap.add_argument("--densidad", type=int, default=270)
ap.add_argument("--norma", action="store_true", help="comparar con el Cuadro 1 de la OM 1061 en vez del 40%% estandar")
ap.add_argument("--cesion", type=float, default=40.0); ap.add_argument("--tolerancia", type=float, default=2.0)
a = ap.parse_args()
msp = ezdxf.readfile(a.dxf).modelspace()
lotes = polis(msp, a.capa_lotes)
if not lotes:
    sys.exit("Sin polilineas cerradas en la capa de lotes. Capas: " + ", ".join(sorted({e.dxf.layer for e in msp})))
obs = []
for i, p in enumerate(lotes, 1):
    r = p.minimum_rotated_rectangle; c = list(r.exterior.coords)
    l1, l2 = math.dist(c[0], c[1]), math.dist(c[1], c[2])
    fr, fo = min(l1, l2), max(l1, l2)
    m = []
    if p.area < a.lote_min: m.append("area %.1f < %.0f" % (p.area, a.lote_min))
    if fr < a.frente_min: m.append("frente %.2f < %.1f" % (fr, a.frente_min))
    if fr > 0 and not (1.5 <= fo / fr <= 3.5): m.append("fondo/frente %.2f fuera de 1.5-3.5" % (fo / fr))
    if m:
        q = p.representative_point(); obs.append({"lote": i, "E": round(q.x, 2), "N": round(q.y, 2), "obs": m})
res = {"lotes": len(lotes), "sup_lotes": round(sum(p.area for p in lotes), 2),
       "lote_min": round(min(p.area for p in lotes), 2), "lote_prom": round(sum(p.area for p in lotes) / len(lotes), 2),
       "observados": len(obs)}
if a.capa_perimetro:
    per = polis(msp, a.capa_perimetro)
    if per:
        T = max(per, key=lambda p: p.area).area
        av = sum(p.area for p in polis(msp, a.capa_av)) if a.capa_av else 0
        res.update({"sup_total": round(T, 2), "residencial_pct": round(100 * res["sup_lotes"] / T, 2),
                    "av_eq_pct": round(100 * av / T, 2),
                    "vias_pct_aprox": round(100 * (T - res["sup_lotes"] - av) / T, 2),
                    "cesion_total_pct": round(100 * (T - res["sup_lotes"]) / T, 2),
                    })
        if a.norma:
            res["criterio"] = "OM 1061/91 Cuadro 1, %d hab/ha" % a.densidad
            res["cesion_requerida_pct"] = CUADRO1[a.densidad]
            res["cumple_cesion"] = res["cesion_total_pct"] >= CUADRO1[a.densidad]
        else:  # estandar del proyectista: 40% = AV 15 + equipamiento 5 + vias 20, +/-2
            res["criterio"] = "estandar 40%% (AV 15 + EQ 5 + vias 20) +/-%g" % a.tolerancia
            res["cesion_requerida_pct"] = a.cesion
            res["desvio_cesion"] = round(res["cesion_total_pct"] - a.cesion, 2)
            res["desvio_av_eq_vs_20"] = round(res["av_eq_pct"] - 20.0, 2)
            res["desvio_vias_vs_20"] = round(res["vias_pct_aprox"] - 20.0, 2)
            res["cumple_cesion"] = abs(res["desvio_cesion"]) <= a.tolerancia
print(json.dumps({"resumen": res, "observaciones": obs[:200]}, ensure_ascii=False, indent=2))
