# -*- coding: utf-8 -*-
"""Busca nos roteiros coletados pelo canal.py os shorts que servem de molde para um personagem ou tema.

    python referencias/buscar.py "jaw|masculin|beard|rugged"          # regex no título + roteiro (inglês)
    python referencias/buscar.py "jaw|beard" --dur 20-60 --top 30
    python referencias/buscar.py --top 40                              # sem termo: os mais fortes do canal
    python referencias/buscar.py --ver x-5DsMoO1aI                     # mostra o roteiro de um short

Pontuação de encaixe: termo no título = 3, no gancho (1ª frase) = 2, no resto do roteiro = 1 por frase (máx. 4).
Força = percentil de views no canal (0–100), com bônus pelo percentil de views/dia (o que está em alta).
Ordena por encaixe e depois por força. Use a lista como pré-seleção; a escolha final é lendo os roteiros.
"""
import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

R = Path(__file__).resolve().parent


def carregar(canal):
    regs = []
    for f in (R / canal / "dados").glob("*.json"):
        r = json.loads(f.read_text(encoding="utf-8"))
        if r.get("erro") or r.get("tipo") != "short":
            continue
        dias = max(1, (date.today() - datetime.strptime(r["data"], "%Y%m%d").date()).days) if r.get("data") else 9999
        r["_vdia"] = (r.get("views") or 0) / dias
        r["_eng"] = 100 * ((r.get("likes") or 0) + (r.get("comentarios") or 0)) / r["views"] if r.get("views") else 0
        regs.append(r)
    for chave, nome in (("views", "_pv"), ("_vdia", "_pd")):
        ordem = sorted(regs, key=lambda r: r.get(chave) or 0)
        for i, r in enumerate(ordem):
            r[nome] = 100 * i / max(1, len(ordem) - 1)
    for r in regs:
        r["_forca"] = round(0.75 * r["_pv"] + 0.25 * r["_pd"])
    return regs


def encaixe(r, rx):
    if not rx:
        return 0
    s = 3 * bool(rx.search(r.get("titulo", "")))
    fr = r.get("frases") or []
    if fr and rx.search(fr[0]["txt"]):
        s += 2
    s += min(4, sum(1 for f in fr[1:] if rx.search(f["txt"])))
    return s


def ver(regs, vid):
    r = next((x for x in regs if x["id"] == vid), None)
    if not r:
        sys.exit("id não encontrado")
    print(f"{r['titulo']}\nhttps://www.youtube.com/shorts/{r['id']} · {r.get('duracao')} s · {r.get('views'):,} views · "
          f"força {r['_forca']}\n")
    for f in r.get("frases") or []:
        print(f"{f['ini']:6.1f}–{f['fim']:5.1f}  {f['txt']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("termo", nargs="?", help="regex (inglês), ex.: \"jaw|beard|masculin\"")
    ap.add_argument("--canal", default="qoves")
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--dur", help="faixa de duração em s, ex.: 20-60")
    ap.add_argument("--min-views", type=int, default=0)
    ap.add_argument("--ver", help="id do short para mostrar o roteiro")
    a = ap.parse_args()
    regs = carregar(a.canal)
    if a.ver:
        return ver(regs, a.ver)
    rx = re.compile(a.termo, re.I) if a.termo else None
    lo, hi = (map(float, a.dur.split("-")) if a.dur else (0, 1e9))
    sel = []
    for r in regs:
        if not (lo <= (r.get("duracao") or 0) <= hi) or (r.get("views") or 0) < a.min_views:
            continue
        r["_enc"] = encaixe(r, rx)
        if rx and r["_enc"] == 0:
            continue
        sel.append(r)
    sel.sort(key=lambda r: (r["_enc"], r["_forca"]), reverse=True)
    print(f"{len(sel)} shorts encontrados (de {len(regs)}). Mostrando {min(a.top, len(sel))}.\n")
    print(f"{'enc':>3} {'força':>5} {'views':>11} {'v/dia':>8} {'eng%':>5} {'dur':>4}  id           título | gancho")
    for r in sel[:a.top]:
        g = (r.get("frases") or [{"txt": "(sem fala)"}])[0]["txt"]
        print(f"{r['_enc']:>3} {r['_forca']:>5} {r.get('views') or 0:>11,} {r['_vdia']:>8,.0f} {r['_eng']:>5.1f} "
              f"{r.get('duracao') or 0:>4}  {r['id']}  {r['titulo'][:60]} | {g[:90]}")


if __name__ == "__main__":
    main()
