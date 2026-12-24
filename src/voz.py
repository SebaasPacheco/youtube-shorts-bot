"""Voz en español con Kokoro (local)."""
import re
import numpy as np
from . import config as c

SR = 24000


def narrar(escenas):
    """Devuelve (audio, palabras, cortes). palabras = [(texto, ini, fin)]; cortes = [(ini, fin)] por escena."""
    from kokoro_onnx import Kokoro
    k = Kokoro(str(c.MODELOS / "kokoro-v1.0.onnx"), str(c.MODELOS / "voices-v1.0.bin"))
    trozos, palabras, cortes, t = [], [], [], 0.0
    for n, e in enumerate(escenas):
        ini = t
        frases = [f.strip() for f in re.findall(r"[^.!?…]+[.!?…]*", e["narracion"]) if re.search(r"\w", f)]
        for m, frase in enumerate(frases):
            audio, sr = k.create(frase, voice=c.VOZ, speed=c.VELOCIDAD, lang="es-419")
            assert sr == SR
            voz = np.where(np.abs(audio) > 0.004)[0]
            audio = audio[max(0, voz[0] - 600): voz[-1] + 1800].astype(np.float32)
            dur = len(audio) / SR
            toks = frase.split()
            pesos = [len(re.sub(r"\W", "", w)) + 1.5 + (2.5 if w[-1] in ",;:" else 0) for w in toks]
            x, util = t + 0.02, dur - 0.09
            for w, p in zip(toks, pesos):
                d = util * p / sum(pesos)
                palabras.append((w, x, x + d)); x += d
            seg = c.PAUSA_GANCHO if n == m == 0 else c.PAUSA_PREGUNTA if frase[-1] == "?" else c.PAUSA_PUNTO
            if m == len(frases) - 1:
                seg = 0.1 if n == len(escenas) - 1 else seg + c.PAUSA_ESCENA
            pausa = np.zeros(int(seg * SR), np.float32)
            trozos += [audio, pausa]; t += dur + len(pausa) / SR
        cortes.append((ini, t))
    return np.concatenate(trozos), palabras, cortes


def mezclar(voz, cortes, semilla=0):
    """Añade ambiente y efectos generados por código (sin derechos de autor de terceros)."""
    rng = np.random.default_rng(semilla)
    n = len(voz) + int(0.6 * SR)
    t = np.arange(n) / SR
    base = [55.0, 49.0, 58.27][semilla % 3]
    pad = sum(np.sin(2 * np.pi * base * m * t + rng.uniform(0, 6)) * a * (0.7 + 0.3 * np.sin(2 * np.pi * f * t))
              for m, a, f in [(1, .5, .11), (1.5, .3, .07), (2, .35, .13), (2.378, .2, .05), (4, .08, .17)])
    pulso = np.sin(2 * np.pi * base * t) * np.exp(-((t % 0.6) * 9))
    mix = np.zeros(n, np.float32); mix[:len(voz)] = voz / (np.abs(voz).max() + 1e-6) * 0.85
    mix += (pad * 0.035 + pulso * 0.06 * np.linspace(0.4, 1, n)).astype(np.float32)
    largo = int(0.45 * SR)
    for ini, _ in cortes[1:]:
        ruido = np.cumsum(rng.normal(size=largo)); ruido -= np.convolve(ruido, np.ones(400) / 400, "same")
        ruido *= np.hanning(largo) / (np.abs(ruido).max() + 1e-6) * 0.22
        a = max(0, int(ini * SR) - largo // 2); mix[a:a + largo] += ruido[:n - a][:largo]
    g = np.arange(int(1.2 * SR)) / SR
    golpe = np.sin(2 * np.pi * (38 * g + 12 * (1 - np.exp(-g * 12)))) * np.exp(-g * 4) * 0.35
    mix[:len(golpe)] += golpe.astype(np.float32)
    mix[-int(.3 * SR):] *= np.linspace(1, 0, int(.3 * SR))
    return np.tanh(mix * 1.1)
