"""Vozes do vídeo-diálogo: 1 chamada do ElevenLabs por fala, com o tempo de cada letra (legenda exata sem Whisper).

  python dialogo/ferramentas/vozes.py <projeto> [--refazer 3,7] [--pausa 0.2] [--ritmo 1.2]
  --ritmo acelera cada fala sem mudar o tom (atempo); o original anda a ~224 palavras/min

Lê <projeto>/roteiro.json e dialogo/elenco/<pack>/pack.json (voice_id e ajustes por papel).
Grava <projeto>/audio/fala_XX.mp3 (cache: só gera o que falta ou o que mudou de texto/voz),
<projeto>/audio/voz.wav (falas coladas com --pausa s entre elas) e <projeto>/tempos.json:
  {"total": s, "falas": [{"i", "papel", "pose", "ini", "fim", "palavras": [{"t", "ini", "fim"}]}]}
A pronúncia da marca vem de marcas/<marca>/marca.json (pronuncia): o texto falado usa a grafia falada e a legenda
continua com a grafia oficial.
"""
import base64, hashlib, json, os, re, subprocess, sys, tempfile, unicodedata
from pathlib import Path
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ)); from kit.config import env, marca  # noqa: E402
MODELO = "eleven_multilingual_v2"


def chave():
    return env("ELEVENLABS_API_KEY") or sys.exit("falta ELEVENLABS_API_KEY no .env da raiz do kit")


def regras():
    try:
        r = marca().get("pronuncia") or []
    except SystemExit:
        r = []
    return [(re.compile(a, re.I), b) for a, b in r]


# números redondos por extenso na voz (a legenda continua com o algarismo: troca 1 palavra por 1 palavra)
NUMEROS = {"100": "cem", "200": "duzentos", "300": "trezentos", "400": "quatrocentos", "500": "quinhentos",
           "600": "seiscentos", "700": "setecentos", "800": "oitocentos", "900": "novecentos", "1000": "mil"}


def falado(texto, rg):
    for a, b in rg:
        texto = a.sub(b, texto)
    return re.sub(r"\b(\d+)\b", lambda m: NUMEROS.get(m.group(1), m.group(1)), texto)


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


def palavras_com_tempo(texto_legenda, al):
    """al = alignment do ElevenLabs (characters, starts, ends) do texto FALADO. Junta letras em palavras e troca o texto
    de cada palavra pelo da legenda (mesma ordem; a regra de pronúncia troca palavra por palavra)."""
    ws, cur = [], None
    for ch, a, b in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch.isspace():
            if cur: ws.append(cur); cur = None
            continue
        if cur is None:
            cur = {"t": "", "ini": a, "fim": b}
        cur["t"] += ch; cur["fim"] = b
    if cur: ws.append(cur)
    leg = texto_legenda.split()
    if len(leg) == len(ws):
        for w, t in zip(ws, leg):
            w["t"] = t
    else:  # a regra mudou o número de palavras (ex. site): mantém o falado, mas devolve a marca à grafia certa
        try:
            m = marca(); nome = m["nome"]; faladas = [b for _, b in (m.get("pronuncia") or []) if len(b.split()) == 1]
        except SystemExit:
            nome, faladas = None, []
        for w in ws:
            for f in faladas:
                if nome and sem_acento(w["t"]).strip(".,!?:;").lower() == sem_acento(f).lower():
                    w["t"] = re.sub(re.escape(f), nome, w["t"], flags=re.I) if f.lower() in w["t"].lower() else nome
    return ws


def tts(texto, voz, k):
    r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voz['voice_id']}/with-timestamps",
                      params={"output_format": "mp3_44100_128"}, headers={"xi-api-key": k},
                      json={"text": texto, "model_id": MODELO, "voice_settings": voz.get("ajustes", {})}, timeout=120)
    if r.status_code != 200:
        sys.exit(f"ElevenLabs {r.status_code}: {r.text[:300]}")
    j = r.json()
    return base64.b64decode(j["audio_base64"]), j["alignment"]


def rot_ritmo(proj):
    return json.load(open(proj / "roteiro.json", encoding="utf-8")).get("ritmo", 1.0)


def dur(arq):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(arq)],
                                capture_output=True, text=True).stdout)


# nivelamento: cada voz do ElevenLabs sai num volume (Cartman -12 LUFS, Kyle -23). Compressor leve tira os picos dentro da fala,
# depois cada fala vai para o mesmo volume (ALVO) e um limitador segura os picos.
ALVO = -16.0
COMP = "acompressor=threshold=-22dB:ratio=3:attack=5:release=120:makeup=1"


def nivelar(src, dst):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    ganho = ALVO - float(m[-1]) if m and float(m[-1]) > -70 else 0.0
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-af",
                    f"volume={ganho:.2f}dB,alimiter=limit=0.89:attack=2:release=50:level=false,"
                    # corta o rabo: o alinhamento do ElevenLabs estica a última palavra e deixa estalo + silêncio no fim
                    "areverse,silenceremove=start_periods=1:start_threshold=-38dB:start_silence=0.04:detection=rms,areverse",
                    "-ar", "48000", "-ac", "1", str(dst)], check=True)


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    proj = Path(a[0]).resolve()
    refazer = set()
    pausa = 0.2
    ritmo = float(a[a.index("--ritmo") + 1]) if "--ritmo" in a else float(rot_ritmo(proj))
    if "--refazer" in a:
        refazer = {int(x) for x in a[a.index("--refazer") + 1].split(",")}
    if "--pausa" in a:
        pausa = float(a[a.index("--pausa") + 1])
    rot = json.load(open(proj / "roteiro.json", encoding="utf-8"))
    pack = json.load(open(RAIZ / "dialogo" / "elenco" / rot["pack"] / "pack.json", encoding="utf-8"))
    rg, k = regras(), chave()
    aud = proj / "audio"; aud.mkdir(exist_ok=True)
    cache_arq = aud / "cache.json"
    cache = json.load(open(cache_arq, encoding="utf-8")) if cache_arq.exists() else {}
    falas, lista, pausas, t = [], [], [], 0.0
    tmp = Path(tempfile.mkdtemp())
    for i, f in enumerate(rot["falas"], 1):
        voz = pack["papeis"][f["papel"]]
        txt = falado(f["texto"], rg)
        h = hashlib.md5(json.dumps([txt, voz["voice_id"], voz.get("ajustes"), MODELO]).encode()).hexdigest()
        mp3, js = aud / f"fala_{i:02d}.mp3", aud / f"fala_{i:02d}.json"
        if i in refazer or cache.get(str(i)) != h or not mp3.exists() or not js.exists():
            print(f"[{i:02d}] {voz['nome']}: {f['texto']}")
            dados, al = tts(txt, voz, k)
            mp3.write_bytes(dados)
            json.dump(al, open(js, "w", encoding="utf-8"))
            cache[str(i)] = h
            json.dump(cache, open(cache_arq, "w", encoding="utf-8"), indent=1)
        al = json.load(open(js, encoding="utf-8"))
        ws = palavras_com_tempo(f["texto"], al)
        # corta o silêncio de antes e depois da fala
        c0 = max(0.0, ws[0]["ini"] - 0.04)
        c1 = min(dur(mp3), ws[-1]["fim"] + 0.12)
        bruto, wav = tmp / f"{i:02d}b.wav", tmp / f"{i:02d}.wav"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{c0:.3f}", "-to", f"{c1:.3f}", "-i",
                        str(mp3), "-af", f"atempo={ritmo},{COMP}", "-ar", "48000", "-ac", "1", str(bruto)], check=True)
        nivelar(bruto, wav)
        d = dur(wav)
        for w in ws:
            w["ini"] = round(t + (w["ini"] - c0) / ritmo, 3); w["fim"] = round(min(t + d, t + (w["fim"] - c0) / ritmo), 3)
            w["ini"] = min(w["ini"], w["fim"])
        falas.append({"i": i, "papel": f["papel"], "pose": f.get("pose", "neutro"), "ini": round(t, 3), "fim": round(t + d, 3),
                      "palavras": ws})
        lista.append(wav)
        pausas.append(float(f.get("pausa_depois", pausa)))   # "pausa_depois" no roteiro.json: respiro maior (troca de esquete)
        t += d + pausas[-1]
    sils = {}
    for p in set(pausas):
        sils[p] = tmp / f"sil_{p:.3f}.wav"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
                        "-t", str(p), str(sils[p])], check=True)
    txt = tmp / "lista.txt"
    with open(txt, "w", encoding="utf-8") as fh:
        for j, w in enumerate(lista):
            fh.write(f"file '{w.as_posix()}'\n")
            if j < len(lista) - 1:
                fh.write(f"file '{sils[pausas[j]].as_posix()}'\n")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(txt),
                    "-c", "pcm_s16le", str(aud / "voz.wav")], check=True)
    total = round(dur(aud / "voz.wav"), 3)
    json.dump({"total": total, "falas": falas}, open(proj / "tempos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    n = sum(len(f["palavras"]) for f in falas)
    print(f"ok: {len(falas)} falas, {n} palavras, {total:.1f} s ({n / total * 60:.0f} palavras/min)")


if __name__ == "__main__":
    main()
