"""Robot diario: mira qué triunfa hoy en el nicho, elige el tema y deja el video listo.
Lo ejecuta Windows cada día.   A mano: python diario.py [--solo-elegir] [--dias 3]"""
import json, sys, traceback
from datetime import date, datetime
import requests
from src import config as c, entrega, tendencias
from src.guionista import Guionista
import crear

E_ELEGIR = lambda n: {"type": "object", "additionalProperties": False, "required": ["tendencia", "motivo", "numero"], "properties": {
    "tendencia": {"type": "string"}, "motivo": {"type": "string"}, "numero": {"type": "integer", "minimum": 1, "maximum": n}}}
E_NUEVA = {"type": "object", "additionalProperties": False, "required": ["titulo", "serie", "busquedas"], "properties": {
    "titulo": {"type": "string"}, "serie": {"type": "string", "enum": ["Tierra", "Historia", "Cuerpo", "Espacio"]},
    "busquedas": {"type": "array", "minItems": 3, "maxItems": 3, "items": {"type": "string"}}}}
E_HECHOS = {"type": "object", "additionalProperties": False, "required": ["hechos"], "properties": {
    "hechos": {"type": "array", "minItems": 6, "maxItems": 7, "items": {"type": "string"}}}}


TEMAS = ["planeta", "espacio", "historia", "cuerpo", "animales", "ciencia"]
OTROS = ["videojuegos", "futbol", "series_y_anime", "humor_y_vida_diaria", "otro"]


def filtrar(g, videos):
    """Deja solo los temas del canal: el buscador mezcla juegos, fútbol, humor..."""
    buenos = []
    for k in range(0, len(videos), 10):
        t = videos[k:k + 10]
        esquema = {"type": "object", "additionalProperties": False, "required": ["temas"], "properties": {"temas": {
            "type": "array", "minItems": len(t), "maxItems": len(t), "items": {"type": "string", "enum": TEMAS + OTROS}}}}
        r = json.loads(g._pedir([
            {"role": "system", "content": "Clasificas títulos de videos por tema. planeta: geografía, países, clima, océanos, catástrofes. espacio: astros, gravedad. "
             "historia: épocas y civilizaciones reales. cuerpo: salud y cuerpo humano. animales: animales reales. ciencia: física, química, tecnología. "
             "videojuegos: Minecraft, Free Fire, Roblox, Sonic... futbol: deportes. series_y_anime: personajes de ficción, Goku. "
             "humor_y_vida_diaria: familia, escuela, bromas, canciones, famosos. Un elemento por título, en orden."},
            {"role": "user", "content": "\n".join(f"{n}. {v['titulo']}" for n, v in enumerate(t, 1))}], 0.0, esquema))["temas"]
        buenos += [dict(v, tema=x) for v, x in zip(t, r) if x in TEMAS]
    return buenos


def lista(videos):
    return "\n".join(f"- {v['titulo']} ({v['vistas']:,} visitas)" for v in videos[:12])


SERIE = {"planeta": "Tierra", "espacio": "Espacio", "historia": "Historia", "cuerpo": "Cuerpo"}


def elegir_revisado(g, videos, libres, ultima):
    """1) Gana la serie con más tirón hoy, sin repetir la anterior. 2) El modelo elige el guion dentro de ella."""
    fuerza = {}
    for v in videos:
        s = SERIE.get(v.get("tema"))
        if s:      # raíz cuadrada: un solo viral no decide todo
            fuerza[s] = fuerza.get(s, 0) + max(v.get("por_hora") or v["vistas"] / 1000, 0) ** 0.5
    total = sum(fuerza.values()) or 1
    print("Fuerza por tema: " + ", ".join(f"{s} {f / total:.0%}" for s, f in sorted(fuerza.items(), key=lambda x: -x[1])), flush=True)
    otros = [i for i in libres if i["serie"] != ultima] or libres
    serie = max({i["serie"] for i in otros}, key=lambda s: fuerza.get(s, 0))
    otros = [i for i in otros if i["serie"] == serie]
    afines = [v for v in videos if SERIE.get(v.get("tema")) == serie] or videos
    menu = "\n".join(f"{n}. {i['titulo']}" for n, i in enumerate(otros, 1))
    r = json.loads(g._pedir([
        {"role": "system", "content": "Eres estratega de YouTube Shorts. Eliges qué video publicar hoy según lo que más se ve. "
         "'tendencia': copia el título de la lista de tendencias más parecido al video elegido. 'motivo': una frase en español que diga qué tienen en común. 'numero': el video elegido."},
        {"role": "user", "content": f"Tendencias de hoy, de más a menos crecimiento:\n{lista(afines)}\n\nVideos disponibles:\n{menu}\n\n"
         "Elige el video disponible cuyo tema se parezca más a alguna de las tendencias."}], 0.2, E_ELEGIR(len(otros))))
    return otros[r["numero"] - 1], (f"el tema {serie} concentra el {fuerza.get(serie, 0) / total:.0%} del interés de hoy "
        f"(no se repite el tema del video anterior). {r['motivo']} Tendencia relacionada: «{r['tendencia']}».")


def wikipedia(busquedas):
    textos = []
    for q in busquedas:
        j = requests.get("https://es.wikipedia.org/w/api.php", timeout=30, headers={"User-Agent": "shorts-local/1.0"}, params={
            "action": "query", "format": "json", "generator": "search", "gsrsearch": q, "gsrlimit": 1,
            "prop": "extracts", "explaintext": 1, "exchars": 2500}).json()
        for p in j.get("query", {}).get("pages", {}).values():
            if p.get("extract") and p["title"] not in [t[0] for t in textos]:
                textos.append((p["title"], p["extract"]))
    return textos


def idea_nueva(g, videos, usados):
    """Sin guiones revisados: inventa una pregunta afín y saca los hechos de Wikipedia."""
    r = json.loads(g._pedir([
        {"role": "system", "content": "Creas ideas originales para Shorts en español del tipo «¿Qué pasaría si...?» sobre ciencia, historia o el cuerpo humano. "
         "Debe poder explicarse con hechos reales. 'busquedas': 3 artículos de Wikipedia en español con esos hechos."},
        {"role": "user", "content": f"Triunfan hoy:\n{lista(videos)}\n\nYa publicados, no repetir:\n" + "\n".join(usados) +
         "\n\nPropón UNA idea nueva inspirada en los temas que triunfan, sin copiar ningún título."}], 0.7, E_NUEVA))
    textos = wikipedia(r["busquedas"])
    if not textos:
        raise RuntimeError("Wikipedia no devolvió información para la idea nueva")
    fuentes = "\n\n".join(f"## {t}\n{x}" for t, x in textos)
    h = json.loads(g._pedir([
        {"role": "system", "content": "Extraes hechos. Usa SOLO lo que dicen los textos, sin añadir nada. Cada hecho: una frase corta en español."},
        {"role": "user", "content": f"Pregunta del video: {r['titulo']}\n\n{fuentes}\n\nDa los 6 hechos más sorprendentes y útiles para responder la pregunta."}], 0.2, E_HECHOS))["hechos"]
    return ({"titulo": r["titulo"], "serie": r["serie"], "hechos": h, "escenas": [], "fuentes": [t for t, _ in textos]},
            "Idea nueva inspirada en las tendencias. Hechos tomados de Wikipedia: " + ", ".join(t for t, _ in textos))


def main():
    for d in (c.SALIDA, c.TRABAJO):
        d.mkdir(exist_ok=True)
    c.bloquear()
    print(f"\n===== {datetime.now():%d/%m/%Y %H:%M} =====", flush=True)
    solo = "--solo-elegir" in sys.argv; hist = entrega.historial()
    if not solo and "--dias" not in sys.argv and any(v["fecha"] == date.today().isoformat() for v in hist):
        return print("El video de hoy ya está listo.")
    videos, aviso = tendencias.hoy()
    print(aviso or f"{len(videos)} videos del nicho analizados", flush=True)
    usados = [v["titulo"] for v in hist]
    libres = [i for i in crear.leer("guiones.txt") if i["titulo"] not in usados]
    ultima = hist[-1]["serie"] if hist else None
    dias = int(sys.argv[sys.argv.index("--dias") + 1]) if "--dias" in sys.argv else 1
    guiones = []
    with Guionista() as g:
        buenos = filtrar(g, videos)
        print(f"{len(buenos)} de {len(videos)} son de los temas del canal", flush=True)
        if len(buenos) >= 5:
            videos = buenos
        if solo:
            print("\n".join(f"  [{v.get('tema', '-')}] {v['titulo']}" for v in videos[:25]), flush=True)
        for _ in range(1 if solo else dias):
            if libres and "--idea-nueva" not in sys.argv:
                idea, motivo = elegir_revisado(g, videos, libres, ultima)
                libres.remove(idea)
            else:
                idea, motivo = idea_nueva(g, videos, usados)
            print("Elegido:", idea["titulo"], "|", motivo, flush=True)
            usados.append(idea["titulo"]); ultima = idea["serie"]
            if not idea["escenas"]:
                guion = g.escribir(idea)
                guion["hechos"], guion["fuentes"] = idea["hechos"], idea["fuentes"]
            else:
                guion = crear.ya_escrito(idea)
            guiones.append((idea["titulo"], motivo, guion))
    if solo:
        return print(json.dumps(guiones[0][2], ensure_ascii=False, indent=1))
    tendencias.informe(videos, aviso, " / ".join(t for t, _, _ in guiones), " | ".join(m for _, m, _ in guiones))
    for _, _, guion in guiones:     # el modelo de texto ya se cerró: la tarjeta gráfica queda libre
        crear.producir(guion)

if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc(); sys.exit(1)
