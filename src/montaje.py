"""Anima cada imagen con paralaje 3D (mapa de profundidad) y quema subtítulos."""
import subprocess
from functools import lru_cache
from pathlib import Path
import cv2, imageio_ffmpeg, numpy as np, onnxruntime as ort, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from . import config as c, voz

W, H = c.ANCHO, c.ALTO


def profundidad(img, ses):
    x = cv2.resize(img, (392, 686), interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32) / 255
    x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    d = ses.run(None, {ses.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0].squeeze()
    d = (d - d.min()) / (np.ptp(d) + 1e-6)
    d = cv2.dilate(d.astype(np.float32), np.ones((7, 7)))
    return cv2.GaussianBlur(cv2.resize(d, (W, H)), (0, 0), 14)


@lru_cache(None)
def fuente(tam):
    for f in ("C:/Windows/Fonts/ariblk.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if Path(f).exists():
            return ImageFont.truetype(f, tam)
    return ImageFont.load_default(tam)


def grupos(palabras):
    out, act = [], []
    for p in palabras:
        if act and (len(act) == 3 or sum(len(q[0]) + 1 for q in act) + len(p[0]) > 17):
            out.append(act); act = []
        act.append(p)
        if p[0][-1] in ".?!,;:…":
            out.append(act); act = []
    return out + ([act] if act else [])


@lru_cache(400)
def rotulo(textos, activa):
    tam = 92
    while fuente(tam).getlength(" ".join(textos)) > W - 130:
        tam -= 4
    f = fuente(tam); im = Image.new("RGBA", (W, 190)); d = ImageDraw.Draw(im)
    x = (W - f.getlength(" ".join(textos))) / 2
    for i, w in enumerate(textos):
        d.text((x, 95), w, font=f, anchor="lm", fill=(255, 221, 0) if i == activa else "white",
               stroke_width=9, stroke_fill="black")
        x += f.getlength(w + " ")
    a = np.array(im).astype(np.float32)
    return a[:, :, 2::-1], a[:, :, 3:] / 255


def foco(prof):
    """Punto donde acercar la cámara en el segundo plano: lo más cercano (suele ser el protagonista)."""
    p = cv2.resize(prof + 0.5, (108, 192)) ** 6
    ys, xs = np.mgrid[0:192, 0:108]
    return float((xs * p).sum() / p.sum() * W / 108), float((ys * p).sum() / p.sum() * H / 192)


def corte_interno(palabras, ini, fin):
    """Segundo plano dentro de la escena, en una pausa de la narración cerca de la mitad."""
    if fin - ini < 3.4:
        return None
    cand = [p[1] for k, p in enumerate(palabras) if ini + 1.3 < p[1] < fin - 1.3 and k and
            palabras[k - 1][0][-1] in ".,?!;:…"] or [p[1] for p in palabras if ini + 1.3 < p[1] < fin - 1.3]
    return min(cand, key=lambda x: abs(x - (ini + fin) / 2)) if cand else None


@lru_cache(4)
def cabecera(titulo):
    f = fuente(74); lineas, act = [], ""
    for w in titulo.upper().split():
        if act and f.getlength(act + " " + w) > W - 150:
            lineas.append(act); act = w
        else:
            act = (act + " " + w).strip()
    lineas.append(act)
    im = Image.new("RGBA", (W, 100 * len(lineas) + 60)); d = ImageDraw.Draw(im)
    for k, l in enumerate(lineas):
        d.text((W / 2, 80 + 100 * k), l, font=f, anchor="mm", fill="white", stroke_width=10, stroke_fill="black")
    a = np.array(im).astype(np.float32)
    return a[:, :, 2::-1], a[:, :, 3:] / 255


def montar(imagenes, audio, palabras, cortes, salida, semilla=0, titulo=""):
    ses = ort.InferenceSession(str(c.MODELOS / "depth.onnx"), providers=["CPUExecutionProvider"])
    wav = salida.with_suffix(".wav")
    sf.write(wav, voz.mezclar(audio, cortes, semilla), voz.SR)
    total = int((len(audio) / voz.SR + 0.6) * c.FPS)
    ff = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(c.FPS), "-i", "-", "-i", str(wav),
        "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "48000", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(salida)],
        stdin=subprocess.PIPE)
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    cx, cy = gx - W / 2, gy - H / 2
    vin = (1 - 0.38 * ((cx / (W * 0.62)) ** 2 + (cy / (H * 0.62)) ** 2)).clip(0.5, 1)[..., None].astype(np.float32)
    cab = cabecera(titulo) if titulo else None
    grs = grupos(palabras); ig = 0; f = 0
    for i, ruta in enumerate(imagenes):
        img = cv2.imdecode(np.fromfile(ruta, np.uint8), cv2.IMREAD_COLOR)
        prof = profundidad(img, ses) - 0.5
        img = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4)
        img = cv2.addWeighted(img, 1.25, cv2.GaussianBlur(img, (0, 0), 1.5), -0.25, 0)
        fin = total if i == len(imagenes) - 1 else int(cortes[i][1] * c.FPS)
        medio = corte_interno(palabras, cortes[i][0], fin / c.FPS)
        planos = [(f, fin)] if medio is None else [(f, int(medio * c.FPS)), (int(medio * c.FPS), fin)]
        fx, fy = foco(prof); signo = 1 if i % 2 == 0 else -1
        for k, (a, b) in enumerate(planos):
            n = max(1, b - a); cerca = k == 1
            for j in range(n):
                u = j / n; t = f / c.FPS
                if cerca:     # primer plano: centrado en el protagonista, se aleja despacio
                    z = 1.38 - 0.08 * u; lim = (1 - 1 / z) * 0.92   # el protagonista queda al 40 % de alto, sobre los subtítulos
                    ox = float(np.clip(fx - W / 2, -W / 2 * lim, W / 2 * lim)); oy = float(np.clip(fy - H / 2 + 0.10 * H / z, -H / 2 * lim, H / 2 * lim))
                else:         # plano general: acercamiento lento
                    z = 1.06 + 0.10 * (u if i % 3 else 1 - u); ox = oy = 0.0
                z = float(z + 0.06 * np.exp(-j / 3))
                lado = signo * 30 * (u * 2 - 1); alto = float(10 * np.sin(u * np.pi))
                esc = 1 / z - prof * 0.03 * u
                cuadro = cv2.remap(img, cx * esc + W / 2 + ox + prof * lado, cy * esc + H / 2 + oy + prof * alto,
                                   cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32) * vin
                if i and k == 0 and j < 6:      # destello al cambiar de escena
                    cuadro += (255 - cuadro) * (0.55 * np.exp(-j / 1.4))
                if cab is not None and i == 0:
                    alfa = cab[1] * min(1.0, (planos[-1][1] - f) / 9)
                    zona = cuadro[170:170 + alfa.shape[0]]; zona[:] = zona * (1 - alfa) + cab[0] * alfa
                while ig < len(grs) - 1 and t >= grs[ig + 1][0][1]:
                    ig += 1
                g = grs[ig]
                act = max([q for q, p in enumerate(g) if t >= p[1]] or [0])
                col, alfa = rotulo(tuple(p[0].strip(".,;:…").upper() for p in g), act)
                y = int(H * 0.60); zona = cuadro[y:y + 190]
                zona[:] = zona * (1 - alfa) + col * alfa
                ff.stdin.write(cuadro.clip(0, 255).astype(np.uint8).tobytes()); f += 1
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError("ffmpeg falló")
    wav.unlink()
