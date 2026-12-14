# -*- coding: utf-8 -*-
"""
Anteproyecto de urbanizacion (lotizacion) a partir de un perimetro UTM.
Estilo de los planos del proyectista (Arbieto / Distrito 5 Angostura, Cochabamba).

Uso:
  python -I lotizar.py PERIMETRO.csv --nombre "URBANIZACION X" --salida D:/ruta/urb_x
  python -I lotizar.py PERIMETRO.dxf --capa PERIMETRO ...

PERIMETRO.csv: una fila por vertice, en orden. Acepta P,E,N / P,N,E / P,N,E,Z,D,
con o sin encabezado: el Norte se reconoce por su magnitud (>= 1 000 000).
Salidas: <salida>.dxf, <salida>_lotes.csv, <salida>_resumen.json (+ resumen en pantalla).
Requiere: ezdxf, shapely.
"""
import argparse, csv, json, math, os, sys
from collections import defaultdict

import ezdxf
from ezdxf.enums import TextEntityAlignment
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity

# Cuadro N.1 OM 1061/91 (densidad hab/ha -> % cesion total, vias max, equip, AV min)
CUADRO1 = {50: (32, 18, 1.7, 12.3), 180: (37, 18, 1.7, 17.3), 200: (39, 18, 1.9, 19.1),
           225: (41, 18, 2.1, 20.9), 270: (44, 18, 2.4, 23.6)}

# ---------------------------------------------------------------- entrada
def leer_perimetro(ruta, capa=None):
    ext = os.path.splitext(ruta)[1].lower()
    if ext in (".dxf",):
        doc = ezdxf.readfile(ruta)
        cands = []
        for e in doc.modelspace().query("LWPOLYLINE POLYLINE"):
            if capa and e.dxf.layer.upper() != capa.upper():
                continue
            pts = [tuple(p[:2]) for p in (e.get_points("xy") if e.dxftype() == "LWPOLYLINE"
                                          else [v.dxf.location for v in e.vertices])]
            if len(pts) >= 3:
                cands.append(pts)
        if not cands:
            sys.exit("No hay polilineas en el DXF (revisa --capa).")
        pts = max(cands, key=lambda p: Polygon(p).area)
        return [("P%d" % (i + 1), x, y) for i, (x, y) in enumerate(pts)]
    filas = []
    with open(ruta, newline="", encoding="utf-8-sig") as f:
        muestra = f.read(2048); f.seek(0)
        sep = ";" if muestra.count(";") > muestra.count(",") else ("\t" if "\t" in muestra else ",")
        for r in csv.reader(f, delimiter=sep):
            nums = []
            for v in r:
                try:
                    nums.append(float(v.replace(" ", "")))
                except ValueError:
                    pass
            grandes = [v for v in nums if abs(v) >= 1e5]
            if len(grandes) < 2:
                continue  # encabezado o fila vacia
            n = [v for v in grandes if v >= 1e6]
            e = [v for v in grandes if v < 1e6]
            if not n or not e:
                continue
            nombre = r[0].strip() if r and not _es_num(r[0]) else "P%d" % (len(filas) + 1)
            filas.append((nombre, e[0], n[0]))
    if len(filas) >= 2 and math.dist(filas[0][1:], filas[-1][1:]) < 0.01:
        filas = filas[:-1]
    if len(filas) < 3:
        sys.exit("El perimetro necesita al menos 3 vertices.")
    return filas


def _es_num(s):
    try:
        float(s); return True
    except ValueError:
        return False

# ---------------------------------------------------------------- utilidades
def partes(g):
    if g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    if isinstance(g, MultiPolygon):
        return list(g.geoms)
    return [p for p in getattr(g, "geoms", []) if isinstance(p, Polygon)]


def mayor(g):
    p = partes(g)
    return max(p, key=lambda x: x.area) if p else None


def dentro(site, x, y):
    return site.contains(Point(x, y))


def orientacion_auto(poly):
    r = poly.minimum_rotated_rectangle
    c = list(r.exterior.coords)
    best = max(((c[i], c[i + 1]) for i in range(4)), key=lambda s: math.dist(*s))
    return math.degrees(math.atan2(best[1][1] - best[0][1], best[1][0] - best[0][0])) % 180

# ---------------------------------------------------------------- diseno
def lado_perimetro(verts, texto):
    """'P3-P4' -> LineString UTM de ese lado del perimetro."""
    a_, b_ = [t.strip().upper() for t in texto.split("-")]
    pos = {n.upper(): (e, nn) for n, e, nn in verts}
    if a_ not in pos or b_ not in pos:
        sys.exit("No existen los vertices %s / %s (hay: %s)" % (a_, b_, ", ".join(pos)))
    return LineString([pos[a_], pos[b_]])


def disenar(site_utm, a, verts=None):
    c = site_utm.centroid
    calle = lado_perimetro(verts, a.alinear_con) if a.alinear_con else None
    if calle is not None:
        # como el ALIGN del video: manzanas paralelas a la calle existente, arrancando desde ella
        (x1, y1), (x2, y2) = calle.coords
        ang = math.degrees(math.atan2(y2 - y1, x2 - x1)) % 360
        loc = affinity.rotate(calle, -ang, origin=c).centroid.y
        s_ = affinity.rotate(site_utm, -ang, origin=c)
        if loc > (s_.bounds[1] + s_.bounds[3]) / 2:
            ang = (ang + 180) % 360  # que la calle quede abajo (inicio de la rejilla)
    else:
        ang = orientacion_auto(site_utm) if a.angulo is None else a.angulo
    site = affinity.rotate(site_utm, -ang, origin=c)
    # zona con acceso: el terreno mas la calle existente (los lotes pueden dar frente a ella)
    acceso = site
    if calle is not None:
        acceso = site.union(affinity.rotate(calle, -ang, origin=c).buffer(a.ancho_calle_existente, cap_style=2))
    minx, miny, maxx, maxy = site.bounds
    L = sum(anchos_lotes(a))
    D = 2 * a.fondo

    # rejilla de manzanas
    xs, x = [], minx + a.desfase_x
    while x < maxx:
        xs.append(x); x += L + a.via
    anchos_v = [a.via] * len(xs)  # ancho de la calle ANTES de cada manzana (indice 0 sin uso)
    if getattr(a, "entrada_principal", False) and len(xs) > 2:
        # calle perpendicular al frente mas cercana al centro del terreno -> colectora (entrada principal)
        cx = (minx + maxx) / 2
        k = min(range(1, len(xs)), key=lambda i: abs(xs[i] - a.via / 2 - cx))
        xs = [v + (a.colectora - a.via if i >= k else 0) for i, v in enumerate(xs)]
        anchos_v[k] = a.colectora
        while xs and xs[-1] >= maxx:
            xs.pop(); anchos_v.pop()
    ys, y, j = [], miny + a.desfase_y, 0
    anchos_h = []
    while y < maxy:
        ys.append(y)
        w = a.colectora if (a.colectora_cada and (j + 1) % a.colectora_cada == 0) else a.via
        anchos_h.append(w)
        y += D + w; j += 1

    manzanas, remanentes = [], []
    for jy, y0 in enumerate(ys):
        for ix, x0 in enumerate(xs):
            rect = box(x0, y0, x0 + L, y0 + D)
            clip = rect.intersection(site)
            if clip.area < 1:
                continue
            m = {"rect": (x0, y0, x0 + L, y0 + D), "clip": clip, "lotes": [], "rem": []}
            subdividir(m, acceso, a)
            manzanas.append(m)

    # ejes de vias (en coordenadas locales)
    ejes = []
    for i, x0 in enumerate(xs[1:]):
        w = anchos_v[i + 1]
        xc = x0 - w / 2
        ejes.append((LineString([(xc, miny - 10), (xc, maxy + 10)]), w))
    for jy, y0 in enumerate(ys[1:]):
        w = anchos_h[jy]
        yc = y0 - w / 2
        ejes.append((LineString([(minx - 10, yc), (maxx + 10, yc)]), w))

    calle_local = affinity.rotate(calle, -ang, origin=c) if calle is not None else None
    X = sorted(set([v for x in xs for v in (x, x + L)] + [minx - 1, maxx + 1]))
    Y = sorted(set([v for y in ys for v in (y, y + D)] + [miny - 1, maxy + 1]))
    return {"ang": ang, "c": c, "site": site, "manzanas": manzanas, "ejes": ejes, "calle_local": calle_local,
            "grilla": (X, Y), "acceso": acceso}


def cortar_x(R, n):
    """Divide R en n franjas verticales de igual area (cortes en x, coordenadas locales)."""
    x0, y0, x1, y1 = R.bounds
    A = R.area
    cortes = [x0 - 1]
    for k in range(1, n):
        lo_, hi = x0, x1
        for _ in range(40):
            xm = (lo_ + hi) / 2
            if R.intersection(box(x0 - 1, y0 - 1, xm, y1 + 1)).area < A * k / n:
                lo_ = xm
            else:
                hi = xm
        cortes.append((lo_ + hi) / 2)
    cortes.append(x1 + 1)
    return [mayor(R.intersection(box(cortes[i], y0 - 1, cortes[i + 1], y1 + 1))) for i in range(n)]


def fusionar_chicas(d, a):
    """Manzanas con pocos lotes (p. ej. un triangulo de esquina) se unen a la manzana vecina de su fila:
    desaparece la calle entre ambas y el terreno se reparte entre los lotes del extremo,
    sin bajar de --lote-min (pueden quedar mayores de 300 m2)."""
    d.setdefault("sin_via", [])
    site = d["site"]
    for m in sorted([m for m in d["manzanas"] if 0 < len(m["lotes"]) <= a.fusionar_chicas],
                    key=lambda m: len(m["lotes"])):
        x0, y0, x1, y1 = m["rect"]
        vec = [n for n in d["manzanas"] if n is not m and len(n["lotes"]) > a.fusionar_chicas
               and abs(n["rect"][1] - y0) < 0.5
               and (abs(n["rect"][2] + a.via - x0) < 0.5 or abs(x1 + a.via - n["rect"][0]) < 0.5)]
        if not vec:
            continue
        n = max(vec, key=lambda n: len(n["lotes"]))
        izq = n["rect"][2] <= x0
        gx0, gx1 = (n["rect"][2], x0) if izq else (x1, n["rect"][0])
        gap = box(gx0, y0, gx1, y1).intersection(site)
        extra = unary_union([gap, m["clip"]])
        ym = (y0 + y1) / 2
        nuevos_lotes = [l for l in n["lotes"]]
        resto = []
        for lado, ya, yb in (("S", y0 - 50, ym), ("N", ym, y1 + 50)):
            banda = extra.intersection(box(min(gx0, x0) - 50, ya, max(gx1, x1) + 50, yb))
            if banda.area < 1:
                continue
            fila = [l for l in n["lotes"] if l["lado"] == lado]
            if not fila:
                resto.append(banda); continue
            ext = max(fila, key=lambda l: l["geom"].centroid.x) if izq else min(fila, key=lambda l: l["geom"].centroid.x)
            R = mayor(unary_union([ext["geom"], banda]).buffer(0.001).buffer(-0.001))
            ancho = R.bounds[2] - R.bounds[0]
            k = max(1, round(ancho / a.frente))
            while k > 1 and R.area / k < a.lote_min:
                k -= 1
            while R.area / k > a.lote_max:
                k += 1
            nuevos_lotes.remove(ext)
            for g in cortar_x(R, k):
                if g is not None and g.area > 1:
                    nuevos_lotes.append({"geom": g, "lado": lado, "k": ext["k"], "frente": a.frente, "ok": True})
        n["lotes"] = nuevos_lotes
        n["rem"] += resto
        n["clip"] = unary_union([n["clip"], extra])
        d["sin_via"].append(gap)
        d["manzanas"].remove(m)


def vias_muertas(d, a):
    """Tramos de calle que no dan frente a ningun lote (solo a AV/equipamiento o al lindero) pasan a AV.
    La calle se divide en celdas con la grilla de manzanas: un tramo se queda si comparte borde con un lote;
    un cruce, si une al menos dos tramos que se quedan."""
    site = d["site"]
    lotes = unary_union([l["geom"] for m in d["manzanas"] for l in m["lotes"]])
    borde_lotes = lotes.boundary
    via = site.difference(unary_union([m["clip"] for m in d["manzanas"]]))
    if d.get("sin_via"):
        via = via.difference(unary_union(d["sin_via"]))
    X, Y = d["grilla"]
    celdas = []
    for i in range(len(X) - 1):
        for j in range(len(Y) - 1):
            g = box(X[i], Y[j], X[i + 1], Y[j + 1]).intersection(via)
            for q in partes(g):
                if q.area > 0.5:
                    celdas.append(q)
    queda = [q.buffer(0.05).intersection(borde_lotes).length > 2.0 for q in celdas]
    for _ in range(3):  # cruces que conectan tramos que se quedan
        for k, q in enumerate(celdas):
            if queda[k]:
                continue
            vec = sum(1 for t, qq in enumerate(celdas) if queda[t] and t != k
                      and q.buffer(0.05).intersection(qq).length > 2.0)
            if vec >= 2:
                queda[k] = True
    muertas = unary_union([q for k, q in enumerate(celdas) if not queda[k]])
    return [p for p in partes(muertas.buffer(0.01).buffer(-0.01)) if p.area > 20]


def rescatar_frente(d, a):
    """Sobrantes que dan a la calle existente: lote propio si cumple, o se suman al lote vecino.
    Asi el frente de la urbanizacion queda con lotes y no con astillas de area verde."""
    calle = d.get("calle_local")
    if calle is None:
        return
    for m in d["manzanas"]:
        nuevos = []
        for g in m["rem"]:
            fr = g.buffer(0.5).intersection(calle).length
            if fr < 1.0:
                nuevos.append(g); continue
            if g.area >= a.lote_min and fr >= a.frente_min and g.area <= a.lote_max:
                m["lotes"].append({"geom": g, "lado": "S", "k": -1, "frente": fr, "ok": True})
                continue
            vec = [l for l in m["lotes"] if l["geom"].buffer(0.05).intersects(g)]
            vec = [l for l in vec if l["geom"].area + g.area <= a.lote_max]
            if vec:
                l = min(vec, key=lambda l: l["geom"].area)
                u = mayor(unary_union([l["geom"], g]).buffer(0.001).buffer(-0.001))
                if u is not None and len(partes(u)) == 1:
                    l["geom"] = u; continue
            nuevos.append(g)
        m["rem"] = nuevos


# ---------------------------------------------------------------- reglas TREN (el proyectista, 2026-12-14)
def _k_lotes(A, a):
    """Cuantos lotes iguales caben en A: cerca del lote tipo, sin bajar de --lote-min ni pasar --lote-max."""
    k = max(1, int(A / (a.frente * a.fondo) + 0.5))
    while k > 1 and A / k < a.lote_min:
        k -= 1
    while A / k > a.lote_max:
        k += 1
    return k


def _repartir(m, sel, extra, d, a):
    """Une los lotes 'sel' (misma fila) con 'extra' y parte el conjunto en lotes de igual area
    con cortes paralelos a los costados (x = cte). Devuelve True si quedo hecho."""
    lado = sel[0]["lado"]
    U = mayor(unary_union([l["geom"] for l in sel] + [extra]).buffer(0.01, join_style=2).buffer(-0.01, join_style=2))
    if U is None or len(partes(unary_union([l["geom"] for l in sel] + [extra]).buffer(0.01))) != 1:
        return False
    x0, y0, x1, y1 = m["rect"]
    site = d.get("acceso", d["site"])
    k = _k_lotes(U.area, a)
    while k >= 1:
        if U.area / k <= a.lote_max:
            piezas = cortar_x(U, k) if k > 1 else [U]
            nuevos = [evaluar({"geom": g, "lado": lado, "k": sel[0]["k"]}, site, a, y0, y1)
                      for g in piezas if g is not None]
            if len(nuevos) == k and all(l["ok"] for l in nuevos):
                for l in sel:
                    m["lotes"].remove(l)
                m["lotes"] += nuevos
                m["clip"] = unary_union([m["clip"], extra])
                return True
        k -= 1
    return False


def _grupos(m, l):
    """[l] y [l, su vecino de fila] (el lote que comparte costado con l): grupos a repartir con un sobrante."""
    yield [l]
    vec = [v for v in m["lotes"] if v is not l and v["lado"] == l["lado"]
           and v["geom"].buffer(0.05).intersection(l["geom"]).area > 0.5]
    for v in vec:
        yield [l, v]


def _bandas(m, a):
    """Franja en y de cada fila de lotes de la manzana: {'S': (ya, yb), 'N': (ya, yb)}."""
    x0, y0, x1, y1 = m["rect"]
    lados = {l["lado"] for l in m["lotes"]}
    if lados == {"S", "N"}:
        return {"S": (y0, (y0 + y1) / 2), "N": ((y0 + y1) / 2, y1)}
    if lados == {"S"}:
        return {"S": (y0, y0 + a.fondo)}
    if lados == {"N"}:
        return {"N": (y1 - a.fondo, y1)}
    return {}


def absorber_cabeceras(d, a):
    """Regla 10/12: la calle que solo bordea la cabecera de una manzana (al otro lado no hay lotes,
    solo lindero o AV suelta) se elimina. La manzana llega al lindero; la franja se reparte entre los
    lotes de cabecera (1 o 2 por fila), que se parten en lotes iguales cercanos al tipo."""
    d.setdefault("sin_via", [])
    site = d["site"]
    minx, _, maxx, _ = site.bounds
    hecho = 0
    for m in list(d["manzanas"]):
        if m not in d["manzanas"] or not m["lotes"]:
            continue
        x0, y0, x1, y1 = m["rect"]
        fila_mz = [n for n in d["manzanas"] if n is not m and abs(n["rect"][1] - y0) < 0.5]
        for derecha in (True, False):
            lado_x = [n for n in fila_mz if (n["rect"][0] >= x1 - 0.5 if derecha else n["rect"][2] <= x0 + 0.5)]
            if any(n["lotes"] for n in lado_x):
                continue  # al otro lado hay lotes: la calle sirve
            xa, xb = (x1, maxx + 1) if derecha else (minx - 1, x0)
            otros = unary_union([n["clip"] for n in d["manzanas"] if n is not m and n not in lado_x] or [Polygon()])
            R = box(xa, y0, xb, y1).intersection(site).difference(otros).difference(m["clip"])
            R = mayor(R.buffer(0.01, join_style=2).buffer(-0.01, join_style=2)) if R.area > 1 else None
            if R is None or R.area < 20 or R.distance(m["clip"]) > 0.05:
                continue
            for lado, (ya, yb) in _bandas(m, a).items():
                banda = mayor(R.intersection(box(xa - 1, ya, xb + 1, yb)))
                if banda is None or banda.area < 1:
                    continue
                fila = sorted([l for l in m["lotes"] if l["lado"] == lado], key=lambda l: l["geom"].centroid.x,
                              reverse=derecha)
                mejor = None
                for g in (1, 2):  # cabecera sola o junto con su vecino: el reparto mas cercano al lote tipo
                    if len(fila) < g:
                        break
                    A = sum(l["geom"].area for l in fila[:g]) + banda.area
                    k = _k_lotes(A, a)
                    dev = abs(A / k - a.frente * a.fondo)
                    if mejor is None or dev < mejor[0] - 1:
                        mejor = (dev, g)
                if mejor and _repartir(m, fila[:mejor[1]], banda, d, a):
                    R = R.difference(banda)
            resto = [p for p in partes(R.buffer(-0.01).buffer(0.01)) if p.area > 0.5]
            m["rem"] += resto
            m["clip"] = unary_union([m["clip"]] + resto)
            for n in lado_x:  # AV suelta del otro lado de la calle eliminada
                if n["clip"].intersects(box(xa, y0, xb, y1)):
                    d["manzanas"].remove(n)
            d["sin_via"].append(box(xa, y0, xb, y1).intersection(site))
            hecho += 1
    return hecho


def av_sueltas_a_lotes(d, a):
    """Regla 11: un remanente (AV suelta) pegado al COSTADO de un lote se fusiona con el, sin ochave,
    y el conjunto se parte en lotes iguales (2 si alcanza). Lo que no cumple sigue siendo AV."""
    n = 0
    for m in d["manzanas"]:
        if not m["lotes"]:
            continue
        quedan = []
        for g in sorted(m["rem"], key=lambda g: -g.area):
            if g.area < 1:
                continue
            cand = []
            for l in m["lotes"]:
                comun = l["geom"].boundary.intersection(g.buffer(0.05))
                if comun.length < 2.0:
                    continue
                bx0, by0, bx1, by1 = comun.bounds
                if (by1 - by0) < (bx1 - bx0):
                    continue  # toca por el fondo, no por el costado
                cand.append((comun.length, l))
            if any(_repartir(m, sel, g, d, a) for _, l in sorted(cand, key=lambda t: -t[0]) for sel in _grupos(m, l)):
                n += 1
            else:
                quedan.append(g)
        m["rem"] = quedan
    return n


def pegar_astillas(d, ces, a):
    """Astillas de AV (< --lote-min, p. ej. remates de calle contra el lindero) pegadas a un lote:
    se suman a ese lote, o se reparten con el si pasa de --lote-max."""
    n = 0
    quedan = []
    for g in ces["av"]:
        if g.area >= a.lote_min or g.area < 0.5:
            quedan.append(g); continue
        cand = []
        for m in d["manzanas"]:
            for l in m["lotes"]:
                c = l["geom"].boundary.intersection(g.buffer(0.05)).length
                if c > 2.0:
                    cand.append((c, m, l))
        if any(_repartir(m, sel, g, d, a) for _, m, l in sorted(cand, key=lambda t: -t[0]) for sel in _grupos(m, l)):
            n += 1
        else:
            quedan.append(g)
    ces["av"] = quedan
    return n


def equipamiento_en_franja(d, ces, a):
    """Regla 14: AV y equipamiento en una sola zona al fondo; el equipamiento es la franja de esa zona
    a lo largo de su calle de abajo (hacia el frente), pegada al lindero, con el area exacta."""
    obj = ces["obj_eq"]
    if obj <= 0:
        return False
    site = d["site"]
    zona = unary_union(ces["av"] + ces["eq"]).buffer(0.05, join_style=2).buffer(-0.05, join_style=2)
    cands = [p for p in partes(zona) if p.area > obj * 1.3 and p.distance(site.exterior) < 0.5]
    if not cands:
        return False
    Z = max(cands, key=lambda p: p.area)
    zx0, zy0, zx1, zy1 = Z.bounds
    lo_, hi = zy0, zy1
    for _ in range(60):
        h = (lo_ + hi) / 2
        if Z.intersection(box(zx0 - 1, zy0 - 1, zx1 + 1, h)).area < obj:
            lo_ = h
        else:
            hi = h
    eq = Z.intersection(box(zx0 - 1, zy0 - 1, zx1 + 1, (lo_ + hi) / 2))
    if len(partes(eq)) != 1 or eq.distance(site.exterior) > 0.5 or abs(eq.area - obj) > 0.5:
        return False
    eq = mayor(eq)
    resto = unary_union(ces["av"] + ces["eq"]).difference(eq.buffer(0.001))
    ces["eq"] = [eq]
    ces["av"] = [p for p in partes(resto.buffer(-0.01, join_style=2).buffer(0.01, join_style=2)) if p.area > 0.5]
    return True


def anchos_lotes(a):
    """Frentes de una fila: esquinas con --frente-esquina, el resto con --frente."""
    n = max(1, a.lotes_fila)
    fe = a.frente_esquina or a.frente
    return [a.frente] if n == 1 else [fe] + [a.frente] * (n - 2) + [fe]


def subdividir(m, site, a):
    x0, y0, x1, y1 = m["rect"]
    ym = (y0 + y1) / 2
    anchos = anchos_lotes(a)
    cortes = [x0]
    for w in anchos:
        cortes.append(cortes[-1] + w)
    n = len(anchos)
    muestras = [x0 + (k + 0.5) * (x1 - x0) / 12 for k in range(12)]
    acc_s = sum(dentro(site, xx, y0 - 1.0) for xx in muestras) / 12
    acc_n = sum(dentro(site, xx, y1 + 1.0) for xx in muestras) / 12
    filas = []
    if acc_s > 0.15 and acc_n > 0.15:
        filas = [("S", y0, ym), ("N", ym, y1)]
    elif acc_s > 0.15:
        filas = [("S", y0, y0 + a.fondo)]
    elif acc_n > 0.15:
        filas = [("N", y1 - a.fondo, y1)]
    usado = []
    for lado, ya, yb in filas:
        fila = []
        for k in range(n):
            r = box(cortes[k], ya, cortes[k + 1], yb)
            p = mayor(r.intersection(m["clip"]))
            if p is None or p.area < 1:
                continue
            fila.append({"geom": p, "lado": lado, "k": k})
        fila = validar_fila(fila, site, a, lado, y0, y1)
        m["lotes"] += [l for l in fila if l["ok"]]
        m["rem"] += [l["geom"] for l in fila if not l["ok"]]
        usado += [l["geom"] for l in fila]
    resto = m["clip"].difference(unary_union(usado)) if usado else m["clip"]
    m["rem"] += [p for p in partes(resto) if p.area > 0.5]


def frente_efectivo(p, site, lado, y0, y1, a):
    xmin, _, xmax, _ = p.bounds
    yf = y0 if lado == "S" else y1
    off = -1.0 if lado == "S" else 1.0
    linea = LineString([(xmin - 1, yf), (xmax + 1, yf)])
    seg = p.buffer(0.01).intersection(linea)
    if seg.is_empty:
        return 0.0
    pts = [xmin + (xmax - xmin) * (t + 0.5) / 10 for t in range(10)]
    con_via = [xx for xx in pts if dentro(site, xx, yf + off) and p.buffer(0.02).contains(Point(xx, yf))]
    return seg.length * (len(con_via) / 10.0)


def evaluar(l, site, a, y0, y1):
    p = l["geom"]
    fe = frente_efectivo(p, site, l["lado"], y0, y1, a)
    l["frente"] = fe
    l["ok"] = p.area >= a.lote_min and fe >= a.frente_min
    return l


def validar_fila(fila, site, a, lado, y0, y1):
    for l in fila:
        evaluar(l, site, a, y0, y1)
    # fusionar piezas invalidas con su vecino si el resultado es valido
    cambio = True
    while cambio:
        cambio = False
        for i, l in enumerate(fila):
            if l["ok"]:
                continue
            for j in (i + 1, i - 1):
                if not (0 <= j < len(fila)):
                    continue
                u = unary_union([l["geom"], fila[j]["geom"]]).buffer(0.001).buffer(-0.001)
                if len(partes(u)) != 1 or u.area > a.lote_max:
                    continue  # no son contiguos o queda demasiado grande
                nuevo = evaluar({"geom": mayor(u), "lado": lado, "k": min(l["k"], fila[j]["k"])}, site, a, y0, y1)
                if nuevo["ok"]:
                    for idx in sorted((i, j), reverse=True):
                        fila.pop(idx)
                    fila.insert(min(i, j), nuevo)
                    cambio = True
                    break
            if cambio:
                break
    return fila

# ---------------------------------------------------------------- cesiones
def asignar_cesiones(d, a, area_total, av_extra=0.0):
    site = d["site"]
    if a.av_al_fondo:
        rescatar_frente(d, a)
    ms = d["manzanas"]
    sum_clip = sum(m["clip"].area for m in ms)
    area_vias = area_total - sum_clip
    if a.norma:  # Cuadro 1 de la OM 1061/91 segun densidad
        pct_total, _, pct_eq, pct_av_norma = CUADRO1[a.densidad]
        pct_av = max(pct_total - 100 * area_vias / area_total - pct_eq, a.av_min)
    else:        # estandar del proyectista: 40% = AV 15 + equipamiento 5 + vias 20 (con pequena variacion)
        pct_total, pct_eq, pct_av_norma = a.cesion, a.eq, a.av
        pct_av = max(a.av, pct_total - 100 * area_vias / area_total - pct_eq)
    obj_eq = area_total * pct_eq / 100
    obj_av = area_total * pct_av / 100
    if av_extra:  # calles sin salida que pasaran a AV: se ganan lotes
        obj_av = max(0.0, area_total * a.av / 100 - av_extra)

    av = [g for m in ms for g in m["rem"]]
    area_av = sum(g.area for g in av)
    eq = []

    def eficiencia(m):
        return sum(l["geom"].area for l in m["lotes"]) / max(m["clip"].area, 1)

    # equipamiento: lotes contiguos de la manzana mas central
    c = site.centroid
    if a.av_al_fondo:
        # frente a la calle existente (abajo en coordenadas locales) van lotes; cesiones al fondo
        cand = sorted([m for m in ms if m["lotes"]], key=lambda m: -m["clip"].centroid.y)
    else:
        cand = sorted([m for m in ms if m["lotes"]], key=lambda m: m["clip"].centroid.distance(c))
    if cand and obj_eq > 0:
        # equipamiento SIEMPRE = objetivo exacto (el proyectista: "si o si 5%"): lotes contiguos de una o mas manzanas;
        # el ultimo lote se corta para no pasarse y su sobrante va al area verde
        primera = cand[0]
        restantes = [primera]  # una sola manzana: el equipamiento debe ser un solo predio
        area_eq = 0.0
        for m in restantes:
            if area_eq >= obj_eq - 0.01:
                break
            orden = sorted(m["lotes"], key=lambda l: l["geom"].centroid.x)
            while orden and area_eq < obj_eq - 0.01:
                l = orden.pop(0)
                m["lotes"].remove(l)
                falta = obj_eq - area_eq
                g = l["geom"]
                if g.area > falta + 0.01:
                    izq, der = partir_area(g, falta)
                    eq.append(izq); av.append(der); area_eq += izq.area
                    area_av += der.area
                else:
                    eq.append(g); area_eq += g.area
    # area verde: manzanas enteras, agrupadas (el proyectista concentra el AV en 1-2 bloques grandes):
    # la primera es la de menor eficiencia; las siguientes, las vecinas del AV ya elegida.
    bloque_av = None
    while area_av < obj_av:
        libres = [m for m in ms if m["lotes"]]
        if not libres:
            break
        falta = obj_av - area_av

        def prioridad(m):
            if a.av_al_fondo:
                return (-round(m["clip"].centroid.y / 10), eficiencia(m))
            if bloque_av is None:
                return (0, eficiencia(m))
            vecina = m["clip"].distance(bloque_av) <= max(a.via, a.colectora) + 1
            return (0 if vecina else 1, m["clip"].distance(bloque_av), eficiencia(m))
        m = min(libres, key=prioridad)
        area_lotes = sum(l["geom"].area for l in m["lotes"])
        if area_lotes <= falta * 1.15:
            av += [l["geom"] for l in m["lotes"]]
            area_av += area_lotes
            m["lotes"] = []
            nuevo = m["clip"]
        else:
            g = []
            tomar(m, falta, g)
            av += g
            area_av += sum(x.area for x in g)
            nuevo = unary_union(g) if g else m["clip"]
        bloque_av = nuevo if bloque_av is None else unary_union([bloque_av, nuevo])
    # completar el equipamiento al objetivo exacto, en una sola pieza:
    # 1) con el area verde contigua (el AV puede quedar algo menor); 2) si no hay, con lotes vecinos
    area_eq = sum(g.area for g in eq)
    if eq and area_eq < obj_eq - 0.5:
        falta = obj_eq - area_eq
        equ = unary_union(eq).buffer(0.05)
        avu = unary_union(av) if av else Polygon()
        pieza = max((p for p in partes(avu) if p.intersects(equ) and p.area > falta),
                    key=lambda p: p.area, default=None)
        if pieza is not None:
            if unary_union(eq).centroid.x <= pieza.centroid.x:
                corte, _ = partir_area(pieza, falta)
            else:
                _, corte = partir_area(pieza, pieza.area - falta)
            eq.append(corte)
            av = partes(avu.difference(corte).buffer(-0.01).buffer(0.01))
        else:
            for m in sorted([m for m in ms if m["lotes"]], key=lambda m: m["clip"].distance(unary_union(eq))):
                orden = sorted(m["lotes"], key=lambda l: l["geom"].distance(unary_union(eq)))
                while orden and falta > 0.5:
                    l = orden.pop(0); m["lotes"].remove(l)
                    g = l["geom"]
                    if g.area > falta + 0.01:
                        izq, der = partir_area(g, falta)
                        cerca, lejos = (izq, der) if izq.distance(unary_union(eq)) <= der.distance(unary_union(eq)) else (der, izq)
                        if cerca.area < falta * 0.5:  # el corte quedo al reves
                            cerca, lejos = partir_area(g, g.area - falta)[::-1]
                        eq.append(cerca); av.append(lejos); falta -= cerca.area
                    else:
                        eq.append(g); falta -= g.area
                if falta <= 0.5:
                    break
    return {"av": av, "eq": eq, "area_vias": area_vias, "obj_av": obj_av, "obj_eq": obj_eq,
            "pct_total_req": pct_total, "pct_av_norma": pct_av_norma, "pct_eq_norma": pct_eq}


def REGLAS_NUEVAS(a):
    return any(getattr(a, k, False) for k in ("absorber_cabeceras", "av_sueltas_a_lotes", "eq_franja"))


def construir(site_utm, a, verts, T, av_extra=0.0):
    d = disenar(site_utm, a, verts)
    reg = d["reglas"] = {}
    if a.av_al_fondo:
        rescatar_frente(d, a)
    if a.fusionar_chicas:
        fusionar_chicas(d, a)
    if getattr(a, "absorber_cabeceras", False):
        reg["cabeceras_sin_calle"] = absorber_cabeceras(d, a)
    if getattr(a, "av_sueltas_a_lotes", False):
        reg["av_sueltas_a_lotes"] = av_sueltas_a_lotes(d, a)
    ces = asignar_cesiones(d, a, T, av_extra)
    if a.cerrar_vias_muertas:
        muertas = vias_muertas(d, a)
        ces["av"] += muertas
        d.setdefault("sin_via", []).extend(muertas)
        ces["vias_muertas_m2"] = sum(g.area for g in muertas)
    if getattr(a, "av_sueltas_a_lotes", False):
        reg["astillas_a_lotes"] = pegar_astillas(d, ces, a)
    if getattr(a, "eq_franja", False):
        reg["equipamiento_en_franja"] = equipamiento_en_franja(d, ces, a)
    return d, ces


def generar(site_utm, a, verts, T):
    """Diseno completo con todas las reglas activas (y 2a pasada si hubo calles muertas)."""
    d, ces = construir(site_utm, a, verts, T)
    if a.cerrar_vias_muertas and ces.get("vias_muertas_m2", 0) > 1:
        d2, ces2 = construir(site_utm, a, verts, T, ces["vias_muertas_m2"])  # el AV de calles muertas libera manzanas
        if sum(len(m["lotes"]) for m in d2["manzanas"]) >= sum(len(m["lotes"]) for m in d["manzanas"]):
            d, ces = d2, ces2
    return d, ces


def buscar_variante(site_utm, a, verts, T):
    """Prueba orientaciones (lado largo, cada lado del perimetro, cada 15 grados) y desfases;
    elige la de mas lotes con la cesion mas cercana al objetivo. Devuelve una copia de a."""
    import copy
    angs = {round(orientacion_auto(site_utm), 1)}
    pts = list(site_utm.exterior.coords)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if math.hypot(x2 - x1, y2 - y1) >= 30:
            angs.add(round(math.degrees(math.atan2(y2 - y1, x2 - x1)) % 180, 1))
    angs |= set(range(0, 180, 15))
    dxs, dys = (0.0, a.frente), (0.0, a.fondo / 2)
    if a.alinear_con:  # angulo fijo por la calle existente; la rejilla arranca en ella
        angs, dys = {None}, (0.0,)
        dxs = [i * 3.0 for i in range(int((sum(anchos_lotes(a)) + a.via) / 3))]
    mejor = None
    for ang in sorted(angs, key=lambda v: -1 if v is None else v):
        for dx in dxs:
            for dy in dys:
                b = copy.copy(a); b.angulo, b.desfase_x, b.desfase_y = ang, dx, dy
                try:
                    if REGLAS_NUEVAS(b):
                        d, ces = generar(site_utm, b, verts, T)
                    else:
                        d = disenar(site_utm, b, verts)
                        ces = asignar_cesiones(d, b, T)
                except Exception:
                    continue
                res = sum(l["geom"].area for m in d["manzanas"] for l in m["lotes"])
                nl = sum(len(m["lotes"]) for m in d["manzanas"])
                ces_pct = 100 * (T - res) / T
                fuera = max(0.0, abs(ces_pct - ces["pct_total_req"]) - (0 if a.norma else a.tolerancia))
                clave = (-round(fuera) if not a.norma else -(ces_pct < ces["pct_total_req"]), nl, res)
                if mejor is None or clave > mejor[0]:
                    mejor = (clave, b, nl, ces_pct)
    if mejor is None:
        return a
    print("Variante elegida: angulo %s, desfase %.1f/%.1f -> %d lotes, cesion %.2f%%"
          % (mejor[1].angulo if mejor[1].angulo is not None else "calle", mejor[1].desfase_x, mejor[1].desfase_y, mejor[2], mejor[3]), file=sys.stderr)
    return mejor[1]


def partir_area(g, area_izq):
    """Corta g con una linea x = cte (coordenadas locales) dejando area_izq a la izquierda."""
    x0, y0, x1, y1 = g.bounds
    lo_, hi = x0, x1
    for _ in range(50):
        xm = (lo_ + hi) / 2
        if g.intersection(box(x0 - 1, y0 - 1, xm, y1 + 1)).area < area_izq:
            lo_ = xm
        else:
            hi = xm
    xm = (lo_ + hi) / 2
    return (unary_union(partes(g.intersection(box(x0 - 1, y0 - 1, xm, y1 + 1)))),
            unary_union(partes(g.intersection(box(xm, y0 - 1, x1 + 1, y1 + 1)))))


def tomar(m, objetivo, destino):
    """Quita lotes de una manzana (desde un extremo) hasta sumar el objetivo."""
    orden = sorted(m["lotes"], key=lambda l: (l["geom"].centroid.x))
    s = 0
    while orden and s < objetivo:
        l = orden.pop(0)
        destino.append(l["geom"]); s += l["geom"].area
        m["lotes"].remove(l)

# ---------------------------------------------------------------- numeracion
def letra(i):
    """1->A, 26->Z, 27->AA (manzanas con letras: Art. 95 OM 1061 y planimetrias 2026 del proyectista)."""
    s = ""
    while i > 0:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def numerar(d, codigo="letra"):
    ms = [m for m in d["manzanas"] if m["lotes"]]
    ms.sort(key=lambda m: (round(m["rect"][1], 1), m["rect"][0]))
    for i, m in enumerate(ms, 1):
        m["nombre"] = letra(i) if codigo == "letra" else "M-%d" % i
        sur = sorted([l for l in m["lotes"] if l["lado"] == "S"], key=lambda l: -l["geom"].centroid.x)
        nor = sorted([l for l in m["lotes"] if l["lado"] == "N"], key=lambda l: l["geom"].centroid.x)
        for k, l in enumerate(sur + nor, 1):
            l["num"] = k
    d["manzanas_ok"] = ms

def redondear_manzanas(d, a):
    """Formato La Florida: esquinas de manzana con Fillet R (5 m), arcos de RADIO y diagonal de
    TRIANGULACION. Recorta los lotes de esquina al contorno redondeado (coordenadas locales)."""
    r = a.radio
    for m in d["manzanas_ok"]:
        raw = unary_union([l["geom"] for l in m["lotes"]]).buffer(0.01, join_style=2).buffer(-0.01, join_style=2)
        raw = mayor(raw) or raw
        m["raw"] = raw
        red = raw
        if r > 0:
            red = raw.buffer(-r, join_style=2).buffer(r, resolution=16, join_style=1)
            red = mayor(red) if not isinstance(red, Polygon) else red
            if red is None or red.is_empty or red.area < raw.area * 0.97:
                red = raw  # manzana muy angosta o irregular: se deja con esquinas vivas
            else:
                # ochave SOLO en cruces de dos vias: las esquinas que tocan el lindero del predio quedan vivas
                borde = d["site"].exterior
                if getattr(a, "ochave_franja", False) and d.get("calle_local") is not None:
                    # la franja de seguridad / calle existente del frente cuenta como via: alli SI hay ochave
                    borde = borde.difference(d["calle_local"].buffer(1.0, cap_style=2))
                cortes = [p for p in partes(raw.difference(red)) if p.area > 0.01 and p.distance(borde) > 0.5]
                red = raw.difference(unary_union(cortes)) if cortes else raw
                red = mayor(red) if not isinstance(red, Polygon) else red
        m["redondeada"] = red
        if red is not raw:
            for l in m["lotes"]:
                g = l["geom"].intersection(red)
                l["geom"] = mayor(g) if not isinstance(g, Polygon) else g
            arcos = red.exterior.difference(raw.exterior.buffer(0.05))
            m["arcos"] = [g for g in (getattr(arcos, "geoms", None) or [arcos])
                          if isinstance(g, LineString) and g.length > 1]
        else:
            m["arcos"] = []
        cs = list(raw.convex_hull.exterior.coords)[:-1]
        best = max(((math.dist(p, q), p, q) for i, p in enumerate(cs) for q in cs[i + 1:]), default=None)
        m["diagonal"] = LineString([best[1], best[2]]) if best and a.triangulacion else None


def nombre_calle(t, w, site_utm):
    """CALLE COMPARTIDA si el eje corre por el lindero (media calle del vecino); si no, INNOMINADA."""
    borde = site_utm.exterior.buffer(w / 2 + 1.0)
    tipo = "COMPARTIDA" if t.intersection(borde).length > 0.8 * t.length else "INNOMINADA"
    return "CALLE %s DE %.2f mts." % (tipo, w)


# ---------------------------------------------------------------- DXF
CAPAS = {
    "PERIMETRO": (1, "DASHDOT"), "MANZANAS": (7, "CONTINUOUS"), "LOTES": (8, "CONTINUOUS"),
    "EJES_VIA": (2, "CENTER"), "AREA_VERDE": (3, "CONTINUOUS"), "EQUIPAMIENTO": (3, "CONTINUOUS"),
    "TXT_MANZANA": (5, "CONTINUOUS"), "TXT_LOTE": (1, "CONTINUOUS"), "TXT_SUP": (3, "CONTINUOUS"),
    "TXT_VIAS": (7, "CONTINUOUS"), "COTAS_LOTES": (8, "CONTINUOUS"), "VERTICES": (7, "CONTINUOUS"),
    "RETICULA": (8, "CONTINUOUS"), "CUADROS": (7, "CONTINUOUS"), "REMANENTE": (30, "CONTINUOUS"),
    "RADIO": (8, "CONTINUOUS"), "TRIANGULACION": (8, "DASHED"),
}


def escribir_dxf(d, ces, verts, site_utm, a, ruta):
    doc = ezdxf.new("R2010", setup=["linetypes"])  # solo tipos de linea, sin estilos de relleno
    doc.header["$INSUNITS"] = 6
    doc.styles.add("ARIAL", font="arial.ttf")
    for n, (col, lt) in CAPAS.items():
        doc.layers.add(n, color=col, linetype=lt if lt in doc.linetypes else "CONTINUOUS")
    msp = doc.modelspace()
    ang, c = d["ang"], d["c"]

    def utm(g):
        return affinity.rotate(g, ang, origin=c)

    def pl(g, capa, cerrar=True):
        for p in partes(g) if not isinstance(g, LineString) else [g]:
            pts = list(p.exterior.coords) if isinstance(p, Polygon) else list(p.coords)
            msp.add_lwpolyline([q[:2] for q in pts], close=cerrar, dxfattribs={"layer": capa})

    def hatch(g, capa, color=3):
        for p in partes(g):
            h = msp.add_hatch(color=color, dxfattribs={"layer": capa})
            h.paths.add_polyline_path([q[:2] for q in p.exterior.coords], is_closed=True)

    def txt(s, x, y, h, capa, rot=0.0):
        t = msp.add_text(s, height=h, rotation=rot, dxfattribs={"layer": capa, "style": "ARIAL"})
        t.set_placement((x, y), align=TextEntityAlignment.MIDDLE_CENTER)

    def rot_legible(r):
        r = r % 360
        return r - 180 if 90 < r <= 270 else r

    # perimetro y vertices
    pl(site_utm, "PERIMETRO")
    for nombre, e, n in verts:
        msp.add_circle((e, n), 0.4, dxfattribs={"layer": "VERTICES"})
        txt(nombre, e + 3, n + 3, 3.0, "VERTICES")

    # manzanas, lotes
    florida = a.estilo == "florida"
    for m in d["manzanas_ok"]:
        pl(utm(m.get("redondeada", m["clip"])), "MANZANAS")
        for arco in m.get("arcos", []):
            pl(utm(arco), "RADIO", cerrar=False)
            q = utm(arco).interpolate(0.5, normalized=True)
            txt("R=%gm" % a.radio, q.x, q.y, a.h_lote * 0.7, "RADIO")
        if m.get("diagonal") is not None:
            dg = utm(m["diagonal"])
            pl(dg, "TRIANGULACION", cerrar=False)
            (x1, y1), (x2, y2) = dg.coords[0], dg.coords[-1]
            q = dg.interpolate(0.35, normalized=True)
            txt("%.2f m" % dg.length, q.x, q.y, a.h_lote * 0.6, "TRIANGULACION",
                rot_legible(math.degrees(math.atan2(y2 - y1, x2 - x1))))
        cm = utm(unary_union([l["geom"] for l in m["lotes"]])).centroid
        etq = ("Mz-" + m["nombre"].replace("M-", "")) if florida else m["nombre"]
        txt(etq, cm.x, cm.y, a.h_manzana, "TXT_MANZANA", rot_legible(ang))
        for l in m["lotes"]:
            g = utm(l["geom"])
            pl(g, "LOTES")
            p = g.representative_point()
            r = rot_legible(ang + 90)
            dx = math.cos(math.radians(ang)) * a.h_lote * 0.8
            dy = math.sin(math.radians(ang)) * a.h_lote * 0.8
            if florida:
                txt("LOTE N%s %d" % ("º", l["num"]), p.x - dx, p.y - dy, a.h_lote, "TXT_LOTE", r)
                txt("%.2f m%s" % (g.area, "²"), p.x + dx, p.y + dy, a.h_lote * 0.9, "TXT_SUP", r)
            else:
                txt("Lote %d" % l["num"], p.x - dx, p.y - dy, a.h_lote, "TXT_LOTE", r)
                txt("Sup.= %.2f m2" % g.area, p.x + dx, p.y + dy, a.h_lote * 0.8, "TXT_SUP", r)
            if a.cotas:
                cs = list(g.exterior.coords)
                for i in range(len(cs) - 1):
                    s = math.dist(cs[i], cs[i + 1])
                    if s < 2:
                        continue
                    mx, my = (cs[i][0] + cs[i + 1][0]) / 2, (cs[i][1] + cs[i + 1][1]) / 2
                    ra = math.degrees(math.atan2(cs[i + 1][1] - cs[i][1], cs[i + 1][0] - cs[i][0]))
                    # desplazar hacia el interior del lote
                    nx, ny = -math.sin(math.radians(ra)), math.cos(math.radians(ra))
                    if not g.contains(Point(mx + nx, my + ny)):
                        nx, ny = -nx, -ny
                    txt("%.2f" % s, mx + nx * a.h_lote * 0.6, my + ny * a.h_lote * 0.6,
                        a.h_lote * 0.6, "COTAS_LOTES", rot_legible(ra))

    # cesiones
    av = utm(unary_union(ces["av"])) if ces["av"] else None
    eq = utm(unary_union(ces["eq"])) if ces["eq"] else None
    for g, capa, rot in ((av, "AREA_VERDE", "AREA VERDE"), (eq, "EQUIPAMIENTO", "AREA EQUIPAMIENTO")):
        if g is None:
            continue
        for p in partes(g):
            pl(p, capa)
            if p.area >= 30:
                hatch(p, capa)
            if p.area >= 150:
                q = p.representative_point()
                txt(rot, q.x, q.y + a.h_lote, a.h_lote * 1.6, "TXT_VIAS", rot_legible(ang))
                txt("Sup.= %.2f m2" % p.area, q.x, q.y - a.h_lote, a.h_lote, "TXT_VIAS", rot_legible(ang))

    # vias: ejes + rotulo
    for eje, w in d["ejes"]:
        e = utm(eje).intersection(site_utm)
        if d.get("sin_via"):
            e = e.difference(utm(unary_union(d["sin_via"])).buffer(0.2))
        trozos = [e] if isinstance(e, LineString) else [g for g in getattr(e, "geoms", []) if isinstance(g, LineString)]
        for t in trozos:
            if t.length < 15:
                continue
            msp.add_lwpolyline(list(t.coords), dxfattribs={"layer": "EJES_VIA"})
            mid = t.interpolate(0.5, normalized=True)
            (x1, y1), (x2, y2) = t.coords[0], t.coords[-1]
            txt(nombre_calle(t, w, site_utm) if florida else "Calle de %g mts." % w, mid.x, mid.y, a.h_via, "TXT_VIAS",
                rot_legible(math.degrees(math.atan2(y2 - y1, x2 - x1))))

    # reticula UTM cada 50 m
    minx, miny, maxx, maxy = site_utm.bounds
    paso = a.reticula
    gx0, gy0 = math.floor(minx / paso - 1) * paso, math.floor(miny / paso - 1) * paso
    gx1, gy1 = math.ceil(maxx / paso + 1) * paso, math.ceil(maxy / paso + 1) * paso
    msp.add_lwpolyline([(gx0, gy0), (gx1, gy0), (gx1, gy1), (gx0, gy1)], close=True, dxfattribs={"layer": "RETICULA"})
    x = gx0 + paso
    while x < gx1 - 1:
        msp.add_line((x, gy0), (x, gy1), dxfattribs={"layer": "RETICULA"})
        txt("E-%d" % x, x, gy1 + 3, 2.5, "RETICULA"); txt("E-%d" % x, x, gy0 - 3, 2.5, "RETICULA")
        x += paso
    y = gy0 + paso
    while y < gy1 - 1:
        msp.add_line((gx0, y), (gx1, y), dxfattribs={"layer": "RETICULA"})
        txt("N-%d" % y, gx0 - 3, y, 2.5, "RETICULA", 90); txt("N-%d" % y, gx1 + 3, y, 2.5, "RETICULA", 90)
        y += paso

    # cuadros a la derecha
    x0 = gx1 + 30
    yb = cuadro_areas(msp, txt, x0, gy1, ces, a)
    yb = cuadro_coordenadas(msp, txt, x0, yb - 15, verts)
    cuadro_manzanas(msp, txt, x0 + 165, gy1, d["manzanas_ok"])
    doc.saveas(ruta)


def tabla(msp, txt, x0, y0, cols, filas, h=2.0, titulo=None):
    """Dibuja una tabla con lineas; cols = [(encabezado, ancho)]. Devuelve y inferior."""
    fh = h * 1.9
    y = y0
    if titulo:
        txt(titulo, x0 + sum(w for _, w in cols) / 2, y - fh / 2, h * 1.3, "CUADROS"); y -= fh * 1.2
    ancho = sum(w for _, w in cols)
    todas = [[c for c, _ in cols]] + filas
    for r in todas:
        x = x0
        for (cab, w), v in zip(cols, r):
            txt(str(v), x + w / 2, y - fh / 2, h, "CUADROS"); x += w
        msp.add_line((x0, y), (x0 + ancho, y), dxfattribs={"layer": "CUADROS"})
        y -= fh
    msp.add_line((x0, y), (x0 + ancho, y), dxfattribs={"layer": "CUADROS"})
    ytop = y0 - (fh * 1.2 if titulo else 0)
    x = x0
    for _, w in cols:
        msp.add_line((x, ytop), (x, y), dxfattribs={"layer": "CUADROS"}); x += w
    msp.add_line((x, ytop), (x, y), dxfattribs={"layer": "CUADROS"})
    return y


def cuadro_areas(msp, txt, x0, y0, ces, a):
    R = ces["resumen"]
    T = R["total"]
    f = lambda v: "{:,.2f}".format(v)
    p = lambda v: "%.2f%%" % (100 * v / T)
    filas = [["SUP. S/ESCRITURAS", f(a.sup_escrituras or T), p(a.sup_escrituras or T)],
             ["SUP. S/MENSURA", f(T), "100.00%"],
             ["SUP. RESIDENCIA", f(R["residencial"]), p(R["residencial"])],
             ["SUP. AREA VERDE", f(R["area_verde"]), p(R["area_verde"])],
             ["SUP. EQUIPAMIENTO", f(R["equipamiento"]), p(R["equipamiento"])],
             ["SUP. VIAS", f(R["vias"]), p(R["vias"])],
             ["TOTAL URBANIZACION", f(T), "100.00%"]]
    return tabla(msp, txt, x0, y0, [("AREA", 50), ("SUPERFICIE M2", 32), ("%", 20)], filas, 2.2, "RELACION DE AREAS")


def rumbo(e1, n1, e2, n2):
    """Rumbo topografico N xx°xx'xx" E (como en las planillas del proyectista)."""
    az = math.degrees(math.atan2(e2 - e1, n2 - n1)) % 360
    if az <= 90:
        q, ang = ("N", "E"), az
    elif az <= 180:
        q, ang = ("S", "E"), 180 - az
    elif az <= 270:
        q, ang = ("S", "W"), az - 180
    else:
        q, ang = ("N", "W"), 360 - az
    g = int(ang); mi = int((ang - g) * 60); s = ((ang - g) * 60 - mi) * 60
    if s >= 59.995:
        s = 0; mi += 1
    if mi == 60:
        mi = 0; g += 1
    return "%s %02d%%%%d%02d'%05.2f\" %s" % (q[0], g, mi, s, q[1])


def cuadro_coordenadas(msp, txt, x0, y0, verts):
    filas = []
    k = len(verts)
    for i, (n, e, nn) in enumerate(verts):
        n2, e2, nn2 = verts[(i + 1) % k]
        filas.append(["%s-%s" % (n, n2), rumbo(e, nn, e2, nn2), "%.2f" % math.dist((e, nn), (e2, nn2)),
                      n, "%.2f" % e, "%.2f" % nn])
    return tabla(msp, txt, x0, y0, [("LADO", 18), ("RUMBO", 34), ("DIST. m", 18), ("VERTICE", 16),
                                    ("ESTE", 30), ("NORTE", 32)], filas, 2.0,
                 "PLANILLA DE COORDENADAS UTM WGS84 Z19")


def cuadro_manzanas(msp, txt, x0, y0, ms):
    x, y, ymin = x0, y0, y0
    for m in ms:
        filas = [[l["num"], "%.2f" % l["geom"].area] for l in sorted(m["lotes"], key=lambda l: l["num"])]
        filas.append(["Total", "%.2f" % sum(l["geom"].area for l in m["lotes"])])
        alto = (len(filas) + 2.2) * 1.6 * 1.9
        if y - alto < y0 - 260:
            x += 36; y = y0
        yb = tabla(msp, txt, x, y, [("Lote", 12), ("Superf m2", 20)], filas, 1.6, m["nombre"])
        y = yb - 6
    txt("DETALLE DE SUPERFICIES POR MANZANOS", x0 + 60, y0 + 8, 3.0, "CUADROS")

# ---------------------------------------------------------------- GeoJSON para ArcGIS
def escribir_geojson(d, ces, verts, site_utm, a, carpeta):
    """Capas con los nombres y campos del modelo de planimetria del proyectista en ArcGIS Pro
    (Perimetro, Vertice_Perimetro, Manzano, Predio, Area_Verde, Area_de_Equipamiento, Eje_de_Via).
    Coordenadas UTM WGS84 19S (EPSG:32719)."""
    from shapely.geometry import mapping
    os.makedirs(carpeta, exist_ok=True)
    ang, c = d["ang"], d["c"]
    utm = lambda g: affinity.rotate(g, ang, origin=c)
    crs = {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::32719"}}

    def guardar(nombre, feats):
        with open(os.path.join(carpeta, nombre + ".geojson"), "w", encoding="utf-8") as f:
            json.dump({"type": "FeatureCollection", "crs": crs,
                       "features": [{"type": "Feature", "properties": p, "geometry": mapping(g)} for g, p in feats]}, f)

    guardar("Perimetro", [(site_utm, {"SUPERFICIE": round(site_utm.area, 2)})])
    guardar("Vertice_Perimetro", [(Point(e, n), {"PUNTO": i, "ESTE": round(e, 3), "NORTE": round(n, 3)})
                                  for i, (_, e, n) in enumerate(verts, 1)])
    mz, pr = [], []
    for m in d["manzanas_ok"]:
        lotes = [utm(l["geom"]) for l in m["lotes"]]
        mz.append((utm(m["redondeada"]) if "redondeada" in m else
                   (mayor(unary_union(lotes).buffer(0.01).buffer(-0.01)) or unary_union(lotes)), {"N_MANZANO": m["nombre"]}))
        for l in sorted(m["lotes"], key=lambda l: l["num"]):
            g = utm(l["geom"])
            pr.append((g, {"N_MANZANO": m["nombre"], "N_LOTE": l["num"], "SUPERFICIE": round(g.area, 2),
                           "FUNCION": "RESIDENCIAL"}))
    guardar("Manzano", mz)
    guardar("Predio", pr)
    av = partes(utm(unary_union(ces["av"]))) if ces["av"] else []
    eq = partes(utm(unary_union(ces["eq"]))) if ces["eq"] else []
    av = [p for p in av if p.area >= 30]
    guardar("Area_Verde", [(p, {"NRO": i, "SUPERFICIE": round(p.area, 2)}) for i, p in
                           enumerate(sorted(av, key=lambda p: -p.area), 1)])
    guardar("Area_de_Equipamiento", [(p, {"NRO": i, "SUPERFICIE": round(p.area, 2)}) for i, p in enumerate(eq, 1)])
    ejes = []
    for eje, w in d["ejes"]:
        e = utm(eje).intersection(site_utm)
        if d.get("sin_via"):
            e = e.difference(utm(unary_union(d["sin_via"])).buffer(0.2))
        for t in ([e] if isinstance(e, LineString) else [g for g in getattr(e, "geoms", []) if isinstance(g, LineString)]):
            if t.length >= 15:
                ejes.append((t, {"NOMBRE_Y_PERFIL": nombre_calle(t, w, site_utm) if a.estilo == "florida"
                                  else "Calle innominada de %.2f m." % w}))
    guardar("Eje_de_Via", ejes)
    guardar("Radio", [(utm(g), {}) for m in d["manzanas_ok"] for g in m.get("arcos", [])])
    guardar("Triangulacion", [(utm(m["diagonal"]), {}) for m in d["manzanas_ok"] if m.get("diagonal") is not None])

# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("perimetro")
    ap.add_argument("--capa", help="capa de la polilinea si el perimetro es DXF")
    ap.add_argument("--nombre", default="URBANIZACION")
    ap.add_argument("--salida", required=True, help="ruta base sin extension")
    ap.add_argument("--frente", type=float, default=12.0, help="frente tipico del lote (m); 12x25=300 m2 es el lote del proyectista")
    ap.add_argument("--fondo", type=float, default=25.0, help="fondo tipico del lote (m)")
    ap.add_argument("--frente-esquina", type=float, default=None, help="frente de los lotes de esquina (p. ej. 15); por defecto igual a --frente")
    ap.add_argument("--lotes-fila", type=int, default=8, help="lotes por fila de manzana (8 -> manzana 96 x 50 m)")
    ap.add_argument("--via", type=float, default=9.0, help="ancho de calle local (m)")
    ap.add_argument("--colectora", type=float, default=12.0, help="ancho de colectora (m)")
    ap.add_argument("--entrada-principal", action="store_true", help="la calle perpendicular al frente mas central sale con el ancho de --colectora (entrada principal)")
    ap.add_argument("--colectora-cada", type=int, default=0, help="cada cuantas calles horizontales va una colectora (0 = ninguna)")
    ap.add_argument("--angulo", type=float, default=None, help="orientacion de manzanas en grados (por defecto: lado largo del terreno)")
    ap.add_argument("--alinear-con", help="lado del perimetro que es calle existente, p. ej. P3-P4: "
                    "las manzanas se alinean a ella y los lotes pueden dar frente a ella")
    ap.add_argument("--ancho-calle-existente", type=float, default=12.0)
    ap.add_argument("--desfase-x", type=float, default=0.0)
    ap.add_argument("--desfase-y", type=float, default=0.0)
    ap.add_argument("--lote-min", type=float, default=200.0)
    ap.add_argument("--lote-max", type=float, default=600.0)
    ap.add_argument("--frente-min", type=float, default=8.0)
    ap.add_argument("--densidad", type=int, default=270, choices=sorted(CUADRO1))
    ap.add_argument("--av-min", type=float, default=10.0, help="(solo con --norma) %% minimo de area verde")
    ap.add_argument("--cesion", type=float, default=40.0, help="%% de cesion total objetivo (estandar del proyectista: 40)")
    ap.add_argument("--av", type=float, default=15.0, help="%% de area verde objetivo (15)")
    ap.add_argument("--eq", type=float, default=5.0, help="%% de equipamiento objetivo (5)")
    ap.add_argument("--vias-obj", type=float, default=20.0, help="%% de vias de referencia (20)")
    ap.add_argument("--tolerancia", type=float, default=2.0, help="variacion aceptada en puntos %% (2)")
    ap.add_argument("--av-al-fondo", action="store_true",
                    help="area verde y equipamiento en las manzanas mas alejadas de la calle existente "
                         "(--alinear-con): el frente de la urbanizacion queda con lotes")
    ap.add_argument("--fusionar-chicas", type=int, default=0, metavar="N",
                    help="manzanas con N lotes o menos se unen a la vecina de su fila y se elimina la calle entre ambas")
    ap.add_argument("--cerrar-vias-muertas", action="store_true",
                    help="tramos de calle que no dan a ningun lote pasan a area verde (y se ganan lotes)")
    ap.add_argument("--absorber-cabeceras", action="store_true",
                    help="regla 10/12: sin calle entre la cabecera de una manzana y el lindero; la franja pasa a los "
                         "lotes de cabecera, que se parten en lotes iguales (p. ej. 2 lotes grandes -> 3)")
    ap.add_argument("--av-sueltas-a-lotes", action="store_true",
                    help="regla 11: AV suelta al costado de un lote se fusiona con el y se parte en lotes iguales")
    ap.add_argument("--eq-franja", action="store_true",
                    help="regla 14: AV y equipamiento en una zona al fondo; equipamiento = franja a lo largo de la "
                         "calle de abajo de esa zona, pegada al lindero, con el 5%% exacto")
    ap.add_argument("--ochave-franja", action="store_true",
                    help="regla 13: ochave R tambien donde una calle llega a la franja de seguridad / calle existente")
    ap.add_argument("--todas-las-reglas", dest="todas_reglas", action="store_true",
                    help="todas las reglas del proyectista: --av-al-fondo --fusionar-chicas 2 --cerrar-vias-muertas "
                         "--entrada-principal --absorber-cabeceras --av-sueltas-a-lotes --eq-franja --ochave-franja "
                         "--lote-max 399.99")
    ap.add_argument("--sin-optimizar", dest="optimizar", action="store_false",
                    help="no probar orientaciones/desfases: usar el lado largo (o --angulo)")
    ap.add_argument("--norma", action="store_true",
                    help="usar el Cuadro 1 de la OM 1061/91 por --densidad en lugar del 40/15/5/20")
    ap.add_argument("--sup-escrituras", type=float, default=None)
    ap.add_argument("--h-lote", type=float, default=1.2)
    ap.add_argument("--h-manzana", type=float, default=4.0)
    ap.add_argument("--h-via", type=float, default=2.5)
    ap.add_argument("--reticula", type=float, default=50.0)
    ap.add_argument("--sin-cotas", dest="cotas", action="store_false")
    ap.add_argument("--codigo-manzana", choices=["letra", "numero"], default="letra",
                    help="letra: A, B, C (planimetrias 2026, Art. 95); numero: M-1, M-2 (planos 2019)")
    ap.add_argument("--geojson", action="store_true",
                    help="ademas escribe <salida>_geojson/ con capas para ArcGIS Pro (planimetria_arcgis.py)")
    ap.add_argument("--radio", type=float, default=5.0,
                    help="radio de las esquinas de manzana (Fillet R=5 m, formato La Florida); 0 = esquinas vivas")
    ap.add_argument("--sin-triangulacion", dest="triangulacion", action="store_false",
                    help="no dibujar la diagonal de cada manzana (capa TRIANGULACION)")
    ap.add_argument("--estilo", choices=["florida", "clasico"], default="florida",
                    help="rotulos: florida = 'LOTE Nº n / 300.00 m²', 'Mz-A', 'CALLE INNOMINADA/COMPARTIDA DE x mts.' "
                         "(video FORMATO DE URBANIZACION); clasico = 'Lote n / Sup.= ...', 'Calle de 9 mts.'")
    a = ap.parse_args()
    if a.todas_reglas:
        a.av_al_fondo = a.cerrar_vias_muertas = a.entrada_principal = True
        a.absorber_cabeceras = a.av_sueltas_a_lotes = a.eq_franja = a.ochave_franja = True
        a.fusionar_chicas = a.fusionar_chicas or 2
        if a.lote_max == 600.0:
            a.lote_max = 399.99

    verts = leer_perimetro(a.perimetro, a.capa)
    site_utm = Polygon([(e, n) for _, e, n in verts])
    if not site_utm.is_valid:
        site_utm = site_utm.buffer(0)
    T = site_utm.area
    if T < 1000:
        sys.exit("Area %.1f m2: revisa el orden Este/Norte del CSV." % T)

    if a.optimizar and a.angulo is None:
        a = buscar_variante(site_utm, a, verts, T)
    d, ces = generar(site_utm, a, verts, T)
    if a.cerrar_vias_muertas:
        print("Calles sin salida convertidas en AV: %.2f m2" % ces.get("vias_muertas_m2", 0), file=sys.stderr)
    for k_, v_ in d.get("reglas", {}).items():
        print("Regla %s: %s" % (k_, v_), file=sys.stderr)
    numerar(d, a.codigo_manzana)
    redondear_manzanas(d, a)

    res = sum(l["geom"].area for m in d["manzanas_ok"] for l in m["lotes"])
    av = sum(g.area for g in ces["av"]); eq = sum(g.area for g in ces["eq"])
    vias = T - res - av - eq
    ces["resumen"] = {"total": T, "residencial": res, "area_verde": av, "equipamiento": eq, "vias": vias}

    os.makedirs(os.path.dirname(os.path.abspath(a.salida)), exist_ok=True)
    escribir_dxf(d, ces, verts, site_utm, a, a.salida + ".dxf")

    with open(a.salida + "_lotes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["MANZANA", "LOTE", "SUP_M2", "FRENTE_M"])
        for m in d["manzanas_ok"]:
            for l in sorted(m["lotes"], key=lambda l: l["num"]):
                w.writerow([m["nombre"], l["num"], round(l["geom"].area, 2), round(l["frente"], 2)])

    nl = sum(len(m["lotes"]) for m in d["manzanas_ok"])
    areas = [l["geom"].area for m in d["manzanas_ok"] for l in m["lotes"]]
    pct = lambda v: round(100 * v / T, 2)
    cesion = av + eq + vias
    resumen = {
        "nombre": a.nombre, "orientacion_grados": round(d["ang"], 2),
        "superficie_total_m2": round(T, 2), "manzanas": len(d["manzanas_ok"]), "lotes": nl,
        "lote_min_m2": round(min(areas), 2) if areas else 0, "lote_prom_m2": round(sum(areas) / nl, 2) if nl else 0,
        "lote_max_m2": round(max(areas), 2) if areas else 0,
        "residencial": [round(res, 2), pct(res)], "area_verde": [round(av, 2), pct(av)],
        "equipamiento": [round(eq, 2), pct(eq)], "vias": [round(vias, 2), pct(vias)],
        "cesion_total_pct": pct(cesion), "cesion_requerida_pct": ces["pct_total_req"],
        "cumple_cesion_total": pct(cesion) >= ces["pct_total_req"] - (0 if a.norma else a.tolerancia),
    }
    if a.norma:
        resumen.update({"criterio": "OM 1061/91 Cuadro 1", "densidad_hab_ha": a.densidad,
                        "av_norma_literal_pct": ces["pct_av_norma"], "cumple_av_literal": pct(av) >= ces["pct_av_norma"],
                        "vias_supera_18pct": pct(vias) > 18})
    else:
        tol = a.tolerancia
        obj = {"cesion": a.cesion, "area_verde": a.av, "equipamiento": a.eq, "vias": a.vias_obj}
        real = {"cesion": pct(cesion), "area_verde": pct(av), "equipamiento": pct(eq), "vias": pct(vias)}
        resumen.update({"criterio": "estandar 40%% (AV %g + EQ %g + vias %g), tolerancia +/-%g" % (a.av, a.eq, a.vias_obj, tol),
                        "objetivo_pct": obj,
                        "desvio_pct": {k: round(real[k] - obj[k], 2) for k in obj},
                        "dentro_de_tolerancia": {k: abs(real[k] - obj[k]) <= tol for k in obj}})
    resumen.update({
        "viviendas_estimadas": nl, "habitantes_estimados_5_4": round(nl * 5.4),
    })
    if a.geojson:
        escribir_geojson(d, ces, verts, site_utm, a, a.salida + "_geojson")

    with open(a.salida + "_resumen.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)
    print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
