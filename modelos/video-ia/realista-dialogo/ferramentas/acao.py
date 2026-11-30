"""Vídeo-diálogo PS2 (receita do ia5): planos de AÇÃO (sem fala) pelo Veo 3.1 Fast do ElevenLabs (pago: ~2.424 créditos por clipe de 4 s; medido em 24/11).
Uso (na pasta do projeto):  python ferramentas/acao.py [--so S05,S15] [--refazer]
Saída: saida/cenas/<ID>_t1.mp4 (4 s, 720x1280, sem áudio). Só gera o que falta.
(O Seedance está bloqueado na conta: "ByteDance models ... require explicit approval"; pedir ao suporte do ElevenLabs.)
"""
import json, subprocess, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
PREFIXO = ("Keep EXACTLY the same PlayStation 2-era low-poly game cutscene graphics as the image (low-poly models, blurry "
           "low-res textures, chunky hair, baked lighting, slightly stiff game animation), the same characters and the same place. ")
NEG = "photorealistic, modern CGI, extra people, morphing faces, text, subtitles"

planos = json.loads((BASE / "planos.json").read_text(encoding="utf-8"))["planos"]
so = set(sys.argv[sys.argv.index("--so") + 1].split(",")) if "--so" in sys.argv else None
for p in planos:
    if p["tipo"] != "acao" or (so and p["id"] not in so):
        continue
    dst = BASE / "saida" / "cenas" / f"{p['id']}_t1.mp4"
    if dst.exists() and "--refazer" not in sys.argv:
        print(p["id"], "já existe"); continue
    print(f"== {p['id']} ({p['img']}): {p['movimento']}", flush=True)
    subprocess.run([sys.executable, str(BASE / "ferramentas" / "eleven_video.py"), p["id"], "--take", "1",
                    "--modelo", "veo-3.1-fast-generate-001", "--dur", "4", "--res", "720p",
                    "--inicio", f"imagens/{p['img']}.jpg", "--prompt", PREFIXO + p["movimento"] + " " + p.get("camera", "Static camera.") + " Nobody else appears.",
                    "--neg", NEG], check=False)
