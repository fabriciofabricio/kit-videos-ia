"""Cria a pasta de um vídeo novo da vertente IA (ia1, ia2...) a partir deste kit (modelos/video-ia/).
Uso (na raiz do kit):
  python modelos/video-ia/novo_projeto.py ia3 "Nome" --formato recriacao   # recriar referência só com música (receita do ia2)
  python modelos/video-ia/novo_projeto.py ia3 "Nome" --formato narracao    # anúncio com narração + apresentador (receita do ia1)
  python modelos/video-ia/novo_projeto.py ia4 "Nome" --formato cantado     # história CANTADA (Suno) + 3D + legenda TikTok (receita do ia3)
  python modelos/video-ia/novo_projeto.py ia6 "Nome" --formato ps2         # diálogo de personagens, cutscene PS2, lip-sync (receita do ia5)
  python modelos/video-ia/novo_projeto.py ia7 "Nome" --formato realista    # anúncio-diálogo FOTORREALISTA, lip-sync LTX-2.5 (receita do ia6;
                                                                             kit modelos/video-ia/realista-dialogo/, docs/PROCESSO-VIDEO-REALISTA-DIALOGO.md)
Copia: ferramentas/, colab/ia1_pipeline.py, fontes/, o cenas.json modelo do formato, o lote-gemini.json modelo e o escolhas.json.
Não copia imagens, áudio, saídas nem renders. Receitas: docs/PROCESSO-VIDEO-RECRIACAO.md, docs/PROCESSO-VIDEO-IA.md e
docs/PROCESSO-VIDEO-CANTADO.md e docs/PROCESSO-VIDEO-PS2-DIALOGO.md (formato ps2: kit em modelos/video-ia/ps2-dialogo/).
Cria também o ESTADO.md do vídeo (etapas + modo; kit/estado.py), que o /continuar usa para retomar.
"""
import argparse, json, shutil, sys
from pathlib import Path

KIT = Path(__file__).resolve().parent          # modelos/video-ia/
RAIZ = KIT.parent.parent                        # raiz do kit
sys.path.insert(0, str(RAIZ))
from kit.config import env, pasta_marca  # noqa: E402
from kit import estado  # noqa: E402
FONTES_WINDOWS = {"segoeui.ttf": "fontes", "arialbd.ttf": "fontes"}   # fontes da Microsoft: copiadas do Windows, não vêm no kit


def copiar_marca(dest, slug, produto_id=None):
    """Copia marcas/<slug>/ (marca.json + logos + resumo dos produtos, sem os prints) para <projeto>/marca/.
    Cada projeto guarda a marca com que foi feito; --produto grava o produto do vídeo em marca.json > produto_ativo."""
    if slug:
        src = RAIZ / "marcas" / slug
        if not (src / "marca.json").exists():
            sys.exit(f"marcas/{slug}/marca.json não existe: rode a skill /nova-marca")
    else:
        src = pasta_marca()
    shutil.copytree(src, dest / "marca", dirs_exist_ok=True, ignore=shutil.ignore_patterns("prints", "pagina.json"))
    m = json.loads((src / "marca.json").read_text(encoding="utf-8"))
    ids = [p.get("id") for p in (m.get("produtos") or []) if p.get("id") and not p["id"].startswith("id-do-produto")]
    if produto_id:
        if produto_id not in ids:
            shutil.rmtree(dest)
            sys.exit(f"produto '{produto_id}' não existe na marca (tem: {', '.join(ids) or 'nenhum'}). Cadastre com /nova-marca")
        m["produto_ativo"] = produto_id
        (dest / "marca" / "marca.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    elif len(ids) > 1 and not m.get("produto_principal") in ids:
        print(f"aviso: a marca tem {len(ids)} produtos e nenhum principal; use --produto ID")
    return m


def fontes_windows(pasta_fontes):
    for f in FONTES_WINDOWS:
        win = Path("C:/Windows/Fonts") / f
        if win.exists() and not (pasta_fontes / f).exists():
            shutil.copy2(win, pasta_fontes / f)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("nome")
    ap.add_argument("titulo", nargs="?", default="")
    ap.add_argument("--formato", choices=["recriacao", "narracao", "cantado", "ps2", "realista"], required=True)
    ap.add_argument("--marca", default=None, help="pasta em marcas/ (padrão: MARCA do .env)")
    ap.add_argument("--produto", default=None, help="id do produto em marca.json > produtos (padrão: produto_principal)")
    ap.add_argument("--modo", default=None, help="guiado | pede | automatico (padrão: preferencias.json, ver /modo)")
    ap.add_argument("--economia", default=None, help="sim | nao (padrão: preferencias.json)")
    a = ap.parse_args()
    dest = RAIZ / a.nome
    if dest.exists():
        sys.exit(f"{dest} já existe")
    if a.formato == "ps2":
        novo_ps2(dest, a)
    elif a.formato == "realista":
        novo_ps2(dest, a, kit_nome="realista-dialogo", exemplo="ia6e3", doc="docs/PROCESSO-VIDEO-REALISTA-DIALOGO.md")
    else:
        novo_padrao(dest, a)
    estado.criar(dest, a.formato, a.titulo, a.modo, a.economia)
    criar_etapa = {"narracao": 1, "recriacao": 3}.get(a.formato)
    if criar_etapa:
        estado.feita(dest, criar_etapa, "pasta criada")
    print()
    print(estado.ver(dest))


def novo_padrao(dest, a):
    pastas = ["imagens", "audio", "referencia", "colab", "saida/cenas", "revisao/folhas", "render"]
    for d in pastas:
        (dest / d).mkdir(parents=True)
    shutil.copytree(KIT / "ferramentas", dest / "ferramentas", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(KIT / "fontes", dest / "fontes")
    fontes_windows(dest / "fontes")
    m = copiar_marca(dest, a.marca, a.produto)
    shutil.copy2(KIT / "colab" / "ia1_pipeline.py", dest / "colab" / "ia1_pipeline.py")
    if a.formato == "narracao":       # telas montadas por código e batidas são do formato recriação
        for f in ("tela_c03.py",):
            (dest / "ferramentas" / f).unlink()

    cenas = json.loads((KIT / f"cenas-{a.formato}.json").read_text(encoding="utf-8"))
    cenas["projeto"] = f"{a.nome} - {a.titulo or a.nome}"
    if "marca" in cenas:
        arq = m.get("arquivos") or {}
        cenas["marca"] = {"nome": m["nome"], "site": m.get("site", ""), "arroba": m.get("arroba", ""),
                          "logo": "marca/" + (arq.get("logo") or "logo.png")}
    (dest / "cenas.json").write_text(json.dumps(cenas, ensure_ascii=False, indent=2), encoding="utf-8")
    lote = json.loads((KIT / "lote-gemini.json").read_text(encoding="utf-8"))
    lote["nome"] = a.nome
    (dest / "lote-gemini.json").write_text(json.dumps(lote, ensure_ascii=False, indent=2), encoding="utf-8")
    (dest / "escolhas.json").write_text(json.dumps(
        {"_nota": "take escolhido de cada cena; _cortes = usar só até N s; _vel_max = desacelerar no máximo N×; "
                  "_encaixar = cenas cujo clipe cabe INTEIRO na cena (Wan 2.2 com 1º e último quadro)",
         "_cortes": {}, "_vel_max": {}, "_encaixar": [], "_motivos": {}}, ensure_ascii=False, indent=2), encoding="utf-8")
    receita, exemplo = {"recriacao": ("docs/PROCESSO-VIDEO-RECRIACAO.md", "ia2"), "narracao": ("docs/PROCESSO-VIDEO-IA.md", "ia1"),
                        "cantado": ("docs/PROCESSO-VIDEO-CANTADO.md", "ia3")}[a.formato]
    print(f"criado {dest}\nReceita: {receita} (os JSONs de modelo trazem o exemplo real do {exemplo}, do projeto de origem).")


def novo_ps2(dest, a, kit_nome="ps2-dialogo", exemplo="ia5", doc="docs/PROCESSO-VIDEO-PS2-DIALOGO.md"):
    """Vídeo-diálogo PS2 (receita do ia5) ou FOTORREALISTA (receita do ia6, kit realista-dialogo): mesmo esqueleto."""
    kit = KIT / kit_nome
    for d in ["imagens", "audio", "referencia", "personagens", "colab/entrada_falas", "saida/falas", "saida/cenas", "render"]:
        (dest / d).mkdir(parents=True)
    shutil.copytree(kit / "ferramentas", dest / "ferramentas", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(kit / "fontes", dest / "fontes")
    fontes_windows(dest / "fontes")
    copiar_marca(dest, a.marca, a.produto)
    shutil.copy2(kit / "colab" / "ia1_pipeline.py", dest / "colab" / "ia1_pipeline.py")
    for f in ("planos.json", "imagens.json"):
        if (kit / "modelos" / f).exists():
            shutil.copy2(kit / "modelos" / f, dest / f)
    rot = json.loads((kit / "modelos" / "roteiro.json").read_text(encoding="utf-8"))
    rot["titulo"], rot["pack"] = f"{a.nome} - {a.titulo or a.nome}", a.nome
    (dest / "roteiro.json").write_text(json.dumps(rot, ensure_ascii=False, indent=1), encoding="utf-8")
    pack = RAIZ / "dialogo" / "elenco" / a.nome
    if not (pack / "pack.json").exists():
        pack.mkdir(parents=True, exist_ok=True)
        pk = json.loads((kit / "modelos" / "pack.json").read_text(encoding="utf-8")); pk["nome"] = a.nome
        (pack / "pack.json").write_text(json.dumps(pk, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"criado {dest} (+ dialogo/elenco/{a.nome}/pack.json)\nOs JSONs vêm com o EXEMPLO do {exemplo}: troque pelo roteiro novo.\n"
          f"Receita: {doc} (os JSONs de modelo trazem o exemplo real do {exemplo}, do projeto de origem).")


if __name__ == "__main__":
    main()
