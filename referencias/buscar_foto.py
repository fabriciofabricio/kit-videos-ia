# -*- coding: utf-8 -*-
"""Busca e baixa fotos de uma pessoa/personagem na web e monta uma folha numerada para escolher.

    python referencias/buscar_foto.py "Jason Duval GTA 6 official artwork; Jason Duval GTA VI face close up" --saida <pasta>
    Opções: --n 24 (fotos a baixar)  --min 700 (menor lado mínimo em px)

Várias buscas separadas por ";". Saída em <pasta>/: 01.jpg, 02.jpg... (originais), fontes.json (url da imagem, página,
tamanho) e FOLHA.jpg (miniaturas numeradas). Busca de imagens pelo DuckDuckGo (o Google Imagens bloqueia automação).
"""
import argparse
import io
import json
import sys
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/130.0 Safari/537.36"}


def buscar(consultas, n):
    from ddgs import DDGS
    vistos, res = set(), []
    for q in consultas:
        try:
            for x in DDGS().images(q, max_results=n * 2):
                u = x.get("image")
                if u and u not in vistos:
                    vistos.add(u)
                    res.append({"url": u, "pagina": x.get("url"), "titulo": x.get("title"), "busca": q,
                                "w": int(x.get("width") or 0), "h": int(x.get("height") or 0)})
        except Exception as ex:
            print(f"busca falhou ({q}): {ex}")
    res.sort(key=lambda r: min(r["w"], r["h"]), reverse=True)  # maiores primeiro
    return res


def folha(pasta, itens):
    th, cols = 300, 6
    linhas = (len(itens) + cols - 1) // cols
    F = Image.new("RGB", (cols * th, linhas * (th + 30)), "white")
    d = ImageDraw.Draw(F)
    try:
        fonte = ImageFont.truetype("arialbd.ttf", 22)
    except OSError:
        fonte = ImageFont.load_default()
    for i, it in enumerate(itens):
        im = Image.open(pasta / it["arquivo"]).convert("RGB")
        im.thumbnail((th, th))
        x, y = (i % cols) * th, (i // cols) * (th + 30)
        F.paste(im, (x + (th - im.width) // 2, y + 30 + (th - im.height) // 2))
        d.text((x + 6, y + 4), f"{it['arquivo'][:2]}  {it['w']}x{it['h']}", fill="black", font=fonte)
    F.save(pasta / "FOLHA.jpg", quality=85)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("busca")
    ap.add_argument("--saida", required=True)
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--min", type=int, default=700)
    a = ap.parse_args()
    pasta = Path(a.saida)
    pasta.mkdir(parents=True, exist_ok=True)
    cands = buscar([q.strip() for q in a.busca.split(";") if q.strip()], a.n)
    ok = []
    for c in cands:
        if len(ok) >= a.n:
            break
        try:
            r = requests.get(c["url"], headers=UA, timeout=20)
            r.raise_for_status()
            im = Image.open(io.BytesIO(r.content)).convert("RGB")
        except Exception:
            continue
        if min(im.size) < a.min:
            continue
        nome = f"{len(ok) + 1:02d}.jpg"
        im.save(pasta / nome, quality=95)
        c.update(arquivo=nome, w=im.width, h=im.height)
        ok.append(c)
        print(f"{nome} {im.width}x{im.height}  {c['pagina']}", flush=True)
    if not ok:
        sys.exit("Nenhuma foto baixada (tente outras buscas ou --min menor).")
    (pasta / "fontes.json").write_text(json.dumps(ok, ensure_ascii=False, indent=1), encoding="utf-8")
    folha(pasta, ok)
    print(f"{len(ok)} fotos. Folha: {pasta / 'FOLHA.jpg'}")


if __name__ == "__main__":
    main()
