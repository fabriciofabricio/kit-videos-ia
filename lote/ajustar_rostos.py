"""python lote/ajustar_rostos.py crNN  (depois do bocas.py): em cada plano de fala com mais de um rosto detectado,
define "falantes" (quem fala) e "ouvintes" (os outros) pelos índices do bocas.json (esquerda -> direita), usando a posição
escrita no "quem" ("on the left" / "on the right" / "center"); sem posição, o maior rosto é quem fala.
Plano de fala com 1 rosto só: tira "ouvintes" (o escolher_takes mede só esse rosto)."""
import json, sys
from pathlib import Path

B = Path(__file__).resolve().parent.parent / sys.argv[1]
d = json.loads((B / "planos.json").read_text(encoding="utf-8"))
bocas = json.loads((B / "bocas.json").read_text(encoding="utf-8"))
for p in d["planos"]:
    if p["tipo"] != "fala":
        continue
    rs = bocas.get(p["id"], [])
    if len(rs) <= 1:
        p.pop("ouvintes", None); p.pop("falantes", None)
        continue
    q = p["quem"].lower()
    if "fala_idx" in p:          # escolha manual (definir.py), conferida no revisao_bocas_ids.jpg
        f = p["fala_idx"]
    elif " on the left" in q:
        f = 0
    elif " on the right" in q:
        f = len(rs) - 1
    elif "center" in q or "middle" in q:
        f = len(rs) // 2
    else:
        f = max(range(len(rs)), key=lambda k: rs[k][2] * rs[k][3])
    p["falantes"], p["ouvintes"] = [f], [k for k in range(len(rs)) if k != f]
    print(f"{p['id']}: {len(rs)} rostos, fala {f}")
(B / "planos.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
