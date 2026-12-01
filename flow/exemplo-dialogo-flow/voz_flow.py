"""cr01 v2: troca a voz que o gerador de vídeo inventou em cada clipe pela voz do personagem (pack dialogo/elenco/cr01), SEM mudar o tempo.
Clipe videos/Dxx.mp4 -> áudio -> ElevenLabs audio-isolation (só a voz) -> speech-to-speech na voz do papel -> voz/Dxx.wav
(mesma duração do clipe; a boca do clipe continua batendo). Também transcreve a fala do clipe (faster-whisper) para conferir o texto.
python cr01/flow-v2/voz_flow.py [D06,D07]   (sem lista = todos os clipes com fala que já têm vídeo; pula os prontos, --refazer)
"""
import io, json, subprocess, sys
from pathlib import Path
import requests

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "dialogo" / "ferramentas")); _a = sys.argv; sys.argv = ["x"]
import vozes  # noqa: E402
sys.argv = _a
API = "https://api.elevenlabs.io/v1"


def ff(*a):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, a)], check=True)


def isolar(wav, k):
    with open(wav, "rb") as f:
        r = requests.post(f"{API}/audio-isolation", headers={"xi-api-key": k}, files={"audio": ("a.wav", f, "audio/wav")},
                          timeout=300)
    r.raise_for_status()
    return r.content


def trocar(audio, voz, k):
    aj = dict(voz.get("ajustes", {}))
    aj.pop("speed", None)
    r = requests.post(f"{API}/speech-to-speech/{voz['voice_id']}", headers={"xi-api-key": k},
                      params={"output_format": "mp3_44100_192"},
                      data={"model_id": "eleven_multilingual_sts_v2", "voice_settings": json.dumps(aj),
                            "remove_background_noise": "true"},
                      files={"audio": ("v.mp3", io.BytesIO(audio), "audio/mpeg")}, timeout=300)
    r.raise_for_status()
    return r.content


def transcrever(wav):
    from faster_whisper import WhisperModel
    global _W
    if "_W" not in globals():
        _W = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = _W.transcribe(str(wav), language="pt", word_timestamps=True)
    pal = [(w.start, w.end, w.word.strip()) for s in segs for w in s.words]
    return pal


def main():
    lote = {"videos": [v for arq in sorted(AQUI.glob("lote-flow*.json"))
                       for v in json.loads(arq.read_text(encoding="utf-8"))["videos"]]}
    pack = json.loads((RAIZ / "dialogo" / "elenco" / AQUI.parent.name / "pack.json").read_text(encoding="utf-8"))["papeis"]
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    so = set(args[0].split(",")) if args else None
    refazer = "--refazer" in sys.argv
    k = vozes.chave()
    pasta = AQUI / "voz"; pasta.mkdir(exist_ok=True)
    rel = json.loads((pasta / "transcricoes.json").read_text(encoding="utf-8")) if (pasta / "transcricoes.json").exists() else {}
    for v in lote["videos"]:
        cod, papel = v["codigo"], v.get("papel")
        mp4 = AQUI / "videos" / f"{cod}.mp4"
        if not papel or (so and cod not in so) or not mp4.exists():
            continue
        out = pasta / f"{cod}.wav"
        if out.exists() and not refazer:
            continue
        bruto = pasta / f"{cod}_orig.wav"
        # audio-isolation exige >= 4,6 s (clipe do Omni pode ter 3-4 s): completa com silêncio NO FIM (o tempo não muda)
        ff("-i", mp4, "-vn", "-ac", "1", "-ar", "44100", "-af", "apad=whole_dur=5", bruto)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                                   capture_output=True, text=True).stdout)          # duração do CLIPE (sem o silêncio extra)
        limpa = isolar(bruto, k)
        (pasta / f"{cod}_orig_isolada.mp3").write_bytes(limpa)
        nova = trocar(limpa, pack[papel], k)
        tmp = pasta / f"{cod}_sts.mp3"; tmp.write_bytes(nova)
        ff("-i", tmp, "-af", f"apad,atrim=0:{dur:.3f}", "-ac", "1", "-ar", "48000", out)   # mesma duração do clipe
        pal = transcrever(pasta / f"{cod}_orig_isolada.mp3")
        dito = " ".join(w for _, _, w in pal)
        rel[cod] = {"papel": papel, "pedido": v["fala"], "clipe_disse": dito,
                    "palavras": [[round(a, 2), round(b, 2), w] for a, b, w in pal]}
        print(f"{cod} ({papel}): pedido: {v['fala']!r}\n      clipe disse: {dito!r}  ({pal[0][0]:.2f}-{pal[-1][1]:.2f} s)" if pal
              else f"{cod}: o clipe não falou nada!", flush=True)
    (pasta / "transcricoes.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
