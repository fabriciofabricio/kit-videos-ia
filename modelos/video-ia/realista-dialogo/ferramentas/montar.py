"""Vídeo-diálogo PS2 (receita do ia5, docs/PROCESSO-VIDEO-PS2-DIALOGO.md): montagem final plano a plano (FFmpeg + ASS), 1080x1920, 30 fps.
Tudo o que muda de um roteiro para outro fica no bloco "montagem" do planos.json (ver MONTAGEM_PADRAO abaixo = valores do ia5):
cor quente por plano, deixas da trilha (entra / fica lenta / para / volta), efeitos sonoros por plano e texto da cartela.
Uso (na raiz do kit):  python <projeto>/ferramentas/montar.py [--refazer S03,S12] [--sem-legenda] [--saida nome.mp4]
Entra: planos.json + tempos.json + audio/voz.wav, saida/falas/<S>.mp4 (InfiniteTalk), saida/cenas/<S>_t1.mp4 (ação, Wan no Colab),
audio/trilha.mp3 e sfx_*. Plano sem vídeo ainda = imagem do plano com zoom lento (prévia).
Trilha só no boteco: entra no S13a, fica lenta no S23 ("a música fica lenta"), para com arranhão de disco no S27
("A música parou") e volta no S29. Legenda amarela por frase, como a referência.
Final contínuo: S40 (Pedro fala) -> S40b (Gabriel invade o quadro: Wan 2.2 do último quadro do S40 até o V14, acelerado para
caber no plano) -> S41 (Gabriel fala, começa no V14). Ouvintes: o InfiniteTalk em modo dois falantes já os deixa de boca
fechada (ferramentas/mascaras.py); o antigo "congelar boca" partia o rosto no nariz e foi abandonado.
"""
import re, subprocess, sys
from pathlib import Path
from linha import carregar, palavras_saida, BASE

RAIZ = BASE.parent
R = BASE / "render"; SEG = R / "seg"
W, H, FPS = 1080, 1920, 30
# fps do vídeo final configurável (bloco "montagem" do planos.json): ia6 = 24, a taxa nativa do LTX-2.5 (30 repetia quadros)
FPS = __import__("json").loads((BASE / "planos.json").read_text(encoding="utf-8")).get("montagem", {}).get("fps", FPS)
PRE = 0.2
CARTELA = 2.8
FONTES = "modelos/video-ia/fontes"
# padrão = ia5. Num projeto novo, copie para "montagem" no planos.json e troque os ids dos planos.
MONTAGEM_PADRAO = {
    "cor_quente": ["S22", "S23"],                        # planos com cor mais quente (momento "aura")
    "trilha": {"arquivo": "trilha.mp3", "volume": 0.13,  # entra / lenta / para / volta = id do plano onde acontece (null = não tem)
               "entra": "S13a", "lenta": "S23", "para": "S27", "volta": "S29"},
    "efeitos": [                                         # plano = id do plano ou "cartela"; desloc em s (negativo = antes)
        {"arquivo": "sfx_tesoura.mp3", "plano": "S05", "desloc": 0.0, "volume": 0.45},
        {"arquivo": "sfx_disco.mp3", "plano": "S27", "desloc": -0.1, "volume": 0.6},
        {"arquivo": "sfx_whoosh.mp3", "plano": "S13a", "desloc": -0.2, "volume": 0.3},
        {"arquivo": "sfx_sting.mp3", "plano": "cartela", "desloc": 0.0, "volume": 0.4},
        {"arquivo": "sfx_whoosh.mp3", "plano": "S40b", "desloc": -0.05, "volume": 0.25},
    ],
    "cartela": None,   # None = vem da marca (marca.json > cartela); ou escreva o bloco no planos.json > montagem
}
COBRIR = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1"
BOCAS = __import__("json").loads((BASE / "bocas.json").read_text(encoding="utf-8")) if (BASE / "bocas.json").exists() else {}
COR_QUENTE = ",eq=saturation=1.18,colorbalance=rs=0.10:gs=0.03:bs=-0.10:rm=0.08:bm=-0.08"


def ff(*a):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *a], check=True, cwd=RAIZ)


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))


def imagem(cod):
    return sorted((BASE / "imagens").glob(cod + ".*"))[0]


def enc(dst):
    return ["-an", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS), str(dst)]


def still(img, nf, dst, cor="", z=(1.0, 1.06)):
    q = nf
    ff("-loop", "1", "-i", str(img), "-vf",
       f"{COBRIR},zoompan=z='{z[0]}+{z[1] - z[0]}*on/{q}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={q}:s={W}x{H}:fps={FPS}{cor}",
       "-frames:v", str(q), *enc(dst))


def seg_video(vid, ini, nf, dst, cor="", interp=False, bocas=None, encaixar=False):
    d = nf / FPS
    fator = d / max(0.1, dur(vid) - ini) if encaixar else max(1.0, d / max(0.1, dur(vid) - ini - 0.05))
    mi = f",minterpolate=fps={FPS}:mi_mode=mci" if interp else f",fps={FPS}"
    resto = f"setpts={fator:.4f}*PTS,{COBRIR}{mi},tpad=stop_mode=clone:stop_duration=3{cor},unsharp=5:5:0.4"
    if bocas:
        still_png, mask = congelar(vid, ini, bocas, R)
        ff("-ss", f"{ini:.3f}", "-i", str(vid), "-loop", "1", "-i", str(still_png), "-loop", "1", "-i", str(mask),
           "-filter_complex", f"[0:v]format=gbrp[a];[1:v]format=gbrp[b];[2:v]format=gbrp[m];[a][b][m]maskedmerge,format=yuv420p,{resto}",
           "-frames:v", str(nf), *enc(dst))
    else:
        ff("-ss", f"{ini:.3f}", "-i", str(vid), "-vf", resto, "-frames:v", str(nf), *enc(dst))


def congelar(vid, ini, bocas, dst_png_dir):
    """Máscara (bocas dos ouvintes, borda suave) + quadro parado do próprio clipe, no tamanho do clipe."""
    from PIL import Image, ImageDraw, ImageFilter
    import json as _j
    w, h = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                                             "-of", "csv=p=0", str(vid)], text=True).strip().split(","))
    m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m)
    for cx, cy, rx, ry in bocas:
        RX, RY = rx * w * 1.35, ry * h * 1.6
        d.ellipse([cx * w - RX, cy * h - RY * 0.8, cx * w + RX, cy * h + RY * 1.1], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(max(3, int(w * 0.012))))
    mask, still_png = dst_png_dir / "_mask.png", dst_png_dir / "_still.png"
    m.convert("RGB").save(mask)
    ff("-ss", f"{max(0, ini - 0.15):.3f}", "-i", str(vid), "-frames:v", "1", str(still_png))
    return still_png, mask


def cartela_da_marca():
    """Cartela final a partir de marcas/<marca>/marca.json (bloco "cartela" + logo branco)."""
    import sys as _s
    _s.path.insert(0, str(RAIZ)); from kit.config import marca  # noqa: E402
    m = marca(BASE)
    c = {"titulo": m["nome"].upper(), "linha1": "", "linha2": "", "detalhe": m.get("site", ""), "botao": "LINK NA BIO",
         **(m.get("cartela") or {})}
    c["logo"] = m.get("_logo_branco") or m.get("_logo")
    return c


def seg_cartela(dst, c):
    # textos em arquivo (textfile + expansion=none): dois-pontos, vírgula, %, aspas e acentos não quebram o filtro
    tf = {}
    for k, v in c.items():
        if k != "logo":
            arq = Path(dst).with_name(f"_cartela_{k}.txt")
            arq.write_text(str(v), encoding="utf-8")
            tf[k] = Path(__import__("os").path.relpath(arq, RAIZ)).as_posix()
    logo = Path(c["logo"]) if Path(c["logo"]).is_absolute() else RAIZ / c["logo"]
    txt = (f"drawtext=fontfile={FONTES}/Montserrat-Black.ttf:textfile='{tf['titulo']}':expansion=none:fontsize=104:fontcolor=white:x=(w-tw)/2:y=900:"
           f"alpha='min(1,max(0,(t-0.1)/0.3))',"
           f"drawtext=fontfile={FONTES}/Montserrat-Black.ttf:textfile='{tf['linha1']}':expansion=none:fontsize=78:fontcolor=white:x=(w-tw)/2:y=1090:"
           f"alpha='min(1,max(0,(t-0.25)/0.3))',"
           f"drawtext=fontfile={FONTES}/Montserrat-Black.ttf:textfile='{tf['linha2']}':expansion=none:fontsize=78:fontcolor=0xFFD400:x=(w-tw)/2:y=1180:"
           f"alpha='min(1,max(0,(t-0.35)/0.3))',"
           f"drawtext=fontfile={FONTES}/segoeui.ttf:textfile='{tf['detalhe']}':expansion=none:fontsize=50:fontcolor=white:x=(w-tw)/2:y=1300:"
           f"alpha='min(1,max(0,(t-0.6)/0.3))',"
           f"drawtext=fontfile={FONTES}/Montserrat-Black.ttf:textfile='{tf['botao']}':expansion=none:fontsize=64:fontcolor=black:box=1:boxcolor=0xFFD400:"
           f"boxborderw=26:x=(w-tw)/2:y=1450:enable='gte(t,0.9)'")
    ff("-f", "lavfi", "-i", f"color=c=0x101014:s={W}x{H}:r={FPS}:d={CARTELA}", "-loop", "1", "-i", str(logo),
       "-filter_complex", f"[1]scale=400:-1,format=rgba,fade=in:st=0:d=0.35:alpha=1[l];[0][l]overlay=(W-w)/2:440:shortest=1,{txt}",
       "-frames:v", str(round(CARTELA * FPS)), "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(dst))


def invadir(fundo_seg, dst_seg):
    """O plano entra deslizando da direita por cima do último quadro do plano anterior (0,25 s)."""
    ult = R / "_ultimo.png"
    ff("-sseof", "-0.05", "-i", str(fundo_seg), "-frames:v", "1", str(ult))
    tmp = dst_seg.with_name("_inv.mp4")
    ff("-loop", "1", "-i", str(ult), "-i", str(dst_seg), "-filter_complex",
       "[0]format=yuv420p[b];[b][1]overlay=x='max(0,W*(1-t/0.25))':y=0:shortest=1", *enc(tmp))
    tmp.replace(dst_seg)


# ---------------------------------------------------------------- legenda amarela por frase
def ass_t(t):
    h, r = divmod(max(0, t), 3600); m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def duas_linhas(txt, maxc=32):
    if len(txt) <= maxc:
        return txt
    ps = txt.split(); melhor = None
    for i in range(1, len(ps)):
        a, b = " ".join(ps[:i]), " ".join(ps[i:])
        k = max(len(a), len(b))
        if melhor is None or k < melhor[0]:
            melhor = (k, a + r"\N" + b)
    return melhor[1]


def eventos_legenda(pal, maxc=58, minp=30):
    """Blocos por fala; quebra em pontuação ou em salto de tempo (fala dividida entre planos).
    maxc/minp: tamanho máximo do bloco e mínimo para quebrar na pontuação (ia5: 58/30; estilo "caixa": 30/10)."""
    ev, cur = [], []
    def fecha():
        if cur:
            ev.append([cur[0][2] - 0.05, cur[-1][3] + 0.25, " ".join(w[1] for w in cur)])
    for k, w in enumerate(pal):
        if cur and (w[0] != cur[-1][0] or w[2] - cur[-1][3] > 0.6):
            fecha(); cur = []
        prox = pal[k + 1] if k + 1 < len(pal) else None
        resto = [x for x in pal[k:] if x[0] == w[0]]          # palavras que faltam nesta fala (incluindo esta)
        sobra_uma = len(resto) == 1 and len(" ".join(x[1] for x in cur + [w])) <= maxc + 10
        if cur and len(" ".join(x[1] for x in cur + [w])) > maxc and not sobra_uma:
            # não termina o bloco em palavrinha solta ("só a sobrancelha no" | "formato certo"): ela passa para o próximo
            leva = []
            while len(cur) > 1 and len(cur[-1][1]) <= 3 and not re.search(r"[.?!:,]$", cur[-1][1]) and len(leva) < 3:
                leva.insert(0, cur.pop())
            fecha(); cur = leva
        cur.append(w)
        txt = " ".join(x[1] for x in cur)
        if len(txt) >= minp and re.search(r"[.?!:,]$" if maxc < 40 else r"[.?!:]$", w[1]) and prox and prox[0] == w[0]                 and sum(1 for x in pal[k + 1:] if x[0] == w[0]) > 1:   # não deixa 1 palavra sozinha ("né?")
            fecha(); cur = []
    fecha()
    for i in range(len(ev) - 1):
        ev[i][1] = min(ev[i][1], ev[i + 1][0])
    return ev


# estilo "caixa" (ia6, como a referência m1883748532985562): texto preto em caixa branca, frase curta, a ~1/4 do rodapé.
# BorderStyle 3 = caixa opaca na cor do contorno (OutlineColour); Outline = margem da caixa.
ESTILO_CAIXA = "Style: Ref,Arial,62,&H00141414,&H00141414,&H00FFFFFF,&H00000000,1,0,0,0,100,100,0,0,3,16,0,2,90,90,470,1"


def legenda(ev, dst, estilo=None, maxc_linha=32):
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{estilo or "Style: Ref,Arial,72,&H0000E6FF,&H0000E6FF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,5,2,2,60,60,360,1"}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    dst.write_text(cab + "\n".join(f"Dialogue: 0,{ass_t(a)},{ass_t(b)},Ref,,0,0,0,,{duas_linhas(t, maxc_linha)}" for a, b, t in ev)
                   + "\n", encoding="utf-8")


# ---------------------------------------------------------------- principal
def main():
    refazer = set(sys.argv[sys.argv.index("--refazer") + 1].split(",")) if "--refazer" in sys.argv else set()
    nome = sys.argv[sys.argv.index("--saida") + 1] if "--saida" in sys.argv else "final.mp4"
    planos, falas, T, total_planos = carregar()
    cfg = {**MONTAGEM_PADRAO, **__import__("json").loads((BASE / "planos.json").read_text(encoding="utf-8")).get("montagem", {})}
    cfg["cartela"] = cfg.get("cartela") or cartela_da_marca()
    QUENTE = set(cfg["cor_quente"])
    ids = {p["id"] for p in planos} | {"cartela"}
    tr0 = cfg.get("trilha") or {}
    for chave in ("entra", "lenta", "para", "volta"):
        if tr0.get(chave) and tr0[chave] not in ids:
            print(f"aviso: trilha '{chave}' aponta para {tr0[chave]}, que não existe no planos.json (ignorado)"); tr0[chave] = None
    efs = [e for e in cfg.get("efeitos", []) if e["plano"] in ids]
    for e in cfg.get("efeitos", []):
        if e["plano"] not in ids:
            print(f"aviso: efeito {e['arquivo']} aponta para {e['plano']}, que não existe no planos.json (ignorado)")
    cfg = {**cfg, "trilha": tr0, "efeitos": efs}
    SEG.mkdir(parents=True, exist_ok=True)
    marca = {p["id"]: p["ini"] for p in planos}
    lista, previa = [], []
    for j, p in enumerate(planos):
        dst = SEG / f"{j:02d}_{p['id']}.mp4"
        lista.append(dst)
        cor = COR_QUENTE if p["id"] in QUENTE else ""
        nf = round((p["ini"] + p["dur"]) * FPS) - round(p["ini"] * FPS)
        ltx_cob = p["tipo"] == "acao" and p.get("motor") == "ltx"     # cobertura no LTX (ia6e3): sai junto com as falas
        fonte = (BASE / "saida" / "falas" / f"{p['id']}.mp4") if p["tipo"] in ("fala", "reacao") or ltx_cob else \
                (BASE / "saida" / "cenas" / f"{p['id']}_t1.mp4") if p["tipo"] == "acao" else None
        tem_video = fonte is not None and fonte.exists()
        # a data do clipe entra na chave: clipe novo com a mesma duração também refaz o segmento (no ia5 não refazia)
        mt = int(fonte.stat().st_mtime) if tem_video else 0
        chave = f"{nf}|{tem_video}|{p.get('ini_clip', 0)}|{p.get('congelar')}|{p.get('tela')}|{mt}"
        cache = dst.with_suffix(".txt")
        if dst.exists() and p["id"] not in refazer and cache.exists() and cache.read_text() == chave:
            continue
        print(f"segmento {dst.name} ({p['dur']:.2f}s){'' if tem_video or p['tipo'] == 'cod' else '  [prévia: imagem parada]'}", flush=True)
        if p["tipo"] == "cod":
            still(imagem(p["img"]), nf, dst, cor, z=(1.0, 1.12))
        elif tem_video:
            bocas = [BOCAS[p["id"]][k] for k in p.get("congelar", [])] if p["tipo"] in ("fala", "reacao") else None
            seg_video(fonte, PRE if p["tipo"] in ("fala", "reacao") or ltx_cob else p.get("ini_clip", 0.0), nf, dst, cor,
                      interp=p["tipo"] == "acao" and not ltx_cob, bocas=bocas, encaixar=bool(p.get("ultimo")))
        else:
            previa.append(p["id"])
            still(imagem(p["img"]), nf, dst, cor)
        if p.get("tela") and tem_video:   # celular de tela verde: encaixa o app (progresso contínuo entre os planos com tela)
            grupo = [q for q in planos if q.get("tela")]
            T0, T1 = grupo[0]["ini"], grupo[-1]["ini"] + grupo[-1]["dur"]
            subprocess.run([sys.executable, str(BASE / "ferramentas" / "tela_celular.py"), str(dst), str(dst), "--tipo", p["tela"],
                            "--p0", f"{(p['ini'] - T0) / (T1 - T0):.4f}", "--p1", f"{(p['ini'] + p['dur'] - T0) / (T1 - T0):.4f}"],
                           check=True, cwd=RAIZ)
        cache.write_text(chave)
    cart = SEG / "99_cartela.mp4"
    if not cart.exists() or "cartela" in refazer:
        seg_cartela(cart, cfg["cartela"])
    lista.append(cart)
    total = total_planos + CARTELA
    (R / "lista.txt").write_text("".join(f"file '{p.as_posix()}'\n" for p in lista), encoding="utf-8")
    ff("-f", "concat", "-safe", "0", "-i", str(R / "lista.txt"), "-c", "copy", str(R / "video.mp4"))

    # voz: trechos de voz.wav nos planos com voz, silêncio nos planos sem voz e na cartela
    filt, n = [], 0
    for p in planos:
        if p["voz"]:
            filt.append(f"[0]atrim={p['src_ini']:.3f}:{min(p['src_fim'], T):.3f},asetpts=PTS-STARTPTS,apad=whole_dur={p['dur']:.3f}[v{n}]")
        else:
            filt.append(f"anullsrc=r=48000:cl=mono,atrim=0:{p['dur']:.3f}[v{n}]")
        n += 1
    filt.append(f"anullsrc=r=48000:cl=mono,atrim=0:{CARTELA}[v{n}]"); n += 1
    filt.append("".join(f"[v{k}]" for k in range(n)) + f"concat=n={n}:v=0:a=1[voz]")

    A = BASE / "audio"
    ms = lambda s: int(round(s * 1000))
    entradas = [str(BASE / "audio" / "voz.wav")]
    mix = ["[vz]"]
    filt.append("[voz]aresample=44100,pan=stereo|c0=c0|c1=c0[vz]")
    tr = cfg.get("trilha") or {}
    if tr.get("entra"):
        entradas.append(str(A / tr["arquivo"])); k = len(entradas) - 1; vol = tr.get("volume", 0.13)
        t_ini = marca[tr["entra"]]
        t_lenta = marca.get(tr.get("lenta")); t_para = marca.get(tr.get("para")); t_volta = marca.get(tr.get("volta"))
        fim1 = t_lenta or t_para or total
        filt.append(f"[{k}]asplit=3[ma][mb][mc]")
        filt.append(f"[ma]atrim=0:{fim1 - t_ini:.3f},asetpts=PTS-STARTPTS,afade=in:d=0.8,volume={vol},adelay={ms(t_ini)}:all=1[m1]")
        mix.append("[m1]")
        if t_lenta:   # trecho em câmera lenta: a música desce de tom e anda a 80% até "para" (ou o fim)
            lenta = (t_para or total) - t_lenta
            filt.append(f"[mb]atrim={t_lenta - t_ini:.3f}:{t_lenta - t_ini + lenta * 0.8:.3f},asetpts=PTS-STARTPTS,asetrate=44100*0.8,"
                        f"aresample=44100,volume={vol * 1.1},afade=out:st={max(0, lenta - 0.08):.3f}:d=0.08,adelay={ms(t_lenta)}:all=1[m2]")
            mix.append("[m2]")
        else:
            filt.append("[mb]anullsink")
        if t_para and t_volta:   # volta depois do silêncio (a partir de 5 s da trilha, com fade no fim do vídeo)
            fim_m = total - t_volta
            filt.append(f"[mc]atrim=5:{5 + fim_m:.3f},asetpts=PTS-STARTPTS,afade=in:d=1.2,afade=out:st={fim_m - 0.8:.3f}:d=0.8,"
                        f"volume={vol},adelay={ms(t_volta)}:all=1[m3]")
            mix.append("[m3]")
        else:
            filt.append("[mc]anullsink")
    for j, e in enumerate(cfg.get("efeitos", [])):
        t0 = total_planos if e["plano"] == "cartela" else marca[e["plano"]]
        entradas.append(str(A / e["arquivo"])); k = len(entradas) - 1
        filt.append(f"[{k}]volume={e.get('volume', 0.4)},adelay={ms(max(0, t0 + e.get('desloc', 0)))}:all=1[s{j}]")
        mix.append(f"[s{j}]")
    # som ambiente por cenário (ia6): {"arquivo", "de": id do 1º plano, "ate": id do último plano, "volume"}; repete em loop
    em_loop = set()
    for j, e in enumerate(cfg.get("ambiente", [])):
        if e["de"] not in marca or e["ate"] not in marca:
            print(f"aviso: ambiente {e['arquivo']} aponta para plano inexistente (ignorado)"); continue
        a0 = marca[e["de"]]; fim_p = next(p for p in planos if p["id"] == e["ate"]); a1 = fim_p["ini"] + fim_p["dur"]
        entradas.append(str(A / e["arquivo"])); k = len(entradas) - 1; em_loop.add(k)
        filt.append(f"[{k}]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{a1 - a0:.3f},asetpts=PTS-STARTPTS,"
                    f"afade=in:d=0.25,afade=out:st={max(0, a1 - a0 - 0.3):.3f}:d=0.3,volume={e.get('volume', 0.2)},adelay={ms(a0)}:all=1[amb{j}]")
        mix.append(f"[amb{j}]")
    filt.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    args = []
    for i, e in enumerate(entradas):
        args += (["-stream_loop", "-1"] if i in em_loop else []) + ["-i", e]
    ff(*args, "-filter_complex", ";".join(filt),
       "-map", "[a]", "-ar", "48000", "-c:a", "pcm_s16le", str(R / "audio.wav"))

    if cfg.get("legenda") == "caixa":
        legenda(eventos_legenda(palavras_saida(planos, falas), maxc=30, minp=10), R / "legenda.ass", ESTILO_CAIXA, 20)
    else:
        legenda(eventos_legenda(palavras_saida(planos, falas)), R / "legenda.ass")
    vf = [] if "--sem-legenda" in sys.argv else ["-vf", f"subtitles={BASE.name}/render/legenda.ass:fontsdir={BASE.name}/fontes"]
    ff("-i", str(R / "video.mp4"), "-i", str(R / "audio.wav"), *vf, "-map", "0:v", "-map", "1:a",
       "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
       "-shortest", str(R / nome))
    print(f"pronto: {R / nome}  ({total:.1f} s)")
    if previa:
        print(f"{len(previa)} planos ainda em imagem parada: {', '.join(previa)}")


if __name__ == "__main__":
    main()
