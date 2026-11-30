"""Variações da mesma pessoa (formato de rosto, penteado, barba...): guia de prompts, alinhamento e morph.

Uso:
  python ferramentas/variacoes.py guia [variante]       escreve GUIA.md e prompts/*.txt a partir do variacoes.json
  python ferramentas/variacoes.py grade [variante]      modo grade: monta a grade (a base repetida, um quadro por
        variação) e o prompt único, para gerar todas as variações numa imagem só -> variacoes/grade/
  python ferramentas/variacoes.py separar [variante] [resultado.png]   modo grade: corta a grade gerada, alinha cada
        quadro, devolve a nitidez da base e aplica a "intensidade" -> variacoes/<nome>.png (antigas: individuais/)
  python ferramentas/variacoes.py alinhar <variante>    alinha as imagens geradas à foto base
        -> variantes/<v>/media/var_<nome>.png  +  CONFERENCIA.jpg (para olhar)
  python ferramentas/variacoes.py morph <variante> [quadros]   transição entre variações seguidas (padrão 12 quadros)
        -> variantes/<v>/media/morph/<a>__<b>_<i>.png   (i = 1..quadros-1)
  python ferramentas/variacoes.py lote [variante] [--takes N] [--so a,b] [--refazer] [--conta X] [--esperar] [--so-json]
        modo AUTOMÁTICO: escreve variacoes/lote-gemini.json (uma conversa nova por imagem, sempre com a foto base,
        os mesmos prompts do guia) e gera tudo no chat do Gemini pelo ../gemini/gemini.py (contas cadastradas,
        troca de conta no limite). Padrão: 2 takes por variação (<nome>.png e <nome>_t2.png). Pula as que já existem.
        Com "base_preparo" no json e sem base.*, gera só a base (ex. cabelo preso) e para, para conferir.
  python ferramentas/variacoes.py takes [variante]      compara os takes de cada variação, alinhados à base
        -> variacoes/TAKES.jpg
  python ferramentas/variacoes.py escolher [variante] <nome>:<take> ...   fica com o take escolhido como <nome>.png
        (ex. quadrado:2); os outros takes vão para variacoes/individuais/

Pasta: variantes/<v>/variacoes/ se existir, senão variacoes/ (na raiz do projeto). Dentro dela:
  variacoes.json    o que muda e a lista de variações (escrito pelo Claude a partir do short)
  base.jpg|png      a foto base da pessoa (o usuário coloca)
  <nome>.jpg|png    uma imagem gerada no chat por variação, com o nome da variação (o usuário coloca)
  GUIA.md, prompts/ gerados pelo comando guia

variacoes.json:
{
  "atributo": "formato do rosto",                    pt, para o guia
  "mudar": "the face shape (jawline, chin, cheekbones and forehead width)",   en, o que o prompt manda mudar
  "manter": ["hair, hairline and hairstyle", "facial hair"],   en, o que mais o prompt manda manter
  "base": "foto de frente, cabelo preso para trás, testa e mandíbula à mostra...",   pt, como deve ser a base
  "quadro": {"largura": 1000, "altura": 1255, "rosto_y": 0.47, "rosto_altura": 0.42, "fundo": "transparente"},
  "variacoes": [
    {"nome": "oval", "titulo": "Rosto oval", "alvo": "an oval face shape: ...", "momento": "\\"oval\\" em 12,3 s"},
    ...
  ]
}
"quadro": tamanho da imagem final e onde fica o rosto (centro e altura da caixa do rosto, em fração da altura).
"fundo": "transparente" recorta o fundo (rembg) | "manter".
"sequencia": opcional, a ordem em que as imagens aparecem no vídeo, para o morph (ex. ["base", "oval", "quadrado"]);
             sem ela, segue a ordem de "variacoes". A base vira var_base.png e pode entrar na sequência.
Uma variação pode ter "manter_extra": [...] e "nao_mudar": "..." para casos especiais.
Modo automático: "base_preparo": {"de": "base_cabelo_solto.jpg", "prompt": "..."} (opcional) gera a base a partir
dessa foto; "modelo_gemini": "" (opcional) nome do modelo no Gemini (ver gemini.py modelos NOME).

Dois modos (o usuário escolhe): UMA POR UMA (guia -> usuário gera cada imagem -> alinhar -> morph; maior qualidade)
ou GRADE, todas numa imagem (grade -> usuário gera uma imagem -> separar -> alinhar -> morph). Campos do modo grade:
"grade": {"colunas": 3, "proporcao": [3, 2]}   tela 3:2 com quadros quadrados (1536x1024 do ChatGPT, 3:2 do Gemini);
                   sem faixas sobrando, senão a IA reenquadra os quadros
em cada variação, "rotulo" (nome em inglês) e "contraste" (frase em inglês com {nome} das variações parecidas,
ex. "Compared with {quadrado}, the jaw has no corners at all"): a IA tende a fazer quadros parecidos
"intensidade": 3   (no json, ou por variação) multiplica a mudança que a IA fez no contorno (fluxo óptico), com os
                   traços protegidos: na grade a IA muda pouco; 3 deixa os formatos distintos e naturais, 4 já é
                   caricato. Só para mudança de forma (formato do rosto, gordura); barba e cabelo: 1.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from projeto import RAIZ, var_dir

EXT = (".jpg", ".jpeg", ".png", ".webp")
CASCATA = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
_sessao = None

MANTER_SEMPRE = [
    "the same person: identity, age, skin tone and skin texture, eyes, eyebrows, nose, lips and ears",
    "the same head position, angle and size in the frame: front-facing, looking straight at the camera",
    "the same neutral expression, mouth closed",
    "the same lighting, colors, white balance, focus and background",
    "the same clothing",
    "the same image size, aspect ratio and crop",
]


def pasta(var=None):
    if var:
        p = var_dir(var) / "variacoes"
        if p.is_dir():
            return p
    return RAIZ / "variacoes"


def conf(p):
    arq = p / "variacoes.json"
    if not arq.exists():
        sys.exit(f"falta {arq}")
    return json.loads(arq.read_text(encoding="utf-8"))


def prompt(c, v):
    extras = [m if m.lower().startswith("the same") else "the same " + m
              for m in c.get("manter", []) + v.get("manter_extra", [])]
    manter = MANTER_SEMPRE + extras
    linhas = [
        "Edit the attached photo. This is a precise, photorealistic edit of a real photo, not a new image.",
        "",
        f"CHANGE ONLY {c['mudar']}, so that the person has {v['alvo']}",
        "Make this change clearly visible at a glance: the result will be shown side by side with the original "
        "photo to compare them.",
        "",
        "KEEP EXACTLY THE SAME:",
        *[f"- {m}" for m in manter],
        "",
        "Do not change anything else. Do not add or remove accessories, makeup, tattoos or text. "
        "Do not beautify, slim, smooth the skin or change the age.",
    ]
    if v.get("nao_mudar"):
        linhas.append(v["nao_mudar"])
    linhas.append("The result must look like an unedited real photo of the same person, taken in the same session.")
    return "\n".join(linhas)


# ------------------------------------------------------------------ guia
def guia(var=None):
    p = pasta(var)
    c = conf(p)
    (p / "prompts").mkdir(exist_ok=True)
    md = [
        f"# Imagens para o vídeo: {c['atributo']}",
        "",
        "Você vai gerar no chat do **Gemini** uma imagem por variação, todas a partir da **mesma foto base**.",
        "",
        "## 1. Foto base",
        f"Salve como `base.jpg` (ou `.png`) nesta pasta: `{p}`",
        "",
        c["base"],
        "",
        "## 2. Como gerar (vale para todas)",
        "1. Abra uma **conversa nova** no Gemini para cada imagem.",
        "2. Anexe a **foto base** (sempre a original, nunca uma imagem já editada).",
        "3. Cole o prompt da variação e envie.",
        "4. Gere 2 vezes e fique com a que: parece a mesma pessoa; deixa a mudança bem visível; não mexeu na pose, na luz nem no fundo.",
        "5. Baixe em tamanho máximo e salve nesta pasta com o nome indicado.",
        "",
        "Se a imagem vier com a estrelinha do Gemini no canto, tudo bem: o recorte do vídeo pega só a pessoa. "
        "Por isso a foto base precisa ter margem em volta da pessoa.",
        "",
        f"Os prompts também estão, um por arquivo, em `{p / 'prompts'}`.",
        "",
        "## 3. Variações",
    ]
    for i, v in enumerate(c["variacoes"], 1):
        txt = prompt(c, v)
        (p / "prompts" / f"{i:02d}_{v['nome']}.txt").write_text(txt, encoding="utf-8")
        md += [
            f"### {i}. {v['titulo']}  ->  salve como `{v['nome']}.png`",
            *( [f"Entra no vídeo em: {v['momento']}"] if v.get("momento") else [] ),
            "",
            "```",
            txt,
            "```",
            "",
        ]
    md += [
        "## 4. Se uma imagem sair errada",
        "- **Virou outra pessoa, mudou a pose ou o fundo:** gere de novo numa conversa nova, a partir da foto base.",
        "- **A mudança ficou fraca:** na mesma conversa, peça: `Keep this image exactly the same, but make the change "
        "stronger and more obvious: <o que falta>.`",
        "- **Mudou outra coisa junto** (cabelo, barba, roupa): na mesma conversa, peça: `Keep this image exactly the same, "
        "but restore the <o que mudou> exactly as in the original photo.`",
        "",
        "Quando todas estiverem na pasta, avise o Claude.",
    ]
    (p / "GUIA.md").write_text("\n".join(md), encoding="utf-8")
    print(f"{p / 'GUIA.md'}  ({len(c['variacoes'])} prompts em {p / 'prompts'})")


# ------------------------------------------------------------------ grade
def layout(n, c):
    g = c.get("grade", {})
    if "colunas" in g:
        cols = g["colunas"]
    else:
        cols = 2 if n <= 4 else 3
    return cols, -(-n // cols)


def posicao(i, cols, rows):
    r, k = divmod(i, cols)
    linha = {1: [""], 2: ["top row", "bottom row"], 3: ["top row", "middle row", "bottom row"]}.get(
        rows, [f"row {j + 1}" for j in range(rows)])[r]
    coluna = {2: ["left", "right"], 3: ["left", "center", "right"]}.get(cols, [f"column {j + 1}" for j in range(cols)])[k]
    return f"{linha}, {coluna}".strip(", ")


def prompt_grade(c, cols, rows, n, formato="square"):
    """Grade de cópias da base + a foto original. No estilo do prompt individual (que dá resultado natural), com
    "contraste" opcional em cada variação: {nome} vira "cell N (RÓTULO)", para separar os pares parecidos."""
    extras = [m if m.lower().startswith("the same") else "the same " + m for m in c.get("manter", [])]
    manter = [m for m in MANTER_SEMPRE if "image size" not in m] + extras + [
        "the same position, size and crop of the person inside the cell"]
    total = cols * rows
    ref = {v["nome"]: f"cell {i + 1} ({v.get('rotulo', v['nome']).upper()})" for i, v in enumerate(c["variacoes"])}
    linhas = [
        f"Image 1 is a grid of {total} identical copies of the same real photo ({cols} columns x {rows} rows), "
        "separated by black lines. Image 2 is the original photo, only as a reference for the person's identity "
        "and fine details.",
        "",
        f"Edit Image 1: make {n} separate, precise, photorealistic edits, one per cell, each one starting from that "
        "cell's photo. Treat each cell as if it were a separate edit of the original photo: each cell must look "
        "exactly as natural and realistic as a single careful edit of the photo. This is an edit of a real photo, "
        "not a new image.",
        "",
        f"OUTPUT: one single image with exactly the same grid as Image 1: the same {formato} format, the same cells "
        "in the same positions, the same black lines and black borders. Do not add text, numbers, labels or frames. "
        "Use the highest resolution available.",
        "",
        f"In each cell, CHANGE ONLY {c['mudar']}, in a natural, realistic way: the way a real person with that "
        "face shape looks. No caricature: no exaggerated, pointed or swollen chin, no distorted jaw. The change "
        "must still be clearly visible at a glance, because the cells will be compared side by side, and each cell "
        "must be clearly different from the others, especially where noted:",
    ]
    for i, v in enumerate(c["variacoes"]):
        txt = v["alvo"]
        if v.get("contraste"):
            txt += " " + v["contraste"].format(**ref)
        linhas.append(f"- Cell {i + 1} ({posicao(i, cols, rows)}), {v.get('rotulo', v['nome']).upper()}: {txt}")
    for i in range(n, total):
        linhas.append(f"- Cell {i + 1} ({posicao(i, cols, rows)}): leave this cell exactly as it is, unchanged.")
    linhas += [
        "",
        "In EVERY cell, KEEP EXACTLY THE SAME as the original photo:",
        *[f"- {m}" for m in manter],
        "",
        "Do not change anything else. Do not add or remove accessories, makeup, tattoos or text. "
        "Do not beautify, slim, smooth the skin or change the age. Do not mix the cells: each cell shows only "
        "its own change. Every cell must look like an unedited real photo of the same person, taken in the same "
        "session.",
    ]
    return "\n".join(linhas)


def grade(var=None):
    """Modo grade: 1_grade_base.jpg (a base repetida, um quadro por variação, linhas pretas, sem faixas sobrando: a
    foto é cortada na proporção do quadro, senão a IA reenquadra) + 2_foto_original + PROMPT.txt + grade.json."""
    p = pasta(var)
    c = conf(p)
    fb = acha(p, "base")
    if not fb:
        sys.exit(f"falta a foto base (base.jpg) em {p}")
    base = le(fb)
    H, W = base.shape[:2]
    n = len(c["variacoes"])
    cols, rows = layout(n, c)
    lado = c.get("grade", {}).get("lado", 3072)
    pw, ph = c.get("grade", {}).get("proporcao", [1, 1])   # [3, 2]: 1536x1024 do ChatGPT, 3:2 do Gemini
    TW, TH = lado, round(lado * ph / pw)
    gap = round(lado * 0.012)
    cw = (TW - (cols + 1) * gap) // cols
    ch = (TH - (rows + 1) * gap) // rows
    # recorte da base na proporção do quadro, centrado no rosto
    rb = rosto(base)
    centro = rb[0] + rb[2] / 2 if rb is not None else W / 2
    if W / H > cw / ch:
        rw, rh = round(H * cw / ch), H
        rx, ry = int(min(max(0, centro - rw / 2), W - rw)), 0
    else:
        rw, rh = W, round(W * ch / cw)
        ry = int(min(max(0, (rb[1] + rb[3] / 2 if rb is not None else H / 2) - rh / 2), H - rh))
        rx = 0
    tela = Image.new("RGB", (TW, TH), "black")
    quadros = []
    for i in range(cols * rows):
        r, k = divmod(i, cols)
        x, y = gap + k * (cw + gap), gap + r * (ch + gap)
        nome = c["variacoes"][i]["nome"] if i < n else f"controle{i - n + 1}"
        tela.paste(Image.fromarray(base[ry:ry + rh, rx:rx + rw]).resize((cw, ch), Image.LANCZOS), (x, y))
        quadros.append({"nome": nome, "caixa": [x, y, cw, ch], "posicao": posicao(i, cols, rows)})
    d = p / "grade"
    d.mkdir(exist_ok=True)
    tela.save(d / "1_grade_base.jpg", quality=93)
    for f in d.glob("2_foto_original.*"):
        f.unlink()
    shutil.copy(fb, d / f"2_foto_original{fb.suffix.lower()}")
    formato = "square" if pw == ph else f"{'landscape' if pw > ph else 'portrait'} {pw}:{ph}"
    txt = prompt_grade(c, cols, rows, n, formato)
    (d / "PROMPT.txt").write_text(txt, encoding="utf-8")
    (d / "grade.json").write_text(json.dumps(
        {"tela": [TW, TH], "colunas": cols, "linhas": rows, "recorte_base": [rx, ry, rw, rh],
         "quadros": quadros}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{d}  ({cols}x{rows}, quadro {cw}x{ch}): anexar 1_grade_base.jpg + 2_foto_original, colar PROMPT.txt")
    for q in quadros:
        print(f"  {q['posicao']:20s} {q['nome']}")


# ------------------------------------------------------------------ separar (resultado da grade)
def corta_grade(img, cols, rows):
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

    def faixas(perfil, n):
        claro, seg, ini = perfil < 0.9, [], None    # 0.9: só as linhas pretas (o cabelo escuro não chega a isso)
        for i, v in enumerate(claro):
            if v and ini is None:
                ini = i
            if not v and ini is not None:
                seg.append((ini, i))
                ini = None
        if ini is not None:
            seg.append((ini, len(claro)))
        seg = [s for s in seg if s[1] - s[0] > len(perfil) / (3 * n)]
        if len(seg) != n:
            sys.exit(f"esperava {n} faixas e achei {len(seg)}: o Gemini mexeu nas linhas pretas da grade?")
        return seg
    cs, rs = faixas((g < 40).mean(0), cols), faixas((g < 40).mean(1), rows)
    m = 4   # a borda do quadro tem o preto da linha borrado nela: corta uns px para não virar uma linha na emenda
    return [img[r0 + m:r1 - m, c0 + m:c1 - m] for r0, r1 in rs for c0, c1 in cs]


_sift = {}


def alinha_quadro(base, cel):
    """Leva o quadro (pequeno, recortado) ao espaço da base: SIFT + RANSAC afim, refinado por ECC.
    Devolve imagem na resolução da base, escala (px da base por px do quadro), máscara de onde há quadro, correlação."""
    H, W = base.shape[:2]
    sift = cv2.SIFT_create(4000)
    if "base" not in _sift:
        gb = cv2.cvtColor(cv2.resize(base, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
        _sift["base"] = sift.detectAndCompute(gb, None)
    kb, db = _sift["base"]
    ki, di = sift.detectAndCompute(cv2.cvtColor(cel, cv2.COLOR_RGB2GRAY), None)
    bons = [a for a, b in cv2.BFMatcher().knnMatch(di, db, k=2) if a.distance < 0.75 * b.distance]
    A, _ = cv2.estimateAffine2D(np.float32([ki[a.queryIdx].pt for a in bons]),
                                np.float32([kb[a.trainIdx].pt for a in bons]) * 2,
                                ransacReprojThreshold=6, maxIters=5000)
    A = A.astype(np.float32)
    um = np.full(cel.shape[:2], 255, np.uint8)
    img = cv2.warpAffine(cel, A, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    val = cv2.warpAffine(um, A, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    rb = rosto(base)
    k = 0.5
    cz = lambda m: cv2.cvtColor(cv2.resize(m, None, fx=k, fy=k, interpolation=cv2.INTER_AREA),
                                cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    x, y, w, h = rb
    mask = np.zeros((round(H * k), round(W * k)), np.uint8)
    mask[int((y + .15 * h) * k):int((y + .70 * h) * k), int((x + .12 * w) * k):int((x + .88 * w) * k)] = 255
    cc = 0.0
    try:
        cc, Wk = cv2.findTransformECC(cz(base), cz(img), np.eye(2, 3, dtype=np.float32), cv2.MOTION_AFFINE,
                                      (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6), mask, 5)
        Wk[:, 2] /= k
        fl = cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP
        img = cv2.warpAffine(img, Wk, (W, H), flags=fl, borderMode=cv2.BORDER_REPLICATE)
        val = cv2.warpAffine(val, Wk, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=0)
    except cv2.error:
        pass
    escala = float(np.sqrt(abs(np.linalg.det(A[:, :2]))))
    val = cv2.GaussianBlur(cv2.erode(val, np.ones((31, 31), np.uint8)), (0, 0), 12).astype(np.float32)[..., None] / 255
    return img, escala, val, float(cc)


def detalhe_guiado(up, base, s):
    """Devolve a nitidez da foto base a um quadro ampliado: as baixas frequências (forma, cor, sombra) vêm do quadro;
    os detalhes finos (fios, cílios, pele) vêm da base deformada pelo fluxo óptico até o quadro. Onde a base não
    bate com o quadro (o que a IA mudou de verdade), fica o próprio quadro."""
    if s <= 1.05:
        return up
    H, W = base.shape[:2]
    pq = (round(W / s), round(H / s))
    g = lambda im: cv2.cvtColor(cv2.resize(im, pq, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
    par = dict(pyr_scale=0.5, levels=5, winsize=21, iterations=5, poly_n=7, poly_sigma=1.5, flags=0)
    F = cv2.calcOpticalFlowFarneback(g(up), g(base), None, **par)
    F = cv2.resize(F, (W, H), interpolation=cv2.INTER_CUBIC) * s
    mx, my = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    cand = cv2.remap(base, mx + F[..., 0], my + F[..., 1], cv2.INTER_CUBIC,
                     borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    upf = up.astype(np.float32)
    low = lambda im: cv2.GaussianBlur(im, (0, 0), 0.6 * s)
    dif = np.abs(low(cand) - low(upf)).mean(2)
    conf = cv2.GaussianBlur(np.clip(1 - (dif - 6) / 14, 0, 1), (0, 0), 2 * s)[..., None]
    out = low(upf) + (cand - low(cand)) * conf + (upf - low(upf)) * (1 - conf)
    return np.clip(out, 0, 255).astype(np.uint8)


def amplia_mudanca(var, base, k):
    """Multiplica por k a mudança que a própria IA fez no contorno do rosto (fluxo óptico base -> variação).
    Direção e anatomia continuam as da IA; olhos, nariz e boca ficam protegidos, e longe do rosto nada mexe.
    k=1 não muda nada; 3 deixou os formatos bem distintos e ainda naturais (Bruna); 4 já fica caricato."""
    if abs(k - 1) < 1e-3:
        return var
    H, W = base.shape[:2]
    x, y, w, h = rosto(base)
    cx = x + w / 2
    mx, my = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    tracos = np.exp(-((((mx - cx) / w) / .26) ** 2 + (((my - (y + .62 * h)) / h) / .42) ** 2) ** 2)
    perto = np.exp(-(((mx - cx) / (1.05 * w)) ** 2 + ((my - (y + .7 * h)) / (1.15 * h)) ** 2) ** 2)
    peso = cv2.GaussianBlur(np.clip(perto - tracos, 0, 1).astype(np.float32), (0, 0), .05 * w)
    e = .5
    g = lambda im: cv2.cvtColor(cv2.resize(im, None, fx=e, fy=e, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
    par = dict(pyr_scale=0.5, levels=5, winsize=31, iterations=6, poly_n=7, poly_sigma=1.5, flags=0)
    F = cv2.calcOpticalFlowFarneback(g(var), g(base), None, **par)   # var(x) ~ base(x + F)
    F = cv2.GaussianBlur(cv2.resize(F, (W, H), interpolation=cv2.INTER_CUBIC) / e, (0, 0), .04 * w)
    d = (k - 1) * F * peso[..., None]
    return cv2.remap(var, mx + d[..., 0], my + d[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def separar(var=None, arquivo=None):
    """Modo grade: resultado -> uma imagem por variação em variacoes/<nome>.png, na resolução e no espaço da base:
    corta, alinha, devolve a nitidez da base e multiplica a mudança pela "intensidade" (se houver).
    Imagens individuais antigas com o mesmo nome vão para variacoes/individuais/."""
    p = pasta(var)
    c = conf(p)
    arq = Path(arquivo) if arquivo else acha(p / "grade", "resultado")
    if not arq or not arq.exists():
        sys.exit(f"falta o resultado da grade (salve como {p / 'grade' / 'resultado.png'})")
    meta = json.loads((arq.parent / "grade.json").read_text(encoding="utf-8"))
    base = le(acha(p, "base"))
    var_por_nome = {v["nome"]: v for v in c["variacoes"]}
    cels = corta_grade(le(arq), meta["colunas"], meta["linhas"])
    marca = p / "grade" / ".separadas"
    minhas = set(marca.read_text(encoding="utf-8").split()) if marca.exists() else set()
    feitas = []
    for q, cel in zip(meta["quadros"], cels):
        nome = q["nome"]
        if nome not in var_por_nome:
            continue
        for e in EXT:
            antigo = p / f"{nome}{e}"
            if antigo.exists() and nome not in minhas:
                (p / "individuais").mkdir(exist_ok=True)
                shutil.move(antigo, p / "individuais" / antigo.name)
        img, s, val, cc = alinha_quadro(base, cel)
        img = detalhe_guiado(img, base, s)
        img = (img * val + base * (1 - val)).astype(np.uint8)       # fora do recorte da grade, a própria base
        k = var_por_nome[nome].get("intensidade", c.get("intensidade", 1))
        img = amplia_mudanca(img, base, k)
        Image.fromarray(img).save(p / f"{nome}.png")
        feitas.append(nome)
        aviso = "  <- ALINHAMENTO FRACO: o quadro mudou a pose ou o enquadramento" if cc < 0.9 else ""
        print(f"  {nome}: quadro {cel.shape[1]}x{cel.shape[0]}, ampliado {s:.1f}x, correlação {cc:.3f}"
              f"{f', mudança x{k:g}' if k != 1 else ''}{aviso}")
    marca.write_text("\n".join(sorted(minhas | set(feitas))), encoding="utf-8")
    print(f"{len(feitas)} imagens em {p}  ->  agora: alinhar + morph (o fazer.py roda sozinho)")


# ------------------------------------------------------------------ alinhar
def acha(p, nome):
    for e in EXT:
        for cand in (p / f"{nome}{e}", *p.glob(f"[0-9][0-9]_{nome}{e}")):
            if cand.exists():
                return cand
    return None


def le(f):
    return np.asarray(ImageOps.exif_transpose(Image.open(f)).convert("RGB"))


def rosto(rgb):
    h, w = rgb.shape[:2]
    k = min(1.0, 1000 / max(h, w))
    peq = cv2.resize(rgb, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else rgb
    cinza = cv2.equalizeHist(cv2.cvtColor(peq, cv2.COLOR_RGB2GRAY))
    lado = max(24, int(min(peq.shape[:2]) * 0.12))
    r = CASCATA.detectMultiScale(cinza, 1.08, 5, minSize=(lado, lado))
    if len(r) == 0:
        return None
    return np.array(max(r, key=lambda x: x[2] * x[3]), float) / k


def alinha(base, img, rb):
    """Leva img para o espaço da base: caixa do rosto (escala e posição) + ECC afim na faixa olhos-nariz."""
    H, W = base.shape[:2]
    ri = rosto(img)
    if ri is None:
        s = W / img.shape[1]
        A = np.array([[s, 0, 0], [0, s, (H - s * img.shape[0]) / 2]], np.float32)
    else:
        s = rb[3] / ri[3]
        cb, ci = rb[:2] + rb[2:] / 2, ri[:2] + ri[2:] / 2
        A = np.array([[s, 0, cb[0] - s * ci[0]], [0, s, cb[1] - s * ci[1]]], np.float32)
    grosso = cv2.warpAffine(img, A, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    k = min(1.0, 800 / max(H, W))
    cinza = lambda im: cv2.cvtColor(cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA),
                                    cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    gb, gi = cinza(base), cinza(grosso)
    x, y, w, h = rb
    mask = np.zeros_like(gb, np.uint8)
    mask[int((y + .15 * h) * k):int((y + .70 * h) * k), int((x + .12 * w) * k):int((x + .88 * w) * k)] = 255
    try:
        crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6)
        cc, Wk = cv2.findTransformECC(gb, gi, np.eye(2, 3, dtype=np.float32), cv2.MOTION_AFFINE, crit, mask, 5)
    except cv2.error:
        return grosso, 0.0
    Wk[:, 2] /= k
    fino = cv2.warpAffine(grosso, Wk, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP,
                          borderMode=cv2.BORDER_REPLICATE)
    return fino, float(cc)


def caixa_quadro(rb, q):
    Hq = rb[3] / q.get("rosto_altura", 0.42)
    Wq = Hq * q.get("largura", 1000) / q.get("altura", 1255)
    cx, cy = rb[0] + rb[2] / 2, rb[1] + rb[3] / 2
    y0 = cy - q.get("rosto_y", 0.47) * Hq
    return int(round(cx - Wq / 2)), int(round(y0)), int(round(Wq)), int(round(Hq))


def recorta(rgb, cx):
    x, y, w, h = cx
    pad = max(w, h)
    # espelha a borda: quando o quadro passa da foto, a roupa continua (em vez de virar faixas esticadas)
    grande = cv2.copyMakeBorder(rgb, pad, pad, pad, pad, cv2.BORDER_REFLECT)
    return grande[y + pad:y + pad + h, x + pad:x + pad + w]


def tira_branco(rgb, a):
    """Zera na máscara as manchas quase brancas e sem cor que encostam no fundo já recortado (restos do fundo
    claro entre o cabelo e o ombro, ou em volta do cabelo). Brilho na pele não encosta no fundo, então fica."""
    a = a.copy()
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    branco = ((hsv[..., 2] > 170) & (hsv[..., 1] < 22)).astype(np.uint8)   # cinza/branco sem cor (o blazer amarelo fica)
    n, rot = cv2.connectedComponents(branco)
    perto = cv2.dilate((a < 128).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    for i in set(np.unique(rot[perto & (branco > 0)])) - {0}:
        a[rot == i] = 0
    return a


def sem_fundo(rgb):
    global _sessao
    from rembg import new_session, remove
    if _sessao is None:
        _sessao = new_session("isnet-general-use")
    a = np.asarray(remove(Image.fromarray(rgb), session=_sessao, post_process_mask=True))[..., 3]
    a = tira_branco(rgb, a)
    # encolhe a máscara 2 px e suaviza a borda: tira o halo do fundo claro em volta do cabelo
    a = cv2.erode(a, np.ones((3, 3), np.uint8), iterations=2)
    return cv2.GaussianBlur(a, (5, 5), 0)


def fonte(t, negrito=False):
    for n in (("arialbd.ttf", "DejaVuSans-Bold.ttf") if negrito else ("arial.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(n, t)
        except OSError:
            pass
    return ImageFont.load_default(size=t)


def alinhar(var):
    p = pasta(var)
    c = conf(p)
    q = c.get("quadro", {})
    fb = acha(p, "base")
    if not fb:
        sys.exit(f"falta a foto base (base.jpg) em {p}")
    base = le(fb)
    rb = rosto(base)
    if rb is None:
        sys.exit("não achei o rosto na foto base: ela precisa ser de frente e com o rosto visível")
    cx = caixa_quadro(rb, q)
    tam = (q.get("largura", 1000), q.get("altura", 1255))
    transp = q.get("fundo", "transparente") == "transparente"
    destino = var_dir(var) / "media"
    destino.mkdir(exist_ok=True)

    prontas, faltam = [("base", recorta(base, cx), 1.0)], []
    for v in c["variacoes"]:
        f = acha(p, v["nome"])
        if not f:
            faltam.append(f"{v['nome']}.png")
            continue
        img, cc = alinha(base, le(f), rb)
        prontas.append((v["nome"], recorta(img, cx), cc))
        fraco = "  <- ALINHAMENTO FRACO: a pose ou o rosto mudaram demais em relação à base" if cc < 0.85 else ""
        print(f"  {v['nome']}: {f.name}  correlação {cc:.3f}{fraco}")
    # uma máscara só, a da foto base, para todas: o contorno do rosto encosta no cabelo e no pescoço, não no
    # fundo, então serve para todas as variações e o recorte não "treme" entre uma e outra
    # ("mascara": "cada" no quadro volta ao recorte separado por imagem)
    mascara = None
    if transp and q.get("mascara", "base") == "base":
        mascara = sem_fundo(cv2.resize(prontas[0][1], tam, interpolation=cv2.INTER_AREA))
    for nome, crop, _ in prontas:
        rgb = cv2.resize(crop, tam, interpolation=cv2.INTER_AREA)
        if transp:
            if mascara is not None:
                # máscara da base + limpeza do branco desta imagem (o cabelo gerado pode terminar um pouco diferente)
                a = tira_branco(rgb, mascara)
                a = np.minimum(mascara, cv2.GaussianBlur(cv2.erode(a, np.ones((3, 3), np.uint8)), (5, 5), 0))
            else:
                a = sem_fundo(rgb)
            Image.fromarray(np.dstack([rgb, a]), "RGBA").save(destino / f"var_{nome}.png")
        else:
            Image.fromarray(rgb).save(destino / f"var_{nome}.png")

    # folha de conferência: linha 1 = imagens alinhadas; linha 2 = cada uma meio a meio com a base
    th = 360
    tw = round(th * tam[0] / tam[1])
    n = len(prontas)
    folha = Image.new("RGB", (n * (tw + 12) + 12, 2 * (th + 40) + 20), "white")
    d = ImageDraw.Draw(folha)
    b0 = Image.fromarray(cv2.resize(prontas[0][1], (tw, th)))
    for i, (nome, crop, cc) in enumerate(prontas):
        im = Image.fromarray(cv2.resize(crop, (tw, th)))
        x = 12 + i * (tw + 12)
        folha.paste(im, (x, 12))
        folha.paste(Image.blend(b0, im, 0.5), (x, th + 52))
        d.text((x, th + 16), nome + ("" if nome == "base" else f"  {cc:.2f}"),
               font=fonte(16, True), fill="red" if cc < 0.85 else "black")
    d.text((12, 2 * th + 96), "linha de baixo: meio a meio com a base (olhos e nariz devem ficar nítidos, sem fantasma)",
           font=fonte(14), fill=(90, 90, 90))
    folha = folha.crop((0, 0, folha.width, 2 * th + 118))
    folha.save(p / "CONFERENCIA.jpg", quality=88)
    print(f"{p / 'CONFERENCIA.jpg'}  ->  imagens em {destino} (var_<nome>.png)")
    if faltam:
        print("faltam: " + ", ".join(faltam))


# ------------------------------------------------------------------ morph
def morph(var, quadros=12):
    p = pasta(var)
    c = conf(p)
    media = var_dir(var) / "media"
    ordem = c.get("sequencia") or [v["nome"] for v in c["variacoes"]]
    nomes = [n for n in ordem if (media / f"var_{n}.png").exists()]
    saida = media / "morph"
    if saida.exists():
        shutil.rmtree(saida)
    saida.mkdir()
    for a, b in zip(nomes, nomes[1:]):
        A = np.asarray(Image.open(media / f"var_{a}.png").convert("RGBA")).astype(np.float32)
        B = np.asarray(Image.open(media / f"var_{b}.png").convert("RGBA")).astype(np.float32)
        ga = cv2.cvtColor(A[..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY)
        gb = cv2.cvtColor(B[..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY)
        # fluxo nos dois sentidos: A(x) ~ B(x + F_ab(x)),  B(x) ~ A(x + F_ba(x))
        par = dict(pyr_scale=0.5, levels=5, winsize=41, iterations=5, poly_n=7, poly_sigma=1.5, flags=0)
        Fab = cv2.calcOpticalFlowFarneback(ga, gb, None, **par)
        Fba = cv2.calcOpticalFlowFarneback(gb, ga, None, **par)
        h, w = ga.shape
        gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        for i in range(1, quadros):
            t = i / quadros
            # t=0 -> A(x); t=1 -> A(x + F_ba) ~ B(x)
            wa = cv2.remap(A, gx + t * Fba[..., 0], gy + t * Fba[..., 1],
                           cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            # t=0 -> B(x + F_ab) ~ A(x); t=1 -> B(x)
            wb = cv2.remap(B, gx + (1 - t) * Fab[..., 0], gy + (1 - t) * Fab[..., 1],
                           cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            mix = (1 - t) * wa + t * wb
            Image.fromarray(np.clip(mix, 0, 255).astype(np.uint8), "RGBA").save(saida / f"{a}__{b}_{i:02d}.png")
        print(f"  {a} -> {b}: {quadros - 1} quadros")
    print(f"morph em {saida}")


# ------------------------------------------------------------------ automático (chat do Gemini pela integração)
GEMINI = RAIZ.parent / "gemini" / "gemini.py"
RE_TAKE = re.compile(r"^(.+)_t(\d+)$")
COM_VALOR = ("--so", "--takes", "--conta")


def separa_args(a):
    """Primeiro argumento solto = variante; o resto (flags e valores) segue para o gemini.py."""
    var, extra, i = None, [], 0
    while i < len(a):
        if a[i].startswith("--"):
            extra.append(a[i])
            if a[i] in COM_VALOR and i + 1 < len(a):
                extra.append(a[i + 1])
                i += 1
        elif var is None:
            var = a[i]
        i += 1
    return var, extra


def lote(var=None, extra=()):
    p = pasta(var)
    c = conf(p)
    extra = list(extra)
    refazer = "--refazer" in extra
    prep = c.get("base_preparo")
    fb = acha(p, "base")
    aviso = None
    if prep and not fb:
        de = p / prep["de"]
        if not de.exists():
            sys.exit(f"falta {de} (a foto original para preparar a base)")
        chats = [{"nome": "base", "imagens": [{"codigo": "base", "anexos": [str(de)], "prompt": prep["prompt"]}]}]
        aviso = ("Só a base foi gerada (base.png e os takes). Confira se é a mesma pessoa (python ferramentas/"
                 f"variacoes.py takes {var or ''}), escolha e rode o lote de novo para as variações.")
    else:
        if not fb:
            sys.exit(f"falta a foto base (base.jpg) em {p}")
        chats = [{"nome": v["nome"], "imagens": [{"codigo": v["nome"], "anexos": [str(fb)], "prompt": prompt(c, v)}]}
                 for v in c["variacoes"] if refazer or not acha(p, v["nome"])]
        if not chats:
            print("Todas as variações já têm imagem. Para refazer algumas: lote --refazer --so nome1,nome2")
            return
    cfg = {"nome": RAIZ.name + (f"/{var}" if var else ""), "saida": ".", "formato": "livre",
           "conversa_por_imagem": True, "modelo": c.get("modelo_gemini", ""), "pausa_s": [15, 40], "chats": chats}
    arq = p / "lote-gemini.json"
    arq.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{arq}  ({len(chats)} imagem(ns))")
    if "--so-json" in extra:
        return
    if not GEMINI.exists():
        sys.exit(f"falta {GEMINI} (a integração com o Gemini)")
    if "--takes" not in extra:
        extra += ["--takes", "2"]
    r = subprocess.run([sys.executable, str(GEMINI), "lote", str(arq), *[x for x in extra if x != "--so-json"]])
    if aviso:
        print(aviso)
    elif any(RE_TAKE.match(f.stem) for f in p.iterdir() if f.suffix.lower() in EXT):
        print(f"Compare os takes: python ferramentas/variacoes.py takes {var or ''}".rstrip())
    if r.returncode:
        sys.exit(r.returncode)


def lista_takes(p, nome):
    tk = []
    for f in p.iterdir():
        m = RE_TAKE.match(f.stem)
        if f.is_file() and f.suffix.lower() in EXT and m and m.group(1) == nome:
            tk.append((int(m.group(2)), f))
    return sorted(tk)


def takes(var=None):
    p = pasta(var)
    c = conf(p)
    q = c.get("quadro", {})
    fb = acha(p, "base")
    linhas = []
    for nome in ["base"] + [v["nome"] for v in c["variacoes"]]:
        tk = lista_takes(p, nome)
        if not tk:
            continue
        f1 = acha(p, nome)
        ref = p / c["base_preparo"]["de"] if nome == "base" and c.get("base_preparo") else fb
        if ref is None or not ref.exists():
            continue
        linhas.append((nome, ref, ([(1, f1)] if f1 else []) + tk))
    if not linhas:
        sys.exit("nenhum take extra (<nome>_t2...) nesta pasta")
    th = 320
    tw = round(th * q.get("largura", 1000) / q.get("altura", 1255))
    cols = 1 + max(len(t) for _, _, t in linhas)
    folha = Image.new("RGB", (cols * (tw + 12) + 12, len(linhas) * (th + 40) + 12), "white")
    d = ImageDraw.Draw(folha)
    for li, (nome, ref, tk) in enumerate(linhas):
        base = le(ref)
        rb = rosto(base)
        cx = caixa_quadro(rb, q) if rb is not None else None
        y = 12 + li * (th + 40)
        itens = [("referência" if nome == "base" else "base", base, None)]
        for n, f in tk:
            img, cc = alinha(base, le(f), rb) if rb is not None else (le(f), 0.0)
            itens.append((f"{nome} take {n}", img, cc))
            print(f"  {nome} take {n}: {f.name}" + ("" if rb is None else f"  correlação {cc:.3f}"))
        for ci, (rot, img, cc) in enumerate(itens):
            crop = recorta(img, cx) if cx else img
            x = 12 + ci * (tw + 12)
            folha.paste(Image.fromarray(cv2.resize(crop, (tw, th), interpolation=cv2.INTER_AREA)), (x, y))
            d.text((x, y + th + 6), rot + ("" if cc is None else f"  {cc:.2f}"), font=fonte(15, True),
                   fill="red" if cc is not None and cc < 0.85 else "black")
    folha.save(p / "TAKES.jpg", quality=88)
    print(f"{p / 'TAKES.jpg'}  ->  escolha com: python ferramentas/variacoes.py escolher "
          f"{var + ' ' if var else ''}<nome>:<take> ...")


def escolher(var, pares):
    p = pasta(var)
    guarda = p / "individuais"
    guarda.mkdir(exist_ok=True)
    for par in pares:
        nome, _, n = par.partition(":")
        n = int(n or 1)
        tk = dict(lista_takes(p, nome))
        atual = acha(p, nome)
        if atual and atual.stem == nome:
            tk[1] = atual
        if n not in tk:
            sys.exit(f"{nome}: não achei o take {n} (há: {sorted(tk)})")
        escolhido = tk.pop(n)
        for k, f in tk.items():
            alvo = guarda / f"{nome}_t{k}{f.suffix.lower()}"
            if alvo.exists():
                alvo.unlink()
            shutil.move(str(f), alvo)
        destino = p / f"{nome}{escolhido.suffix.lower()}"
        if escolhido != destino:
            shutil.move(str(escolhido), destino)
        print(f"  {nome}: take {n} -> {destino.name}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("guia", "grade", "separar", "alinhar", "morph", "lote", "takes", "escolher"):
        print(__doc__)
        sys.exit(0 if not a else 1)
    if a[0] == "guia":
        guia(a[1] if len(a) > 1 else None)
    elif a[0] == "grade":
        grade(a[1] if len(a) > 1 else None)
    elif a[0] == "separar":
        separar(a[1] if len(a) > 1 else None, a[2] if len(a) > 2 else None)
    elif a[0] == "alinhar":
        alinhar(a[1])
    elif a[0] == "lote":
        lote(*separa_args(a[1:]))
    elif a[0] == "takes":
        takes(a[1] if len(a) > 1 else None)
    elif a[0] == "escolher":
        escolher(next((x for x in a[1:] if ":" not in x), None), [x for x in a[1:] if ":" in x])
    else:
        morph(a[1], int(a[2]) if len(a) > 2 else 12)
