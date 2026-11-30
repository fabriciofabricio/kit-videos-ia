# MODELO (do ia3: ferramentas/cabeca_r2.py): recorta a cabeça de uma ficha (rembg) e encaixa numa cena. Ajuste FICHAS/SAIDAS.
"""Monta as imagens finais do holograma a partir de RECORTES das fichas (cabelo/barba idênticos às fichas):
  imagens/C43R.jpg = sala vazia (C44F.jpg, sem o holograma) com a cabeça do Rafael ANTES com o cabelo NOVO (imagens/R1H.jpg)
  imagens/C44R.jpg = sala vazia (C44F.jpg) com a cabeça do Rafael DEPOIS (imagens/R2.jpg)
Cada cabeça ganha contorno de luz azul e o pescoço some nas partículas do holograma.
Recortes pelo rembg (guardados em imagens/_substituidas/c44/<ficha>_recorte.png; refeitos se faltarem).
Alinhamento medido pelos contornos (topo da cabeça, centro, escala) — ver FICHAS.
Uso (dentro de ia3/):  python ferramentas/cabeca_r2.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

BASE = Path(__file__).resolve().parent.parent
PASTA = BASE / "imagens" / "_substituidas" / "c44"
HO_TOPO, HO_CX = 555, 795                 # topo da cabeça e centro horizontal do holograma (C43/C44, 1536x2752)
# ficha: (escala, topo da cabeça, centro x, pescoço some entre estas linhas — antes dos ombros/capuz)
FICHAS = {"R1H": (0.95, 300, 765, (1370, 1440)),
          "R2": (0.95, 290, 765, (1560, 1660))}
SAIDAS = {"C43R.jpg": ("C44F.jpg", "R1H"), "C44R.jpg": ("C44F.jpg", "R2")}   # C44F = a sala SEM o holograma (o molde some todo)


def recorte(ficha):
    p = PASTA / f"{ficha}_recorte.png"
    if not p.exists():
        from rembg import remove
        PASTA.mkdir(parents=True, exist_ok=True)
        remove(Image.open(BASE / "imagens" / f"{ficha}.jpg").convert("RGB")).save(p)
    return np.asarray(Image.open(p).convert("RGBA")).astype(np.float32)


def cabeca_no_holograma(fundo_nome, ficha):
    S, topo, cx, (p0, p1) = FICHAS[ficha]
    a = recorte(ficha)
    alfa = Image.fromarray(a[..., 3].astype(np.uint8)).filter(ImageFilter.MinFilter(5))      # tira a franja do fundo
    alfa = np.asarray(alfa).astype(np.float32) / 255
    ys = np.arange(a.shape[0])[:, None]
    alfa = alfa * np.clip((p1 - ys) / (p1 - p0), 0, 1)                                       # só cabeça + pescoço
    camada = Image.fromarray(np.dstack([a[..., :3], alfa * 255]).clip(0, 255).astype(np.uint8), "RGBA")
    camada = camada.resize((round(camada.width * S), round(camada.height * S)), Image.LANCZOS)
    fundo = Image.open(BASE / "imagens" / fundo_nome).convert("RGB")
    tela = Image.new("RGBA", fundo.size, (0, 0, 0, 0))
    tela.paste(camada, (round(HO_CX - cx * S), round(HO_TOPO - topo * S)), camada)
    c = np.asarray(tela).astype(np.float32); al = c[..., 3:] / 255
    f = np.asarray(fundo).astype(np.float32)
    g = Image.fromarray((al[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(14))
    g = np.asarray(g).astype(np.float32)[..., None] / 255
    f = f + (g * (1 - al)) * np.array([60, 150, 255], np.float32) * 0.9                    # contorno de luz azul
    out = f * (1 - al) + c[..., :3] * 0.92 * al                                              # a sala é escura
    # o pescoço se desfaz numa nuvem de partículas azuis (como o holograma), em vez de terminar num corte reto
    yb = HO_TOPO + (p1 - topo) * S                                                           # fim do pescoço na imagem
    rng = np.random.default_rng(7)
    k = 1400
    py = yb - 50 + rng.gamma(2.0, 55, k)                                                     # mais densas logo abaixo do pescoço
    px = HO_CX + rng.normal(0, 150, k) * (1 + (py - yb).clip(0) / 260)                      # abrem para os lados ao descer
    pts = Image.new("L", fundo.size, 0)
    from PIL import ImageDraw
    d = ImageDraw.Draw(pts)
    for x, y, r, v in zip(px, py, rng.uniform(1.5, 4.5, k), rng.uniform(90, 255, k)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=int(v * np.clip(1 - (y - yb) / 420, 0, 1)))
    nit = np.asarray(pts.filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)[..., None] / 255
    halo = np.asarray(pts.filter(ImageFilter.GaussianBlur(9))).astype(np.float32)[..., None] / 255
    out = out + (nit * 1.0 + halo * 1.6) * np.array([110, 200, 255], np.float32)
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))


def main():
    for saida, (fundo, ficha) in SAIDAS.items():
        cabeca_no_holograma(fundo, ficha).save(BASE / "imagens" / saida, quality=95)
        print(f"imagens/{saida} = {fundo} + cabeça da {ficha}")


if __name__ == "__main__":
    main()
