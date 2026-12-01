"""Vídeo-diálogo PS2 (receita do ia5): gera colab/ia1_entrada.zip (falas.json + áudio de cada plano + imagens) e colab/ia1_colab.ipynb.
Uso (na raiz do kit):  python <projeto>/ferramentas/empacotar.py [--so S03,S12]
Vai para o Colab (InfiniteTalk) todo plano de FALA e de REAÇÃO (personagem ouvindo, áudio em silêncio).
Os planos de AÇÃO (sem fala) vão para o Wan 2.2 no mesmo Colab (cenas.json). Áudio de cada plano = 0,2 s de silêncio (PRE) +
o trecho da voz que o plano cobre (linha.py) + 0,4 s. Na montagem, o vídeo do plano começa a valer em 0,2 s.
Depois suba para  Meu Drive/<projeto>/ :  colab/ia1_entrada.zip, colab/ia1_pipeline.py e colab/ia1_colab.ipynb
"""
import json, subprocess, sys, zipfile
from pathlib import Path
from linha import carregar, BASE

COLAB = BASE / "colab"
PRE, POS = 0.2, 0.4
ESTILO = (", PlayStation 2-era low-poly game cutscene animation, simple stiff early-2000s game-engine motion, "
          "the same low-poly graphics as the image, static camera")


def ff(*a):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *a], check=True)


def prompt(p):
    q = p["quem"][0].upper() + p["quem"][1:]
    if p["tipo"] == "fala":
        return (f"{q} talks with clear, natural lip movement, an expressive face and small head movements. "
                f"Nobody else talks; everyone else in the frame listens with the mouth closed, with small natural head movements and blinks{ESTILO}.")
    return f"{q}, listening silently with the mouth closed, small natural movements and blinks. Nobody talks{ESTILO}."


def main():
    so = set(sys.argv[sys.argv.index("--so") + 1].split(",")) if "--so" in sys.argv else set()
    planos, falas, T, total = carregar()
    pasta = COLAB / "entrada_falas"; pasta.mkdir(parents=True, exist_ok=True)
    voz = BASE / "audio" / "voz.wav"
    jobs = []
    for p in planos:
        if p["tipo"] not in ("fala", "reacao") or (so and p["id"] not in so):
            continue
        wav = pasta / f"{p['id']}.wav"
        d = p["dur"]
        sil = ["-f", "lavfi", "-t", str(PRE), "-i", "anullsrc=r=48000:cl=mono"]
        fim = ["-f", "lavfi", "-t", str(POS), "-i", "anullsrc=r=48000:cl=mono"]
        if p["tipo"] == "fala":
            meio = ["-ss", f"{p['src_ini']:.3f}", "-t", f"{min(d, T - p['src_ini'] + 0.3):.3f}", "-i", str(voz)]
        else:   # reação: o personagem ouve, áudio em silêncio
            meio = ["-f", "lavfi", "-t", f"{d:.3f}", "-i", "anullsrc=r=48000:cl=mono"]
        ff(*sil, *meio, *fim, "-filter_complex", "[0][1][2]concat=n=3:v=0:a=1", "-ar", "48000", "-ac", "1", str(wav))
        job = {"id": p["id"], "plano": p["img"], "audio": f"falas/{p['id']}.wav", "prompt": prompt(p)}
        if "ouvintes" in p:   # modo dois falantes (máscaras do ferramentas/mascaras.py)
            job["mascaras"] = [f"falas/{p['id']}_m0.png", f"falas/{p['id']}_m1.png"]
        jobs.append(job)
    imgs = sorted({j["plano"] for j in jobs})
    zp = COLAB / "ia1_entrada.zip"
    faltam = []
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_STORED) as z:
        z.writestr("falas.json", json.dumps({"falas": jobs}, ensure_ascii=False, indent=1))
        # planos de AÇÃO sem fala (Wan 2.2 no Colab); com "ultimo" = primeiro + último quadro (acelerado na montagem)
        cenas = []
        for p in planos:
            if p["tipo"] != "acao" or (so and p["id"] not in so):
                continue
            c = {"id": p["id"], "tipo": "i2v", "movimento": p["movimento"] + " " + p.get("camera", "Static camera."),
                 "inicio": 0, "fim": 1.5 if p.get("ultimo") else p.get("dur", 4)}
            if p.get("ultimo"):
                c["ultimo"] = p["ultimo"]
            cenas.append(c)
        z.writestr("cenas.json", json.dumps({"cenas": cenas, "estilo": ESTILO}, ensure_ascii=False))
        imgs = sorted(set(imgs) | {c["ultimo"] for c in cenas if c.get("ultimo")})
        # o Colab procura a imagem inicial da cena pelo id (imagens/<id>.*): copia a imagem do plano com esse nome
        img_de = {p["id"]: p.get("img", p["id"]) for p in planos}
        for c in cenas:
            if c["id"] in imgs:
                continue
            achou = sorted((BASE / "imagens").glob(img_de[c["id"]] + ".*"))
            if achou:
                z.write(achou[0], f"imagens/{c['id']}{achou[0].suffix}")
            else:
                faltam.append(img_de[c["id"]])
        for j in jobs:
            z.write(pasta / f"{j['id']}.wav", j["audio"])
            for m in j.get("mascaras", []):
                z.write(pasta / Path(m).name, m)
        for i in imgs:
            achou = sorted((BASE / "imagens").glob(i + ".*"))
            if achou:
                z.write(achou[0], "imagens/" + achou[0].name)
            else:
                faltam.append(i)
    print(f"{zp}  ({zp.stat().st_size / 1e6:.1f} MB)  {len(jobs)} planos para o InfiniteTalk, {len(cenas)} de ação para o Wan")
    if faltam:
        print("FALTAM imagens:", ", ".join(faltam))
    notebook(len(jobs))


def cel(tipo, texto):
    c = {"cell_type": tipo, "metadata": {}, "source": texto.strip("\n").splitlines(keepends=True)}
    if tipo == "code":
        c.update({"execution_count": None, "outputs": []})
    return c


def notebook(n):
    P = f"/content/drive/MyDrive/{BASE.name}/ia1_pipeline.py"
    cells = [
        cel("markdown", f"""
# {BASE.name} — {n} planos com lip-sync (InfiniteTalk)
1. **Ambiente de execução → Alterar o tipo → GPU A100** (ou L4, mais barata e ~2× mais lenta).
2. Rode a célula do Drive e depois o **Atalho**. **Deixe a aba aberta** (o Colab Pro não roda em segundo plano).
3. Tudo vai para `Meu Drive/{BASE.name}/saida/falas/S01.mp4`… Se cair, rode de novo: continua de onde parou.
"""),
        cel("code", """
!nvidia-smi --query-gpu=name,memory.total --format=csv
from google.colab import drive
drive.mount('/content/drive')
"""),
        cel("markdown", "## Atalho: preparar + todos os planos + desligar a GPU no fim (~1 h a 1 h 30 na A100)"),
        cel("code", f"""
!python {P} setup --grupo doutor && python {P} falas
from google.colab import runtime
runtime.unassign()
"""),
        cel("markdown", "## Passo a passo (se preferir)"),
        cel("code", f"!python {P} setup --grupo doutor"),
        cel("code", f"!python {P} falas"),
        cel("markdown", "## Refazer planos específicos (quando houver ajustes)"),
        cel("code", f"!python {P} falas --so S05,S12 --seed 2000 --refazer"),
    ]
    nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"provenance": []},
                                       "kernelspec": {"display_name": "Python 3", "name": "python3"}},
          "nbformat": 4, "nbformat_minor": 0}
    (COLAB / "ia1_colab.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    print(COLAB / "ia1_colab.ipynb")


if __name__ == "__main__":
    main()
