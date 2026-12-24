"""Escribe el guion con un modelo local (llama.cpp). Sin internet ni claves."""
import json, re, socket, subprocess, time
import requests
from . import config as c

ESCENAS = 7


def _esquema(campo, n, extra=None):
    props = {campo: {"type": "array", "minItems": n, "maxItems": n, "items": {"type": "string"}}, **(extra or {})}
    return {"type": "object", "additionalProperties": False, "required": list(props), "properties": props}


E_GUION = _esquema("escenas", ESCENAS, {
    "descripcion": {"type": "string"},
    "etiquetas": {"type": "array", "minItems": 8, "maxItems": 12, "items": {"type": "string"}}})
E_IMAGENES = _esquema("images", ESCENAS)

SISTEMA = """Eres guionista de YouTube Shorts en español latino neutro. Escribes para ser ESCUCHADO: directo, visual y con tensión, como si le pasara ahora mismo al espectador ("tú").
Escribe exactamente 7 escenas:
- Escena 1: la pregunta del título y un giro inesperado.
- Escenas 2 a 6: la situación empeora paso a paso, en orden. Cada una cuenta un hecho distinto de la lista, con una imagen concreta.
- Escena 7: cierre rotundo y UNA pregunta corta que divida opiniones.
Reglas:
- Usa SOLO los hechos dados. No añadas causas, cifras ni consecuencias que no estén en la lista. No exageres.
- Cada escena: 1 o 2 frases, entre 13 y 22 palabras en total.
- Nada repetido entre escenas. Gramática perfecta. Números con letras. Sin emojis ni hashtags.
- "descripcion": 2 frases que inviten a ver el video sin contar el final."""

EJ_PEDIDO = """Título: ¿Qué pasaría si fueras invisible?
Hechos comprobados:
- Para ver, la retina tiene que absorber luz; si la luz te atraviesa, estarías ciego
- Los conductores no te verían
- La ropa seguiría siendo visible
- La comida se vería dentro de ti hasta digerirse
- La lluvia dibujaría tu silueta"""
EJ_GUION = json.dumps({"escenas": [
    "¿Qué pasaría si fueras invisible? Suena genial, hasta que descubres el primer problema: estarías ciego.",
    "Para ver, tus ojos necesitan atrapar la luz. Si la luz te atraviesa, solo queda oscuridad.",
    "Sales a la calle a tientas. Los autos no frenan, porque nadie sabe que estás ahí.",
    "Tu ropa sí se ve. Para esconderte de verdad tendrías que caminar desnudo, incluso en pleno invierno.",
    "Muerdes una manzana, y todos miran con horror cómo los trozos bajan flotando por tu garganta.",
    "Entonces empieza a llover y se acaba el truco: cada gota dibuja tu silueta en el aire.",
    "El superpoder más deseado del mundo te dejaría ciego, solo y con frío. ¿Todavía lo quieres?"],
    "descripcion": "Todos han soñado con ser invisibles, pero la física tiene malas noticias. Mira lo que te pasaría desde el primer minuto.",
    "etiquetas": ["qué pasaría si", "invisible", "ciencia", "física", "superpoderes", "curiosidades", "datos curiosos", "luz"]}, ensure_ascii=False)

SIS_IMG = """You are the art director of a cinematic short film. For each of the 7 narration lines, write ONE image prompt in ENGLISH ONLY (25 to 40 words).
Rules: show exactly what the line says as a concrete frozen moment; name the main subject first, then action, place, camera angle, lighting and color. Spectacular scale, strong foreground and background. Vary the shot every time: aerial view, extreme close-up, low angle, wide shot, point of view. Never repeat a composition. Respect the historical period. No text, letters, logos, blood or split screens."""


def _palabras(g):
    return sum(len(t.split()) for t in g["escenas"])


def problemas(g):
    p = []
    n = _palabras(g)
    if not 85 <= n <= 150:
        p.append(f"el guion tiene {n} palabras y debe tener entre 95 y 135")
    textos = [t.strip() for t in g["escenas"]]
    frases = [f.strip().lower() for t in textos for f in re.split(r"[.!?¿¡]+", t) if len(f.split()) > 3]
    if len(set(frases)) < len(frases):
        p.append("hay frases repetidas")
    if len(textos[0].split()) > 22:
        p.append("el gancho es demasiado largo")
    if "?" not in textos[-1]:
        p.append("la última escena debe acabar con una pregunta")
    if any(re.search(r"\d|#|\*", t) for t in textos):
        p.append("escribe los números con letras y no uses símbolos")
    return p


class Guionista:
    def __enter__(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0)); self.puerto = s.getsockname()[1]
        c.TRABAJO.mkdir(exist_ok=True)
        self.log = open(c.TRABAJO / "llama.log", "w")
        self.proc = subprocess.Popen(
            [str(c.HERR / "llama" / "llama-server.exe"), "-m", str(c.LLM), "--host", "127.0.0.1",
             "--port", str(self.puerto), "-c", "6144", "-np", "1"],
            stdout=self.log, stderr=subprocess.STDOUT)
        self.url = f"http://127.0.0.1:{self.puerto}"
        for _ in range(180):
            if self.proc.poll() is not None:
                raise RuntimeError("llama-server se cerró; mira trabajo/llama.log")
            try:
                if requests.get(self.url + "/health", timeout=2).ok:
                    return self
            except requests.RequestException:
                pass
            time.sleep(1)
        self.__exit__(); raise RuntimeError("llama-server no arrancó")

    def __exit__(self, *_):
        self.proc.terminate(); self.proc.wait(20); self.log.close()

    def _pedir(self, mensajes, temp, esquema):
        r = requests.post(self.url + "/v1/chat/completions", timeout=600, json={
            "messages": mensajes, "temperature": temp, "top_p": 0.9, "max_tokens": 2200,
            "response_format": {"type": "json_schema", "json_schema": {"name": "guion", "schema": esquema}}})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

    def escribir(self, idea):
        pedido = f"Título: {idea['titulo']}\nHechos comprobados:\n" + "\n".join("- " + h for h in idea["hechos"])
        mensajes = [{"role": "system", "content": SISTEMA}, {"role": "user", "content": EJ_PEDIDO},
                    {"role": "assistant", "content": EJ_GUION}, {"role": "user", "content": pedido}]
        mejor = None
        for _ in range(4):
            txt = self._pedir(mensajes, 0.6, E_GUION)
            try:
                g = json.loads(txt)
            except json.JSONDecodeError:
                continue
            fallos = problemas(g)
            if mejor is None or len(fallos) < len(mejor[1]):
                mejor = (g, fallos)
            if not fallos:
                break
            mensajes = mensajes[:4] + [{"role": "assistant", "content": txt},
                {"role": "user", "content": "Corrige y devuelve el guion completo: " + "; ".join(fallos)}]
        if mejor is None:
            raise RuntimeError("El modelo local no devolvió un guion válido")
        g, g["avisos"] = mejor[0], mejor[1]
        lineas = "\n".join(f"{n}. {t}" for n, t in enumerate(g["escenas"], 1))
        img = json.loads(self._pedir([{"role": "system", "content": SIS_IMG},
            {"role": "user", "content": f"Topic: {idea['titulo']}\nNarration:\n{lineas}"}], 0.7, E_IMAGENES))["images"]
        g["escenas"] = [{"narracion": t.strip(), "imagen": i.strip()} for t, i in zip(g["escenas"], img)]
        g["titulo"], g["serie"], g["revisar"] = idea["titulo"], idea["serie"], True
        return g
