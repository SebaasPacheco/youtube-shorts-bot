from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
MODELOS, HERR, DATOS = RAIZ / "modelos", RAIZ / "herramientas", RAIZ / "datos"
SALIDA = RAIZ / "LISTOS PARA PUBLICAR"
TRABAJO = RAIZ / "trabajo"
HISTORIAL = DATOS / "historial.json"
LLM = MODELOS / "Qwen3-4B-Instruct-2507-Q4_K_M.gguf"

# ---- Ajustes que puedes cambiar ----
VOZ = "em_alex"            # em_alex / em_santa (hombre), ef_dora (mujer)
VELOCIDAD = 1.04
# Silencio en segundos después de cada frase (súbelos para un ritmo más pausado)
PAUSA_GANCHO = 0.75        # tras la pregunta inicial
PAUSA_PREGUNTA = 0.55
PAUSA_PUNTO = 0.38
PAUSA_ESCENA = 0.22        # extra al cambiar de imagen
DIAS = [0, 1, 2, 3, 4, 5, 6]  # lunes=0 ... domingo=6
BUSQUEDAS = ["qué pasaría si", "qué pasaría si la tierra", "qué pasaría si tu cuerpo", "qué pasaría si historia",
             "qué pasaría si antigua roma egipto", "qué pasaría si el planeta espacio"]
PAISES = ["PE", "MX"]      # dónde mirar las tendencias
HORA = "19:00"
ESTILO = ("cinematic photorealistic film still, dramatic volumetric lighting, epic scale, "
          "highly detailed, vivid colors, deep depth of field, no text")
ANCHO, ALTO, FPS = 1080, 1920, 30
CALIDAD = "alta"           # "alta" (nítida, ~9 min por video) o "rapida" (~4 min)


_cerrojo = None


def bloquear():
    """Impide dos ejecuciones a la vez (compiten por la tarjeta gráfica). Se libera al terminar."""
    global _cerrojo
    import msvcrt
    TRABAJO.mkdir(exist_ok=True)
    _cerrojo = open(TRABAJO / "en_uso.lock", "a+"); _cerrojo.seek(0)
    try:
        msvcrt.locking(_cerrojo.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        raise SystemExit("Ya hay un video generándose. Espera a que termine.")