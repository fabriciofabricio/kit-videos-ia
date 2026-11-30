"""Confere o vídeo final de uma variante e gera a folha de conferência.

Uso: python ferramentas/verificar.py <variante>
Checa: formato (1080x1920, 30 fps, com áudio), duração = T.fim, última palavra audível (não cortada),
efeitos sonoros presentes, nenhum quadro preto nas trocas de cena.
Gera out/<variante>_conferencia.jpg: um quadro no meio de cada cena, com o tempo e o nome da cena.
Sai com código 1 se algo falhar.
"""
import json
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from projeto import BUILD, OUT, base_audio, cfg

var = sys.argv[1]
c = cfg(var); T = c["T"]
mp4 = OUT / f"{var}.mp4"
ok = True


def falha(msg):
    global ok
    ok = False
    print("  FALHA:", msg)


def probe(*args):
    return subprocess.run(["ffprobe", "-v", "error", *args, "-of", "default=nw=1:nk=1", str(mp4)],
                          capture_output=True, text=True).stdout.split()


if not mp4.exists():
    sys.exit(f"não existe {mp4}")
print(f"conferindo {mp4.name}")
w, h, fps = probe("-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate")
dur = float(probe("-show_entries", "format=duration")[0])
tem_audio = bool(probe("-select_streams", "a", "-show_entries", "stream=codec_name"))
print(f"  {w}x{h} {fps} fps, {dur:.2f} s, áudio: {'sim' if tem_audio else 'NÃO'}")
if (w, h) != ("1080", "1920"): falha("resolução diferente de 1080x1920")
if fps != "30/1": falha("fps diferente de 30")
if not tem_audio: falha("sem áudio")
if abs(dur - T["fim"]) > 0.15: falha(f"duração {dur:.2f} s diferente de T.fim {T['fim']} s")

# áudio do mp4 final
wav = BUILD / var / "conferencia.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-vn", "-ac", "1", "-ar", "48000", str(wav)], check=True)
wf = wave.open(str(wav)); sr = wf.getframerate()
x = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768; wf.close()
db = lambda a, b: 20 * np.log10(np.sqrt(np.mean(x[int(a * sr):int(b * sr)] ** 2)) + 1e-9)
ult = json.loads((base_audio(var) / "audio" / "palavras.json").read_text(encoding="utf-8"))[-1]
v = db(ult["a"], min(ult["b"], dur))
print(f"  última palavra \"{ult['w']}\" ({ult['a']:.2f}-{ult['b']:.2f} s): {v:.1f} dB")
if v < -35: falha("a última palavra está muda ou cortada")
if ult["b"] > dur: falha("o vídeo termina antes do fim da fala")
for nome, t, vol in c.get("sfx", []):
    pico = np.abs(x[int(t * sr):int((t + .06) * sr)]).max()
    if pico < vol * 0.5: falha(f"efeito {nome} em {t} s não aparece no áudio (pico {pico:.3f})")
if c.get("sfx"): print(f"  {len(c['sfx'])} efeitos sonoros: ok")

# um quadro no meio de cada cena
cenas = sorted((t, k) for k, t in T.items() if isinstance(t, (int, float)) and k != "fim")
marcas = [(0.5, "inicio")] + [((a + b) / 2, k) for (a, k), (b, _) in zip(cenas, cenas[1:] + [(T["fim"], "fim")]) if b - a > 0.4]
quadros = []
for t, nome in marcas:
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(mp4), "-frames:v", "1", "-f", "image2pipe",
                        "-vcodec", "png", "-"], capture_output=True)
    im = Image.open(__import__("io").BytesIO(r.stdout)).convert("RGB")
    if np.asarray(im).mean() < 8: falha(f"quadro preto em {t:.2f} s ({nome})")
    quadros.append((t, nome, im.resize((216, 384))))
try:
    fonte = ImageFont.truetype("arial.ttf", 15)
except OSError:
    fonte = ImageFont.load_default()
cols = 8
rows = (len(quadros) + cols - 1) // cols
folha = Image.new("RGB", (cols * 216, rows * 404), (20, 20, 20))
d = ImageDraw.Draw(folha)
for i, (t, nome, im) in enumerate(quadros):
    x0, y0 = (i % cols) * 216, (i // cols) * 404
    folha.paste(im, (x0, y0 + 20))
    d.text((x0 + 4, y0 + 2), f"{t:.1f}s {nome}", fill=(255, 255, 255), font=fonte)
folha.save(OUT / f"{var}_conferencia.jpg", quality=88)
print(f"  folha de conferência: out/{var}_conferencia.jpg ({len(quadros)} quadros)")
print("OK" if ok else "COM FALHAS")
sys.exit(0 if ok else 1)
