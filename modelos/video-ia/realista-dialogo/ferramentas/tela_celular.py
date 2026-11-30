"""Vídeo-diálogo PS2 (receita do ia5): encaixa o app da marca (tela_app.py) na tela VERDE do celular, quadro a quadro, num segmento já montado.
Uso:  python <projeto>/ferramentas/tela_celular.py ENTRADA.mp4 SAIDA.mp4 [--tipo analise] [--p0 0 --p1 1]
      python <projeto>/ferramentas/tela_celular.py --previa IMAGEM.jpg SAIDA.jpg [--tipo analise]   (confere na imagem parada)
p0/p1 = progresso da animação do app no início/fim do segmento (para continuar de um plano para o outro).
Baseado no tela.py do ia3: acha a maior mancha verde, pega os 4 cantos, suaviza os cantos no tempo (o app não treme),
encaixa em perspectiva e tira o verde da borda e da mão (despill). Quadro sem tela verde (celular fora do quadro) fica igual.
O montar.py chama isto para os planos com "tela" no planos.json.
"""
import subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tela_app import conteudo  # noqa: E402

AREA_MIN = 0.002      # mancha verde menor que 0,2% do quadro = não é a tela


def achar_tela(img):
    a = np.asarray(img).astype(np.float32)
    verd = a[..., 1] - np.maximum(a[..., 0], a[..., 2])
    forte = verd > 60
    lab, n = ndimage.label(forte)
    if n == 0:
        return None
    tam = ndimage.sum(forte, lab, range(1, n + 1))
    maior = 1 + int(np.argmax(tam))
    if tam[maior - 1] < AREA_MIN * forte.size:
        return None
    comp = ndimage.binary_fill_holes(lab == maior)
    ys, xs = np.nonzero(comp)
    s, dd = xs + ys, xs - ys
    q = np.array([(xs[s.argmin()], ys[s.argmin()]), (xs[dd.argmax()], ys[dd.argmax()]),
                  (xs[s.argmax()], ys[s.argmax()]), (xs[dd.argmin()], ys[dd.argmin()])], np.float64)
    q = q.mean(0) + (q - q.mean(0)) * 1.06
    alfa = np.clip((verd - 15) / 50, 0, 1) * ndimage.binary_dilation(comp, iterations=6)
    m = Image.fromarray((alfa * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.0))
    return q, m, comp


def despill(img, regioes):
    a = np.asarray(img).astype(np.int16).copy()
    for x0, y0, x1, y1 in regioes:
        r = a[y0:y1, x0:x1]
        r[..., 1] = np.minimum(r[..., 1], np.maximum(r[..., 0], r[..., 2]) + 6)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def luz_da_tela(img, caixa, margem=0.08, f=0.9):
    x0, y0, x1, y1 = caixa
    mx, my = int(img.width * margem), int(img.height * margem)
    X0, Y0, X1, Y1 = max(0, x0 - mx), max(0, y0 - my), min(img.width, x1 + mx), min(img.height, y1 + my)
    a = np.asarray(img).astype(np.float32)
    r = a[Y0:Y1, X0:X1]
    g = np.minimum(r[..., 1], f * r[..., 0] + (1 - f) * r[..., 2]); sobra = r[..., 1] - g
    corr = np.stack([r[..., 0] + sobra * 0.5, g, r[..., 2] + sobra * 0.5], -1)
    m = Image.new("L", (X1 - X0, Y1 - Y0), 0)
    ImageDraw.Draw(m).rectangle((mx // 2, my // 2, X1 - X0 - mx // 2, Y1 - Y0 - my // 2), fill=255)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(max(1, min(mx, my) / 3)))).astype(np.float32)[..., None] / 255
    a[Y0:Y1, X0:X1] = r * (1 - m) + corr * m
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def coef_perspectiva(destino, w, h):
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    A, B = [], []
    for (X, Y), (x, y) in zip(destino, src):
        A += [[X, Y, 1, 0, 0, 0, -x * X, -x * Y], [0, 0, 0, X, Y, 1, -y * X, -y * Y]]
        B += [x, y]
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


def compor(fr, quad, masc, comp, cfg, p, cw, ch):
    ys, xs = np.nonzero(comp)
    fr = despill(fr, [(max(0, xs.min() - 45), max(0, ys.min() - 45), xs.max() + 45, ys.max() + 45)])
    fr = luz_da_tela(fr, (xs.min(), ys.min(), xs.max(), ys.max()))
    tela = Image.blend(conteudo(cfg, cw, ch, p), Image.new("RGB", (cw, ch), (255, 255, 255)), 0.03)
    camada = tela.transform(fr.size, Image.PERSPECTIVE, coef_perspectiva([tuple(x) for x in quad], cw, ch), Image.BICUBIC)
    fr.paste(camada, (0, 0), masc)
    return fr


def tamanho_tela(quads):
    Q = np.array([q for q in quads if q is not None])
    lw = np.median(np.hypot(*(Q[:, 1] - Q[:, 0]).T)); lh = np.median(np.hypot(*(Q[:, 3] - Q[:, 0]).T))
    return 900, int(900 * lh / lw)


def ler(caminho, w, h):
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(caminho), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    while True:
        buf = proc.stdout.read(w * h * 3)
        if len(buf) < w * h * 3:
            break
        yield Image.frombytes("RGB", (w, h), buf)
    proc.wait()


def main():
    a = sys.argv[1:]
    tipo = a[a.index("--tipo") + 1] if "--tipo" in a else "analise"
    p0 = float(a[a.index("--p0") + 1]) if "--p0" in a else 0.0
    p1 = float(a[a.index("--p1") + 1]) if "--p1" in a else 1.0
    cfg = {"tipo": tipo}
    if a[0] == "--previa":
        im = Image.open(a[1]).convert("RGB")
        r = achar_tela(im)
        if r is None:
            sys.exit("nenhuma tela verde encontrada")
        q, m, comp = r
        cw, ch = tamanho_tela([q])
        compor(im, q, m, comp, cfg, 0.8, cw, ch).save(a[2], quality=90); print(a[2]); return
    ent, sai = Path(a[0]), Path(a[1])
    w, h = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                                             "-of", "csv=p=0", str(ent)], text=True).strip().split(","))
    fps = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate",
                                   "-of", "csv=p=0", str(ent)], text=True).strip()
    achados = [achar_tela(fr) for fr in ler(ent, w, h)]
    n = len(achados)
    quads = [r[0] if r else None for r in achados]
    if not any(q is not None for q in quads):
        print("sem tela verde no segmento; nada a fazer"); return
    # suaviza os cantos no tempo (média móvel de 7 quadros, só entre quadros com tela)
    Q = [None] * n
    for i in range(n):
        viz = [quads[j] for j in range(max(0, i - 3), min(n, i + 4)) if quads[j] is not None]
        Q[i] = np.mean(viz, 0) if quads[i] is not None and viz else None
    cw, ch = tamanho_tela(quads)
    tmp = sai.with_name("_tela_tmp.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", fps, "-i", "-",
                           "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-r", fps, str(tmp)], stdin=subprocess.PIPE)
    for i, fr in enumerate(ler(ent, w, h)):
        if Q[i] is not None:
            _, masc, comp = achados[i]
            fr = compor(fr, Q[i], masc, comp, cfg, p0 + (p1 - p0) * i / max(1, n - 1), cw, ch)
        ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait()
    tmp.replace(sai)
    print(f"{sai.name}: app encaixado em {sum(q is not None for q in Q)}/{n} quadros")


if __name__ == "__main__":
    main()
