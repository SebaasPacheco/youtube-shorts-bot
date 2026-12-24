"""Imágenes con Z-Image Turbo en la tarjeta gráfica (stable-diffusion.cpp)."""
import hashlib, subprocess
from . import config as c


def ruta(carpeta, n, prompt):
    """El nombre depende del prompt: si editas el guion, solo se rehace esa imagen."""
    return carpeta / f"{n}-{hashlib.md5(f'{prompt}{c.ESTILO}{c.CALIDAD}'.encode()).hexdigest()[:8]}.png"


def crear(prompt, destino, semilla):
    if destino.exists():
        return
    tmp = destino.with_name("tmp_" + destino.name)
    cmd = [str(c.HERR / "sd" / "sd-cli.exe"), "--diffusion-model", str(c.MODELOS / "z_image_turbo-Q3_K.gguf"),
           "--vae", str(c.MODELOS / "ae.safetensors"), "--llm", str(c.LLM),
           "-p", f"{prompt}. {c.ESTILO}", "--cfg-scale", "1.0", "--steps", "8", "--offload-to-cpu",
           "--diffusion-fa", "--vae-tiling", "-W", "576", "-H", "1024", "-s", str(semilla), "-o", str(tmp)]
    if c.CALIDAD == "alta":   # segunda pasada a 864x1536: añade detalle real (unos 75 s por imagen)
        cmd += ["--hires", "--hires-upscaler", "Lanczos", "--hires-width", "864", "--hires-height", "1536",
                "--hires-denoising-strength", "0.45", "--hires-steps", "6"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    (c.TRABAJO / "imagenes.log").write_text((r.stdout or "") + (r.stderr or ""), encoding="utf-8")
    if r.returncode or not tmp.exists():
        raise RuntimeError("Falló la generación de imagen; mira trabajo/imagenes.log")
    tmp.replace(destino)
