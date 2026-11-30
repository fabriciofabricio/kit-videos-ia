"""Alinhamento do Suno -> tempos.json no formato do vozes.py (cada linha cantada = uma "fala"). Usado no cantado realista
do lote de criativos (docs/exemplos/LOTE-10-CRIATIVOS.md).

Entrada: <projeto>/audio/palavras_suno.txt, uma linha cantada por linha, cada palavra como  palavra@ini-fim  (segundos).
Uma linha  "#DROP a-b"  vira uma fala sem palavras (trecho instrumental com plano próprio).

Uso (dentro do projeto):  python ferramentas/tempos_suno.py --total 67.4 [--papel cantor]
  --total = fim do trecho usado da música (s).
"""
import argparse, json
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--total", type=float, required=True, help="fim do trecho usado da música, em segundos")
ap.add_argument("--papel", default="cantor", help="papel de quem canta (o mesmo do roteiro)")
a = ap.parse_args()
B = Path(__file__).resolve().parent.parent
falas = []
for l in (B / "audio" / "palavras_suno.txt").read_text(encoding="utf-8").splitlines():
    if not l.strip():
        continue
    if l.startswith("#DROP"):
        ini, fim = map(float, l.split()[1].split("-"))
        falas.append({"i": len(falas) + 1, "papel": "drop", "ini": ini, "fim": fim, "palavras": []}); continue
    ps = []
    for w in l.split():
        t, r = w.rsplit("@", 1); ini, fim = map(float, r.split("-"))
        ps.append({"t": t, "ini": ini, "fim": fim})
    falas.append({"i": len(falas) + 1, "papel": a.papel, "ini": ps[0]["ini"] - 0.06, "fim": ps[-1]["fim"], "palavras": ps})
json.dump({"total": a.total, "falas": falas}, open(B / "tempos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(falas), "falas;", " | ".join(f"{f['i']}:{f['ini']:.2f}" for f in falas))
