"""Desenha uma grade em % sobre um recorte da foto, para ler a posição dos pontos do rosto.

Uso:
  python ferramentas/grade_rosto.py <foto.png> <saida.jpg> x0 y0 x1 y1

x0..y1 = região da foto em % (ex.: 15 0 85 90). Linhas amarelas a cada 1%, vermelhas a cada 5% (com o número).
Leia o ponto em %, e converta para px da foto: px = % / 100 * largura (ou altura) da foto.
"""
import sys

from PIL import Image, ImageDraw

p, out, x0, y0, x1, y1 = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7])
im = Image.open(p)
bg = Image.new("RGBA", im.size, (200, 200, 200, 255)); bg.alpha_composite(im.convert("RGBA")); im = bg.convert("RGB")
W, H = im.size
im = im.crop((int(W * x0 / 100), int(H * y0 / 100), int(W * x1 / 100), int(H * y1 / 100)))
S = 1000 / im.width
im = im.resize((1000, round(im.height * S)))
d = ImageDraw.Draw(im)
px = lambda v: (v - x0) / 100 * W * S
py = lambda v: (v - y0) / 100 * H * S
for v in range(int(x0), int(x1) + 1):
    c, w = ((255, 0, 0), 2) if v % 5 == 0 else ((255, 255, 0), 1)
    d.line([(px(v), 0), (px(v), im.height)], fill=c, width=w)
    if v % 5 == 0: d.text((px(v) + 3, 3), str(v), fill=(255, 0, 0))
for v in range(int(y0), int(y1) + 1):
    c, w = ((255, 0, 0), 2) if v % 5 == 0 else ((255, 255, 0), 1)
    d.line([(0, py(v)), (im.width, py(v))], fill=c, width=w)
    if v % 5 == 0: d.text((3, py(v) + 3), str(v), fill=(255, 0, 0))
im.save(out)
print(out, f"(foto {W}x{H})")
