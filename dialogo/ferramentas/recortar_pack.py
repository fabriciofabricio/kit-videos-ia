"""Recorta o fundo das imagens de um pack e padroniza o tamanho (para o render do vídeo-diálogo).

  python dialogo/ferramentas/recortar_pack.py <pack> [--refazer]

Lê dialogo/elenco/<pack>/pack.json; para cada papel, pega <origem>/<emocao>-<fechada|aberta>.jpg e grava
dialogo/elenco/<pack>/<papel>/<emocao>-<boca>.png: sem fundo (rembg, modelo isnet-anime), cortado no contorno do
personagem e com 1000 px de altura. Pula o que já existe (a menos que a origem seja mais nova).
"""
import json, sys
from pathlib import Path
from PIL import Image
from rembg import new_session, remove

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ELENCO = Path(__file__).resolve().parents[1] / "elenco"
ALTURA = 1000


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    pack_dir = ELENCO / a[0]
    pack = json.load(open(pack_dir / "pack.json", encoding="utf-8"))
    refazer = "--refazer" in a
    sess = None
    feitos = faltam = 0
    for papel, cfg in pack["papeis"].items():
        orig = ELENCO / cfg["origem"]
        (pack_dir / papel).mkdir(exist_ok=True)
        for emo in pack["emocoes"]:
            for boca in ("fechada", "aberta"):
                src = orig / f"{emo}-{boca}.jpg"
                dst = pack_dir / papel / f"{emo}-{boca}.png"
                if not src.exists():
                    faltam += 1
                    continue
                if dst.exists() and not refazer and dst.stat().st_mtime >= src.stat().st_mtime:
                    continue
                sess = sess or new_session("isnet-anime")
                im = remove(Image.open(src).convert("RGB"), session=sess, post_process_mask=True)
                al = im.getchannel("A").point(lambda v: 255 if v > 40 else 0)
                bb = al.getbbox()
                im = im.crop(bb)
                h = ALTURA
                w = round(im.width * h / im.height)
                im.resize((w, h), Image.LANCZOS).save(dst)
                feitos += 1
                print(f"ok {papel}/{dst.name} ({w}x{h})")
    print(f"{feitos} recortadas; {faltam} imagens de origem ainda não existem")


if __name__ == "__main__":
    main()
