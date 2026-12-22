# DATOS SIMULADOS: solo para pruebas.
from datetime import datetime, timezone
import vigia as v
LUGAR = [{"nombre": "X", "lat": -31.4, "lon": -64.2, "radio_km": 10}]
AHORA = datetime(2026, 1, 1, tzinfo=timezone.utc)
def cap(i="a", sev="Severe", exp="2026-01-02T00:00:00+00:00", lat=-31.4, tipo="Alert", ref=""):
    r = f"<references>s,{ref},t</references>" if ref else ""
    return (f"<alert><identifier>{i}</identifier><sent>x</sent><status>Actual</status><msgType>{tipo}</msgType>{r}"
            f"<info><event>Tormenta con granizo</event><severity>{sev}</severity><expires>{exp}</expires><area>"
            f"<polygon>{lat+.05},-64.25 {lat+.05},-64.15 {lat-.05},-64.15 {lat-.05},-64.25</polygon></area></info></alert>")
def correr(xml, enviados):
    def get(u):
        return xml if u == "c" else "<rss><channel><item><link>c</link></item></channel></rss>"
    _, _, vig = v.recolectar({}, AHORA, get)
    res = v.novedades(vig, LUGAR, enviados)
    for k, f, _ in res: enviados[k] = f
    return [r for r in res if r[2]]

e = {}
assert len(correr(cap(), e)) == 1, "aviso nuevo (y dos feeds no duplican)" 
assert not correr(cap(), e), "duplicado"
assert not correr(cap("b", tipo="Update", ref="a"), e), "actualización sin cambios"
assert len(correr(cap("c", "Extreme", tipo="Update", ref="b"), e)) == 1, "sube el riesgo"
assert len(correr(cap("d", tipo="Cancel", ref="c"), e)) == 1, "cancelación"
assert not correr(cap(exp="2025-01-01T00:00:00+00:00"), {}), "vencido"
assert not correr(cap(lat=-33.0), {}), "fuera del radio"
def caida(u): raise OSError("caida")
_, f, _ = v.recolectar({}, AHORA, caida)
assert not any(x["ok"] for x in f.values()), "fuente caída"
print("TODAS LAS PRUEBAS OK (datos simulados)")
