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


def prompt_ltx(p, cena):
    """LTX-2.5 A2V: a voz dirige a boca. Piloto ia6: com vários rostos ele escolhia o falante errado quando o prompt
    começava pela cena; agora começa por QUEM FALA e diz QUEM FICA CALADO (campo "calados" do planos.json)."""
    q = p["quem"][0].upper() + p["quem"][1:]
    cal = p.get("calados")
    calados = (f"{cal[0].upper() + cal[1:]} never speak{'' if ' and ' in cal else 's'}: mouth closed the whole time, only "
               f"silent reactions (small nods, smiles, blinks). ") if cal else ""
    return (f"{q} is the ONLY person speaking in this shot, in Brazilian Portuguese: lips moving clearly and in perfect sync "
            f"with the voice, an expressive face, small natural head movements and blinks. {calados}"
            f"The speaker keeps looking at the person he or she is talking to, exactly where the eyes point in the first frame, "
            f"and NEVER turns to look into the camera. "
            + (f"{p['acao']} " if p.get("acao") else "")            # movimento do corpo durante a fala (ia6e3: andando)
            + (f"Camera: {p['camera']} " if p.get("camera") else "")  # movimento de câmera (travelling, aproximação)
            + f"Scene: {cena} Everything stays exactly as in the first frame: same faces, hair, clothes, hands and props{ESTILO}.")


def prompt_cobertura(p, cena):
    """Plano de COBERTURA (tipo "acao" com motor ltx; ia6e3): a voz do plano continua por cima na montagem, mas o LTX recebe
    SILÊNCIO, então ninguém mexe a boca. O prompt é a ação + a câmera."""
    return (f"{p['movimento']} Nobody speaks: every mouth stays closed. "
            + (f"Camera: {p['camera']} " if p.get("camera") else "")
            + f"Scene: {cena} Faces, hair, clothes and objects stay exactly as in the first frame{ESTILO}.")


def main():
    global ESTILO
    so = set(sys.argv[sys.argv.index("--so") + 1].split(",")) if "--so" in sys.argv else set()
    motor_arg = sys.argv[sys.argv.index("--motor") + 1] if "--motor" in sys.argv else None   # infinitetalk | ltx | ambos
    cfg = json.loads((BASE / "planos.json").read_text(encoding="utf-8"))
    ESTILO = cfg.get("estilo_video", ESTILO)          # ia6 fotorrealista; padrão = PS2 do ia5
    if "--pilotos" in sys.argv:
        so = set(cfg.get("pilotos", []))
    # --mais-takes S01,S08 [--n 4]: takes NOVOS para planos que não passaram no escolher_takes.py: n no LTX + 1 no
    # InfiniteTalk, numerados depois dos que já estão em saida/falas/_takes (o escolhedor compara todos)
    mais = set(sys.argv[sys.argv.index("--mais-takes") + 1].split(",")) if "--mais-takes" in sys.argv else set()
    n_mais = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 4
    if mais:
        so = mais
    cenas_img = {}
    if (BASE / "imagens.json").exists():
        cenas_img = {q["codigo"]: q["texto"] for q in json.loads((BASE / "imagens.json").read_text(encoding="utf-8")).get("planos", [])}
    planos, falas, T, total = carregar()
    pasta = COLAB / "entrada_falas"; pasta.mkdir(parents=True, exist_ok=True)
    voz = BASE / "audio" / "voz.wav"
    jobs = []
    for p in planos:
        cobertura = p["tipo"] == "acao" and p.get("motor") == "ltx"
        if (p["tipo"] not in ("fala", "reacao") and not cobertura) or (so and p["id"] not in so):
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
        job = {"id": p["id"], "plano": p["img"], "audio": f"falas/{p['id']}.wav",
               "prompt": p.get("movimento", "") if cobertura else prompt(p)}
        if "ouvintes" in p:   # modo dois falantes (máscaras do ferramentas/mascaras.py)
            job["mascaras"] = [f"falas/{p['id']}_m0.png", f"falas/{p['id']}_m1.png"]
        motor = motor_arg or p.get("motor") or cfg.get("motor_falas", "infinitetalk")
        ltx = {**{k: v for k, v in job.items() if k != "mascaras"}, "motor": "ltx",
               "prompt_ltx": (prompt_cobertura if cobertura else prompt_ltx)(p, cenas_img.get(p["img"], ""))}
        if mais:
            ja = [int(t.stem.split("_t")[-1]) for t in (BASE / "saida" / "falas" / "_takes").glob(f"{p['id']}_t*.mp4")]
            a = max(ja, default=1) + 1
            # --forcas 0.7,0.9: os takes alternam a força da imagem inicial (teste do ia6); fica anotado em colab/takes_forca.json
            forcas = [float(x) for x in sys.argv[sys.argv.index("--forcas") + 1].split(",")] if "--forcas" in sys.argv else [0.7]
            novos = [{**ltx, "id": f"{p['id']}x{k}", "forca_img": forcas[(k - a) * len(forcas) // n_mais]} for k in range(a, a + n_mais)]
            jobs += novos
            meta = BASE / "colab" / "takes_forca.json"
            m = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
            m.update({j["id"]: j["forca_img"] for j in novos})
            meta.write_text(json.dumps(m, indent=1), encoding="utf-8")
            if "--sem-it" not in sys.argv:
                jobs.append({**job, "id": f"{p['id']}x{a + n_mais}"})
            continue
        if motor == "ambos":    # piloto: o mesmo plano nos dois motores (S01.mp4 = InfiniteTalk, S01ltx.mp4 = LTX-2.5)
            jobs += [job, {**ltx, "id": p["id"] + "ltx"}]
        elif motor == "ltx":    # vários rostos: takes extras S01x2, S01x3 (seeds diferentes); escolher_takes.py fica com o melhor
            # takes desde a 1ª rodada (lição do ia6: ~1 em 4 closes precisou de rodada extra; cada rodada extra = setup + espera)
            n = cfg.get("takes_cobertura", 2) if cobertura else                 cfg.get("takes_varios_rostos", 1) if "ouvintes" in p else cfg.get("takes_um_rosto", 1)
            jobs += [ltx] + [{**ltx, "id": f"{p['id']}x{k}"} for k in range(2, n + 1)]
        else:
            jobs.append(job)
    imgs = sorted({j["plano"] for j in jobs})
    zp = COLAB / "ia1_entrada.zip"
    faltam = []
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_STORED) as z:
        z.writestr("falas.json", json.dumps({"falas": jobs}, ensure_ascii=False, indent=1))
        # planos de AÇÃO sem fala (Wan 2.2 no Colab); com "ultimo" = primeiro + último quadro (acelerado na montagem)
        cenas = []
        for p in planos:
            if p["tipo"] != "acao" or (so and p["id"] not in so) and p.get("motor") != "ltx":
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
        for a in sorted({j["audio"] for j in jobs}):     # o job LTX do piloto usa o mesmo áudio do InfiniteTalk
            z.write(pasta / Path(a).name, a)
        for j in jobs:
            for m in j.get("mascaras", []):
                z.write(pasta / Path(m).name, m)
        for i in imgs:
            achou = sorted((BASE / "imagens").glob(i + ".*"))
            if achou:
                z.write(achou[0], "imagens/" + achou[0].name)
            else:
                faltam.append(i)
    print(f"{zp}  ({zp.stat().st_size / 1e6:.1f} MB)  {len(jobs)} planos para o Colab")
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
