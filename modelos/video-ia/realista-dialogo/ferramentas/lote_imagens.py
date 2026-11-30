"""Vídeo-diálogo PS2 (receita do ia5): monta o lote-imagens.json (fichas + planos) a partir do imagens.json do projeto.
Uso (na raiz do kit):  python <projeto>/ferramentas/lote_imagens.py
Depois:  python chatgpt/chatgpt.py lote <projeto>/lote-imagens.json --so R1,R2,R3   (fichas: PARAR e pedir aprovação)
         python chatgpt/chatgpt.py lote <projeto>/lote-imagens.json --so N01,N02,... (planos, só depois das fichas aprovadas)
Regras que vieram do ia5 (ver docs/PROCESSO-VIDEO-PS2-DIALOGO.md):
- todo plano anexa a FICHA de cada personagem que aparece + a imagem de referência do CENÁRIO (consistência);
- o bloco de estilo PS2 vai inteiro no fim de todo prompt (descrever o PS2 em detalhe funcionou; anexar quadro de
  vídeo "3D moderno" como estilo puxava o visual para longe do PS2);
- imagem que anexa outra do MESMO lote (ex.: R3 <- R1) precisa ir numa 2ª chamada com --so (o lote roda abas em paralelo).
"""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent


def main():
    d = json.loads((BASE / "imagens.json").read_text(encoding="utf-8"))
    pers, cen = d["personagens"], d["cenarios"]
    fichas = []
    for f in d.get("fichas", []):
        fichas.append({"codigo": f["codigo"], "anexos": f.get("anexos", []),
                       "prompt": f"{f['texto']}\nRENDER STYLE (most important): {d['estilo_ficha']}\n{d['folha_ficha']}"})
    planos = []
    for p in d.get("planos", []):
        refs = [(pers[k]["ficha"], pers[k]["desc"]) for k in p.get("quem", [])]
        c = cen.get(p.get("cenario")) if p.get("cenario") else None
        if c and c.get("ref") and c["ref"] != p["codigo"]:
            refs.append((c["ref"], c["desc_ref"]))
        leg = "; ".join(f"attached image {k + 1} = {n}" for k, (_, n) in enumerate(refs))
        texto = (f"{leg}.\n" if refs else "") + (c["texto"] + " " if c else "") + p["texto"] + "\n" + d["estilo_cena"]
        planos.append({"codigo": p["codigo"], "anexos": [r for r, _ in refs], "prompt": texto})
    lote = {"nome": BASE.name, "saida": "imagens", "formato": "9:16", "conversa_por_imagem": True, "modelo": "", "pausa_s": [15, 40],
            "chats": [{"nome": "fichas", "anexos": [], "contexto": "", "imagens": fichas},
                      {"nome": "planos", "anexos": [], "contexto": "", "imagens": planos}]}
    (BASE / "lote-imagens.json").write_text(json.dumps(lote, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"lote-imagens.json: {len(fichas)} fichas ({','.join(f['codigo'] for f in fichas)}), "
          f"{len(planos)} planos ({','.join(p['codigo'] for p in planos)})")


if __name__ == "__main__":
    main()
