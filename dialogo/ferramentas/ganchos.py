"""Banco de ganchos virais (vídeo-diálogo).

  python dialogo/ferramentas/ganchos.py buscar "<busca em inglês>" [--n 8]
      vídeos curtos (<4 min) do YouTube ordenados por views: views | duração | id | título
  python dialogo/ferramentas/ganchos.py previa <id> [<id> ...] [--ini 5 --fim 35] [--passo 5] [--folha nome]
      baixa 30 s em 480p de cada id em dialogo/_candidatos/previas/ e monta dialogo/_candidatos/FOLHA_<nome>.jpg
      (uma linha por id, 1 quadro a cada --passo s (máx. 10), com o tempo do arquivo original)
  python dialogo/ferramentas/ganchos.py baixar <id> <ini> <fim> <categoria/nome> --gatilhos "regex1;regex2" --tags "a,b"
          [--janela 2,20] [--nota 5] [--desc "..."] [--x 0.5]
      trecho em 1080x1920, 30 fps, sem áudio, em dialogo/ganchos/<categoria>/<nome>_<id>.mp4 + entrada no indice.json
      --x = centro horizontal do recorte vertical (0 = esquerda, 1 = direita; padrão 0.5)
      antes + depois num clipe só: <ini> = "10-14+1268-1278" (trechos colados em ordem) e <fim> = 0
  python dialogo/ferramentas/ganchos.py limpar      apaga as prévias (economiza disco)
"""
import json, os, subprocess, sys, glob, shutil, tempfile, urllib.parse
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANCO = os.path.join(RAIZ, "ganchos")
INDICE = os.path.join(BANCO, "indice.json")
CAND = os.path.join(RAIZ, "_candidatos")
PREV = os.path.join(CAND, "previas")
YT = [sys.executable, "-m", "yt_dlp", "--no-warnings", "-q"]


def opc(args, nome, padrao=None):
    if nome in args:
        i = args.index(nome)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return padrao


def rodar(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def buscar(q, n=8):
    # 1) curtos (<4 min) por views; 2) busca comum (pega os Shorts que o filtro esconde). Junta e ordena por views.
    fontes = ["https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(q) + "&sp=CAMSAhgB",
              f"ytsearch40:{q}"]
    vistos = {}
    for url in fontes:
        r = rodar(YT + ["--flat-playlist", "--playlist-end", "40", url,
                        "--print", "%(view_count)s|%(duration)s|%(id)s|%(title).70s"])
        for l in r.stdout.splitlines():
            p = l.split("|", 3)
            if len(p) == 4 and p[2] not in vistos:
                vistos[p[2]] = (int(p[0]) if p[0].isdigit() else -1, l)
    print(f"=== {q}")
    for _, l in sorted(vistos.values(), reverse=True)[:n]:
        print(l)


def previa(ids, ini=5, fim=35, nome="previa", passo=5):
    os.makedirs(PREV, exist_ok=True)
    tiras = []
    for vid in ids:
        alvo = os.path.join(PREV, f"{vid}_{ini}-{fim}")
        if not glob.glob(alvo + ".*"):
            r = rodar(YT + ["-f", "bv*[height<=480]/b[height<=480]", "--download-sections", f"*{ini}-{fim}",
                            "-o", alvo + ".%(ext)s", f"https://www.youtube.com/watch?v={vid}"])
            if r.returncode:
                print(f"[falhou] {vid}: {r.stderr.strip()[-150:]}")
                continue
        arq = glob.glob(alvo + ".*")[0]
        tira = os.path.join(PREV, f"_{vid}.png")
        rodar(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", arq, "-vf",
               f"fps=1/{passo},scale=-2:220,pad=392:220:(ow-iw)/2:0,"
               f"drawtext=text='{vid} %{{eif\\:t+{ini}\\:d}}s':x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.6,"
               f"tile={min(10, max(1, int((float(fim) - float(ini)) / float(passo))))}x1", "-frames:v", "1", tira])
        if os.path.exists(tira):
            tiras.append(tira)
    if not tiras:
        sys.exit("nenhuma prévia")
    saida = os.path.join(CAND, f"FOLHA_{nome}.jpg")
    entradas = sum([["-i", t] for t in tiras], [])
    filtro = (f"vstack={len(tiras)}," if len(tiras) > 1 else "") + "scale=-2:'min(ih,2000)'"
    rodar(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + entradas + ["-filter_complex", filtro, saida])
    for t in tiras:
        os.remove(t)
    print(saida)


def baixar(vid, ini, fim, destino, gatilhos, tags, janela, nota, desc, x):
    cat, nome = destino.split("/", 1)
    os.makedirs(os.path.join(BANCO, cat), exist_ok=True)
    rel = f"{cat}/{nome}_{vid}.mp4"
    final = os.path.join(BANCO, rel)
    tmp = tempfile.mkdtemp()
    try:
        # ini pode ser "a-b+c-d" (vários trechos colados em ordem, ex. antes + depois); aí fim é ignorado
        trechos = [t.split("-") for t in ini.split("+")] if "+" in ini else [(ini, fim)]
        partes = []
        for k, (a, b) in enumerate(trechos):
            r = rodar(YT + ["-f", "bv*[height<=1080]", "--download-sections", f"*{a}-{b}",
                            "-o", os.path.join(tmp, f"raw{k}.%(ext)s"), f"https://www.youtube.com/watch?v={vid}"])
            brutos = glob.glob(os.path.join(tmp, f"raw{k}.*"))
            if r.returncode or not brutos:
                sys.exit(f"download falhou: {r.stderr.strip()[-200:]}")
            partes.append(brutos[0])
        cx = float(x)
        vf = (f"crop='min(iw,ih*9/16)':ih:'max(0,min(iw-min(iw,ih*9/16),iw*{cx}-min(iw,ih*9/16)/2))':0,"
              "scale=1080:1920:flags=lanczos,fps=30,setsar=1")
        ents = sum([["-i", p] for p in partes], [])
        filtro = ";".join(f"[{k}:v]{vf}[v{k}]" for k in range(len(partes)))
        filtro += ";" + "".join(f"[v{k}]" for k in range(len(partes))) + f"concat=n={len(partes)}:v=1:a=0[out]"
        r = rodar(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + ents + ["-filter_complex", filtro,
                   "-map", "[out]", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", final])
        if r.returncode:
            sys.exit(r.stderr[-300:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    meta = rodar(YT + ["--skip-download", "--print", "%(view_count)s|%(title)s", f"https://www.youtube.com/watch?v={vid}"])
    views, _, titulo = meta.stdout.strip().partition("|")
    dur = float(rodar(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", final]).stdout or 0)
    idx = json.load(open(INDICE, encoding="utf-8"))
    idx["ganchos"] = [g for g in idx["ganchos"] if g["arquivo"] != rel]
    idx["ganchos"].append({
        "arquivo": rel, "tags": [t.strip() for t in tags.split(",") if t.strip()],
        "gatilhos": [g.strip() for g in gatilhos.split(";") if g.strip()],
        "janela": [float(v) for v in janela.split(",")] if janela else [0.0, round(dur, 1)],
        "nota": int(nota), "fonte": f"https://www.youtube.com/watch?v={vid}",
        "views": int(views) if views.isdigit() else None, "descricao": desc or titulo,
    })
    json.dump(idx, open(INDICE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"ok {rel} ({dur:.1f}s)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd = a.pop(0)
    if cmd == "buscar":
        n = int(opc(a, "--n", 8))
        for q in a:
            buscar(q, n)
    elif cmd == "previa":
        ini, fim = opc(a, "--ini", "5"), opc(a, "--fim", "35")
        nome, passo = opc(a, "--folha", "previa"), opc(a, "--passo", "5")
        previa(a, ini, fim, nome, passo)
    elif cmd == "baixar":
        g, t = opc(a, "--gatilhos", ""), opc(a, "--tags", "")
        j, n, d, x = opc(a, "--janela"), opc(a, "--nota", "4"), opc(a, "--desc"), opc(a, "--x", "0.5")
        baixar(a[0], a[1], a[2], a[3], g, t, j, n, d, x)
    elif cmd == "limpar":
        shutil.rmtree(PREV, ignore_errors=True)
        print("prévias apagadas")
    else:
        sys.exit(__doc__)
