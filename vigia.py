import json, math, os, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone

FEEDS = {"Alertas SMN": "https://ssl.smn.gob.ar/CAP/AR.php",
         "Avisos a corto plazo": "https://ssl.smn.gob.ar/feeds/CAP/avisocortoplazo/rss_acpCAP.xml"}

def bajar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "vigia-granizo/0.1"})
    return urllib.request.urlopen(req, timeout=20).read()

def nom(e): return e.tag.split("}")[-1]
def hijos(e, n): return [h for h in e if nom(h) == n]
def txt(e, n): return next(((h.text or "").strip() for h in hijos(e, n)), "")
def fecha(s): return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None

def leer_cap(xml, url, fuente):
    r = ET.fromstring(xml)
    infos = hijos(r, "info")
    i = next((x for x in infos if txt(x, "language").startswith("es")), infos[0])
    polis = [[[float(v) for v in par.split(",")] for par in p.text.split()]
             for a in hijos(i, "area") for p in hijos(a, "polygon")]
    a = {k: txt(i, k) for k in ("event", "severity", "headline", "description", "instruction", "expires")}
    a.update(id=txt(r, "identifier"), emitido=txt(r, "sent"), tipo_msg=txt(r, "msgType"),
             estado_cap=txt(r, "status"), desde=txt(i, "onset") or txt(i, "effective"),
             refs=[x.split(",")[1] for x in txt(r, "references").split()],
             url=url, fuente=fuente, poligonos=polis)
    return a

def distancia(lat, lon, poli):
    """km desde el punto al polígono; 0 si está adentro."""
    k = 111.32
    p = [((b - lon) * k * math.cos(math.radians(lat)), (a - lat) * k) for a, b in poli]
    dentro, mejor = False, 1e9
    for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]):
        if (y1 > 0) != (y2 > 0) and x1 + (0 - y1) * (x2 - x1) / (y2 - y1) > 0:
            dentro = not dentro
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, -(x1 * dx + y1 * dy) / (dx * dx + dy * dy or 1)))
        mejor = min(mejor, math.hypot(x1 + t * dx, y1 + t * dy))
    return 0 if dentro else mejor

def clasificar(a):
    texto = " ".join(a[k] for k in ("event", "headline", "description")).lower()
    if "granizo" in texto: return "menciona granizo"
    if "tormenta" in texto: return "tormenta, sin mención de granizo"
    return None

def recolectar(previo, ahora, get=bajar):
    cache, nuevas, fuentes, vistos = previo.get("cache", {}), {}, {}, set()
    for nombre, feed in FEEDS.items():
        try:
            links = [(l.text or "").strip() for it in ET.fromstring(get(feed)).iter()
                     if nom(it) in ("item", "entry") for l in hijos(it, "link")]
            fallos = 0
            for u in links:
                try:
                    nuevas[u] = cache.get(u) or leer_cap(get(u), u, nombre)
                except Exception:
                    fallos += 1
            fuentes[nombre] = {"ok": not fallos, "error": f"{fallos} archivos sin leer" if fallos else ""}
        except Exception as e:
            fuentes[nombre] = {"ok": False, "error": str(e)[:120]}
    # Si algo falló, se conservan los avisos anteriores de esa fuente.
    for u, a in cache.items():
        if not fuentes[a["fuente"]]["ok"]: nuevas.setdefault(u, a)
    anulados = {r for a in nuevas.values() if a["tipo_msg"] in ("Cancel", "Update") for r in a["refs"]}
    vigentes = [a for a in nuevas.values()
                if a["estado_cap"] == "Actual" and a["id"] not in anulados
                and (not a["expires"] or fecha(a["expires"]) > ahora) and clasificar(a)]
    return nuevas, fuentes, vigentes

def novedades(vigentes, lugares, enviados):
    salida = []
    orden = {"Minor": 1, "Moderate": 2, "Severe": 3, "Extreme": 4}
    for a in vigentes:
        for l in lugares:
            d = min((distancia(l["lat"], l["lon"], p) for p in a["poligonos"]), default=None)
            if d is None or d > l["radio_km"]: continue
            clave = f'{a["id"]}|{l["nombre"]}'
            if clave in enviados: continue
            firma = [a["fuente"], a["event"], orden.get(a["severity"], 0), clasificar(a), a["poligonos"], a["expires"]]
            firma = json.loads(json.dumps(firma))
            antes = [v for k, v in enviados.items()
                     if k.endswith("|" + l["nombre"]) and k.split("|")[0] in a["refs"]]
            cancel = a["tipo_msg"] == "Cancel"
            if cancel and not antes: continue
            repetido = not cancel and (firma in enviados.values() and
                        any(v == firma and k.endswith("|" + l["nombre"]) for k, v in enviados.items())
                        or any(v[:5] == firma[:5] for v in antes))
            salida.append((clave, firma, None if repetido else (a, l, d)))
    return salida

def publicar(tema, titulo, mensaje, url, prio=4):
    data = json.dumps({"topic": tema, "title": titulo, "message": mensaje, "click": url, "priority": prio}).encode()
    urllib.request.urlopen(urllib.request.Request("https://ntfy.sh", data=data), timeout=20)

def redactar(a, l, d):
    tipo = "Aviso oficial" if a["fuente"] == "Avisos a corto plazo" else "Pronóstico (alerta oficial)"
    if a["tipo_msg"] == "Cancel": tipo = "CANCELACIÓN oficial"
    donde = "dentro de la zona" if d == 0 else f"zona a {d:.0f} km"
    return (f'{tipo} · {l["nombre"]}',
            f'{a["headline"] or a["event"]} ({clasificar(a)}; {donde}).\n{a["description"][:600]}\n'
            f'Emitido: {a["emitido"]}\nVigente hasta: {a["expires"] or "sin dato"}\n'
            'Recomendación: resguardá el vehículo y tené un refugio a mano.')

def main():
    tema, ahora = os.environ.get("NTFY_TOPIC"), datetime.now(timezone.utc)
    if "--prueba" in sys.argv:
        return publicar(tema, "PRUEBA", "Notificación de prueba. No hay ninguna amenaza informada por este mensaje.", "https://www.smn.gob.ar/alertas", 3)
    previo = json.load(open("docs/estado.json")) if os.path.exists("docs/estado.json") else {}
    lugares = json.load(open("docs/lugares.json"))
    cache, fuentes, vigentes = recolectar(previo, ahora)
    enviados = previo.get("enviados", {})
    for clave, firma, aviso in novedades(vigentes, lugares, enviados):
        if aviso:
            if not tema: continue
            try: publicar(tema, *redactar(*aviso), aviso[0]["url"])
            except Exception as e:
                print("No se pudo notificar:", e); continue
        enviados[clave] = firma
    json.dump({"generado": ahora.isoformat(), "fuentes": fuentes, "vigentes": vigentes, "cache": cache,
               "enviados": dict(list(enviados.items())[-500:])}, open("docs/estado.json", "w"), ensure_ascii=False)
    print(fuentes, len(vigentes), "vigentes")

if __name__ == "__main__": main()
