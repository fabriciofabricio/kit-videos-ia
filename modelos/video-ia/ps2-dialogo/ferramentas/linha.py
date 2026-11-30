"""Vídeo-diálogo PS2 (receita do ia5): linha do tempo do plano a plano (planos.json + tempos.json), usada pelo empacotar.py e pelo montar.py.

Plano com voz (fala, ou ação/reação por cima de uma fala com "palavras") cobre a voz de src_ini até o src_ini do próximo
plano com voz. Plano sem voz (ação/reação/cod com "dur") entra como silêncio de "dur" s entre dois planos com voz.
"""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
CAUDA = 0.6


def carregar():
    planos = json.loads((BASE / "planos.json").read_text(encoding="utf-8"))["planos"]
    tem = json.loads((BASE / "tempos.json").read_text(encoding="utf-8"))
    falas = {f["i"]: f for f in tem["falas"]}
    T = tem["total"]
    for p in planos:
        p["voz"] = "fala" in p
        if p["voz"]:
            f = falas[p["fala"]]
            a = (p.get("palavras") or [0, None])[0]
            p["src_ini"] = f["ini"] if a == 0 else f["palavras"][a]["ini"] - 0.04
    voz = [p for p in planos if p["voz"]]
    for k, p in enumerate(voz):
        p["src_fim"] = voz[k + 1]["src_ini"] if k + 1 < len(voz) else T + CAUDA
        p["dur"] = round(p["src_fim"] - p["src_ini"], 3)
    t = 0.0
    for p in planos:
        p["ini"] = round(t, 3)
        t += p["dur"]
    return planos, falas, T, round(t, 3)


def palavras_saida(planos, falas):
    """[(fala, palavra, ini_saida, fim_saida)] na linha do tempo final."""
    voz = [p for p in planos if p["voz"]]
    out = []
    for n, f in sorted(falas.items()):
        for w in f["palavras"]:
            p = next((q for q in voz if q["src_ini"] - 0.05 <= w["ini"] < q["src_fim"]), None)
            if p is None:
                continue
            out.append((n, w["t"], p["ini"] + w["ini"] - p["src_ini"], p["ini"] + w["fim"] - p["src_ini"]))
    return out


if __name__ == "__main__":
    planos, falas, T, total = carregar()
    for p in planos:
        print(f"{p['id']:5} {p['img']:5} {p['tipo']:6} {p['ini']:6.2f} +{p['dur']:.2f}  fala {p.get('fala', '-')}")
    print(f"total {total:.1f} s (voz {T:.1f} s)")
