"""Gera ia1/colab/ia1_entrada.zip (cenas.json + imagens das cenas e do doutor + narração) e o notebook ia1_colab.ipynb.
ANTES: python ferramentas/escolher_modelo.py (cada cena i2v precisa do campo "modelo"; regras em docs/MODELOS-POR-CENA.md).
Uso (dentro de iaN/):  python ferramentas/empacotar.py                 # todas as cenas i2v
                       python ferramentas/empacotar.py --so C03,C04     # SÓ estas (refazer): no zip elas viram i2v (até tipo tela
                                                                        # com tela verde) e as outras ficam marcadas como prontas
Depois suba para o Google Drive, na pasta  Meu Drive/ia1/ :  ia1_entrada.zip, colab/ia1_pipeline.py e colab/ia1_colab.ipynb
"""
import json, sys, zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
COLAB = BASE / "colab"


def zipar():
    cenas = json.loads((BASE / "cenas.json").read_text(encoding="utf-8"))
    so = set(sys.argv[sys.argv.index("--so") + 1].split(",")) if "--so" in sys.argv else set()
    doutor = bool(cenas.get("apresentador")) and not so
    if so:                                   # rodada de refação: o pipeline só anima o que for tipo i2v
        for c in cenas["cenas"]:
            if c["id"] in so:
                c["tipo"] = "i2v"
                c.setdefault("modelo", "wan22")    # tela/still refeita como animação: Wan 2.2 (troque no cenas.json se quiser)
            elif c.get("tipo") == "i2v":
                c["tipo"] = "i2v_feito"
    sem = [c["id"] for c in cenas["cenas"] if c.get("tipo") == "i2v" and not c.get("modelo")]
    if sem:
        sys.exit(f"cenas sem modelo escolhido: {', '.join(sem)}\nRode antes: python ferramentas/escolher_modelo.py "
                 "(e confira a tabela; docs/MODELOS-POR-CENA.md)")
    ids = [c["id"] for c in cenas["cenas"] if c.get("tipo") == "i2v"] + (["D1", "D2"] if doutor else [])
    for c in cenas["cenas"]:
        if c.get("tipo") == "i2v" and c.get("ultimo"):
            ids.append(c["ultimo"])
    conta = {}
    for c in cenas["cenas"]:
        if c.get("tipo") == "i2v":
            conta[c["modelo"]] = conta.get(c["modelo"], 0) + 1
    print("modelos: " + ", ".join(f"{m} {q}" for m, q in sorted(conta.items())))
    zp = COLAB / "ia1_entrada.zip"
    faltam = []
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_STORED) as z:
        z.writestr("cenas.json", json.dumps(cenas, ensure_ascii=False, indent=1))
        if doutor:
            z.write(BASE / "audio" / "narracao.mp3", "audio/narracao.mp3")
        for i in ids:
            achou = sorted((BASE / "imagens").glob(i + ".*"))
            if achou:
                z.write(achou[0], "imagens/" + achou[0].name)
            else:
                faltam.append(i)
    print(f"{zp}  ({zp.stat().st_size / 1e6:.1f} MB)  cenas: {', '.join(ids) if so else len(ids)}")
    if so:
        print(f'Colab: cenas --takes 1 --so {",".join(sorted(so))} --refazer')
    if faltam:
        print("sem imagem (o Colab pula essas):", ", ".join(faltam))


def cel(tipo, texto):
    c = {"cell_type": tipo, "metadata": {}, "source": texto.strip("\n").splitlines(keepends=True)}
    if tipo == "code":
        c.update({"execution_count": None, "outputs": []})
    return c


def notebook():
    dados = json.loads((BASE / "cenas.json").read_text(encoding="utf-8"))
    doutor = bool(dados.get("apresentador"))
    modelos = sorted({c.get("modelo", "wan22") for c in dados["cenas"] if c.get("tipo") == "i2v"})
    ltx = "ltx25" in modelos
    nomes = {"wan22": "Wan 2.2 rápido", "wan22_hq": "Wan 2.2 HQ", "ltx25": "LTX-2.5"}
    P = f"/content/drive/MyDrive/{BASE.name}/ia1_pipeline.py"
    token = ("""
import os
from google.colab import userdata
try:
    os.environ['HF_TOKEN'] = userdata.get('HF_TOKEN')   # segredo do Colab (ícone de chave à esquerda)
    print('HF_TOKEN ok')
except Exception as e:
    print('sem HF_TOKEN: as cenas LTX-2.5 vão cair para o Wan 2.2 ->', e)
""" if ltx else "")
    cells = [
        cel("markdown", f"""
# {BASE.name} — cada cena no melhor modelo open source ({", ".join(nomes.get(m, m) for m in modelos)}{" + InfiniteTalk" if doutor else ""})
1. **Ambiente de execução → Alterar o tipo → GPU A100** (ou L4, mais barata e ~2× mais lenta).
2. Rode as células na ordem. **Deixe a aba aberta** (o Colab Pro não roda em segundo plano).
3. Tudo vai para `Meu Drive/{BASE.name}/saida/`. Se cair, rode a célula de novo: ele continua de onde parou.
4. O modelo de cada cena já vem escolhido no `cenas.json` (`saida/cenas/modelos_usados.txt` registra o que rodou).
""" + ("""5. **LTX-2.5 (1ª vez):** aceite a licença em huggingface.co/Lightricks/LTX-2.5, crie um token de leitura em
   huggingface.co/settings/tokens e salve como segredo `HF_TOKEN` no Colab (ícone de chave), com acesso liberado ao notebook.
""" if ltx else "")),
        cel("code", """
!nvidia-smi --query-gpu=name,memory.total --format=csv
from google.colab import drive
drive.mount('/content/drive')
""" + token),
        cel("markdown", "## 1. Preparar (ComfyUI + só os modelos deste vídeo, ~10-20 min, toda sessão nova)"),
        cel("code", f"!python {P} setup"),
        cel("markdown", "## 2. Cenas (2 versões de cada, cada cena no seu modelo)"),
        cel("code", f"!python {P} cenas"),
    ] + ([
        cel("markdown", "## 3. Doutor falando (lip-sync com a narração; ~30-60 min na A100)"),
        cel("code", f"!python {P} doutor"),
    ] if doutor else []) + [
        cel("markdown", """
## Atalho: tudo de uma vez e desligar a GPU no fim (economiza unidades)
Rode só esta célula depois da célula do Drive.
"""),
        cel("code", f"""
!python {P} setup && python {P} cenas{" && python " + P + " doutor" if doutor else ""}
from google.colab import runtime
runtime.unassign()
"""),
        cel("markdown", """
## Refazer cenas específicas (quando você pedir ajustes)
Troque os códigos e a seed. `--refazer` sobrescreve as versões existentes.
"""),
        cel("code", f"!python {P} cenas --so C05,C11 --seed 2000 --refazer"),
    ]
    nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"provenance": []},
                                       "kernelspec": {"display_name": "Python 3", "name": "python3"}},
          "nbformat": 4, "nbformat_minor": 0}
    (COLAB / "ia1_colab.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    print(COLAB / "ia1_colab.ipynb")


if __name__ == "__main__":
    zipar()
    notebook()
