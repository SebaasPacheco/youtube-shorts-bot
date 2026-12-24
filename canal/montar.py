"""Monta las imágenes del canal a partir de canal/base. Uso: python canal/montar.py"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
D = Path(__file__).parent; AM = (255, 221, 0); F = "C:/Windows/Fonts/ariblk.ttf"
# --- perfil: interrogación cuyo punto es la Tierra ---
S = 1600
im = Image.new("RGB", (S, S)); px = Image.radial_gradient("L").resize((S, S))
im = Image.composite(Image.new("RGB", (S, S), (5, 7, 22)), Image.new("RGB", (S, S), (30, 58, 138)), px)
m = Image.new("L", (S, S)); d = ImageDraw.Draw(m)
cx = 800
f = ImageFont.truetype(F, 1500); x0, y0, x1, y1 = d.textbbox((0, 0), "?", font=f)
q = Image.new("L", (x1-x0, y1-y0)); ImageDraw.Draw(q).text((-x0, -y0), "?", font=f, fill=255)
filas = [y for y in range(q.height) if q.crop((0, y, q.width, y+1)).getbbox()]
corte = next(y for y, z in zip(filas, filas[1:]) if z > y+1) + 1     # hueco entre el gancho y el punto
q = q.crop((0, 0, q.width, corte)); q = q.resize((round(q.width*790/q.height), 790), Image.LANCZOS)
m.paste(q, (cx-q.width//2, 130))
R = 275; ty = 1225
glow = Image.new("L", (S, S)); ImageDraw.Draw(glow).ellipse([cx-R-25, ty-R-25, cx+R+25, ty+R+25], fill=230)
im.paste((255, 110, 20), mask=glow.filter(ImageFilter.GaussianBlur(45)))
im.paste((0, 0, 0), mask=m.filter(ImageFilter.GaussianBlur(28)).point(lambda v: v * 0.7))
im.paste(AM, mask=m)
t = Image.open(D/"base/tierra.png").convert("RGB").crop((384-310, 383-310, 384+310, 383+310)).resize((2*R, 2*R), Image.LANCZOS)
mt = Image.new("L", (2*R, 2*R)); ImageDraw.Draw(mt).ellipse([3, 3, 2*R-3, 2*R-3], fill=255)
im.paste(t, (cx-R, ty-R), mt)
im.resize((800, 800), Image.LANCZOS).save(D/"perfil.png")
# --- portada: el texto queda en la zona visible en todos los dispositivos (1546x423) ---
b = Image.open(D/"base/portada2.png").convert("RGB").resize((2560, 1440), Image.LANCZOS)
som = Image.new("L", b.size); ImageDraw.Draw(som).ellipse([680, 520, 1880, 920], fill=170)
b.paste((4, 6, 18), mask=som.filter(ImageFilter.GaussianBlur(110)))
d = ImageDraw.Draw(b); f = ImageFont.truetype(F, 150); f2 = ImageFont.truetype(F, 50)
a, c = "YSI", "MAGINA"; w = d.textlength(a+c, f); x = 1280 - w/2
kw = dict(font=f, stroke_width=9, stroke_fill=(0, 0, 0), anchor="lm")
d.text((x, 680), a, fill=AM, **kw); d.text((x+d.textlength(a, f), 680), c, fill="white", **kw)
d.text((1280, 820), "¿Qué pasaría si…? Cada día", font=f2, fill="white", stroke_width=5, stroke_fill=(0, 0, 0), anchor="mm")
b.save(D/"portada.jpg", quality=93)
print("ancho texto", w, "max 1546")
