"""Confere se tudo o que o pipeline precisa está instalado.

Uso: python verificar_ambiente.py
"""
import importlib
import shutil
import subprocess
import sys

ok = True


def linha(nome, achou, dica=""):
    global ok
    ok &= achou
    print(f"  [{'OK' if achou else 'FALTA'}] {nome}" + ("" if achou else f"  ->  {dica}"))


print(f"Python {sys.version.split()[0]}")
linha("Python 3.10 ou mais novo", sys.version_info >= (3, 10), "instale um Python mais novo em python.org")

print("\nPacotes Python")
for mod, pip in [("faster_whisper", "faster-whisper"), ("rembg", "rembg[cpu]"), ("onnxruntime", "rembg[cpu]"),
                 ("cv2", "opencv-python"), ("numpy", "numpy"), ("scipy", "scipy"), ("PIL", "Pillow"),
                 ("edge_tts", "edge-tts"), ("yt_dlp", "yt-dlp"), ("requests", "requests")]:
    try:
        importlib.import_module(mod)
        linha(pip, True)
    except Exception:
        linha(pip, False, "pip install -r requirements.txt")

print("\nProgramas")
for prog, dica in [("ffmpeg", "instale o ffmpeg e coloque no PATH (Windows: winget install Gyan.FFmpeg)"),
                   ("ffprobe", "vem junto com o ffmpeg"),
                   ("node", "instale o Node.js LTS (nodejs.org)"),
                   ("npx", "vem junto com o Node.js")]:
    linha(prog, shutil.which(prog) is not None, dica)

print("\nElevenLabs (narração e efeitos automáticos; sem isso, a narração é feita à mão no site)")
import json
import os
from pathlib import Path
_el = Path(__file__).resolve().parent.parent / "elevenlabs"
_linhas = (_el.parent / ".env").read_text(encoding="utf-8").splitlines() if (_el / ".env").exists() else []
_tem_chave = bool(os.environ.get("ELEVENLABS_API_KEY")) or any(
    l.strip().startswith("ELEVENLABS_API_KEY=") and l.split("=", 1)[1].strip(" \"'") for l in _linhas)
print(f"  [{'OK' if _tem_chave else 'AVISO'}] API key" + ("" if _tem_chave else "  ->  coloque ELEVENLABS_API_KEY=... no .env da raiz do kit"))
_vozes = json.loads((_el / "config.json").read_text(encoding="utf-8"))["vozes"]
for _n, _v in _vozes.items():
    print(f"  [{'OK' if _v.get('voice_id') else 'AVISO'}] voz {_n}" + ("" if _v.get("voice_id") else "  ->  preencha o voice_id em elevenlabs/config.json"))
if _tem_chave:
    print("  confira a chave e as vozes de verdade com: python elevenlabs/eleven.py testar")

print("\nGemini automático (imagens das variações pelo chat do Gemini; sem isso, as imagens são feitas à mão)")
try:
    importlib.import_module("gemini_webapi")
    _gm = True
except Exception:
    _gm = False
print(f"  [{'OK' if _gm else 'AVISO'}] gemini-webapi" + ("" if _gm else "  ->  pip install -r requirements.txt"))
_dados = Path(os.environ.get("GEMINI_LOTE_DADOS") or Path.home() / ".gemini-lote")
try:
    _contas = [c for c in json.loads((_dados / "contas.json").read_text(encoding="utf-8")).get("contas", [])
               if c.get("ativa", True)]
except Exception:
    _contas = []
print(f"  [{'OK' if _contas else 'AVISO'}] contas cadastradas: {len(_contas)}"
      + ("" if _contas else "  ->  veja gemini/LEIA-ME.md (python gemini/gemini.py conta login NOME)"))

if shutil.which("npx"):
    print("\nHyperFrames (render): baixando/testando, pode demorar na primeira vez...")
    r = subprocess.run("npx --yes hyperframes@0.8.181 --version", shell=True, capture_output=True, text=True)
    linha("hyperframes@0.8.181", r.returncode == 0, "confira a internet e rode: npx --yes hyperframes@0.8.181 --version")

print("\nTudo certo." if ok else "\nFalta instalar o que está marcado como FALTA.")
sys.exit(0 if ok else 1)
