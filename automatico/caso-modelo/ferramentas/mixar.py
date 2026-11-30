"""Mistura a voz com os efeitos sonoros do config (sfx) -> build/<variante>/mix.wav

Uso: python ferramentas/mixar.py <variante>
sfx no config: [["arquivo_sem_extensao", tempo_s, volume_pico], ...]  (arquivos .wav em audio/sfx/)
Volume de referência: no short original o tique tem ~20% do pico da voz.
"""
import sys
import wave

import numpy as np

from projeto import BUILD, base_audio, cfg, pasta_sfx


def le(p):
    w = wave.open(str(p)); sr, ch = w.getframerate(), w.getnchannels()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32).reshape(-1, ch) / 32768
    w.close(); return x, sr


var = sys.argv[1]
c = cfg(var)
voz, sr = le(base_audio(var) / "audio" / "voz.wav")
mixv = voz.copy()
for nome, t, vol in c.get("sfx", []):
    s, ssr = le(pasta_sfx(var) / f"{nome}.wav")
    s = s.mean(1)
    if ssr != sr:
        s = np.interp(np.arange(0, len(s), ssr / sr), np.arange(len(s)), s)
    s = s / (np.abs(s).max() + 1e-9) * vol
    k = int(t * sr); e = min(len(mixv), k + len(s))
    mixv[k:e] += s[:e - k, None]
mixv = np.clip(mixv, -1, 1)
dst = BUILD / var / "mix.wav"
dst.parent.mkdir(parents=True, exist_ok=True)
out = wave.open(str(dst), "wb"); out.setnchannels(mixv.shape[1]); out.setsampwidth(2); out.setframerate(sr)
out.writeframes((mixv * 32767).astype(np.int16).tobytes()); out.close()
print(f"{dst.name}: voz + {len(c.get('sfx', []))} efeitos")
