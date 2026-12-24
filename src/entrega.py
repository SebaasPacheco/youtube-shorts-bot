"""Carpetas listas para publicar y cronograma."""
import csv, html, json
from datetime import date, datetime, timedelta
from . import config as c

NOMBRES = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def historial():
    return json.loads(c.HISTORIAL.read_text("utf-8")) if c.HISTORIAL.exists() else []


def siguiente_fecha(h):
    """Primer día libre; hoy solo cuenta si aún no ha pasado la hora de publicar."""
    ocupadas = {v["fecha"] for v in h}; d = date.today()
    if f"{datetime.now():%H:%M}" >= c.HORA:
        d += timedelta(days=1)
    while d.isoformat() in ocupadas or d.weekday() not in c.DIAS:
        d += timedelta(days=1)
    return d


def registrar(g, carpeta, fecha):
    etiquetas = [e.strip("# ") for e in g["etiquetas"]]
    (carpeta / "publicar.txt").write_text(
        ("*** REVISAR: guion escrito por el modelo local. Comprueba los datos antes de publicar. ***\n\n" if g.get("revisar") else "") +
        ("Hechos usados (Wikipedia: " + ", ".join(g["fuentes"]) + ")\n- " + "\n- ".join(g["hechos"]) + "\n\n" if g.get("fuentes") else "") +
        f"PUBLICAR: {NOMBRES[fecha.weekday()]} {fecha:%d/%m/%Y} a las {c.HORA}\n\n"
        f"TÍTULO\n{g['titulo']} #shorts\n\nDESCRIPCIÓN\n{g['descripcion']}\n\n#shorts #quepasariasi #curiosidades\n\n"
        f"ETIQUETAS\n{', '.join(etiquetas)}\n\n"
        "AL SUBIRLO\n- No es contenido para niños.\n- En 'Contenido alterado', marca Sí: las imágenes realistas son de IA.\n", "utf-8")
    h = [v for v in historial() if v["titulo"] != g["titulo"]]
    h.append({"fecha": fecha.isoformat(), "titulo": g["titulo"], "serie": g["serie"], "carpeta": carpeta.name,
              "creado": datetime.now().isoformat(timespec="minutes")})
    c.HISTORIAL.write_text(json.dumps(h, ensure_ascii=False, indent=1), "utf-8")
    cronograma(h)


def cronograma(h):
    filas = sorted(h, key=lambda v: v["fecha"])
    with open(c.SALIDA / "CRONOGRAMA.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";"); w.writerow(["Fecha", "Día", "Hora", "Título", "Serie", "Carpeta", "Publicado"])
        for v in filas:
            d = date.fromisoformat(v["fecha"]); w.writerow([f"{d:%d/%m/%Y}", NOMBRES[d.weekday()], c.HORA, v["titulo"], v["serie"], v["carpeta"], ""])
    tr = "".join(f"<tr><td>{NOMBRES[(d := date.fromisoformat(v['fecha'])).weekday()]} {d:%d/%m/%Y}<td>{c.HORA}<td>"
                 f"<a href=\"{html.escape(v['carpeta'])}/video.mp4\">{html.escape(v['titulo'])}</a><td>{v['serie']}" for v in filas)
    (c.SALIDA / "CRONOGRAMA.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Cronograma</title><style>body{font:16px system-ui;max-width:860px;margin:40px auto;padding:0 16px}"
        "table{border-collapse:collapse;width:100%}td,th{padding:10px;text-align:left;border-bottom:1px solid #ccc}</style>"
        f"<h1>Cronograma de publicación</h1><table><tr><th>Día<th>Hora<th>Video<th>Serie{tr}</table>", "utf-8")
