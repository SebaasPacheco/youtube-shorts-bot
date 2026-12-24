"""Crea Shorts completos en tu PC.   python crear.py [--cantidad 3] [--solo-guion]"""
import argparse, json, re, sys, time, traceback, unicodedata
from datetime import date
from src import config as c, entrega, imagenes, montaje, voz
from src.guionista import Guionista


def slug(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-").removeprefix("que-pasaria-si-")[:45].strip("-")


def leer(nombre):
    ideas = []
    for l in (c.DATOS / nombre).read_text("utf-8-sig").splitlines():
        l = l.strip()
        if m := re.match(r"## (.+?) \[(.+)\]$", l):
            ideas.append({"titulo": m[1], "serie": m[2], "hechos": [], "escenas": []})
        elif l.startswith("- "):
            ideas[-1]["hechos"].append(l[2:])
        elif "|" in l and not l.startswith("#"):
            n, i = l.split("|", 1)
            ideas[-1]["escenas"].append({"narracion": n.strip(), "imagen": i.strip()})
    return ideas


def elegir(n, solo_mias):
    hechos = entrega.historial(); usados = {v["titulo"] for v in hechos}
    out, ultima = [], hechos[-1]["serie"] if hechos else None
    for nombre in (["mis ideas.txt"] if solo_mias else ["guiones.txt", "mis ideas.txt"]):
        libres = [i for i in leer(nombre) if i["titulo"] not in usados]
        while libres and len(out) < n:   # alterna las series para no parecer repetitivo
            i = next((x for x in libres if x["serie"] != ultima), libres[0])
            libres.remove(i); out.append(i); ultima = i["serie"]
    return out


def ya_escrito(i):
    quitar = " ¿?¡!"
    return {"titulo": i["titulo"], "serie": i["serie"], "escenas": i["escenas"], "avisos": [],
            "descripcion": f"{i['titulo']} Mira hasta el final y responde en los comentarios.",
            "etiquetas": ["qué pasaría si", i["titulo"].strip(quitar).lower(), i["serie"].lower(), "curiosidades",
                          "datos curiosos", "ciencia", "sabías que", "what if español"]}


def producir(g, previo=None):
    """Guion -> imágenes -> voz -> video -> carpeta de entrega."""
    t0 = time.time(); esc = g["escenas"]; d = c.TRABAJO / slug(g["titulo"]); d.mkdir(exist_ok=True)
    (d / "guion.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), "utf-8")
    print(f"\n{g['titulo']}", flush=True)
    rutas = [imagenes.ruta(d, n, e["imagen"]) for n, e in enumerate(esc)]
    for n, e in enumerate(esc):
        imagenes.crear(e["imagen"], rutas[n], 1000 + n)
        print(f"  imagen {n + 1}/{len(esc)}  ({time.time() - t0:.0f} s)", flush=True)
    audio, pal, cortes = voz.narrar(esc)
    fecha = date.fromisoformat(previo["fecha"]) if previo else entrega.siguiente_fecha(entrega.historial())
    out = c.SALIDA / f"{fecha} {slug(g['titulo'])}"; out.mkdir(exist_ok=True)
    print("  montando...", flush=True)
    montaje.montar(rutas, audio, pal, cortes, out / "video.mp4", len(entrega.historial()), g["titulo"])
    entrega.registrar(g, out, fecha)
    print(f"  LISTO en {time.time() - t0:.0f} s: {out}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cantidad", type=int, default=1)
    ap.add_argument("--solo-guion", action="store_true")
    ap.add_argument("--mis-ideas", action="store_true", help="usa solo 'datos/mis ideas.txt'")
    ap.add_argument("--rehacer", metavar="TEXTO", help="vuelve a crear un video del cronograma cuyo título contenga TEXTO")
    a = ap.parse_args()
    for d in (c.SALIDA, c.TRABAJO):
        d.mkdir(exist_ok=True)
    c.bloquear()
    previos = {}
    if a.rehacer:
        previos = {v["titulo"]: v for v in entrega.historial() if slug(a.rehacer) in slug(v["titulo"])}
        ideas = [i for n in ("guiones.txt", "mis ideas.txt") for i in leer(n) if i["titulo"] in previos]
    else:
        ideas = elegir(a.cantidad, a.mis_ideas)
    if not ideas:
        sys.exit("No hay ningún video que crear. Añade más en 'datos/mis ideas.txt'")
    pend = []
    for i in ideas:
        d = c.TRABAJO / slug(i["titulo"]); d.mkdir(exist_ok=True); pend.append((i, d))
        if i["escenas"]:
            (d / "guion.json").write_text(json.dumps(ya_escrito(i), ensure_ascii=False, indent=1), "utf-8")
    if any(not (d / "guion.json").exists() for _, d in pend):
        print("Escribiendo guiones con el modelo local...", flush=True)
        with Guionista() as g:
            for i, d in pend:
                if not (d / "guion.json").exists():
                    (d / "guion.json").write_text(json.dumps(g.escribir(i), ensure_ascii=False, indent=1), "utf-8")
                    print("  guion:", i["titulo"], flush=True)
    if a.solo_guion:
        return print("Guiones en", c.TRABAJO)
    fallos = 0
    for i, d in pend:
        try:
            producir(json.loads((d / "guion.json").read_text("utf-8")), previos.get(i["titulo"]))
        except Exception:
            fallos += 1; traceback.print_exc()
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
