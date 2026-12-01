"""Montagem do vídeo final (1080x1920, 30 fps) só com FFmpeg.
Uso (dentro da pasta do projeto, ex.: ia1/):
  python ferramentas/montar.py cenas      -> render/seg/{id}.mp4 (cada cena no tempo exato da narração; cache)
  python ferramentas/montar.py legenda    -> render/legenda.ass (estilo TikTok, palavra por palavra)
  python ferramentas/montar.py video      -> render/sem_legenda.mp4 e render/final.mp4
  python ferramentas/montar.py            -> tudo
  --refazer C04,C14  regera só esses segmentos
Lê: cenas.json (tempos), escolhas.json (versão de cada cena + cortes), saida/cenas, saida/doutor.mp4, audio/.
"""
import json, re, subprocess, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
REN, SEG = BASE / "render", BASE / "render" / "seg"
FPS, W, H = 30, 1080, 1920
# Tudo que é específico de um vídeo fica no cenas.json:
#   apresentador.altura_rel / apresentador.chroma, cena.doutor=false (o apresentador sai de cena),
#   cena.zoom={"z":[ini,fim],"cy":[ini,fim]} (stills), legenda.y / legenda.destaques, cartelas[]


def ff(*args):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], cwd=BASE)
    if r.returncode:
        sys.exit(f"ffmpeg falhou: {args}")


def probe(p, campo="format=duration"):
    return subprocess.run(["ffprobe", "-v", "error", "-show_entries", campo, "-of", "csv=p=0", str(p)],
                          capture_output=True, text=True).stdout.strip()


def projeto():
    return json.loads((BASE / "cenas.json").read_text(encoding="utf-8"))


def audio_base():
    """Narração (ia1) ou, em vídeo só com música (ia2), a trilha do cenas.json."""
    narr = BASE / "audio" / "narracao.mp3"
    return narr if narr.exists() else BASE / projeto().get("trilha", "audio/trilha.mp3")


def linha_tempo():
    cenas = projeto()["cenas"]
    total = projeto().get("fim_video") or float(probe(audio_base()))   # fim_video: encerra antes do fim da trilha
    out = []
    for i, c in enumerate(cenas):
        ini = 0.0 if i == 0 else c["inicio"]
        fim = cenas[i + 1]["inicio"] if i + 1 < len(cenas) else total
        f0, f1 = round(ini * FPS), round(fim * FPS)
        out.append({**c, "t0": f0 / FPS, "t1": f1 / FPS, "n": f1 - f0})
    return out, total


# ---------------------------------------------------------------- cenas
def seg_clipe(c, esc):
    take = esc[c["id"]]
    src = BASE / "saida" / "cenas" / f"{c['id']}_t{take}.mp4"
    corte = esc.get("_cortes", {}).get(c["id"])
    L = float(probe(src))
    usa = min(L, corte) if corte else L
    D = c["n"] / FPS
    k = max(1.0, D / usa)                       # desacelera se o clipe for curto
    if c["id"] in esc.get("_encaixar", []):   # clipe com 1º e último quadro definidos (Wan 2.2 FLF): cabe inteiro na cena
        k = D / usa
    k = min(k, esc.get("_vel_max", {}).get(c["id"], k))   # limite; o resto fica no último quadro (tpad)
    fps_src = eval(probe(src, "stream=r_frame_rate").splitlines()[0])
    interp = (f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
              if fps_src < 29 else f"fps={FPS}")
    vf = (f"trim=0:{usa:.3f},setpts={k:.4f}*(PTS-STARTPTS),{interp},"
          f"scale={W}:-2:flags=lanczos,crop={W}:{H},unsharp=5:5:0.4,"
          f"tpad=stop_mode=clone:stop_duration=3")
    ff("-i", src, "-vf", vf, "-frames:v", c["n"], "-an", "-c:v", "libx264", "-crf", "15", "-preset", "medium",
       "-pix_fmt", "yuv420p", "-r", FPS, SEG / f"{c['id']}.mp4")
    return f"t{take} {usa:.1f}s -> {D:.2f}s (x{k:.2f})"


def seg_still(c):
    img = next((BASE / "imagens").glob(c["id"] + ".*"))
    N = c["n"]
    zm = c.get("zoom", {"z": [1.0, 1.12], "cy": [0.5, 0.5]})   # padrão: aproxima devagar
    (z0, z1), (c0, c1) = zm["z"], zm["cy"]
    z = f"{z0}+({z1 - z0})*on/{N}"
    cy = f"({c0}+({c1 - c0})*on/{N})"
    vf = (f"scale=2160:-2:flags=lanczos,"
          f"zoompan=z='{z}':x='iw/2-iw/zoom/2':y='max(0,min(ih-ih/zoom,ih*{cy}-ih/zoom/2))':d=1:s={W}x{H}:fps={FPS},"
          f"unsharp=5:5:0.3")
    ff("-loop", "1", "-framerate", FPS, "-i", img, "-vf", vf, "-frames:v", N, "-c:v", "libx264", "-crf", "15",
       "-pix_fmt", "yuv420p", "-r", FPS, SEG / f"{c['id']}.mp4")
    return "still zoompan"


def cenas(refazer=()):
    SEG.mkdir(parents=True, exist_ok=True)
    esc = json.loads((BASE / "escolhas.json").read_text(encoding="utf-8"))
    tl, _ = linha_tempo()
    for c in tl:
        alvo = SEG / f"{c['id']}.mp4"
        if alvo.exists() and c["id"] not in refazer:
            continue
        if c["tipo"] == "tela":          # montada à parte (ex.: ferramentas/tela_c03.py)
            subprocess.run([sys.executable, str(BASE / "ferramentas" / f"tela_{c['id'].lower()}.py")], check=True)
            info = "tela (ferramenta própria)"
        else:
            info = seg_still(c) if c["tipo"] == "still" else seg_clipe(c, esc)
        print(f"{c['id']}  {c['t0']:6.2f}-{c['t1']:6.2f}  {info}", flush=True)


# ---------------------------------------------------------------- legenda
# números por extenso viram dígitos na legenda ("um/uma/duas" ficam: artigo e "duas vezes")
NUM = {"dois": "2", "três": "3", "quatro": "4", "cinco": "5", "seis": "6", "sete": "7", "oito": "8",
       "nove": "9", "dez": "10", "onze": "11", "doze": "12", "treze": "13", "quatorze": "14", "catorze": "14",
       "quinze": "15", "dezesseis": "16", "dezessete": "17", "dezoito": "18", "dezenove": "19", "vinte": "20",
       "trinta": "30", "quarenta": "40", "cinquenta": "50", "sessenta": "60", "setenta": "70", "oitenta": "80",
       "noventa": "90", "cem": "100"}
BRANCO, AMARELO, VERDE = "&H00FFFFFF", "&H0000E1FF", "&H0055F23D"


def ts(t):
    t = max(0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def limpa(w):
    nu = re.sub(r"[.,;:…]+$", "", w).replace("...", "")
    base = nu.lower().strip("!?")
    nu = NUM.get(base, nu)
    return nu.upper(), NUM.get(base, base)


def blocos(pal):
    out, cur = [], []
    for i, p in enumerate(pal):
        cur.append(p)
        prox = pal[i + 1] if i + 1 < len(pal) else None
        txt = " ".join(limpa(x["w"])[0] for x in cur)
        quebra = (prox is None or re.search(r"[.,;:!?…]$", p["w"]) or len(cur) >= 3
                  or len(txt) + 1 + len(limpa(prox["w"])[0]) > 16 or prox["ini"] - p["fim"] > 0.3
                  or prox["cena"] != p["cena"])
        if quebra:
            out.append(cur)
            cur = []
    return out


def texto_final():
    """Vídeo sem narração: em vez da legenda, só o texto final (cenas.json "texto_final") sobre a última cena."""
    tf = projeto()["texto_final"]
    tl, total = linha_tempo()
    y = tf.get("y", 360)
    fade = "\\fad(500,0)\\blur5"
    linhas = "\\N".join(tf["linhas"])
    ev = f"Dialogue: 1,{ts(tf['inicio'])},{ts(total + 1)},Final,,0,0,0,,{{\\an8\\pos(540,{y}){fade}}}{linhas}"
    ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Final,{tf.get("fonte", "Segoe UI")},{tf.get("tamanho", 50)},&H00FFFFFF,&H00FFFFFF,&H50000000,&H78000000,0,0,0,0,100,100,0,0,1,3,0,8,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
{ev}
"""
    REN.mkdir(exist_ok=True)
    (REN / "legenda.ass").write_text(ass, encoding="utf-8-sig")
    print("texto final:", " / ".join(tf["linhas"]))


def legenda_linhas(cfg):
    """Vídeo cantado (ia3): uma linha da letra por vez (audio/linhas.json, tempos do Suno), como no vídeo de referência.
    A linha entra com um 'pop' curto; as palavras de legenda.destaques ficam amarelas."""
    linhas = json.loads((BASE / cfg.get("arquivo", "audio/linhas.json")).read_text(encoding="utf-8"))
    Y = cfg.get("y", 1350)
    dest = [d.lower() for d in cfg.get("destaques", [])]
    pop = "\\fscx88\\fscy88\\t(0,120,\\fscx104\\fscy104)\\t(120,200,\\fscx100\\fscy100)"
    ev = []
    for k, l in enumerate(linhas):
        t0 = max(0, l["inicio"] - 0.05)
        prox = linhas[k + 1]["inicio"] - 0.05 if k + 1 < len(linhas) else None
        t1 = prox if prox is not None and prox - l["fim"] < 0.7 else l["fim"] + 0.35
        txt = l["texto"].replace("\"", "")
        palavras = []
        for w in txt.split():
            limpo = re.sub(r"[^\wÀ-ú]", "", w).lower()
            palavras.append(f"{{\\c{AMARELO}}}{w}{{\\c{BRANCO}}}" if limpo in dest else w)
        ev.append(f"Dialogue: 1,{ts(t0)},{ts(t1)},Linha,,0,0,0,,{{\\an5\\pos(540,{Y}){pop}}}" + " ".join(palavras))
    ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Linha,Montserrat,66,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,1,0,0,0,100,100,0,0,1,6,3,5,90,90,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n"
    REN.mkdir(exist_ok=True)
    (REN / "legenda.ass").write_text(ass, encoding="utf-8-sig")
    print(f"legenda (linhas): {len(ev)} linhas")


def legenda():
    if not projeto().get("legenda"):
        return texto_final()
    if projeto()["legenda"].get("modo") == "linhas":
        return legenda_linhas(projeto()["legenda"])
    pal = json.loads((BASE / "audio" / "palavras.json").read_text(encoding="utf-8"))
    pj = projeto()
    tl, total = linha_tempo()
    bl = blocos(pal)
    cfg = pj.get("legenda", {})
    Y = cfg.get("y", 1085)
    DESTAQUE = {d.lower() for d in cfg.get("destaques", [])}
    ev = []
    for b, grupo in enumerate(bl):
        fim_bloco = grupo[-1]["fim"] + 0.12
        if b + 1 < len(bl):
            prox = bl[b + 1][0]["ini"]
            fim_bloco = prox if prox - grupo[-1]["fim"] < 0.5 else fim_bloco
        for j, p in enumerate(grupo):
            t0 = p["ini"]
            t1 = grupo[j + 1]["ini"] if j + 1 < len(grupo) else fim_bloco
            partes = []
            for m, q in enumerate(grupo):
                txt, chave = limpa(q["w"])
                cor = VERDE if chave in DESTAQUE else (AMARELO if m == j else BRANCO)
                if m == j and j > 0:
                    partes.append(f"{{\\c{cor}\\fscx116\\fscy116}}{txt}{{\\fscx100\\fscy100}}")
                else:
                    partes.append(f"{{\\c{cor}}}{txt}")
            pop = "\\fscx72\\fscy72\\t(0,90,\\fscx110\\fscy110)\\t(90,170,\\fscx100\\fscy100)" if j == 0 else ""
            ev.append(f"Dialogue: 1,{ts(t0)},{ts(t1)},Leg,,0,0,0,,{{\\an5\\pos(540,{Y}){pop}}}" + " ".join(partes))

    # cartelas (cenas.json "cartelas"): entram quando a "palavra" é dita na "cena" e ficam até o fim dela
    # (ou até "ate", em segundos). Estilos: Card = caixa vermelha/texto branco; Card2 = caixa amarela/texto escuro.
    pop = "\\fscx0\\fscy0\\t(0,140,\\fscx112\\fscy112)\\t(140,240,\\fscx100\\fscy100)"
    for k in pj.get("cartelas", []):
        cena = next(c for c in tl if c["id"] == k["cena"])
        t0 = next(p["ini"] for p in pal if p["cena"] == k["cena"] and limpa(p["w"])[1] == k["palavra"].lower())
        ev.append(f"Dialogue: 2,{ts(t0)},{ts(k.get('ate', cena['t1']))},{k.get('estilo', 'Card')},,0,0,0,,"
                  f"{{\\an5\\pos(540,{k.get('y', 330)})\\frz{k.get('rot', 0)}{pop}}}{k['texto']}")

    ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Leg,Montserrat,88,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,1,0,1,8,4,5,40,40,0,1
Style: Card,Montserrat,104,&H00FFFFFF,&H00FFFFFF,&H001E1ED2,&H64000000,1,0,0,0,100,100,1,0,3,22,0,5,40,40,0,1
Style: Card2,Montserrat,72,&H00202020,&H00FFFFFF,&H0000D7FF,&H64000000,1,0,0,0,100,100,1,0,3,20,0,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n"
    REN.mkdir(exist_ok=True)
    (REN / "legenda.ass").write_text(ass, encoding="utf-8-sig")
    print(f"legenda: {len(bl)} blocos, {len(ev)} eventos")


# ---------------------------------------------------------------- vídeo
def fade_out(total):
    f = projeto().get("fade_audio")
    return f",afade=t=out:st={total - f:.3f}:d={f}" if f else ""


def video():
    ap = projeto().get("apresentador") or {}
    doutor_h = round(H * ap.get("altura_rel", 0.42))
    chroma = ap.get("chroma", "0x08A70B")
    tl, total = linha_tempo()
    lista = REN / "lista.txt"
    lista.write_text("".join(f"file 'seg/{c['id']}.mp4'\n" for c in tl), encoding="utf-8")
    # Áudio normalizado ANTES, num arquivo à parte: com o loudnorm dentro do filter_complex junto do vídeo, o ia3 perdeu
    # 2 janelas de 3 s de música (buracos em 63,5 s e 66,6 s). Aqui a duração é conferida.
    ss = ["-ss", str(projeto()["trilha_inicio"])] if projeto().get("trilha_inicio") else []
    fin = f",afade=t=in:d={projeto()['fade_in']}" if projeto().get("fade_in") else ""
    ff(*ss, "-i", audio_base(), "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000{fin}", "-c:a", "pcm_s16le",
       REN / "audio_norm.wav")
    dur_a = float(probe(REN / "audio_norm.wav"))
    if dur_a + 0.05 < min(total, float(probe(audio_base())) - (float(ss[1]) if ss else 0)):
        sys.exit(f"áudio normalizado curto demais: {dur_a:.2f} s")
    audio = "render/audio_norm.wav"
    if ap:
        sem = "+".join(f"between(t,{c['t0']:.3f},{c['t1'] - 0.001:.3f})" for c in tl if c.get("doutor") is False) or "0"
        base = (f"[1:v]fps={FPS},scale=-2:{doutor_h}:flags=lanczos,chromakey={chroma}:0.12:0.05,despill=type=green[d];"
                f"[0:v][d]overlay=(W-w)/2:H-h:enable='not({sem})'")
        aud = f"[2:a]anull{fade_out(total)}[a]"
        comum = ["-f", "concat", "-safe", "0", "-i", "render/lista.txt", "-i", "saida/doutor.mp4", "-i", audio]
    else:                                   # sem apresentador (ia2): só as cenas + a trilha
        base = "[0:v]null"
        aud = f"[1:a]anull{fade_out(total)}[a]"
        comum = ["-f", "concat", "-safe", "0", "-i", "render/lista.txt", "-i", audio]
    saida = ["-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}", "-c:v", "libx264", "-crf", "18", "-preset", "slow",
             "-pix_fmt", "yuv420p", "-r", FPS, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]
    ff(*comum, "-filter_complex", f"{base}[v];{aud}", *saida, "render/sem_legenda.mp4")
    print("render/sem_legenda.mp4")
    if (REN / "legenda.ass").exists():
        ff(*comum, "-filter_complex", f"{base},subtitles=render/legenda.ass:fontsdir=fontes[v];{aud}", *saida,
           "render/final.mp4")
        print("render/final.mp4")


if __name__ == "__main__":
    args = sys.argv[1:]
    ref = ()
    if "--refazer" in args:
        i = args.index("--refazer")
        ref = tuple(args[i + 1].split(","))
        del args[i:i + 2]
    cmd = args[0] if args else "tudo"
    if cmd in ("cenas", "tudo"):
        cenas(ref)
    if cmd in ("legenda", "tudo"):
        legenda()
    if cmd in ("video", "tudo"):
        video()
