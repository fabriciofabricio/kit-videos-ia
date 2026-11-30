"""Vídeo-diálogo PS2 (receita do ia5): máscaras do InfiniteTalk em modo dois falantes (troca o "congelar boca" da montagem, que partia o rosto no nariz).
Uso (na raiz do kit):  python <projeto>/ferramentas/mascaras.py   -> colab/entrada_falas/<S>_m0.png (quem fala) e _m1.png (ouvintes)
                                                              + <projeto>/revisao_mascaras.jpg (verde = fala, vermelho = ouve)
Planos com "ouvintes" no planos.json (índices das bocas do bocas.json, da esquerda para a direita).
"rostos_extra": [[cx, cy, rx, ry], ...] = rostos que o MediaPipe não achou (perfil low-poly), mesmo formato do bocas.json.
"falantes": índices que falam (padrão: todos os rostos que não são ouvintes).
A máscara cobre a cabeça inteira (cabelo até o pescoço); onde duas cabeças se sobrepõem, o pixel vai para o rosto mais perto.
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parent.parent
W, H = 480, 848
OUT = BASE / "colab" / "entrada_falas"


def recorte(src):
    im = Image.open(src).convert("RGB")
    a = W / H; w, h = im.size
    if w / h > a:
        nw = round(h * a); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = round(w / a); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    return im.resize((W, H), Image.LANCZOS)


def cabeca(b):
    """Caixa da cabeça (px) a partir da boca [cx, cy, rx, ry] (frações; rx = meia largura dos lábios x1,5)."""
    cx, cy, rx, _ = b
    lw = rx / 1.5 * W                         # meia largura dos lábios em px
    X, Y = cx * W, cy * H
    return (X - 3.4 * lw, Y - 7.0 * lw, X + 3.4 * lw, Y + 3.2 * lw), (X, Y - 2.0 * lw)


def mascaras(p, bocas):
    rostos = list(bocas) + p.get("rostos_extra", [])
    ouv = set(p["ouvintes"])
    fal = set(p.get("falantes", [k for k in range(len(rostos)) if k not in ouv]))
    yy, xx = np.mgrid[0:H, 0:W]
    dono = np.full((H, W), -1); dist = np.full((H, W), np.inf)
    for k, b in enumerate(rostos):
        (x0, y0, x1, y1), (fx, fy) = cabeca(b)
        dentro = (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)
        d = np.hypot(xx - fx, yy - fy)
        melhor = dentro & (d < dist)
        dono[melhor] = k; dist[melhor] = d[melhor]
    m_fala = np.isin(dono, list(fal)); m_ouve = np.isin(dono, list(ouv))
    return m_fala, m_ouve, rostos


def main():
    planos = json.loads((BASE / "planos.json").read_text(encoding="utf-8"))["planos"]
    bocas = json.loads((BASE / "bocas.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    cards = []
    for p in planos:
        if "ouvintes" not in p:
            continue
        mf, mo, rostos = mascaras(p, bocas.get(p["id"], []))
        if not mf.any() and p["tipo"] == "fala":
            print(f"!! {p['id']}: nenhum rosto de quem fala (use rostos_extra/falantes)")
        for nome, m in (("m0", mf), ("m1", mo)):
            Image.fromarray((m * 255).astype(np.uint8)).convert("RGB").save(OUT / f"{p['id']}_{nome}.png")
        im = recorte(BASE / "imagens" / f"{p['img']}.jpg")
        cor = np.asarray(im).astype(float)
        cor[mf] = cor[mf] * 0.55 + np.array([0, 255, 0]) * 0.45
        cor[mo] = cor[mo] * 0.55 + np.array([255, 0, 0]) * 0.45
        c = Image.fromarray(cor.astype(np.uint8)); d = ImageDraw.Draw(c)
        for k, (cx, cy, _, _) in enumerate(rostos):
            d.text((cx * W + 6, cy * H - 6), str(k), fill="yellow", stroke_width=2, stroke_fill="black")
        d.text((6, 6), f"{p['id']} {p['img']}", fill="yellow", stroke_width=2, stroke_fill="black")
        cards.append(c.resize((240, 424)))
    cols = 7
    folha = Image.new("RGB", (240 * cols, 424 * ((len(cards) + cols - 1) // cols)))
    for k, c in enumerate(cards):
        folha.paste(c, ((k % cols) * 240, (k // cols) * 424))
    folha.save(BASE / "revisao_mascaras.jpg", quality=85)
    print(len(cards), "planos com máscara ->", BASE / "revisao_mascaras.jpg")


if __name__ == "__main__":
    main()
