"""Analisa a trilha para sincronizar os cortes com a música (usado no ia2).
Mostra: onde o som começa (silêncio inicial -> cenas.json "trilha_inicio"), os ataques (tempo:força),
o pulso estimado e, para cada corte atual do cenas.json, o ataque mais próximo (já no tempo do vídeo).
Uso (dentro de iaN/):  python ferramentas/batidas.py [audio/trilha.mp3]
Depois: escolha os cortes nos ataques fortes, subtraia o trilha_inicio e grave inicio/fim no cenas.json.
Conferência no vídeo pronto:  python ferramentas/batidas.py --conferir   (corte de imagem x ataque, em ms)
"""
import json, re, subprocess, sys
from pathlib import Path

import numpy as np
from numpy.fft import rfft

BASE = Path(__file__).resolve().parent.parent
SR = 22050


def ler(caminho):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(caminho), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.float32)


def ataques(x):
    n, h = 1024, 128
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::h] * np.hanning(n)
    S = np.log1p(np.abs(rfft(fr, axis=1)))
    flux = np.r_[0, np.maximum(0, np.diff(S, axis=0)).sum(1)]
    t = np.arange(len(flux)) * h / SR
    thr = np.percentile(flux, 90); w = int(0.12 * SR / h)
    pk = [i for i in range(w, len(flux) - w) if flux[i] > thr and flux[i] == flux[i - w:i + w + 1].max()]
    return t[pk], flux[pk] / flux[pk].max()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--conferir" in sys.argv:
        video = BASE / "render" / "final.mp4"
        x = ler(video); on, _ = ataques(x)
        print(f"som começa em {np.argmax(np.abs(x) > 10 ** (-40 / 20)) / SR:.3f} s")
        out = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf", "scale=180:-2,select='gt(scene,0.2)',metadata=print",
                              "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
        for c in (float(m) for m in re.findall(r"pts_time:([\d.]+)", out)):
            print(f"corte {c:6.2f} s -> ataque mais próximo a {(on[np.argmin(np.abs(on - c))] - c) * 1000:+5.0f} ms")
        return
    pj = json.loads((BASE / "cenas.json").read_text(encoding="utf-8"))
    trilha = BASE / (args[0] if args else pj.get("trilha", "audio/trilha.mp3"))
    x = ler(trilha)
    s0 = np.argmax(np.abs(x) > 10 ** (-40 / 20)) / SR
    print(f"som começa em {s0:.3f} s  -> sugestão: \"trilha_inicio\": {max(0, s0 - 0.03):.2f}")
    on, st = ataques(x)
    print("ataques (tempo na trilha : força 0-1):")
    print(" ".join(f"{a:.2f}:{b:.2f}" for a, b in zip(on, st)))
    fortes = on[st > 0.55]
    if len(fortes) > 3:
        d = np.diff(fortes); d = d[(d > 0.25) & (d < 1.2)]
        if len(d):
            print(f"intervalo típico entre ataques fortes: {np.median(d):.3f} s (pode ser meio pulso; o pulso real pode ser o dobro, "
                  f"{2 * np.median(d):.3f} s). Confira nos ataques: o pulso é o intervalo que se repete nos mais fortes.")
    ti = pj.get("trilha_inicio", 0)
    print(f"\ncortes atuais (tempo do vídeo; trilha_inicio={ti}) -> ataque forte mais próximo:")
    for c in pj["cenas"][1:]:
        a = c["inicio"] + ti
        j = np.argmin(np.abs(fortes - a)) if len(fortes) else None
        if j is not None:
            print(f"  {c['id']} {c['inicio']:6.2f} s -> ataque em {fortes[j] - ti:6.2f} s do vídeo ({(fortes[j] - a) * 1000:+.0f} ms)")


if __name__ == "__main__":
    main()
