"""Shorts del nicho que más crecen ahora mismo, con la API oficial y gratuita de YouTube."""
import json, re
from datetime import datetime, timedelta, timezone
import requests
from . import config as c

API = "https://www.googleapis.com/youtube/v3/"
CLAVE = c.DATOS / "clave_youtube.txt"
BASE = c.DATOS / "tendencias_base.json"
DEL_NICHO = re.compile(r"pasar[ií]a si|pasa si|^[¿\s]*y si |imagina que|qu[eé] pasar[aá] si", re.I)

RUIDO = re.compile(r"goku|dragon ball|naruto|free ?fire|\bgta|roblox|minecraft|fortnite|sonic|brawl|among us|pok[eé]mon|f[uú]tbol|\bgol(es)?\b", re.I)


def clave():
    if not CLAVE.exists():
        return None
    lineas = [l.strip() for l in CLAVE.read_text("utf-8-sig").splitlines()]
    return next((l for l in lineas if l and not l.startswith("#")), None)


def _get(ruta, **p):
    r = requests.get(API + ruta, params=p, headers={"X-Goog-Api-Key": clave()}, timeout=30)
    if not r.ok:
        try:
            motivo = r.json()["error"]["message"]
        except (ValueError, KeyError):
            motivo = r.text[:200]
        raise RuntimeError(f"YouTube respondió {r.status_code}: {motivo}")
    return r.json()


def _segundos(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    d, h, mi, s = (int(x or 0) for x in m.groups()) if m else (9, 0, 0, 0)
    return d * 86400 + h * 3600 + mi * 60 + s


def descargar():
    ahora = datetime.now(timezone.utc); ids = set()
    for dias in (3, 14):      # lo que despega ahora y lo que se ha sostenido
        desde = (ahora - timedelta(days=dias)).strftime("%Y-%m-%dT%H:%M:%SZ")
        for q in c.BUSQUEDAS:
            for region in c.PAISES:
                j = _get("search", part="id", q=q, type="video", videoDuration="short", order="viewCount",
                         publishedAfter=desde, relevanceLanguage="es", regionCode=region, maxResults=50)
                ids |= {i["id"]["videoId"] for i in j.get("items", []) if "videoId" in i.get("id", {})}
    ids = sorted(ids); videos = []
    for k in range(0, len(ids), 50):
        for v in _get("videos", part="snippet,statistics,contentDetails", id=",".join(ids[k:k + 50]), maxResults=50)["items"]:
            titulo = v["snippet"]["title"]
            if _segundos(v["contentDetails"].get("duration")) > 180 or not DEL_NICHO.search(titulo) or RUIDO.search(titulo):
                continue
            vistas = int(v["statistics"].get("viewCount", 0))
            pub = datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
            horas = max(6, (ahora - pub).total_seconds() / 3600)
            videos.append({"id": v["id"], "titulo": re.sub(r"#\S+", "", titulo).strip(), "canal": v["snippet"]["channelTitle"],
                           "vistas": vistas, "por_hora": round(vistas / horas)})
    return sorted(videos, key=lambda v: -v["por_hora"])[:75]


def hoy():
    """Devuelve (videos, aviso). Si falla la API usa lo último conocido, para no perder el día."""
    ultimo = c.DATOS / "tendencias_ultimas.json"
    try:
        if not clave():
            raise RuntimeError("falta la clave gratuita en datos/clave_youtube.txt")
        videos = descargar()
        if not videos:
            raise RuntimeError("la búsqueda no devolvió videos del nicho")
        ultimo.write_text(json.dumps(videos, ensure_ascii=False, indent=1), "utf-8")
        return videos, None
    except (RuntimeError, requests.RequestException) as e:
        f = ultimo if ultimo.exists() else BASE
        dia = datetime.fromtimestamp(f.stat().st_mtime)
        return json.loads(f.read_text("utf-8")), f"NO se pudo analizar hoy ({e}). Se usan los datos del {dia:%d/%m/%Y}."


def informe(videos, aviso, elegido, motivo):
    l = [f"TENDENCIAS DEL NICHO - {datetime.now():%d/%m/%Y %H:%M}", ""]
    if aviso:
        l += ["AVISO: " + aviso, ""]
    l += [f"Video de hoy: {elegido}", f"Por qué: {motivo}", "", "Lo que más crece:"]
    for v in videos[:15]:
        ritmo = f", {v['por_hora']:,} por hora" if v.get("por_hora") else ""
        l.append(f"- {v['titulo']} ({v['vistas']:,} visitas{ritmo})  https://youtube.com/shorts/{v['id']}")
    (c.SALIDA / "TENDENCIAS DE HOY.txt").write_text("\n".join(l) + "\n", "utf-8-sig")
