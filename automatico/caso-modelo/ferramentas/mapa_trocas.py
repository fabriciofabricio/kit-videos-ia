"""Desenha trocas/MAPA.jpg: todas as imagens do vídeo que podem ser trocadas, com o nome de cada uma.

Uso: python ferramentas/mapa_trocas.py <variante>

Cada quadro mostra a imagem que está no vídeo hoje, o nome a usar na pasta trocas/ e a descrição do
trocas/trocas.json. As que já foram trocadas aparecem com a imagem nova e a etiqueta TROCADA.
"""
import json
import sys

from PIL import Image, ImageDraw, ImageFont

from projeto import COMUM, RAIZ, var_dir

ALT, LARG_MAX, MARGEM, TEXTO = 300, 300, 24, 90


def fonte(tam, negrito=False):
    for nome in (("arialbd.ttf", "DejaVuSans-Bold.ttf") if negrito else ("arial.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(nome, tam)
        except OSError:
            pass
    return ImageFont.load_default(size=tam)


def xadrez(w, h, q=12):
    im = Image.new("RGB", (w, h), (235, 235, 235))
    d = ImageDraw.Draw(im)
    for y in range(0, h, q):
        for x in range((y // q % 2) * q, w, 2 * q):
            d.rectangle([x, y, x + q - 1, y + q - 1], fill=(210, 210, 210))
    return im


def quebra(texto, f, larg, d):
    linhas, atual = [], ""
    for p in texto.split():
        t = (atual + " " + p).strip()
        if d.textlength(t, font=f) <= larg:
            atual = t
        else:
            linhas.append(atual); atual = p
    return linhas + ([atual] if atual else [])


def main(var):
    V = var_dir(var)
    regras = {}
    p = RAIZ / "trocas" / "trocas.json"
    if p.exists():
        regras = json.loads(p.read_text(encoding="utf-8"))
    imagens = {f.stem: f for f in sorted((COMUM / "media").glob("*.png"))}
    imagens.update({f.stem: f for f in sorted((V / "media").glob("*.png"))})
    trocadas = {f.stem: f for f in sorted((V / "media_trocas").glob("*.png"))} if (V / "media_trocas").is_dir() else {}
    ordem = [n for n in regras if n in imagens and not n.startswith("_")] + sorted(n for n in imagens if n not in regras)

    quadros = []
    for nome in ordem:
        im = Image.open(trocadas.get(nome, imagens[nome])).convert("RGBA")
        k = min(ALT / im.height, LARG_MAX / im.width)
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        fundo = xadrez(LARG_MAX, ALT)
        fundo.paste(im, ((LARG_MAX - im.width) // 2, (ALT - im.height) // 2), im)
        quadros.append((nome, fundo, nome in trocadas))

    if not quadros:
        sys.exit("nenhuma imagem em comum/media nem na variante")
    cols = min(5, len(quadros))
    linhas = -(-len(quadros) // cols)
    cel_w, cel_h = LARG_MAX, ALT + TEXTO
    topo = 90
    mapa = Image.new("RGB", (MARGEM + cols * (cel_w + MARGEM), topo + linhas * (cel_h + MARGEM)), "white")
    d = ImageDraw.Draw(mapa)
    d.text((MARGEM, 20), "Imagens que podem ser trocadas", font=fonte(30, True), fill="black")
    d.text((MARGEM, 56), "Coloque a sua foto em trocas/ com o nome do quadro (ex.: est_com1.jpg)",
           font=fonte(18), fill=(90, 90, 90))
    f_nome, f_desc = fonte(20, True), fonte(15)
    for i, (nome, img, trocada) in enumerate(quadros):
        x = MARGEM + (i % cols) * (cel_w + MARGEM)
        y = topo + (i // cols) * (cel_h + MARGEM)
        mapa.paste(img, (x, y))
        d.rectangle([x, y, x + cel_w - 1, y + ALT - 1], outline=(200, 200, 200))
        if trocada:
            d.rectangle([x, y, x + 92, y + 26], fill=(30, 150, 70))
            d.text((x + 8, y + 4), "TROCADA", font=fonte(15, True), fill="white")
        d.text((x, y + ALT + 6), nome, font=f_nome, fill="black")
        desc = regras.get(nome, {}).get("descricao", "")
        for j, l in enumerate(quebra(desc, f_desc, cel_w, d)[:3]):
            d.text((x, y + ALT + 32 + j * 18), l, font=f_desc, fill=(90, 90, 90))
    (RAIZ / "trocas").mkdir(exist_ok=True)
    destino = RAIZ / "trocas" / "MAPA.jpg"
    mapa.save(destino, quality=88)
    print(f"{destino}  ({len(quadros)} imagens, {len(trocadas)} trocadas)")


if __name__ == "__main__":
    main(sys.argv[1])
