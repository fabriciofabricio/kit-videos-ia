"""Corrige os tempos do Whisper pelo volume real da voz e (opcional) aumenta uma pausa.

Uso: python ferramentas/ajustar_tempos.py variantes/<nome> [--pausa SEG DUR]
  - Encaixa o começo de cada frase (fala que volta depois de >=0,18 s de silêncio) no começo real do som:
    o Whisper costuma atrasar 0,1-0,3 s essas palavras.
  - --pausa 3.2 1.0  insere 1,0 s de silêncio em 3,2 s (dentro de uma pausa) em audio/voz.wav
    e empurra todas as palavras depois disso. Rode logo depois do gerar_voz.py (ele recria o voz.wav).
"""
import json, sys, wave
from pathlib import Path
import numpy as np

var = Path(sys.argv[1]); A = var / "audio"
w = wave.open(str(A / "voz.wav")); sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).reshape(-1, ch); w.close()
x = raw.astype(np.float32).mean(1) / 32768
W = json.loads((A / "palavras.json").read_text(encoding="utf-8"))

hop = int(sr * 0.01); n = len(x) // hop
db = np.array([20 * np.log10(np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2)) + 1e-9) for i in range(n)])
voz = db > -45
ons, sil = [], 0
for i in range(n):
    if not voz[i]: sil += 1
    else:
        if sil >= 18: ons.append(round(i * 0.01, 3))
        sil = 0
for o in ons:
    cand = [w for w in W if -0.08 <= w["a"] - o <= 0.4]
    if cand:
        w0 = min(cand, key=lambda w: w["a"]); print(f"  {w0['w']:>16}: {w0['a']:.2f} -> {o:.2f}"); w0["a"] = o

# palavra marcada dentro de um silêncio -> vai para o próximo começo de fala (até 0,6 s depois)
for w in W:
    i0 = int(w["a"] / 0.01)
    if 0 <= i0 < n and not voz[max(0, i0 - 2):i0 + 3].any():
        prox = [o for o in ons if 0 < o - w["a"] <= 0.6]
        if prox: print(f"  {w['w']:>16}: {w['a']:.2f} -> {prox[0]:.2f} (estava no silêncio)"); w["a"] = prox[0]
    # palavra que "atravessa" um silêncio (começa antes e termina depois de um começo de fala)
    dentro = [o for o in ons if w["a"] + 0.2 < o < w["b"]]
    if dentro: print(f"  {w['w']:>16}: {w['a']:.2f} -> {dentro[0]:.2f} (atravessava o silêncio)"); w["a"] = dentro[0]

if "--pausa" in sys.argv:
    i = sys.argv.index("--pausa"); t0, dur = float(sys.argv[i + 1]), float(sys.argv[i + 2])
    k = int(t0 * sr)
    raw = np.concatenate([raw[:k], np.zeros((int(dur * sr), ch), dtype=np.int16), raw[k:]])
    for w in W:
        if w["a"] >= t0: w["a"] = round(w["a"] + dur, 3); w["b"] = round(w["b"] + dur, 3)
    out = wave.open(str(A / "voz.wav"), "wb"); out.setnchannels(ch); out.setsampwidth(sw); out.setframerate(sr)
    out.writeframes(raw.tobytes()); out.close()
    print(f"pausa de {dur}s inserida em {t0}s; duração nova {len(raw) / sr:.2f}s")
(A / "palavras.json").write_text(json.dumps(W, ensure_ascii=False, indent=0), encoding="utf-8")
