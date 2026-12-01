"""Confere se o áudio do vídeo FINAL está no lugar certo em cada plano de fala: compara o contorno do áudio final com o da
voz original do clipe (voz/<cod>_orig_isolada.mp3) nos mesmos instantes do clipe. Defasagem ≈ 0 = sincronizado.
python flow/conferir_montagem.py <pasta flow-v2> <video final> [velocidade]
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

pasta, final = Path(sys.argv[1]), sys.argv[2]
vel = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
SR, HOP = 16000, 160


def env(arq, ss=None, dur=None, tempo=None):
    a = ["ffmpeg", "-hide_banner", "-loglevel", "error"] + (["-ss", f"{ss:.3f}"] if ss is not None else []) + \
        (["-t", f"{dur:.3f}"] if dur is not None else []) + ["-i", str(arq)]
    a += (["-af", f"atempo={tempo}"] if tempo else []) + ["-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    x = np.frombuffer(subprocess.run(a, capture_output=True).stdout, np.int16).astype(np.float32) / 32768
    return np.array([np.sqrt(np.mean(x[i:i + HOP] ** 2)) for i in range(0, len(x) - HOP, HOP)])


for p in json.loads((pasta / "render" / "planos.json").read_text(encoding="utf-8")):
    if not p.get("fala"):
        continue
    cod, t, d, ini = p["c"], p["t"], p["dur"], p["ini_clip"]
    f = env(final, t / vel, d / vel, tempo=1 / vel if vel != 1 else None)     # trecho do final, de volta à velocidade 1
    o = env(pasta / "voz" / f"{cod}_orig_isolada.mp3", ini, d)
    m = min(len(f), len(o))
    if m < 30:
        continue
    a, b = f[:m] - f[:m].mean(), o[:m] - o[:m].mean()
    cc = np.correlate(a, b, "full")
    lag = (cc.argmax() - (m - 1)) * HOP / SR
    c = cc.max() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9)
    print(f"{cod} t={t / vel:6.2f}s  defasagem {lag:+.3f}s  correlação {c:.2f}" + ("  <-- DESLOCADO" if abs(lag) > 0.06 else ""))
