"""C03: notebook com tela verde (imagens/C03.jpg) -> render/seg/C03.mp4 com a tela da marca por cima.
Tela (tempos relativos ao início da cena): preta com logo branco -> branca com logo escuro -> relatório
"Protocolo do Caramelo" com as fotos Antes (R1) e Depois (R2). Zoom lento da cena inteira (cenas.json: C03.zoom).
Uso (dentro de ia2/):  python ferramentas/tela_c03.py [--quadros 0,20,40,80]   (--quadros: só salva prévias em revisao/)
"""
import argparse, json, subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from kit.config import marca as _marca  # noqa: E402
_M = _marca(Path(__file__).resolve().parents[1])
MARCA_NOME, MARCA_SITE = _M["nome"], _M.get("site", "")

BASE = Path(__file__).resolve().parent.parent
W, H, FPS = 1080, 1920, 30
T_BRANCA, T_RELATORIO, FADE = 0.63, 1.13, 0.12      # trocas de tela (s, relativos ao início da C03)
ESCURO, CINZA, LINHA = (37, 51, 59), (150, 158, 165), (222, 226, 230)
FONTE = "C:/Windows/Fonts/segoeui.ttf"
FONTE_B = "C:/Windows/Fonts/segoeuib.ttf"
FONTE_L = "C:/Windows/Fonts/segoeuil.ttf"


def fonte(caminho, tam):
    return ImageFont.truetype(caminho, tam)


def mascara_verde(img):
    a = np.asarray(img).astype(np.float32)
    verdice = a[..., 1] - np.maximum(a[..., 0], a[..., 2])
    alfa = np.clip((verdice - 15) / 50, 0, 1)
    m = Image.fromarray((alfa * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.0))
    ys, xs = np.where(alfa > 0.5)
    return m, (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)


def tirar_verde(img, caixa, folga=14):
    """Despill: na moldura da tela, o verde não passa do maior entre vermelho e azul (some o contorno verde)."""
    a = np.asarray(img).astype(np.int16).copy()
    x0, y0, x1, y1 = caixa
    r = a[max(0, y0 - folga):y1 + folga, max(0, x0 - folga):x1 + folga]
    r[..., 1] = np.minimum(r[..., 1], np.maximum(r[..., 0], r[..., 2]) + 6)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def tela_logo(w, h, fundo, logo_png, cor_txt):
    t = Image.new("RGB", (w, h), fundo)
    logo = Image.open(logo_png).convert("RGBA")
    lh = int(h * 0.30); logo = logo.resize((int(logo.width * lh / logo.height), lh), Image.LANCZOS)
    f = fonte(FONTE_B, int(h * 0.15))
    d = ImageDraw.Draw(t)
    tw = d.textlength(MARCA_NOME, font=f)
    gap = int(h * 0.04)
    total = logo.width + gap + tw
    x0 = int((w - total) / 2)
    t.paste(logo, (x0, int((h - lh) / 2)), logo)
    asc, desc = f.getmetrics()
    d.text((x0 + logo.width + gap, int(h / 2 - (asc + desc) / 2 - h * 0.01)), MARCA_NOME, font=f, fill=cor_txt)
    return t


def foto_card(p, w, h):
    im = Image.open(p).convert("RGB")
    # recorte do rosto/peito: faixa de cima da ficha (fundo azul-ardósia, como no original)
    cw = im.width; ch = int(cw * h / w)
    y0 = int(im.height * 0.08)
    im = im.crop((0, y0, cw, min(im.height, y0 + ch))).resize((w, h), Image.LANCZOS)
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=int(w * 0.03), fill=255)
    return im, m


def tela_relatorio(w, h):
    t = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(t)
    mx = int(w * 0.13)
    f_tit = fonte(FONTE_B, int(h * 0.075)); f_tit2 = fonte(FONTE_L, int(h * 0.075))
    y = int(h * 0.06)
    d.text((mx, y), "Protocolo do ", font=f_tit2, fill=CINZA)
    d.text((mx + d.textlength("Protocolo do ", font=f_tit2), y), "Caramelo", font=f_tit, fill=ESCURO)
    logo = Image.open(BASE / "marca" / "logo-escuro.png").convert("RGBA")
    lh = int(h * 0.07); logo = logo.resize((int(logo.width * lh / logo.height), lh), Image.LANCZOS)
    t.paste(logo, (w - mx - logo.width, y + int(h * 0.01)), logo)
    gap = int(w * 0.02)
    cw = int((w - 2 * mx - gap) / 2); chh = int(cw * 0.80)
    yc = int(h * 0.20)
    f_tag = fonte(FONTE_B, int(h * 0.026))
    for i, (cod, tag) in enumerate((("R1", "ANTES"), ("R2", "POTENCIAL"))):
        x = mx + i * (cw + gap)
        im, m = foto_card(next((BASE / "imagens").glob(cod + ".*")), cw, chh)
        t.paste(im, (x, yc), m)
        tw = d.textlength(tag, font=f_tag)
        d.rounded_rectangle((x + 8, yc + 8, x + 8 + tw + 14, yc + 8 + int(h * 0.04)), radius=5, fill=(255, 255, 255))
        d.text((x + 15, yc + 9), tag, font=f_tag, fill=ESCURO)
        # "texto" do relatório: linhas cinza
        yl = yc + chh + int(h * 0.035)
        for k, frac in enumerate((0.98, 0.93, 0.96, 0.62)):
            d.rounded_rectangle((x, yl + k * int(h * 0.028), x + int(cw * frac), yl + k * int(h * 0.028) + int(h * 0.010)),
                                radius=3, fill=LINHA)
    yf = int(h * 0.855)
    f_sec = fonte(FONTE_B, int(h * 0.035))
    d.text((mx, yf), "Potencial projetado", font=f_sec, fill=ESCURO)
    d.rounded_rectangle((mx, yf + int(h * 0.065), mx + int(w * 0.35), yf + int(h * 0.075)), radius=3, fill=LINHA)
    d.text((w - mx - d.textlength(MARCA_SITE, font=fonte(FONTE, int(h * 0.026))), yf + int(h * 0.008)),
           MARCA_SITE, font=fonte(FONTE, int(h * 0.026)), fill=CINZA)
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quadros", help="só salvar estes quadros como prévia (ex. 0,25,60)")
    a = ap.parse_args()
    cena = next(c for c in json.loads((BASE / "cenas.json").read_text(encoding="utf-8"))["cenas"] if c["id"] == "C03")
    dur = cena["fim"] - cena["inicio"]; n = round(dur * FPS)
    global T_BRANCA, T_RELATORIO
    T_BRANCA, T_RELATORIO = cena.get("trocas", [T_BRANCA, T_RELATORIO])
    z0, z1 = cena.get("zoom", {}).get("z", [1.0, 1.06]); c0, c1 = cena.get("zoom", {}).get("cy", [0.5, 0.5])

    base = Image.open(BASE / "imagens" / "C03.jpg").convert("RGB")
    masc, (x0, y0, x1, y1) = mascara_verde(base)
    base = tirar_verde(base, (x0, y0, x1, y1))
    sw, sh = x1 - x0, y1 - y0
    S = 2   # desenha as telas em 2x e reduz (texto mais limpo)
    telas = [tela_logo(sw * S, sh * S, (0, 0, 0), BASE / "marca" / "logo-branco.png", (255, 255, 255)),
             tela_logo(sw * S, sh * S, (255, 255, 255), BASE / "marca" / "logo-escuro.png", ESCURO),
             tela_relatorio(sw * S, sh * S)]
    telas = [t.resize((sw, sh), Image.LANCZOS) for t in telas]
    # brilho de tela: leve, para não parecer colado
    telas = [Image.blend(t, Image.new("RGB", t.size, (255, 255, 255)), 0.03) for t in telas]

    def tela_em(t):
        if t < T_BRANCA - FADE / 2:
            return telas[0]
        if t < T_BRANCA + FADE / 2:
            return Image.blend(telas[0], telas[1], (t - T_BRANCA + FADE / 2) / FADE)
        if t < T_RELATORIO - FADE / 2:
            return telas[1]
        if t < T_RELATORIO + FADE / 2:
            return Image.blend(telas[1], telas[2], (t - T_RELATORIO + FADE / 2) / FADE)
        return telas[2]

    escala = W / base.width
    bw, bh = W, round(base.height * escala)

    def quadro(i):
        t = i / FPS
        comp = base.copy()
        camada = base.copy(); camada.paste(tela_em(t), (x0, y0))
        comp.paste(camada, (0, 0), masc)
        comp = comp.resize((bw, bh), Image.LANCZOS)
        p = i / max(1, n - 1); p = p * p * (3 - 2 * p)
        z = z0 + (z1 - z0) * p; cy = c0 + (c1 - c0) * p
        cw, ch = W / z, H / z
        left = (bw - cw) / 2; top = min(max(0, bh * cy - ch / 2), bh - ch)
        return comp.crop((round(left), round(top), round(left + cw), round(top + ch))).resize((W, H), Image.LANCZOS)

    if a.quadros:
        (BASE / "revisao").mkdir(exist_ok=True)
        for q in map(int, a.quadros.split(",")):
            quadro(q).save(BASE / "revisao" / f"C03_q{q:03d}.jpg", quality=90)
        print("prévias em revisao/C03_q*.jpg"); return

    destino = BASE / "render" / "seg" / "C03.mp4"; destino.parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p", str(destino)],
                          stdin=subprocess.PIPE)
    for i in range(n):
        ff.stdin.write(quadro(i).tobytes())
    ff.stdin.close(); ff.wait()
    print(destino, n, "quadros")


if __name__ == "__main__":
    main()
