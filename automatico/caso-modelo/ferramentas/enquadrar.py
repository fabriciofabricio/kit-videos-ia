"""Recorta e enquadra o par de fotos (com e sem barba) de uma variante no padrão do modelo Qoves.

Uso: python ferramentas/enquadrar.py <variante>
Lê variantes/<v>/fotos.json e grava variantes/<v>/media/pessoa_com.png e pessoa_sem.png
(1000x1255, fundo transparente, proporção do cartão 478x600).

Enquadramento: topo do cabelo a 13% da altura do cartão, fim da barba a 78% (rosto = 65%), centrado em x.
As duas fotos recebem o MESMO recorte, para que só a barba mude entre elas.

fotos.json:
  "com", "sem"            caminhos das fotos (relativos à raiz do projeto)
  "centro_x"              centro do rosto (px, na foto "sem")
  "fim_barba_y"           fim da barba (px, na foto "sem"); o topo do cabelo é medido sozinho na máscara
  "alinhar"               true quando as fotos têm tamanho/enquadramento diferentes: alinha a "com" sobre a "sem"
                          (ECC: escala, rotação e deslocamento) na região que não muda com a barba
  "olhos_com", "olhos_sem"   [[x,y],[x,y]] cantos/pupilas dos olhos nas duas fotos (chute inicial do alinhamento)
  "regiao_alinhamento"    [x0,y0,x1,y1] na foto "sem": cabelo + testa + olhos
  "script"                (alternativa) caminho de um script próprio, para fotos que precisam de limpeza especial
"""
import json
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image
from rembg import new_session, remove

from projeto import RAIZ, var_dir

ASP = 478 / 600
SAIDA = (1000, round(1000 / ASP))

var = sys.argv[1]
V = var_dir(var)
F = json.loads((V / "fotos.json").read_text(encoding="utf-8"))
if "script" in F:
    sys.exit(subprocess.run([sys.executable, str(RAIZ / F["script"])], cwd=RAIZ).returncode)

sess = new_session("isnet-general-use")
sem = np.asarray(Image.open(RAIZ / F["sem"]).convert("RGB"))
com = np.asarray(Image.open(RAIZ / F["com"]).convert("RGB"))
H, W = sem.shape[:2]

if F.get("alinhar"):
    (c1, c2), (s1, s2) = F["olhos_com"], F["olhos_sem"]
    s0 = (s2[0] - s1[0]) / (c2[0] - c1[0])
    A = np.array([[s0, 0, s1[0] - c1[0] * s0], [0, s0, s1[1] - c1[1] * s0]], np.float32)
    com0 = cv2.warpAffine(com, A, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    k = 0.5
    cinza = lambda im: cv2.cvtColor(cv2.resize(im, None, fx=k, fy=k), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    g_sem, g_com = cinza(sem), cinza(com0)
    x0, y0, x1, y1 = F["regiao_alinhamento"]
    mask = np.zeros_like(g_sem, np.uint8)
    mask[int(y0 * k):int(y1 * k), int(x0 * k):int(x1 * k)] = 255
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6)
    cc, Wk = cv2.findTransformECC(g_sem, g_com, np.eye(2, 3, dtype=np.float32), cv2.MOTION_AFFINE, crit, mask, 5)
    print("alinhamento ECC: correlação", round(cc, 4), "(perto de 1 = bem alinhado)")
    if cc < 0.9:
        print("ATENÇÃO: alinhamento fraco; confira olhos_com/olhos_sem e regiao_alinhamento")
    Wf = Wk.copy(); Wf[:, 2] /= k
    com = cv2.warpAffine(com0, Wf, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
elif com.shape != sem.shape:
    sys.exit("as fotos têm tamanhos diferentes: use \"alinhar\": true no fotos.json")


def mascara(rgb):
    return np.asarray(remove(Image.fromarray(rgb), session=sess, post_process_mask=True))[..., 3]


a_com, a_sem = mascara(com), mascara(sem)
topo = int(np.where((a_com > 128).sum(1) > 8)[0][0])
barba, cx = F["fim_barba_y"], F["centro_x"]
h = (barba - topo) / 0.65
w = h * ASP
caixa = tuple(int(round(v)) for v in (cx - w / 2, topo - 0.13 * h, cx + w / 2, topo - 0.13 * h + h))
print("topo do cabelo", topo, "| fim da barba", barba, "| recorte", caixa)
for rgb, a, nome in ((com, a_com, "pessoa_com.png"), (sem, a_sem, "pessoa_sem.png")):
    rgba = Image.fromarray(np.dstack([rgb, a]).astype(np.uint8), "RGBA").crop(caixa).resize(SAIDA, Image.LANCZOS)
    (V / "media").mkdir(exist_ok=True)
    rgba.save(V / "media" / nome)
    print(V / "media" / nome, rgba.size)
