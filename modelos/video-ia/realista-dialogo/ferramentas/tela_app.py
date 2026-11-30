# Telas do app da marca (modelo do ia3, ajustado no ia5). FOTO = ficha do rosto mostrado na análise; pts/lin calibrados para esse rosto.
"""Conteúdo das telas do app da marca (usado por ferramentas/tela.py).
Visual baseado no frontend real (facial-app/web/src/app/globals.css + components/report/Protocol.tsx):
papel branco, painéis cinza-frio, tinta grafite, acento ardósia, título com a parte em destaque (.title em),
etiquetas mono em maiúsculas (.eyebrow), códigos de traço (H, J, S, EY), barras de dificuldade (.diff),
fotos sobre o fundo ardósia (--stage), fonte Geist / Geist Mono.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from kit.config import marca as _marca  # noqa: E402
_M = _marca(Path(__file__).resolve().parents[1])
MARCA_NOME, MARCA_SITE = _M["nome"], _M.get("site", "")

BASE = Path(__file__).resolve().parent.parent
FOTO = "R8"          # ficha do rosto mostrado na análise do app (troque pelo personagem do CTA; os pontos saem sozinhos do rosto)
W, H = 1080, 1920
PAPER, SURFACE, SURFACE2, SURFACE3 = (255, 255, 255), (246, 247, 247), (238, 240, 240), (227, 231, 231)
INK, INK2, INK3, LINE = (29, 34, 35), (74, 83, 84), (139, 150, 151), (233, 236, 236)
EMPH, ACCENT, STAGE = (159, 176, 178), (77, 91, 94), (185, 200, 203)
OK, OK_SOFT = (63, 107, 90), (227, 238, 234)
GEIST, GEIST_MONO = str(BASE / "fontes" / "geist-latin.woff2"), str(BASE / "fontes" / "geist-mono-latin.woff2")


def fnt(tam, peso=400, mono=False):
    f = ImageFont.truetype(GEIST_MONO if mono else GEIST, max(8, int(tam)))
    f.set_variation_by_axes([peso])
    return f


def suave(p):
    p = min(1.0, max(0.0, p))
    return p * p * (3 - 2 * p)


def mistura(cor, b, fundo=PAPER):
    return tuple(int(f + (c - f) * b) for c, f in zip(cor, fundo))


def logo(cor, alt):
    im = Image.open(BASE / "marca" / ("logo-branco.png" if cor == "branco" else "logo-escuro.png")).convert("RGBA")
    return im.resize((int(im.width * alt / im.height), int(alt)), Image.LANCZOS)


def colar_redondo(t, im, xy, r):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=r, fill=255)
    t.paste(im, xy, m)


def topo(t, d, w, h, olho, titulo, destaque):
    """Barra da marca + etiqueta mono + título com a parte em destaque."""
    mx = int(w * 0.07)
    lg = logo("escuro", int(h * 0.026))
    t.paste(lg, (mx, int(h * 0.045)), lg)
    d.text((mx + lg.width + int(w * 0.02), int(h * 0.042)), MARCA_NOME, font=fnt(h * 0.022, 500), fill=INK)
    d.line((0, int(h * 0.09), w, int(h * 0.09)), fill=LINE, width=2)
    d.text((mx, int(h * 0.11)), olho.upper(), font=fnt(h * 0.0135, 400, True), fill=INK3)
    ft = fnt(h * 0.034, 500)
    d.text((mx, int(h * 0.13)), titulo, font=ft, fill=INK)
    d.text((mx, int(h * 0.17)), destaque, font=ft, fill=EMPH)
    return mx, int(h * 0.228)


def chip(d, x, y, txt, h, fundo=SURFACE2, cor=INK2):
    f = fnt(h * 0.0125, 500, True); tw = d.textlength(txt, font=f)
    d.rounded_rectangle((x, y, x + tw + h * 0.018, y + h * 0.024), radius=int(h * 0.005), fill=fundo)
    d.text((x + h * 0.009, y + h * 0.0045), txt, font=f, fill=cor)


def _recorte_foto(im, lw, lh):
    s = int(im.width * 0.84); x0 = (im.width - s) // 2; y0 = int(im.height * 0.03)
    return x0, y0, x0 + s, min(im.height, y0 + int(s * lh / lw))


_PONTOS = {}
_MODELO_ROSTO = None   # lido do kit/config.py na 1ª chamada (modelo_rosto)


def pontos_do_rosto(cod, lw, lh):
    """Pontos e linha da mandíbula da análise, tirados do PRÓPRIO rosto da ficha (MediaPipe), em fração do recorte.
    Antes eram fixos para o rosto do R3 (ia5); assim serve para qualquer personagem. Sem MediaPipe/rosto: os do R3."""
    if cod in _PONTOS:
        return _PONTOS[cod]
    pts = [(0.39, 0.36), (0.60, 0.36), (0.37, 0.30), (0.63, 0.30), (0.5, 0.47), (0.42, 0.555), (0.58, 0.555), (0.26, 0.50), (0.74, 0.50), (0.5, 0.17)]
    lin = [(0.26, 0.50), (0.32, 0.62), (0.5, 0.69), (0.68, 0.62), (0.74, 0.50)]
    try:
        import mediapipe as mp
        from mediapipe.tasks import python as mpt
        from mediapipe.tasks.python import vision
        det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=_MODELO_ROSTO or __import__("kit.config", fromlist=["x"]).modelo_rosto())))
        im = Image.open(next((BASE / "imagens").glob(cod + ".*"))).convert("RGB")
        r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(im.crop(_recorte_foto(im, lw, lh)))))
        if r.face_landmarks:
            lm = r.face_landmarks[0]
            m = lambda *ii: (float(np.mean([lm[i].x for i in ii])), float(np.mean([lm[i].y for i in ii])))
            pts = [m(33, 133), m(362, 263), m(105), m(334), m(1), m(61), m(291), m(234), m(454), m(10)]
            lin = [m(234), m(172), m(152), m(397), m(454)]
    except Exception:
        pass
    _PONTOS[cod] = (pts, lin)
    return pts, lin


def foto_palco(t, d, cod, x, y, lw, lh, r, tag=None, h=0):
    """Foto da ficha sobre o fundo ardósia, recortada no rosto."""
    im = Image.open(next((BASE / "imagens").glob(cod + ".*"))).convert("RGB")
    colar_redondo(t, im.crop(_recorte_foto(im, lw, lh)).resize((lw, lh), Image.LANCZOS), (x, y), r)
    if tag:
        chip(d, x + int(h * 0.01), y + int(h * 0.01), tag, h, fundo=PAPER, cor=INK)


# ---------------------------------------------------------------- telas (p = 0..1 dentro da cena)
def tela_analise(w, h, p):
    t = Image.new("RGB", (w, h), PAPER); d = ImageDraw.Draw(t)
    mx, y = topo(t, d, w, h, "Análise facial", "Analisando", "as suas fotos")
    lado = w - 2 * mx
    fw = int(w * 0.72); fh = int(fw * 1.22); fx = (w - fw) // 2
    d.rounded_rectangle((mx, y, mx + lado, y + fh), radius=int(h * 0.008), fill=STAGE)
    foto_palco(t, d, FOTO, fx, y, fw, fh, int(h * 0.008))
    pts, lin = pontos_do_rosto(FOTO, fw, fh)
    for k, (px, py) in enumerate(pts):
        if p > 0.08 + k * 0.07:
            cx, cy, r = fx + px * fw, y + py * fh, w * 0.011
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=PAPER, outline=ACCENT, width=max(2, int(w * 0.004)))
    if p > 0.75:
        d.line([(fx + a * fw, y + b * fh) for a, b in lin], fill=PAPER, width=max(2, int(w * 0.005)))
    yv = y + fh * ((p * 2.2) % 1.0)
    d.rectangle((fx, yv - 2, fx + fw, yv + 2), fill=PAPER)
    yi = y + fh + int(h * 0.022)
    for k, it in enumerate(["Formato do rosto", "Pele", "Mandíbula", "Proporções"]):
        ok = p > 0.2 + k * 0.18
        yy = yi + k * int(h * 0.052)
        d.rounded_rectangle((mx, yy, mx + lado, yy + int(h * 0.044)), radius=int(h * 0.006), fill=SURFACE)
        d.text((mx + int(w * 0.04), yy + int(h * 0.01)), it, font=fnt(h * 0.02, 500), fill=INK if ok else INK3)
        if ok:
            chip(d, mx + lado - int(w * 0.29), yy + int(h * 0.01), "APROVADO", h, fundo=OK_SOFT, cor=OK)
    yb = int(h * 0.925)
    d.rounded_rectangle((mx, yb, mx + lado, yb + int(h * 0.008)), radius=6, fill=SURFACE2)
    d.rounded_rectangle((mx, yb, mx + max(int(h * 0.008), int(lado * suave(p))), yb + int(h * 0.008)), radius=6, fill=ACCENT)
    d.text((mx, yb + int(h * 0.015)), f"{int(100 * suave(p))}%", font=fnt(h * 0.013, 400, True), fill=INK3)
    return t


def tela_protocolo(w, h, p):
    t = Image.new("RGB", (w, h), PAPER); d = ImageDraw.Draw(t)
    mx, y = topo(t, d, w, h, "Protocolo · Rafael", "Seu protocolo", "personalizado")
    cw = w - 2 * mx; gap = int(w * 0.03); lado = (cw - gap) // 2; alto = int(lado * 1.22)
    foto_palco(t, d, "R1", mx, y, lado, alto, int(h * 0.008), "ANTES", h)
    foto_palco(t, d, "R2", mx + lado + gap, y, lado, alto, int(h * 0.008), "POTENCIAL", h)
    itens = [("H", "Cabelo", "Curto texturizado, degradê baixo", "Hábito", 1),
             ("J", "Mandíbula", "Barba que desenha o contorno", "Hábito", 2),
             ("S", "Pele", "3 produtos, na ordem certa", "Produto", 1),
             ("EY", "Olheiras", "Dormir 7h30, celular fora da cama", "Hábito", 2)]
    yy0 = y + alto + int(h * 0.022)
    for k, (cod, tit, sub, tipo, dif) in enumerate(itens):
        a = suave((p - 0.1 - k * 0.16) / 0.14)
        if a <= 0:
            continue
        yy = yy0 + k * int(h * 0.088) + int((1 - a) * h * 0.015)
        card = Image.new("RGB", (cw, int(h * 0.078)), SURFACE); dc = ImageDraw.Draw(card)
        q = int(h * 0.04); qy = (card.height - q) // 2; qx = int(w * 0.03)
        dc.rounded_rectangle((qx, qy, qx + q, qy + q), radius=int(h * 0.006), fill=PAPER)
        fc = fnt(h * 0.016, 500, True); tw = dc.textlength(cod, font=fc)
        dc.text((qx + (q - tw) / 2, qy + q * 0.2), cod, font=fc, fill=ACCENT)
        xt = qx + q + int(w * 0.035)
        dc.text((xt, int(card.height * 0.14)), tit, font=fnt(h * 0.02, 500), fill=INK)
        dc.text((xt, int(card.height * 0.55)), sub, font=fnt(h * 0.0145, 400), fill=INK2)
        ft = fnt(h * 0.0115, 500, True); tt = tipo.upper(); tw2 = dc.textlength(tt, font=ft)
        dc.text((cw - int(w * 0.04) - tw2, int(card.height * 0.18)), tt, font=ft, fill=INK3)
        for i in range(3):
            x = cw - int(w * 0.04) - 3 * int(w * 0.035) + i * int(w * 0.035) + int(w * 0.007)
            y2 = int(card.height * 0.62)
            dc.rounded_rectangle((x, y2, x + int(w * 0.028), y2 + int(h * 0.005)), radius=2, fill=INK if i < dif else SURFACE3)
        fundo = t.crop((mx, yy, mx + cw, yy + card.height))
        colar_redondo(t, Image.blend(fundo, card, a), (mx, yy), int(h * 0.008))
    b = suave((p - 0.8) / 0.15)
    if b > 0:
        by = int(h * 0.92)
        d.text((mx, by), "PRAZO ESPERADO", font=fnt(h * 0.0125, 400, True), fill=mistura(INK3, b))
        d.text((mx + int(w * 0.45), by - int(h * 0.007)), "6 semanas", font=fnt(h * 0.024, 500), fill=mistura(INK, b))
    return t


def tela_app(w, h, p, cta=False):
    t = Image.new("RGB", (w, h), PAPER); d = ImageDraw.Draw(t)
    mx, y = topo(t, d, w, h, "Relatório facial", "Seu", "potencial")
    cw = w - 2 * mx; gap = int(w * 0.03); lado = (cw - gap) // 2; alto = int(lado * 1.4)
    foto_palco(t, d, "R1", mx, y, lado, alto, int(h * 0.008), "ANTES", h)
    foto_palco(t, d, "R2", mx + lado + gap, y, lado, alto, int(h * 0.008), "POTENCIAL", h)
    yt = y + alto + int(h * 0.025); tw_ = (cw - gap) // 2
    for i, (olho, val) in enumerate((("PRAZO ESPERADO", "6 semanas"), ("RECOMENDAÇÕES", "4 passos"))):
        x = mx + i * (tw_ + gap)
        d.rounded_rectangle((x, yt, x + tw_, yt + int(h * 0.1)), radius=int(h * 0.008), fill=SURFACE)
        d.text((x + int(w * 0.04), yt + int(h * 0.016)), olho, font=fnt(h * 0.0115, 400, True), fill=INK3)
        d.text((x + int(w * 0.04), yt + int(h * 0.05)), val, font=fnt(h * 0.024, 500), fill=INK)
    esc = 1 + (0.035 * np.sin(p * np.pi * 6) if cta else 0)
    bw, bh = int(cw * esc), int(h * 0.062 * esc)
    bx, by = (w - bw) // 2, int(h * 0.885) - bh // 2
    d.rounded_rectangle((bx, by, bx + bw, by + bh), radius=int(h * 0.007), fill=ACCENT)
    txt = "Fazer minha análise"; fb = fnt(h * 0.022 * esc, 500)
    d.text(((w - d.textlength(txt, font=fb)) / 2, by + bh * 0.24), txt, font=fb, fill=PAPER)
    return t


def tela_logo(w, h, p):
    t = Image.new("RGB", (w, h), PAPER); d = ImageDraw.Draw(t)
    a = suave(p / 0.35)
    lg = logo("escuro", int(w * 0.40 * (0.85 + 0.15 * a)))
    if a < 1:
        lg.putalpha(lg.getchannel("A").point(lambda v: int(v * a)))
    t.paste(lg, ((w - lg.width) // 2, int(h * 0.36) - lg.height // 2), lg)
    fb = fnt(h * 0.045, 500)
    d.text(((w - d.textlength(MARCA_NOME, font=fb)) / 2, int(h * 0.47)), MARCA_NOME, font=fb, fill=INK)
    fs = fnt(h * 0.016, 400, True)
    d.text(((w - d.textlength(MARCA_SITE.upper(), font=fs)) / 2, int(h * 0.535)), MARCA_SITE.upper(), font=fs, fill=INK3)
    return t


def tela_marca(p, final=False):
    """Tela cheia 1080x1920 (C77, C81). A legenda fica em y~1350: o conteúdo fica acima."""
    """Entrada animada: o logo sobe crescendo com leve 'quique', nome e site entram em sequência subindo,
    e tudo flutua devagar até o fim (nada fica parado)."""
    t = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(t)
    flut = 8 * np.sin(p * 2 * np.pi)                                   # flutuação contínua
    a = suave(p / 0.22)
    quique = 1 + 0.08 * np.sin(min(1.0, p / 0.32) * np.pi)             # passa um pouco do tamanho e volta
    lg = logo("escuro", int(320 * (0.6 + 0.4 * a) * quique))
    if a < 1:
        lg.putalpha(lg.getchannel("A").point(lambda v: int(v * a)))
    t.paste(lg, ((W - lg.width) // 2, int(560 + (1 - a) * 90 + flut) - lg.height // 2), lg)
    fb, fs = fnt(112, 500), fnt(40, 400, True)
    b1, b2 = suave((p - 0.10) / 0.18), suave((p - 0.18) / 0.18)
    d.text(((W - d.textlength(MARCA_NOME, font=fb)) / 2, 755 + (1 - b1) * 45 + flut * 0.6), MARCA_NOME, font=fb, fill=mistura(INK, b1))
    d.text(((W - d.textlength(MARCA_SITE.upper(), font=fs)) / 2, 905 + (1 - b2) * 35 + flut * 0.5), MARCA_SITE.upper(),
           font=fs, fill=mistura(INK3, b2))
    if final:
        b = suave((p - 0.3) / 0.2); b3 = suave((p - 0.38) / 0.2)
        if b > 0:
            ft = fnt(54, 500); l1, l2 = "Um protocolo feito", "pro seu rosto."
            d.text(((W - d.textlength(l1, font=ft)) / 2, 1010 + (1 - b) * 30), l1, font=ft, fill=mistura(INK, b))
            d.text(((W - d.textlength(l2, font=ft)) / 2, 1078 + (1 - b3) * 30), l2, font=ft, fill=mistura(EMPH, b3))
    return t


def conteudo(cfg, w, h, p):
    tp = cfg["tipo"]
    if tp == "analise":
        return tela_analise(w, h, p)
    if tp == "protocolo":
        return tela_protocolo(w, h, p)
    if tp == "app":
        return tela_app(w, h, p, cfg.get("cta", False))
    return tela_logo(w, h, p)
