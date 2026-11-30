"""ia6: nota de lip-sync de cada clipe de fala e escolha automática do melhor take (planos com vários rostos no LTX-2.5).
Uso (na raiz do kit):  python <projeto>/ferramentas/escolher_takes.py [--so S01,S03]
Para cada plano: lê saida/falas/<S>.mp4 e os takes extras <S>x2.mp4, <S>x3.mp4…; mede, quadro a quadro (MediaPipe), a abertura
da boca de cada rosto e compara com o volume da voz do plano (colab/entrada_falas/<S>.wav, mesma linha do tempo do clipe).
  fala   = rosto de quem fala ("falantes" do planos.json; sem isso, o único rosto) -> correlação com a voz e quanto mexe;
  ouve   = rostos de "ouvintes" -> quanto mexem a boca (deveriam ficar parados).
Nota = corr + 5*mexe(fala) - 10*max(0, mexe(ouve) - 0,012). Passa se corr >= 0,2, mexe(fala) >= 0,012 e mexe(ouve) <= 0,02.
O melhor take vira saida/falas/<S>.mp4; todos os takes ficam em saida/falas/_takes/. Relatório: revisao_takes.txt.
Plano que não passa em nenhum take = candidato ao InfiniteTalk (modo dois falantes) ou a mais takes.
Origem: piloto de 26/11 (o LTX mexia a boca do rosto errado no S01; o InfiniteTalk tirava a mão dos olhos da Juliana).
"""
import json, shutil, subprocess, sys
from pathlib import Path
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BASE = Path(__file__).resolve().parent.parent
FALAS = BASE / "saida" / "falas"
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); from kit.config import modelo_rosto
MODELO = modelo_rosto()
DET = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path=MODELO), num_faces=5, running_mode=vision.RunningMode.IMAGE))


def quadros(v):
    w, h = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                                             "stream=width,height", "-of", "csv=p=0", str(v)], text=True).strip().split(","))
    num, den = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate",
                                        "-of", "csv=p=0", str(v)], text=True).strip().split("/")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(v), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    n = len(raw) // (w * h * 3)
    return np.frombuffer(raw, np.uint8)[:n * w * h * 3].reshape(n, h, w, 3), int(num) / int(den)


def envelope(wav, fps, n):
    a = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(a, np.float32)
    return np.array([np.sqrt((s ** 2).mean()) if len(s := x[int(k / fps * 16000):int((k + 1) / fps * 16000)]) else 0.0
                     for k in range(n)])


DET1 = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path=MODELO), num_faces=1, min_face_detection_confidence=0.3,
    running_mode=vision.RunningMode.IMAGE))


def medir(video, wav, rostos):
    """rostos = [(cx, cy, rx)] do bocas.json (fração do quadro). Para cada rosto, recorta a região em volta da boca e amplia
    (no quadro inteiro o MediaPipe não acha os rostos pequenos dos planos abertos). Devolve a série de abertura (nan = não achou)."""
    from PIL import Image
    fr, fps = quadros(video)
    H, W = fr.shape[1:3]
    series = [np.full(len(fr), np.nan) for _ in rostos]
    giro = [np.full(len(fr), np.nan) for _ in rostos]       # nariz entre as laterais do rosto: 0,5 = de frente p/ a câmera
    for j, (cx, cy, rx) in enumerate(rostos):
        lado = max(0.22, rx * 9) * W                           # janela quadrada ~ cabeça inteira
        for k, im in enumerate(fr):
            # a janela SEGUE o rosto (centro = boca achada no quadro anterior): no ia6e3 (andando, câmera em movimento)
            # a janela fixa do 1º quadro perdia o rosto e a medida dava zero / "vira" absurdo
            x0, y0 = int(max(0, cx * W - lado / 2)), int(max(0, cy * H - lado * 0.62))
            x1, y1 = int(min(W, x0 + lado)), int(min(H, y0 + lado))
            rec = Image.fromarray(im[y0:y1, x0:x1]).resize((512, int(512 * (y1 - y0) / max(1, x1 - x0))), Image.LANCZOS)
            r = DET1.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(rec)))
            if r.face_landmarks:
                lm = r.face_landmarks[0]
                ncx = (x0 + (lm[13].x + lm[14].x) / 2 * (x1 - x0)) / W
                ncy = (y0 + (lm[13].y + lm[14].y) / 2 * (y1 - y0)) / H
                if abs(ncx - cx) < 0.15 and abs(ncy - cy) < 0.12:   # pulo grande = pegou outro rosto: não segue
                    cx, cy = ncx, ncy
                p = lambda i: np.array([lm[i].x, lm[i].y])
                series[j][k] = np.linalg.norm(p(13) - p(14)) / max(1e-6, np.linalg.norm(p(10) - p(152)))
                # direção do olhar = giro da cabeça + desvio da íris dentro do olho (ambos medidos para a direita da imagem);
                # 0,5 = olhando para a câmera. Só a cabeça não bastava: no S07b o Rafael virou só os olhos para a câmera.
                cab = (lm[1].x - lm[234].x) / max(1e-6, lm[454].x - lm[234].x) - 0.5
                olho = np.mean([(lm[i].x - (lm[a].x + lm[b].x) / 2) / max(1e-6, abs(lm[b].x - lm[a].x))
                                for i, a, b in ((468, 33, 133), (473, 362, 263))]) if len(lm) > 473 else 0.0
                giro[j][k] = 0.5 + cab + olho
    medir.giro = giro
    env = envelope(wav, fps, len(fr))
    env = np.convolve(env, np.ones(3) / 3, mode="same")       # volume suavizado (o RMS por quadro é serrilhado)
    return series, env


def corr_com_folga(s, env, folga=3):
    """Maior correlação entre boca e voz com a boca adiantada/atrasada até `folga` quadros (o lip-sync real tem 1-2 quadros
    de diferença; a correlação exata quadro a quadro subestimava clipes bons)."""
    melhor = -1.0
    for d in range(-folga, folga + 1):
        a, b = (s[d:], env[:len(env) - d]) if d >= 0 else (s[:d], env[-d:])
        ok = ~np.isnan(a)
        if ok.sum() > 10 and np.nanstd(a) > 0:
            melhor = max(melhor, float(np.corrcoef(a[ok], b[ok])[0, 1]))
    return melhor


def nota(plano, rostos_bocas, video, wav):
    falantes = plano.get("falantes") or [k for k in range(len(rostos_bocas)) if k not in plano.get("ouvintes", [])]
    ouvintes = plano.get("ouvintes", [])
    usar = sorted(set(falantes) | set(ouvintes))
    idx = {k: n for n, k in enumerate(usar)}
    series, env = medir(video, wav, [(rostos_bocas[k][0], rostos_bocas[k][1], rostos_bocas[k][2]) for k in usar])
    series = {k: series[idx[k]] for k in usar}
    def corr_mexe(s):
        ok = ~np.isnan(s)
        if ok.sum() < len(s) * 0.4 or np.nanstd(s) == 0:
            return 0.0, 0.0
        return corr_com_folga(s, env), float(np.nanstd(s))
    cf, mf = max((corr_mexe(series[k]) for k in falantes), default=(0.0, 0.0))
    mo = max((corr_mexe(series[k])[1] for k in ouvintes), default=0.0)
    # "virou para a câmera": o rosto de quem fala fica mais de frente do que no 1º quadro (no ia6 o LTX fazia o Rafael
    # largar o Marcos e falar com o espectador). vira = quanto se aproximou de 0,5 (de frente), da mediana do começo à do fim
    g = medir.giro[idx[falantes[0]]] if falantes else np.array([np.nan])
    ok = ~np.isnan(g)
    vira = 0.0
    gira_camera = any(w in plano.get("camera", "").lower() for w in ("arc", "orbit", "lateral", "around"))
    if ok.sum() > 10 and not gira_camera:            # câmera girando em volta muda o ângulo do rosto de propósito
        gv = g[ok]; q = max(3, len(gv) // 5)
        # referência = os 3 primeiros quadros (a própria imagem): no S07b o rosto já tinha virado no 1º quinto do clipe
        vira = float(abs(np.median(gv[:3]) - 0.5) - abs(np.median(gv[q:]) - 0.5))
    n = cf + 5 * mf - 10 * max(0.0, mo - 0.012) - 6 * max(0.0, vira - 0.03)
    passa = cf >= 0.2 and mf >= 0.012 and mo <= 0.02 and vira <= 0.065
    return {"nota": round(n, 3), "corr": round(cf, 2), "mexe_fala": round(mf, 3), "mexe_ouve": round(mo, 3),
            "vira": round(vira, 3), "passa": passa}


def movimento(video):
    """Quanto o clipe se mexe (diferença média entre quadros, em tons de cinza reduzidos). Para as COBERTURAS (ia6e3),
    onde não há fala para medir: entre takes parecidos, o que mais se mexe prende mais a atenção. Saltos enormes = defeito."""
    fr, _ = quadros(video)
    from PIL import Image
    g = np.stack([np.asarray(Image.fromarray(f).convert("L").resize((64, 114)), dtype=np.float32) for f in fr])
    dif = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))
    salto = float(dif.max() / max(1e-6, np.median(dif)))
    return float(dif.mean()), salto


def main():
    so = set(sys.argv[sys.argv.index("--so") + 1].split(",")) if "--so" in sys.argv else None
    planos = json.loads((BASE / "planos.json").read_text(encoding="utf-8"))["planos"]
    bocas = json.loads((BASE / "bocas.json").read_text(encoding="utf-8"))
    takes_dir = FALAS / "_takes"; takes_dir.mkdir(parents=True, exist_ok=True)
    rel, ruins = [], []
    for p in planos:
        cobertura = p["tipo"] == "acao" and p.get("motor") == "ltx"
        if (p["tipo"] != "fala" and not cobertura) or (so and p["id"] not in so):
            continue
        S = p["id"]
        # takes: os que estão em _takes (rodada anterior) + os novos que acabaram de chegar
        import re
        novos = sorted(FALAS.glob(f"{S}.mp4")) + sorted(v for v in FALAS.glob(f"{S}x*.mp4") if re.fullmatch(rf"{S}x\d+", v.stem))
        for v in novos:
            k = 1 if v.stem == S else int(v.stem.split("x")[-1])
            alvo = takes_dir / f"{S}_t{k}.mp4"
            # <S>.mp4 igual a um take já guardado = é a escolha da rodada anterior (não é um take 1 novo)
            if v.stem == S and any(t.stat().st_size == v.stat().st_size and t.read_bytes() == v.read_bytes()
                                   for t in takes_dir.glob(f"{S}_t*.mp4")):
                continue
            shutil.copy2(v, alvo) if v.stem == S else shutil.move(str(v), alvo)
        takes = sorted(takes_dir.glob(f"{S}_t*.mp4"), key=lambda t: int(t.stem.split("_t")[-1]))   # t10 depois do t9
        if not takes:
            continue
        if cobertura:              # nota = movimento; salto > 25x a mediana = corte/defeito no meio do clipe (reprova)
            res = []
            for t in takes:
                m, salto = movimento(t)
                res.append((t, {"nota": m, "corr": 0, "mexe_fala": 0, "mexe_ouve": 0, "vira": 0, "passa": salto < 25,
                                "salto": salto}))
            melhor = max(res, key=lambda x: (x[1]["passa"], x[1]["nota"]))
            if p.get("take"):
                melhor = next((x for x in res if x[0].stem.endswith(f"_t{p['take']}")), melhor)
            shutil.copy2(melhor[0], FALAS / f"{S}.mp4")
            linha = f"{S:5} " + "  ".join(f"{t.stem.split('_')[-1]}: movimento {r['nota']:.2f} salto {r['salto']:.0f}x"
                                         f"{' OK' if r['passa'] else ' x'}" for t, r in res) +                     f"   -> {melhor[0].stem.split('_')[-1]} (cobertura)"
            print(linha, flush=True); rel.append(linha)
            continue
        wav = BASE / "colab" / "entrada_falas" / f"{S}.wav"
        res = [(t, nota(p, bocas.get(S, [[0.5, 0.4, 0, 0]]), t, wav)) for t in takes]
        melhor = max(res, key=lambda x: (x[1]["passa"], x[1]["nota"]))
        if p.get("take"):          # escolha feita a olho (continuidade que a nota não mede: mão, objeto, roupa)
            melhor = next((x for x in res if x[0].stem.endswith(f"_t{p['take']}")), melhor)
            melhor = (melhor[0], {**melhor[1], "passa": True})
        shutil.copy2(melhor[0], FALAS / f"{S}.mp4")
        linha = f"{S:5} " + "  ".join(f"{t.stem.split('_')[-1]}: nota {r['nota']:+.2f} corr {r['corr']:+.2f} fala {r['mexe_fala']:.3f} " \
                                     f"ouve {r['mexe_ouve']:.3f} vira {r['vira']:+.2f}{' OK' if r['passa'] else ' x'}" for t, r in res) + \
                f"   -> {melhor[0].stem.split('_')[-1]}{' (fixo: ' + p.get('take_motivo', '') + ')' if p.get('take') else ''}"
        print(linha, flush=True)
        rel.append(linha)
        if not melhor[1]["passa"]:
            ruins.append(S)
    (BASE / "revisao_takes.txt").write_text("\n".join(rel) + ("\n\nNÃO PASSARAM: " + ",".join(ruins) if ruins else "") + "\n",
                                            encoding="utf-8")
    print(f"\n{len(rel)} planos; não passaram: {', '.join(ruins) or 'nenhum'}")


if __name__ == "__main__":
    main()
