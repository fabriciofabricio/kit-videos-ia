"""Gera uma cena (image-to-video) pela API do ElevenLabs e salva em saida/cenas/{ID}_t{N}.mp4.
Chave em .env (raiz do kit) (ELEVENLABS_API_KEY=...). Mede o gasto pelo saldo de créditos antes/depois.
Uso (dentro de ia1/):
  python ferramentas/eleven_video.py C14 --take 3 --prompt "..." [--neg "..."] [--modelo veo-3.1-fast-generate-001] [--dur 8]
  python ferramentas/eleven_video.py --saldo
"""
import argparse, base64, json, os, sys, time, urllib.request, urllib.error
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
API = "https://api.elevenlabs.io/v1"


def chave():
    for env in (BASE / ".env", BASE.parent / ".env"):
        if env.exists():
            for linha in env.read_text(encoding="utf-8").splitlines():
                if linha.strip().startswith("ELEVENLABS_API_KEY="):
                    return linha.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get("ELEVENLABS_API_KEY") or sys.exit("sem ELEVENLABS_API_KEY no .env")


def req(metodo, caminho, corpo=None):
    r = urllib.request.Request(API + caminho, method=metodo, headers={"xi-api-key": chave(), "Content-Type": "application/json"},
                               data=json.dumps(corpo).encode() if corpo is not None else None)
    try:
        with urllib.request.urlopen(r, timeout=120) as f:
            return json.loads(f.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"Erro HTTP {e.code} em {caminho}: {e.read().decode(errors='replace')[:1500]}")


def saldo():
    s = req("GET", "/user/subscription")
    return s.get("character_count"), s.get("character_limit"), s.get("tier")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("id", nargs="?")
    ap.add_argument("--take", type=int, default=3)
    ap.add_argument("--prompt")
    ap.add_argument("--neg")
    ap.add_argument("--modelo", default="veo-3.1-fast-generate-001")
    ap.add_argument("--dur", type=int, default=8)
    ap.add_argument("--res", default="720p")
    ap.add_argument("--saldo", action="store_true")
    ap.add_argument("--inicio", help="imagem do 1º quadro (padrão: imagens/<ID>.*)")
    ap.add_argument("--fim", help="imagem do ÚLTIMO quadro (Veo interpola do início até ela)")
    a = ap.parse_args()

    usado0, limite, plano = saldo()
    print(f"plano {plano}: {usado0}/{limite} créditos usados")
    if a.saldo:
        return

    img = BASE / a.inicio if a.inicio else next((BASE / "imagens").glob(a.id + ".*"))
    mime = "image/png" if img.suffix.lower() == ".png" else "image/jpeg"
    corpo = {"model_id": a.modelo, "prompt": a.prompt, "aspect_ratio": "9:16", "duration_secs": a.dur,
             "resolution": a.res, "generate_audio": False,
             "start_frame": {"type": "inline_base64", "mime_type": mime,
                             "content_base64": base64.b64encode(img.read_bytes()).decode()}}
    if a.fim:
        fim = BASE / a.fim
        corpo["end_frame"] = {"type": "inline_base64", "mime_type": "image/png" if fim.suffix.lower() == ".png" else "image/jpeg",
                              "content_base64": base64.b64encode(fim.read_bytes()).decode()}
    if a.modelo.startswith("veo"):
        if a.neg:
            corpo["negative_prompt"] = a.neg
    g = req("POST", "/flows/video", corpo)
    gid = g["id"]
    print("geração", gid, g.get("status"))

    espera, t0 = 10, time.time()
    while True:
        time.sleep(espera)
        r = req("GET", f"/flows/video/{gid}")
        st = r.get("status")
        print(f"  {int(time.time() - t0)}s  {st}", flush=True)
        if st in ("completed", "failed"):
            break
        if time.time() - t0 > 1200:
            sys.exit("passou de 20 min; rode de novo depois só para baixar")
        espera = min(espera * 2, 60)
    if st == "failed":
        sys.exit(f"falhou: {r.get('failure_reason')}: {r.get('error_message')}")

    destino = BASE / "saida" / "cenas" / f"{a.id}_t{a.take}.mp4"
    urllib.request.urlretrieve(r["content_url"], destino)
    usado1 = saldo()[0]
    print(f"salvo {destino}  ({destino.stat().st_size / 1e6:.1f} MB)")
    if usado0 is not None and usado1 is not None:
        print(f"gasto: {usado1 - usado0} créditos (restam {limite - usado1})")


if __name__ == "__main__":
    main()
