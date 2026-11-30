"""Confere se cada clipe do Flow começou da imagem certa: compara o 1º quadro com todas as imagens das cenas (numérico,
sem olhar a imagem). Clipe cujo 1º quadro se parece mais com OUTRA imagem = gerado do anexo errado -> refazer.
python cr01/flow-v2/conferir_inicio.py
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent
IMG = AQUI.parent / "imagens"


def vetor(img):
    a = np.asarray(img.convert("L").resize((36, 64), Image.BILINEAR), np.float32)
    return (a - a.mean()) / (a.std() + 1e-6)


def main():
    lote = {"videos": [v for arq in sorted(AQUI.glob("lote-flow*.json"))
                       for v in json.loads(arq.read_text(encoding="utf-8"))["videos"]]}
    refs = {p.stem: vetor(Image.open(p)) for p in sorted(IMG.glob("*.jpg")) if not p.stem.startswith("R")}
    ruins = []
    for v in lote["videos"]:
        mp4 = AQUI / "videos" / f"{v['codigo']}.mp4"
        if not mp4.exists():
            continue
        tmp = AQUI / "videos" / "_q0.png"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(mp4), "-frames:v", "1", str(tmp)], check=True)
        q = vetor(Image.open(tmp)); tmp.unlink()
        corr = {k: float((q * r).mean()) for k, r in refs.items()}
        melhor = max(corr, key=corr.get)
        ok = melhor == v["imagem"]
        if not ok:
            ruins.append(v["codigo"])
        print(f"{v['codigo']}: esperado {v['imagem']} ({corr[v['imagem']]:.2f}); mais parecido {melhor} ({corr[melhor]:.2f})"
              f"{'' if ok else '  <-- ANEXO ERRADO'}")
    print("anexo errado:", ",".join(ruins) if ruins else "nenhum")
    sys.exit(1 if ruins else 0)


if __name__ == "__main__":
    main()
