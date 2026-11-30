"""Troca imagens do vídeo pelas imagens que o usuário colocou na pasta trocas/.

Uso: python ferramentas/trocar.py <variante>

Fontes (a da variante tem prioridade):
  trocas/<nome>.jpg|png|webp              vale para todas as variantes
  variantes/<v>/trocas/<nome>.jpg|...      só para esta variante
<nome> é o nome da imagem que vai ser trocada (veja trocas/MAPA.jpg), ex. est_com1.jpg troca media/est_com1.png.

Saída: variantes/<v>/media_trocas/<nome>.png, apagada e refeita a cada execução (tirou a foto da pasta,
a imagem original volta). O montar.py copia essa pasta por cima de todas as outras mídias.

Como cada imagem é preparada (trocas/trocas.json, opcional, por nome):
  "tipo":  "rosto"   o rosto da foto nova fica no mesmo lugar e tamanho do rosto da imagem original
           "inteiro" a foto nova preenche o quadro, cortando as sobras do centro
           (padrão: "rosto" se acha rosto na imagem original, senão "inteiro")
  "fundo": "transparente" recorta o fundo (rembg)   |   "manter" deixa o fundo da foto
           (padrão: igual à imagem original)
  "rosto": [x, y, largura, altura] em fração da foto nova, se a detecção automática errar o rosto
  "zoom":  ajuste fino do tamanho do rosto (1.0 = igual ao original; 1.1 = 10% maior)
  "descricao": onde a imagem aparece no vídeo (vai para o MAPA)
"""
import json
import shutil
import sys

import cv2
import numpy as np
from PIL import Image, ImageOps

from projeto import COMUM, RAIZ, var_dir

EXT = (".jpg", ".jpeg", ".png", ".webp")
CASCATA = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
_sessao = None


def fontes(var):
    """{nome: caminho} das fotos novas; a pasta da variante vence a do projeto."""
    achadas = {}
    for pasta in (RAIZ / "trocas", var_dir(var) / "trocas"):
        if pasta.is_dir():
            for f in sorted(pasta.iterdir()):
                if f.suffix.lower() in EXT and f.stem.upper() != "MAPA":
                    achadas[f.stem] = f
    return achadas


def config_trocas():
    p = RAIZ / "trocas" / "trocas.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def original(var, nome):
    for p in (var_dir(var) / "media" / f"{nome}.png", COMUM / "media" / f"{nome}.png"):
        if p.exists():
            return p
    return None


def rosto(rgb):
    """Maior rosto de frente [x, y, w, h] em px, ou None."""
    h, w = rgb.shape[:2]
    k = min(1.0, 1000 / max(h, w))
    peq = cv2.resize(rgb, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else rgb
    cinza = cv2.equalizeHist(cv2.cvtColor(peq, cv2.COLOR_RGB2GRAY))
    lado = max(24, int(min(peq.shape[:2]) * 0.12))
    achados = CASCATA.detectMultiScale(cinza, 1.08, 5, minSize=(lado, lado))
    if len(achados) == 0:
        return None
    x, y, fw, fh = max(achados, key=lambda r: r[2] * r[3])
    return np.array([x, y, fw, fh], float) / k


def sem_fundo(rgb):
    global _sessao
    from rembg import new_session, remove
    if _sessao is None:
        _sessao = new_session("isnet-general-use")
    return np.asarray(remove(Image.fromarray(rgb), session=_sessao, post_process_mask=True))[..., 3]


def prepara(nome, foto, base, regra):
    ref = Image.open(base)
    W, H = ref.size
    transp_ref = ref.mode == "RGBA" and ref.getchannel("A").getextrema()[0] < 255
    ref_rgb = np.asarray(Image.alpha_composite(Image.new("RGBA", ref.size, (128, 128, 128, 255)), ref.convert("RGBA")).convert("RGB"))

    novo = np.asarray(ImageOps.exif_transpose(Image.open(foto)).convert("RGB"))
    fundo = regra.get("fundo", "transparente" if transp_ref else "manter")
    alfa = sem_fundo(novo) if fundo == "transparente" else np.full(novo.shape[:2], 255, np.uint8)

    tipo = regra.get("tipo")
    r_ref = rosto(ref_rgb) if tipo in (None, "rosto") else None
    if tipo is None:
        tipo = "rosto" if r_ref is not None else "inteiro"
    r_novo = None
    if tipo == "rosto":
        if "rosto" in regra:
            fx, fy, fw, fh = regra["rosto"]
            r_novo = np.array([fx * novo.shape[1], fy * novo.shape[0], fw * novo.shape[1], fh * novo.shape[0]])
        else:
            r_novo = rosto(novo)
        if r_ref is None or r_novo is None:
            falta = "na imagem original" if r_ref is None else "na foto nova"
            print(f"  {nome}: AVISO, não achei o rosto {falta}; usando \"inteiro\" "
                  f"(se ficar ruim, informe \"rosto\" no trocas.json)")
            tipo = "inteiro"

    nh, nw = novo.shape[:2]
    if tipo == "rosto":
        s = r_ref[3] / r_novo[3] * float(regra.get("zoom", 1.0))
        c_ref = r_ref[:2] + r_ref[2:] / 2
        c_novo = r_novo[:2] + r_novo[2:] / 2
        tx, ty = c_ref[0] - s * c_novo[0], c_ref[1] - s * c_novo[1]
        if fundo == "manter":
            # com fundo, a foto precisa cobrir o quadro todo: aumenta o mínimo necessário e encosta nas bordas
            cobre = max(W / nw, H / nh)
            if s < cobre:
                print(f"  {nome}: AVISO, a foto tem pouca margem; o rosto ficou {cobre / s - 1:.0%} maior "
                      f"para cobrir o quadro (uma foto mais aberta resolve)")
                tx = c_ref[0] - cobre * c_novo[0]
                ty = c_ref[1] - cobre * c_novo[1]
                s = cobre
            tx = min(0, max(W - s * nw, tx))
            ty = min(0, max(H - s * nh, ty))
        M = np.array([[s, 0, tx], [0, s, ty]], np.float32)
    else:
        s = max(W / nw, H / nh)
        M = np.array([[s, 0, (W - s * nw) / 2], [0, s, (H - s * nh) / 2]], np.float32)

    interp = cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC
    rgb = cv2.warpAffine(novo, M, (W, H), flags=interp, borderMode=cv2.BORDER_REPLICATE)
    a = cv2.warpAffine(alfa, M, (W, H), flags=interp, borderMode=cv2.BORDER_CONSTANT,
                       borderValue=0 if fundo == "transparente" else 255)
    if fundo == "transparente":
        return Image.fromarray(np.dstack([rgb, a]).astype(np.uint8), "RGBA"), tipo, fundo
    return Image.fromarray(rgb), tipo, fundo


def main(var):
    saida = var_dir(var) / "media_trocas"
    if saida.exists():
        shutil.rmtree(saida)
    achadas = fontes(var)
    if not achadas:
        print("nenhuma troca de imagem")
        return
    regras = config_trocas()
    saida.mkdir()
    erros = []
    for nome, foto in achadas.items():
        base = original(var, nome)
        if base is None:
            erros.append(f"{foto.name}: não existe imagem '{nome}' no vídeo (veja os nomes em trocas/MAPA.jpg)")
            continue
        img, tipo, fundo = prepara(nome, foto, base, regras.get(nome, {}))
        img.save(saida / f"{nome}.png")
        print(f"  {nome}: {foto.relative_to(RAIZ)} -> media_trocas/{nome}.png ({tipo}, fundo {fundo}, {img.size[0]}x{img.size[1]})")
    if erros:
        sys.exit("ERRO:\n  " + "\n  ".join(erros))


if __name__ == "__main__":
    main(sys.argv[1])
