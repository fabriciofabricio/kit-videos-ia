"""Gera a narracao (edge-tts) e as marcacoes de tempo de cada palavra (faster-whisper).

Uso:
  python gerar_voz.py <pasta-da-variante>                          (voz sintética a partir do narracao.txt)
  python gerar_voz.py <pasta-da-variante> --arquivo narracao.mp3    (narração pronta: ElevenLabs, locutor)

Le  <variante>/narracao.txt   (texto falado; pode ter grafia fonetica, ex. "Kóves")
Gera <variante>/audio/voz.wav  e  <variante>/audio/palavras.json
Voz e velocidade: primeira linha opcional do narracao.txt no formato
  # voz=pt-BR-AntonioNeural rate=+8%
"""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

import edge_tts
from faster_whisper import WhisperModel

var = Path(sys.argv[1])
arquivo = None
if "--arquivo" in sys.argv:
    arquivo = Path(sys.argv[sys.argv.index("--arquivo") + 1])

out = var / "audio"
out.mkdir(exist_ok=True)
wav = out / "voz.wav"
if arquivo:
    # narração pronta (ElevenLabs, locutor): mantém as pausas do take, só corta o silêncio
    # do começo, deixa 0,15 s de respiro e normaliza para -16 LUFS
    filtro = "silenceremove=start_periods=1:start_threshold=-45dB,adelay=150:all=1,"
    fonte = arquivo
else:
    lines = (var / "narracao.txt").read_text(encoding="utf-8").splitlines()
    voice, rate = "pt-BR-AntonioNeural", "+0%"
    if lines and lines[0].startswith("#"):
        for kv in lines[0][1:].split():
            k, v = kv.split("=", 1)
            if k == "voz": voice = v
            if k == "rate": rate = v
        lines = lines[1:]
    text = " ".join(l.strip() for l in lines if l.strip())
    fonte = out / "voz_tts.mp3"
    asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(str(fonte)))
    # voz sintética: também encurta pausas longas
    filtro = ("silenceremove=start_periods=1:start_threshold=-45dB:stop_periods=-1:stop_duration=0.32"
              ":stop_threshold=-42dB:stop_silence=0.24,adelay=150:all=1,")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(fonte), "-af",
                filtro + "loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000",
                "-ac", "2", str(wav)], check=True)

m = WhisperModel("medium", device="cpu", compute_type="int8")
segs, _ = m.transcribe(str(wav), language="pt", word_timestamps=True, vad_filter=False)
words = [{"w": w.word.strip(), "a": round(w.start, 3), "b": round(w.end, 3)} for s in segs for w in s.words]
(out / "palavras.json").write_text(json.dumps(words, ensure_ascii=False, indent=0), encoding="utf-8")
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)],
                           capture_output=True, text=True).stdout)
print(f"{wav}  {dur:.2f}s  {len(words)} palavras")
print(" ".join(f"{x['w']}@{x['a']:.2f}" for x in words))
