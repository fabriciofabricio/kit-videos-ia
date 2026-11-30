"""Gera audio/legendas.js (legenda palavra a palavra) a partir de audio/palavras.json.

Uso: python ferramentas/gerar_legendas.py <variante>
A legenda vai para a mesma pasta de áudio da variante (comum/audio, ou variantes/<v>/audio se ela tiver narração própria).
Palavras de 1-2 letras grudam na seguinte. As grafias que o Whisper erra ficam em audio.corrige no config.
"""
import json
import re
import sys

from projeto import base_audio, cfg

var = sys.argv[1]
A = base_audio(var) / "audio"
CORRIGE = cfg(var).get("audio", {}).get("corrige", {})
# a voz fala a grafia FALADA da marca (marca.json > pronuncia), mas a legenda mostra sempre a grafia oficial.
# MARCA_RX casa a grafia falada (ex.: "Faciáliti"); ajuste "legenda_rx" no marca.json se a sua marca precisar.
import sys as _s
from pathlib import Path as _P
_s.path.insert(0, str(_P(__file__).resolve().parents[3])); from kit.config import marca as _marca  # noqa: E402
_M = _marca()
MARCA_NOME, MARCA_SITE = _M["nome"], _M.get("site", "")
MARCA_RX = re.compile(_M.get("legenda_rx") or re.escape(MARCA_NOME), re.I)
ws = json.loads((A / "palavras.json").read_text(encoding="utf-8"))
# site falado (ex.: "Marca ponto com ponto bêérri") vira uma palavra só na legenda: MARCA_SITE
SITE_RX = re.compile(r"^(ponto|\.?com|\.?br|b[eêé]+[eé]?r+[ie]?|b[eêé]|[eé]r+[ei]|ponto\.com(\.br)?)$", re.I)
i = 0
while i < len(ws):
    if MARCA_RX.search(ws[i]["w"]):
        j, viu_com = i + 1, False
        while j < len(ws) and j - i <= 7 and SITE_RX.match(ws[j]["w"].strip(".,!?").lower()):
            viu_com |= "com" in ws[j]["w"].lower()
            j += 1
        if viu_com:
            pont = re.search(r"[.,!?]*$", ws[j - 1]["w"]).group()
            ws[i:j] = [{"w": MARCA_SITE + pont, "a": ws[i]["a"], "b": ws[j - 1]["b"]}]
    i += 1
grupos, buf = [], None
for w in ws:
    txt = CORRIGE.get(w["w"], w["w"])
    if not (MARCA_SITE and txt.startswith(MARCA_SITE)):
        txt = MARCA_RX.sub(MARCA_NOME, txt)
    if buf is None:
        buf = {"w": txt, "a": w["a"], "b": w["b"]}
    else:
        buf["w"] += " " + txt; buf["b"] = w["b"]
    if len(txt.strip(".,?!")) > 2 or txt.endswith((".", "?", ",")):
        grupos.append(buf); buf = None
if buf:
    grupos.append(buf)
for i, g in enumerate(grupos):
    prox = grupos[i + 1]["a"] if i + 1 < len(grupos) else g["b"] + 0.6
    g["z"] = round(min(prox, g["b"] + 0.45), 3)
(A / "legendas.js").write_text("window.LEG = " + json.dumps(grupos, ensure_ascii=False) + ";\n", encoding="utf-8")
print(f"{A / 'legendas.js'}: {len(grupos)} trechos")
