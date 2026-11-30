"""Prepara o render do vídeo-diálogo: corta os trechos de vídeo que o Remotion vai usar e grava as props.

  python dialogo/ferramentas/montar.py <projeto> [--fundo parkour-shaders-4k-ceu.mp4 --fundo-ini 40]

Lê <projeto>/roteiro.json + tempos.json (de vozes.py), o pack e os bancos (ganchos, fundos). Grava em <projeto>/render/:
  public/  só o necessário (voz, sfx, PNGs do elenco, ganchos/cartelas/parkour já cortados) -> o bundle fica pequeno
  props.json  linha do tempo para a composição DialogoConspira (dialogo/app/src/videos/dialogo)
"""
import json, random, shutil, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = Path(__file__).resolve().parents[2]
DIA = RAIZ / "dialogo"
SFX = RAIZ / "sfx-biblioteca"
sys.path.insert(0, str(RAIZ)); from kit.config import marca as _marca  # noqa: E402
FPS = 30


def ff(*args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-400:])


def cortar(src, ini, dur, dst, largura=1080, altura=1920):
    """trecho re-codificado sem áudio e sem quadros B (o compositor do Remotion falhou com B-frames + lista de edição do
    -stream_loop: "No frame found at position"); repete a fonte só se ela for curta."""
    fonte = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)],
                                 capture_output=True, text=True).stdout or 0)
    loop = ["-stream_loop", "-1"] if ini + dur > fonte - 0.1 else []
    ff(*loop, "-ss", f"{ini:.2f}", "-i", src, "-t", f"{dur:.2f}", "-an",
       "-vf", f"scale={largura}:{altura}:force_original_aspect_ratio=increase,crop={largura}:{altura},fps={FPS},setpts=N/{FPS}/TB",
       "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-bf", "0", "-g", "15", "-pix_fmt", "yuv420p",
       "-movflags", "+faststart", dst)


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    proj = Path(a[0]).resolve()
    opc = lambda n, p=None: a[a.index(n) + 1] if n in a else p
    rot = json.load(open(proj / "roteiro.json", encoding="utf-8"))
    tem = json.load(open(proj / "tempos.json", encoding="utf-8"))
    pack_dir = DIA / "elenco" / rot["pack"]
    pack = json.load(open(pack_dir / "pack.json", encoding="utf-8"))
    ganchos = {g["arquivo"]: g for g in json.load(open(DIA / "ganchos" / "indice.json", encoding="utf-8"))["ganchos"]}
    out = proj / "render"
    pub = out / "public"
    if pub.exists():
        shutil.rmtree(pub)
    (pub / "clipes").mkdir(parents=True)
    total = tem["total"] + 0.6
    falas = tem["falas"]
    assert len(falas) == len(rot["falas"]), "tempos.json desatualizado: rode vozes.py de novo"

    # 1) ganchos em tela cheia até a transição
    trans = next((falas[i]["ini"] for i, f in enumerate(rot["falas"]) if f.get("transicao")), None)
    pontos = [(falas[i]["ini"], f["gancho"]) for i, f in enumerate(rot["falas"]) if f.get("gancho")]
    fundos = []
    for k, (t0, arq) in enumerate(pontos):
        t1 = pontos[k + 1][0] if k + 1 < len(pontos) else (trans if trans is not None else total)
        g = ganchos[arq]
        nome = f"clipes/gancho{k + 1}.mp4"
        cortar(DIA / "ganchos" / arq, g["janela"][0], t1 - t0 + 0.3, pub / nome)
        fundos.append({"src": nome, "ini": round(t0, 3), "fim": round(t1, 3)})
        print(f"gancho {k + 1}: {arq} {t0:.1f}-{t1:.1f}s")

    # 2) parkour (do começo da transição até o fim)
    fundo = opc("--fundo", "parkour-shaders-4k-ceu.mp4")
    fini = float(opc("--fundo-ini", 40))
    t_park = trans if trans is not None else 0.0
    cortar(DIA / "fundos" / fundo, fini, total - t_park + 0.5, pub / "clipes" / "parkour.mp4")
    print(f"parkour: {fundo} a partir de {fini}s, {total - t_park:.1f}s")

    # 3) cartelas no topo
    cart = []
    for i, f in enumerate(rot["falas"]):
        c = f.get("cartela")
        if not c:
            continue
        ini, fim = falas[i]["ini"], max(falas[i]["fim"], falas[i]["ini"] + 3.2)
        if cart and cart[-1]["chave"] == c and ini - cart[-1]["fim"] < 1.0:
            cart[-1]["fim"] = max(cart[-1]["fim"], fim)
            continue
        cart.append({"chave": c, "ini": ini, "fim": fim})
    for k, c in enumerate(cart):
        if k + 1 < len(cart):
            c["fim"] = min(c["fim"], cart[k + 1]["ini"])
        c["fim"] = min(c["fim"], total)
        if c["chave"].startswith("@"):
            c["tipo"] = c["chave"][1:]
        else:
            g = ganchos[c["chave"]]
            nome = f"clipes/cartela{k + 1}.mp4"
            ini_src = g["janela"][0] + (0.5 if g["janela"][1] - g["janela"][0] > 8 else 0)
            cortar(DIA / "ganchos" / c["chave"], ini_src, c["fim"] - c["ini"] + 0.3, pub / nome, 1080, 1350)
            c["tipo"], c["src"] = "video", nome
        c["ini"], c["fim"] = round(c["ini"], 3), round(c["fim"], 3)
        print(f"cartela {k + 1}: {c['chave']} {c['ini']:.1f}-{c['fim']:.1f}s")

    # 4) elenco, voz, sfx, logo
    for papel in pack["papeis"]:
        shutil.copytree(pack_dir / papel, pub / "elenco" / papel)
    shutil.copy(proj / "audio" / "voz.wav", pub / "voz.wav")
    M = _marca(proj)   # marca do projeto (dialogo/<projeto>/marca/) ou a ativa do .env
    shutil.copy(M.get("_logo_escuro") or M["_logo"], pub / "logo.png")
    for s in ("whoosh", "pop"):
        shutil.copy(SFX / f"{s}.wav", pub / f"{s}.wav")
    sfx = ([{"src": "whoosh.wav", "t": round(trans - 0.15, 3), "vol": 0.55}] if trans is not None else [])
    sfx += [{"src": "pop.wav", "t": c["ini"], "vol": 0.35} for c in cart]

    papeis = {p: {"cor": v["cor"], "nome": v["nome"], "escala": v.get("escala", 1.0)} for p, v in pack["papeis"].items()}
    props = {"fps": FPS, "total": round(total, 3), "transicao": trans, "fundos": fundos, "parkour": "clipes/parkour.mp4",
             "falas": [{"papel": f["papel"], "pose": rot["falas"][i].get("pose", "neutro"), "ini": f["ini"], "fim": f["fim"],
                        "palavras": f["palavras"]} for i, f in enumerate(falas)],
             "cartelas": [{k: v for k, v in c.items() if k != "chave"} for c in cart],
             "papeis": papeis, "sfx": sfx, "cta": rot.get("cta", ""),
             "marca": {"nome": M["nome"], "site": M.get("site", ""),
                       "comente": rot.get("comente_texto", "e receba uma oferta exclusiva")}}
    json.dump(props, open(out / "props.json", "w", encoding="utf-8"), ensure_ascii=False)
    mb = sum(p.stat().st_size for p in pub.rglob("*") if p.is_file()) / 1e6
    print(f"ok: {out / 'props.json'} ({total:.1f}s, public {mb:.0f} MB)")


if __name__ == "__main__":
    main()
