# MODELO (do ia3): ajuste TELAS (id da cena -> tipo de tela) e o desenho em tela_app.py para o produto do vídeo novo.
"""Telas do ia3: o app da marca dentro dos celulares de tela verde, e as telas da marca em tela cheia.
- Celular (C40, C42, C70, C71, C76): acha a tela verde (maior mancha), pega os 4 cantos e encaixa o app EM PERSPECTIVA,
  com despill na borda (sem contorno verde) e, onde houver, no brilho verde que a tela jogou no rosto ("despill" abaixo).
- Marca (C77, C81): fundo branco + logo + site da marca, sem imagem de base.
Zoom lento da cena inteira (cenas.json "zoom" da cena; padrão 1.0 -> 1.06).
Uso (dentro de ia3/):  python ferramentas/tela.py C40            -> render/seg/C40.mp4
                       python ferramentas/tela.py C40 --previa   -> revisao/tela_C40.jpg (início | meio | fim)
O montar.py chama ferramentas/tela_<id>.py; esses arquivos só repassam para cá.
"""
import json, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

BASE = Path(__file__).resolve().parent.parent
W, H, FPS = 1080, 1920, 30
sys.path.insert(0, str(BASE / "ferramentas"))
from tela_app import conteudo, tela_marca, suave  # noqa: E402

# o que cada tela mostra; despill = caixa (frações da imagem x0,y0,x1,y1) onde a tela verde tingiu o rosto
TELAS = {
    "C40": {"tipo": "analise", "despill": [(0.0, 0.03, 0.55, 0.62, 0.80), (0.0, 0.55, 0.62, 0.82, 1.0), (0.42, 0.42, 0.80, 0.66, 0.85)]},
    "C42": {"tipo": "protocolo"},
    "C70": {"tipo": "app"},
    "C71": {"tipo": "logo"},
    "C76": {"tipo": "app", "cta": True},
    "C77": {"tipo": "marca"},
    "C81": {"tipo": "marca", "final": True},
}


# ---------------------------------------------------------------- encaixe no celular
def achar_tela(img):
    a = np.asarray(img).astype(np.float32)
    verd = a[..., 1] - np.maximum(a[..., 0], a[..., 2])
    forte = verd > 60
    lab, n = ndimage.label(forte)
    maior = 1 + int(np.argmax(ndimage.sum(forte, lab, range(1, n + 1))))
    comp = ndimage.binary_fill_holes(lab == maior)
    ys, xs = np.nonzero(comp)
    s, dd = xs + ys, xs - ys
    q = np.array([(xs[s.argmin()], ys[s.argmin()]), (xs[dd.argmax()], ys[dd.argmax()]),
                  (xs[s.argmax()], ys[s.argmax()]), (xs[dd.argmin()], ys[dd.argmin()])], np.float64)
    q = q.mean(0) + (q - q.mean(0)) * 1.06          # cantos arredondados: abre um pouco (a máscara recorta)
    alfa = np.clip((verd - 15) / 50, 0, 1) * ndimage.binary_dilation(comp, iterations=6)
    m = Image.fromarray((alfa * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.0))
    return q, m, comp


def despill(img, regioes):
    a = np.asarray(img).astype(np.int16).copy()
    for x0, y0, x1, y1 in regioes:
        r = a[y0:y1, x0:x1]
        r[..., 1] = np.minimum(r[..., 1], np.maximum(r[..., 0], r[..., 2]) + 6)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


_MASCARAS = {}


def tirar_brilho(img, caixas):
    """Brilho verde que a tela jogou no rosto/cabelo/roupa. Caixa = (x0, y0, x1, y1, f) em frações da imagem:
    verde <= f x vermelho + (1-f) x azul; o verde que sobra volta como luz neutra (metade no vermelho, metade no azul).
    Cada caixa entra com borda suave."""
    a = np.asarray(img).astype(np.float32)
    out = a.copy()
    for fx0, fy0, fx1, fy1, f in caixas:
        g = np.minimum(a[..., 1], f * a[..., 0] + (1 - f) * a[..., 2])
        sobra = a[..., 1] - g
        corr = np.stack([a[..., 0] + sobra * 0.5, g, a[..., 2] + sobra * 0.5], -1)
        chave = (img.size, fx0, fy0, fx1, fy1)
        if chave not in _MASCARAS:
            m = Image.new("L", img.size, 0)
            ImageDraw.Draw(m).rectangle((fx0 * img.width, fy0 * img.height, fx1 * img.width, fy1 * img.height), fill=255)
            _MASCARAS[chave] = np.asarray(m.filter(ImageFilter.GaussianBlur(40))).astype(np.float32)[..., None] / 255
        m = _MASCARAS[chave]
        out = out * (1 - m) + corr * m
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))


def luz_da_tela(img, caixa, margem=0.08, f=0.9):
    """Tira o verde que a tela jogou na mão/dedos em volta do celular (verde <= f x vermelho; sobra vira luz neutra)."""
    x0, y0, x1, y1 = caixa
    mx, my = int(img.width * margem), int(img.height * margem)
    X0, Y0, X1, Y1 = max(0, x0 - mx), max(0, y0 - my), min(img.width, x1 + mx), min(img.height, y1 + my)
    a = np.asarray(img).astype(np.float32)
    r = a[Y0:Y1, X0:X1]
    g = np.minimum(r[..., 1], f * r[..., 0] + (1 - f) * r[..., 2]); sobra = r[..., 1] - g
    corr = np.stack([r[..., 0] + sobra * 0.5, g, r[..., 2] + sobra * 0.5], -1)
    m = Image.new("L", (X1 - X0, Y1 - Y0), 0)
    ImageDraw.Draw(m).rectangle((mx // 2, my // 2, X1 - X0 - mx // 2, Y1 - Y0 - my // 2), fill=255)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(min(mx, my) / 3))).astype(np.float32)[..., None] / 255
    a[Y0:Y1, X0:X1] = r * (1 - m) + corr * m
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def coef_perspectiva(destino, w, h):
    """Coeficientes do PIL (saída -> entrada) que levam o retângulo w x h para o quadrilátero 'destino'."""
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    A, B = [], []
    for (X, Y), (x, y) in zip(destino, src):
        A += [[X, Y, 1, 0, 0, 0, -x * X, -x * Y], [0, 0, 0, X, Y, 1, -y * X, -y * Y]]
        B += [x, y]
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


def main():
    cid = sys.argv[1].upper()
    previa = "--previa" in sys.argv
    cfg = TELAS[cid]
    cena = next(c for c in json.loads((BASE / "cenas.json").read_text(encoding="utf-8"))["cenas"] if c["id"] == cid)
    n = round(cena["fim"] * FPS) - round(cena["inicio"] * FPS)      # igual ao montar.py (linha_tempo)

    clipe = BASE / "saida" / "cenas" / f"{cid}_t1.mp4"
    if cfg["tipo"] == "marca":
        quadros = lambda: (tela_marca(i / max(1, n - 1), cfg.get("final", False)) for i in range(n))
    elif cena.get("anima") and clipe.exists():
        quadros = lambda: quadros_video(cid, cfg, n)
    else:
        quadros = lambda: quadros_imagem(cid, cfg, cena, n)

    if previa:
        (BASE / "revisao").mkdir(exist_ok=True)
        alvo = {0: None, n // 2: None, n - 1: None}
        for i, q in enumerate(quadros()):
            if i in alvo:
                alvo[i] = q
        f = Image.new("RGB", (W * 3 // 2, H // 2), "white")
        for k, im in enumerate(alvo.values()):
            f.paste(im.resize((W // 2, H // 2), Image.LANCZOS), (k * W // 2, 0))
        f.save(BASE / "revisao" / f"tela_{cid}.jpg", quality=88)
        print(f"revisao/tela_{cid}.jpg"); return

    destino = BASE / "render" / "seg" / f"{cid}.mp4"; destino.parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p", str(destino)],
                          stdin=subprocess.PIPE)
    k = 0
    for q in quadros():
        if k < n:
            ff.stdin.write(q.tobytes()); k += 1
    ultimo = q
    while k < n:                                   # clipe curto: segura o último quadro
        ff.stdin.write(ultimo.tobytes()); k += 1
    ff.stdin.close(); ff.wait()
    print(destino.name, n, "quadros")


def quadros_imagem(cid, cfg, cena, n):
    """Imagem parada com zoom lento + o app animado na tela (modo antigo, sem clipe do Colab)."""
    base = Image.open(BASE / "imagens" / f"{cid}.jpg").convert("RGB")
    q, masc, comp = achar_tela(base)
    ys, xs = np.nonzero(comp)
    folga = 45
    base = despill(base, [(max(0, xs.min() - folga), max(0, ys.min() - folga), xs.max() + folga, ys.max() + folga)])
    base = luz_da_tela(base, (xs.min(), ys.min(), xs.max(), ys.max()))
    if cfg.get("despill"):
        base = tirar_brilho(base, cfg["despill"])
    lw = np.hypot(*(q[1] - q[0])); lh = np.hypot(*(q[3] - q[0]))
    cw = 900; ch = int(cw * lh / lw)
    coef = coef_perspectiva([tuple(p) for p in q], cw, ch)
    zm = cena.get("zoom", {"z": [1.0, 1.06], "cy": [0.5, 0.5]})
    (z0, z1), (c0, c1) = zm["z"], zm["cy"]
    esc = W / base.width; bw, bh = W, round(base.height * esc)
    for i in range(n):
        p = i / max(1, n - 1)
        tela = Image.blend(conteudo(cfg, cw, ch, p), Image.new("RGB", (cw, ch), (255, 255, 255)), 0.03)
        camada = tela.transform(base.size, Image.PERSPECTIVE, coef, Image.BICUBIC)
        comp_ = base.copy(); comp_.paste(camada, (0, 0), masc)
        comp_ = comp_.resize((bw, bh), Image.LANCZOS)
        ps = suave(p); z = z0 + (z1 - z0) * ps; cy = c0 + (c1 - c0) * ps
        cwz, chz = W / z, H / z
        left = (bw - cwz) / 2; top = min(max(0, bh * cy - chz / 2), bh - chz)
        yield comp_.crop((round(left), round(top), round(left + cwz), round(top + chz))).resize((W, H), Image.LANCZOS)


def ler_quadros(caminho):
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(caminho), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                            stdout=subprocess.PIPE)
    tam = W * H * 3
    while True:
        buf = proc.stdout.read(tam)
        if len(buf) < tam:
            break
        yield Image.frombytes("RGB", (W, H), buf)
    proc.wait()


def quadros_video(cid, cfg, n):
    """Cena ANIMADA pelo Colab (tela verde): a tela é achada em cada quadro, os cantos são suavizados no tempo
    (o app não treme) e o app é encaixado em perspectiva acompanhando o movimento."""
    import montar
    tl, _ = montar.linha_tempo()
    c = next(x for x in tl if x["id"] == cid)
    esc = json.loads((BASE / "escolhas.json").read_text(encoding="utf-8")); esc.setdefault(cid, 1)
    montar.SEG.mkdir(parents=True, exist_ok=True)
    montar.seg_clipe(c, esc)                                  # mesmo ajuste de tempo/fps/escala das outras cenas
    base_mp4 = montar.SEG / f"_base_{cid}.mp4"
    (montar.SEG / f"{cid}.mp4").replace(base_mp4)
    # passo 1: cantos de cada quadro
    quads, ultimo = [], None
    for fr in ler_quadros(base_mp4):
        try:
            q, _, _ = achar_tela(fr); ultimo = q
        except Exception:
            q = ultimo
        quads.append(q)
    quads = [q if q is not None else next(x for x in quads if x is not None) for q in quads]
    Q = np.array(quads)                                       # (quadros, 4, 2)
    k = 3                                                     # média móvel de 7 quadros
    P = np.pad(Q, ((k, k), (0, 0), (0, 0)), mode="edge")
    Qs = np.stack([P[i:i + 2 * k + 1].mean(0) for i in range(len(Q))])
    lw = np.median(np.hypot(*(Qs[:, 1] - Qs[:, 0]).T)); lh = np.median(np.hypot(*(Qs[:, 3] - Qs[:, 0]).T))
    cw = 900; ch = int(cw * lh / lw)
    # passo 2: compõe
    for i, fr in enumerate(ler_quadros(base_mp4)):
        p = i / max(1, n - 1)
        try:
            _, masc, comp = achar_tela(fr)
            ys, xs = np.nonzero(comp)
            fr = despill(fr, [(max(0, xs.min() - 45), max(0, ys.min() - 45), xs.max() + 45, ys.max() + 45)])
            fr = luz_da_tela(fr, (xs.min(), ys.min(), xs.max(), ys.max()))
        except Exception:
            masc = Image.new("L", fr.size, 0)
        if cfg.get("despill"):
            fr = tirar_brilho(fr, cfg["despill"])
        tela = Image.blend(conteudo(cfg, cw, ch, p), Image.new("RGB", (cw, ch), (255, 255, 255)), 0.03)
        camada = tela.transform(fr.size, Image.PERSPECTIVE, coef_perspectiva([tuple(x) for x in Qs[i]], cw, ch), Image.BICUBIC)
        fr.paste(camada, (0, 0), masc)
        yield fr
    base_mp4.unlink()


if __name__ == "__main__":
    main()
