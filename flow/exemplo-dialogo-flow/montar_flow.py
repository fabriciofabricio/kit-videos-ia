"""cr06 v2: montagem do corte de podcast a partir dos clipes do Flow (Veo 3.1 Fast nos abertos, Lite nos closes) com a voz
trocada (voz_flow.py). Cada fala é achada na transcrição (voz/transcricoes.json) e cortada com respiro; a explicação do "plano"
ganha inserts (barbearia, banheiro) por cima da voz (J-cut). Legenda "caixa", trilha lo-fi, efeitos e cartela do kit
(cr06/ferramentas/montar.py). Saída: cr06/flow-v2/render/final.mp4 (1080x1920, 24 fps, -14 LUFS).
python cr06/flow-v2/montar_flow.py [--sem-legenda]
"""
import difflib, json, re, subprocess, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CR = AQUI.parent
RAIZ = CR.parent
sys.path.insert(0, str(CR / "ferramentas"))
import montar as M  # noqa: E402  (seg_cartela, eventos_legenda, legenda, ESTILO_CAIXA)

W, H, FPS = 1080, 1920, 24
R = AQUI / "render"; SEG = R / "seg"
A = CR / "audio"
VID = AQUI / "videos"; VOZ = AQUI / "voz"
CARTELA = M.CARTELA

# ---------------------------------------------------------------- roteiro de montagem
# fala: corta da 1ª à última palavra da fala pedida (pre/pos = respiro em s); ini/dur = tempo fixo (planos sem fala)
# texto = só esse pedaço da fala; ate/de = índice de palavra para partir a fala; sobre = vídeo de outro clipe por cima da voz
# (J-cut); zoom = punch-in; tela = app na tela verde do celular.
EDL = [
    dict(c="F01", ini=0.8, dur=1.6, veo=0.8),                                        # aberto SEM fala: os dois rindo
    dict(c="E01", fala=1, pre=0.10, pos=0.30),                                       # Diogo sozinho (Q10)
    dict(c="E02", fala=1, pre=0.10, pos=0.35),
    dict(c="E03", fala=1, pre=0.10, pos=0.25),                                       # aberto 3/4
    # a foto antiga na TV: IMAGEM PARADA com zoom lento (no clipe do Veo a foto mexia a boca)
    dict(c="Q04", img=1, dur=1.5, sfx=("sfx_whoosh.mp3", 0, -0.08, 0.22)),
    dict(c="E05", fala=1, pre=0.60, pos=0.30, sfx=("sfx_risada.mp3", 0, 0.05, 0.25)),  # aberto com a TV: risada da equipe
    dict(c="E06", fala=1, pre=0.10, pos=0.25),
    dict(c="E10", fala=1, pre=0.10, pos=0.30, tela="analise"),
    # "Aí chega um plano feito pra mim:" | barbearia ("que corte usar,") | banheiro ("como cuidar da pele,") | "da barba..."
    dict(c="E07", fala=1, pre=0.10, ate=7),
    dict(c="E07", fala=1, de=7, ate=10, sobre=("E11", 0.5), sfx=("sfx_whoosh.mp3", 0, -0.05, 0.2)),
    dict(c="E07", fala=1, de=10, ate=14, sobre=("E12", 0.5)),
    dict(c="E07", fala=1, de=14, pos=0.30),
    dict(c="E08", fala=1, pre=0.10, pos=0.20),
    dict(c="E09", fala=1, pre=0.10, pos=0.35),                                       # aberto de frente
    dict(c="E13", fala=1, pre=0.10, pos=0.60),                                       # CTA, aponta para baixo
]
VELOCIDADE = 1.10       # ritmo de corte de podcast (atempo: a voz não muda de tom; o lip-sync continua)
# o que o Veo REALMENTE disse (legenda = o que se ouve); a fala é procurada na transcrição por este texto
FALA_REAL = {
    "E02": "Cara, um ano atrás eu era o feio do grupo. Literalmente.",          # repetiu "literalmente": fica fora
    "E06": "Nada disso. Eu fiz uma análise facial na Faciality.",
    "E10": "Mandei seis fotos do rosto e eles mediram mais de 160 marcadores.",
}
AMBIENTE = []
TRILHA_VOL = 0.07


def ff(*a):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, a)], check=True, cwd=RAIZ)


def dur_de(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))


def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(ch for ch in w if unicodedata.category(ch) != "Mn"))


ACHAR_LIM = {}          # cod -> (não começar antes de, não terminar depois de), em s do clipe


def m_ini(mapa):
    return min(mapa)


def inicio_voz(arq, ate):
    """1º instante em que a voz isolada passa de -35 dB (janelas de 20 ms), procurando até 'ate' + 0,5 s."""
    import numpy as np
    if not arq.exists():
        return None
    raw = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(arq), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = 320
    for i in range(0, min(len(x), int((ate + 0.5) * 16000)) - n, n):
        if 20 * np.log10(np.sqrt(np.mean(x[i:i + n] ** 2)) + 1e-9) > -35:
            return i / 16000
    return None


def achar_fala(cod, pedido, trans):
    """Palavras do pedido com tempo, casadas com a transcrição do Veo. Devolve [(palavra_pedida, ini, fim)]."""
    pal = trans[cod]["palavras"]
    ped = pedido.split()
    a, b = [norm(w) for w in ped], [norm(w[2]) for w in pal]
    # palavra transcrita parecida (>= 80%) com uma pedida conta como a mesma ("armonizacao" ~ "harmonizacao")
    b = [x if x in a else max(a, key=lambda y: difflib.SequenceMatcher(None, x, y).ratio()) if a and
         max(difflib.SequenceMatcher(None, x, y).ratio() for y in a) >= 0.8 else x for x in b]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    blocos = [m for m in sm.get_matching_blocks() if m.size]
    if not blocos:
        sys.exit(f"{cod}: não achei a fala pedida na transcrição ({trans[cod]['veo_disse']!r}). Refaça o clipe.")
    casados = sum(m.size for m in blocos)
    if casados < max(1, len(a) * 0.5):
        print(f"AVISO {cod}: só {casados}/{len(a)} palavras batem ({trans[cod]['veo_disse']!r})")
    mapa = {}
    for m in blocos:
        for k in range(m.size):
            mapa[m.a + k] = (pal[m.b + k][0], pal[m.b + k][1])
    # o whisper costuma dar 0,0 s à 1ª palavra do clipe: o início real vem da energia da voz isolada
    if blocos[0].b == 0 and pal[0][0] < 0.1:
        on = inicio_voz(VOZ / f"{cod}_veo_isolada.mp3", pal[0][1])
        if on is not None and m_ini(mapa) in mapa:
            k0 = m_ini(mapa); mapa[k0] = (on, max(on + 0.08, mapa[k0][1]))
    # limites: não invadir palavras ditas a mais pelo Veo antes/depois da fala ("Lucas! Lucas!", "diferente, diferente")
    # (só palavra separada por pausa real > 0,15 s; grudada costuma ser erro do whisper, ex. "Sem cena nenhuma")
    jb = [m.b + k for m in blocos for k in range(m.size)]
    a0, a1 = min(jb), max(jb)
    ACHAR_LIM[cod] = (pal[a0 - 1][1] + 0.05 if a0 > 0 and pal[a0][0] - pal[a0 - 1][1] > 0.15 else 0.0,
                      pal[a1 + 1][0] - 0.03 if a1 + 1 < len(pal) and (pal[a1 + 1][0] - pal[a1][1] > 0.15 or b[a1 + 1] == b[a1])
                      else 99.0)                                       # repetição colada ("Literalmente, literalmente")
    # palavras pedidas sem par: interpola entre vizinhas casadas
    idx = sorted(mapa)
    out = []
    for i, w in enumerate(ped):
        if i in mapa:
            out.append((w, *mapa[i])); continue
        ant = max([j for j in idx if j < i], default=None); pro = min([j for j in idx if j > i], default=None)
        t0 = mapa[ant][1] if ant is not None else mapa[pro][0] - 0.3
        t1 = mapa[pro][0] if pro is not None else mapa[ant][1] + 0.3
        out.append((w, t0, t1))
    return out


ZOOM_PUNCH = 1.12
SIL_MIN, SIL_FOLGA, SIL_DB = 0.30, 0.08, -33     # silêncio >= 0,4 s abaixo de -38 dB sai; ficam 0,1 s de cada lado


def cortar_silencios(cod, ini, fim):
    """Pedaços [(a, b)] de [ini, fim] sem as pausas longas da voz isolada do Veo (o whisper esconde pausa dentro da palavra)."""
    import numpy as np
    arq = VOZ / f"{cod}_veo_isolada.mp3"
    if not arq.exists():
        return [(ini, fim)]
    raw = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(arq), "-ac", "1", "-ar", "16000", "-f", "s16le",
                          "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = 320                                              # janelas de 20 ms
    db = [20 * np.log10(np.sqrt(np.mean(x[i:i + n] ** 2)) + 1e-9) for i in range(0, len(x) - n, n)]
    corte, run0 = [], None
    for k, v in enumerate(db + [0]):
        tk = k * n / 16000
        if v < SIL_DB and ini + 0.15 < tk < fim - 0.15:
            run0 = tk if run0 is None else run0
        else:
            if run0 is not None and tk - run0 >= SIL_MIN:
                corte.append((run0 + SIL_FOLGA, tk - SIL_FOLGA))
            run0 = None
    pedacos, a = [], ini
    for c0, c1 in corte:
        pedacos.append((a, c0)); a = c1
    pedacos.append((a, fim))
    pedacos = [(p0, p1) for p0, p1 in pedacos if p1 - p0 > 0.25]
    if len(pedacos) > 1:
        print(f"   {cod}: {len(corte)} pausa(s) cortada(s), {sum(c1 - c0 for c0, c1 in corte):.2f} s a menos", flush=True)
    return pedacos or [(ini, fim)]


def segmento(src, ini, dur, dst, tela=None, zoom=None, p=(0, 1)):
    z = f"crop=iw/{zoom}:ih/{zoom}:(iw-iw/{zoom})/2:(ih-ih/{zoom})*0.35," if zoom else ""   # punch-in (rosto no terço de cima)
    vf = (f"{z}scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1,"
          f"unsharp=5:5:0.6:5:5:0.0,eq=contrast=1.04:saturation=1.06,fps={FPS}")
    nf = round(dur * FPS)
    ff("-ss", f"{ini:.3f}", "-i", src, "-vf", vf, "-frames:v", nf, "-an", "-c:v", "libx264", "-crf", 16, "-pix_fmt", "yuv420p", dst)
    if tela:
        subprocess.run([sys.executable, str(CR / "ferramentas" / "tela_celular.py"), str(dst), str(dst), "--tipo", tela,
                        "--p0", f"{p[0]:.4f}", "--p1", f"{p[1]:.4f}"], check=True, cwd=RAIZ)


def main():
    lote = {v["codigo"]: v for arq in sorted(AQUI.glob("lote-flow*.json"))
            for v in json.loads(arq.read_text(encoding="utf-8"))["videos"]}
    trans = json.loads((VOZ / "transcricoes.json").read_text(encoding="utf-8"))
    SEG.mkdir(parents=True, exist_ok=True)
    planos, t, pal_leg = [], 0.0, []
    for j, e in enumerate(EDL):
        if e.get("img"):                                 # imagem parada com zoom lento (sem Veo)
            d = round(e["dur"] * FPS) / FPS
            dst = SEG / f"{j:02d}_{e['c']}.mp4"
            nf = round(d * FPS)
            ff("-loop", "1", "-i", CR / "imagens" / f"{e['c']}.jpg", "-vf",
               f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
               f"zoompan=z='1+0.07*on/{nf}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},"
               "eq=contrast=1.04:saturation=1.06", "-frames:v", nf, "-c:v", "libx264", "-crf", 16, "-pix_fmt", "yuv420p", dst)
            planos.append(dict(e, ini_clip=0.0, dur=d, t=t, arq=dst))
            print(f"{j:02d} {e['c']} (imagem parada): {d:.2f} s -> {t:.2f} s", flush=True)
            t += d
            continue
        cod = e["c"]; clip = VID / f"{cod}.mp4"; dclip = dur_de(clip)
        if e.get("fala"):
            fala = achar_fala(cod, e.get("texto") or FALA_REAL.get(cod, lote[cod]["fala"]), trans)
            parte = fala[e.get("de", 0): e.get("ate", len(fala))]
            ini = parte[0][1] - e.get("pre", 0.0) if "de" not in e else fala[e["de"]][1]   # emenda sem buraco com o "ate"
            fim = parte[-1][2] + e.get("pos", 0.0) if "ate" not in e else fala[e["ate"]][1]
            lim0, lim1 = ACHAR_LIM.get(cod, (0.0, 99.0))
            ini, fim = max(0.0, lim0 if "de" not in e else 0.0, ini), min(dclip - 0.05, lim1 if "ate" not in e else 99.0, fim)
        else:
            ini, fim, parte = e["ini"], min(dclip - 0.05, e["ini"] + e["dur"]), []
        # pausas longas DENTRO da fala (energia da voz isolada): saem, e os pedaços alternam normal / punch-in
        pedacos = [(ini, fim)] if (not e.get("fala") or e.get("sobre")) else cortar_silencios(cod, ini, fim)
        idfala = f"{cod}{j if 'ate' in e or 'de' in e or 'texto' in e else ''}"
        for n, (a0, a1) in enumerate(pedacos):
            d = round((a1 - a0) * FPS) / FPS
            dst = SEG / f"{j:02d}{chr(97 + n) if len(pedacos) > 1 else ''}_{cod}.mp4"
            vsrc, vini = (VID / f"{e['sobre'][0]}.mp4", e["sobre"][1]) if e.get("sobre") else (clip, a0)
            zoom = e.get("zoom") if n % 2 == 0 else (None if e.get("zoom") else ZOOM_PUNCH)
            segmento(vsrc, vini, d, dst, e.get("tela"), zoom, (a0 / dclip, (a0 + d) / dclip))   # app segue o tempo do clipe
            for w, a, b in parte:                        # legenda: palavra no pedaço onde ela começa
                if a0 - 0.15 <= a < a1 or (n == 0 and a < a0) or (n == len(pedacos) - 1 and a >= a1):
                    pal_leg.append([idfala, w.replace("Faciáliti", "Faciality"),
                                    t + max(0.0, a - a0), t + min(d, max(0.05, b - a0))])
            q = dict(e, ini_clip=a0, dur=d, t=t, arq=dst)
            if n:
                q.pop("sfx", None)                       # efeito só no 1º pedaço
            planos.append(q)
            print(f"{j:02d}{chr(97 + n) if len(pedacos) > 1 else ''} {cod}{'+' + e['sobre'][0] if e.get('sobre') else ''}"
                  f"{' zoom' if zoom else ''}: {a0:.2f}-{a0 + d:.2f} s do clipe -> {t:.2f} s", flush=True)
            t += d
    total_planos = t
    (R / "planos.json").write_text(json.dumps([{k: (str(v) if isinstance(v, Path) else v) for k, v in p.items()} for p in planos],
                                              ensure_ascii=False, indent=1), encoding="utf-8")   # p/ conferir sincronia
    cart = SEG / "99_cartela.mp4"
    cfg = json.loads((CR / "planos.json").read_text(encoding="utf-8"))["montagem"]
    M.seg_cartela(cart, cfg["cartela"])
    (R / "lista.txt").write_text("".join(f"file '{p['arq'].as_posix()}'\n" for p in planos) + f"file '{cart.as_posix()}'\n",
                                 encoding="utf-8")
    ff("-f", "concat", "-safe", "0", "-i", R / "lista.txt", "-c", "copy", R / "video.mp4")
    total = total_planos + CARTELA

    # ---------------- áudio
    ms = lambda s: int(round(max(0, s) * 1000))
    entradas, filt, mix = [], [], []
    def entrada(p, loop=False):
        entradas.append((str(p), loop)); return len(entradas) - 1
    marca = {}
    for k, p in enumerate(planos):
        marca.setdefault(p["c"], p["t"])
        if p.get("fala"):                 # voz trocada do mesmo trecho do clipe
            i = entrada(VOZ / f"{p['c']}.wav")
            filt.append(f"[{i}]atrim={p['ini_clip']:.3f}:{p['ini_clip'] + p['dur']:.3f},asetpts=PTS-STARTPTS,"
                        f"afade=in:d=0.02,afade=out:st={max(0, p['dur'] - 0.03):.3f}:d=0.03,aresample=44100,"
                        f"pan=stereo|c0=c0|c1=c0,adelay={ms(p['t'])}:all=1[v{k}]")
            mix.append(f"[v{k}]")
        if p.get("veo"):                  # som do próprio Veo nos planos sem fala (passos, lágrima)
            i = entrada(VID / f"{p['c']}.mp4")
            filt.append(f"[{i}:a]atrim={p['ini_clip']:.3f}:{p['ini_clip'] + p['dur']:.3f},asetpts=PTS-STARTPTS,"
                        f"afade=in:d=0.1,afade=out:st={max(0, p['dur'] - 0.2):.3f}:d=0.2,aresample=44100,"
                        f"aformat=channel_layouts=stereo,volume={p['veo']},adelay={ms(p['t'])}:all=1[o{k}]")
            mix.append(f"[o{k}]")
        if p.get("sfx"):
            arq, quando, desloc, vol = p["sfx"]
            t0 = p["t"] + (p["dur"] - p.get("pos", 0) if quando == "fim_fala" else quando) + desloc
            i = entrada(A / arq)
            filt.append(f"[{i}]aresample=44100,aformat=channel_layouts=stereo,volume={vol},adelay={ms(t0)}:all=1[s{k}]")
            mix.append(f"[s{k}]")
    i = entrada(A / "sfx_sting.mp3")
    filt.append(f"[{i}]aresample=44100,aformat=channel_layouts=stereo,volume=0.4,adelay={ms(total_planos)}:all=1[sc]"); mix.append("[sc]")
    for n, (arq, de, ate, vol) in enumerate(AMBIENTE):
        a0 = marca[de]; ult = [p for p in planos if p["c"] == ate][-1]; a1 = ult["t"] + ult["dur"]
        i = entrada(A / arq, loop=True)
        filt.append(f"[{i}]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{a1 - a0:.3f},asetpts=PTS-STARTPTS,"
                    f"afade=in:d=0.2,afade=out:st={max(0, a1 - a0 - 0.3):.3f}:d=0.3,volume={vol},adelay={ms(a0)}:all=1[amb{n}]")
        mix.append(f"[amb{n}]")
    i = entrada(A / "trilha.mp3")
    filt.append(f"[{i}]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{total:.3f},asetpts=PTS-STARTPTS,afade=in:d=0.6,"
                f"afade=out:st={total - 1.0:.3f}:d=1.0,volume={TRILHA_VOL}[tr]")
    mix.append("[tr]")
    filt.append(f"anullsrc=r=44100:cl=stereo,atrim=0:{total:.3f}[base]")
    filt.append("[base]" + "".join(mix) + f"amix=inputs={len(mix) + 1}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    args = []
    for p, loop in entradas:
        args += (["-stream_loop", "-1"] if loop else []) + ["-i", p]
    ff(*args, "-filter_complex", ";".join(filt), "-map", "[a]", "-ar", "48000", "-c:a", "pcm_s16le", R / "audio.wav")

    # ---------------- legenda + final
    M.legenda(M.eventos_legenda(pal_leg, maxc=30, minp=10), R / "legenda.ass", M.ESTILO_CAIXA, 20)
    rel = lambda p: p.relative_to(RAIZ).as_posix()
    leg = "" if "--sem-legenda" in sys.argv else f"subtitles={rel(R / 'legenda.ass')}:fontsdir={rel(CR / 'fontes')},"
    # 27/11: num comando ÚNICO (legenda + setpts + atempo + loudnorm + -shortest) o ffmpeg DESCARTOU 6 s de áudio no meio
    # (tudo depois ficou adiantado: "legenda e áudio desconexos"). Agora em 3 passos separados + conferência no fim.
    ff("-i", R / "audio.wav", "-af", f"atempo={VELOCIDADE},loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000",
       "-c:a", "pcm_s16le", R / "audio_final.wav")
    # legenda ANTES de acelerar (o .ass está na linha do tempo original)
    ff("-i", R / "video.mp4", "-vf", f"{leg}setpts=PTS/{VELOCIDADE},fps={FPS}", "-an",
       "-c:v", "libx264", "-crf", 18, "-preset", "medium", "-pix_fmt", "yuv420p", R / "video_final.mp4")
    ff("-i", R / "video_final.mp4", "-i", R / "audio_final.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
       "-c:a", "aac", "-b:a", "192k", R / "final.mp4")
    conferir_final(R / "final.mp4", R / "audio_final.wav")
    print(f"pronto: {R / 'final.mp4'}  ({total / VELOCIDADE:.1f} s; {len(planos)} planos + cartela)")


def conferir_final(mp4, ref):
    """O áudio do mp4 final tem de ser o de referência em TODO o vídeo (janelas de 5 s, defasagem 0). Senão, para."""
    import numpy as np
    def env(p):
        raw = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(p), "-vn", "-ac", "1", "-ar", "16000",
                              "-f", "s16le", "-"], capture_output=True).stdout
        x = np.frombuffer(raw, np.int16).astype(np.float32)
        return np.array([np.sqrt(np.mean(x[i:i + 160] ** 2)) for i in range(0, len(x) - 160, 160)])
    a, b = env(mp4), env(ref)
    ruins = []
    for i in range(0, min(len(a), len(b)) - 500, 500):
        x, y = a[i:i + 500] - a[i:i + 500].mean(), b[i:i + 500] - b[i:i + 500].mean()
        if np.linalg.norm(y) < 1e-6:
            continue
        cc = np.correlate(x, y, "full"); lag = (cc.argmax() - 499) / 100
        if abs(lag) > 0.05:
            ruins.append(f"{i / 100:.0f}s ({lag:+.2f}s)")
    if ruins or abs(len(a) - len(b)) > 10:
        sys.exit(f"ERRO: o áudio do final.mp4 escorregou em {', '.join(ruins) or 'duração'} -> não entregue")
    print("conferência: áudio do final idêntico à referência em todo o vídeo (sincronizado)")


if __name__ == "__main__":
    main()
