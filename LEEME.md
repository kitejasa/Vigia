# Vigía de granizo (MVP)
## Publicar
1. Creá un repositorio PÚBLICO en GitHub y subí todo, incluida la carpeta `.github`.
2. Instalá la app **ntfy** (Android o iPhone) y suscribite a un tema largo y difícil de adivinar.
3. Settings > Secrets and variables > Actions: secreto `NTFY_TOPIC` con ese tema.
4. Settings > Pages: rama `main`, carpeta `/docs`. Abrí la URL en el celular y "Agregar a inicio".
5. Actions > vigia > Run workflow, marcando la prueba. Tiene que llegarte al celular.

Local: `python3 test_vigia.py`, `python3 vigia.py`, `python3 -m http.server -d docs`.

Ubicaciones y radios: `docs/lugares.json`. Reportes: `docs/reportes.json`, por ejemplo
`[{"lugar":"...","hora":"2026-01-01T18:00:00-03:00","verificacion":"sin verificar"}]` (no notifican).

## Costos
$0 con repositorio público y ntfy.sh gratuito.

## Límites
- No se probó contra el SMN en vivo; revisá la primera corrida.
- El cron de GitHub puede demorarse o saltearse. Un aviso a corto plazo puede llegar tarde.
- Si GitHub se detiene, no hay alerta de caída; la página muestra "datos desactualizados".
- Sin radar, desplazamiento, tiempo de llegada ni tamaño de piedra.
- GitHub desactiva tareas programadas en repositorios públicos tras 60 días sin actividad.
- Datos: SMN (CC BY 4.0, según proyectos que usan el feed; confirmalo). No reemplaza canales oficiales.
