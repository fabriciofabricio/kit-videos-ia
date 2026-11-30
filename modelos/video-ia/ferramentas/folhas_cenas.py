"""Folhas de revisão das imagens das cenas: revisao/cenas_NN.jpg (10 por folha, com código e trecho da letra).
Uso (dentro de ia3/):  python ferramentas/folhas_cenas.py"""
import json, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent.parent
cenas = [c for c in json.loads((BASE / "cenas.json").read_text(encoding="utf-8"))["cenas"]
         if (BASE / "imagens" / f"{c['id']}.jpg").exists()]
W, H, LEG, COLS, POR = 300, 534, 70, 5, 10
try:
    fonte = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 15); fb = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 20)
except OSError:
    fonte = fb = ImageFont.load_default()
(BASE / "revisao").mkdir(exist_ok=True)
for n in range(0, len(cenas), POR):
    grupo = cenas[n:n + POR]
    folha = Image.new("RGB", (COLS * W, ((len(grupo) - 1) // COLS + 1) * (H + LEG)), "white")
    d = ImageDraw.Draw(folha)
    for i, c in enumerate(grupo):
        x, y = (i % COLS) * W, (i // COLS) * (H + LEG)
        im = Image.open(BASE / "imagens" / f"{c['id']}.jpg").convert("RGB")
        im.thumbnail((W, H)); folha.paste(im, (x + (W - im.width) // 2, y))
        d.text((x + 6, y + H + 2), c["id"], fill="black", font=fb)
        txt = c["fala"] or "(instrumental)"
        d.multiline_text((x + 60, y + H + 4), "\n".join(textwrap.wrap(txt, 30)[:3]), fill="#333", font=fonte)
    out = BASE / "revisao" / f"cenas_{n // POR + 1:02d}.jpg"
    folha.save(out, quality=85); print(out.name, grupo[0]["id"], "a", grupo[-1]["id"])
