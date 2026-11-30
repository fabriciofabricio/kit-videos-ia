# MODELO (do ia3: ferramentas/tela_c44.py): transição por código 'imagem A -> linha de luz -> imagem B'. Ajuste CENAS.
"""Transições do holograma (mesmo enquadramento nas duas cenas):
  C43 ("O corte era errado pro meu rosto"): C43.jpg -> C43R.jpg — o holograma vira o rosto ANTIGO real já com o cabelo NOVO.
  C44 ("A barba escondia o queixo"): C43R.jpg -> C44R.jpg — o rosto antigo vira o Rafael DEPOIS (rosto, cabelo e barba).
  As imagens C43R/C44R saem de ferramentas/cabeca_r2.py (recortes das fichas R1H e R2).
  -> render/seg/C43.mp4 / C44.mp4
Linha do tempo (p = 0..1): holograma tremulando -> uma linha de luz desce pelo rosto e, por onde passa, revela o rosto
real -> rosto real. Zoom lento contínuo na cena inteira.
Uso (dentro de ia3/):  python ferramentas/tela_c44.py [C43|C44] [--previa]   (padrão C44)
"""
import json, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parent.parent
W, H, FPS = 1080, 1920, 30
# cena: (antes, depois, início e fim da descida da linha (fração da cena), faixa vertical que ela percorre (fração da altura))
CENAS = {"C43": ("C43.jpg", "C43R.jpg", 0.12, 0.88, 0.12, 0.74),     # holograma -> rosto ANTIGO com o cabelo NOVO
         "C44": ("C43R.jpg", "C44R.jpg", 0.10, 0.85, 0.12, 0.74)}    # rosto antigo -> Rafael DEPOIS (rosto, cabelo, barba)
TREMULA = {"C43"}                                                     # só o holograma tremula


def carregar(nome):
    im = Image.open(BASE / "imagens" / nome).convert("RGB")
    im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
    top = (im.height - H) // 2
    return np.asarray(im.crop((0, top, W, top + H))).astype(np.float32)


def suave(p):
    p = min(1.0, max(0.0, p)); return p * p * (3 - 2 * p)


def main():
    cid = next((a.upper() for a in sys.argv[1:] if a.upper() in CENAS), "C44")
    antes, depois, INI, FIM_LINHA, TOPO, BASE_Y = CENAS[cid]
    cena = next(c for c in json.loads((BASE / "cenas.json").read_text(encoding="utf-8"))["cenas"] if c["id"] == cid)
    n = round(cena["fim"] * FPS) - round(cena["inicio"] * FPS)
    holo, real = carregar(antes), carregar(depois)
    ys = np.arange(H, dtype=np.float32)[:, None, None]
    ciano = np.array([120, 220, 255], np.float32)

    def quadro(i):
        p = i / max(1, n - 1)
        h = holo * (1 + 0.06 * np.sin(i * 1.7)) if cid in TREMULA else holo  # holograma tremulando
        q = suave((p - INI) / (FIM_LINHA - INI))
        yl = (TOPO + (BASE_Y - TOPO) * q) * H
        if q <= 0:
            yl = -100.0
        m = np.clip((yl - ys) / 40 + 0.5, 0, 1)                             # 1 = acima da linha (já real)
        if q >= 1:
            m = np.clip((BASE_Y * H - ys) / 40 + 0.5, 0, 1)                 # a linha para no fim da faixa
        img = h * (1 - m) + real * m
        if 0 < q < 1:                                                       # brilho da linha de varredura
            g = np.exp(-((ys - yl) / 18) ** 2) * 0.9 + np.exp(-((ys - yl) / 70) ** 2) * 0.25
            img = img + g * ciano
        im = Image.fromarray(img.clip(0, 255).astype(np.uint8))
        z = 1.0 + 0.08 * suave(p)                                           # zoom lento
        cw, ch = W / z, H / z
        return im.crop((round((W - cw) / 2), round((H - ch) * 0.42), round((W + cw) / 2), round((H - ch) * 0.42 + ch))).resize((W, H), Image.LANCZOS)

    if "--previa" in sys.argv:
        tw, th = 432, 768
        f = Image.new("RGB", (tw * 5, th), "white")
        for k, i in enumerate((0, int(n * 0.40), int(n * 0.55), int(n * 0.68), n - 1)):
            f.paste(quadro(i).resize((tw, th), Image.LANCZOS), (k * tw, 0))
        f.save(BASE / "revisao" / f"tela_{cid}.jpg", quality=88); print(f"revisao/tela_{cid}.jpg"); return

    destino = BASE / "render" / "seg" / f"{cid}.mp4"; destino.parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p", str(destino)],
                          stdin=subprocess.PIPE)
    for i in range(n):
        ff.stdin.write(quadro(i).tobytes())
    ff.stdin.close(); ff.wait()
    print(destino.name, n, "quadros")


if __name__ == "__main__":
    main()
