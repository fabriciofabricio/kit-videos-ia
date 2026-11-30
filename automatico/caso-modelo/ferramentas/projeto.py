"""Caminhos e configuração do projeto, usados por todas as ferramentas.

Estrutura:
  comum/config.js        configuração base (tempos, textos, cores, marca, áudio, efeitos)
  comum/media/           imagens que todas as variantes usam (rostos do estudo)
  comum/audio/           narração, tempos das palavras, legendas, efeitos sonoros
  variantes/<v>/config.js  só o que muda:  window.CFG = variante({ ... })
  variantes/<v>/media/     pessoa_com.png, pessoa_sem.png (e o que mais a variante trocar)
  variantes/<v>/audio/     opcional: narração própria (senão usa comum/audio)
  variantes/<v>/fotos.json como gerar as fotos (ferramentas/enquadrar.py)
"""
import json
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
COMUM = RAIZ / "comum"
OUT = RAIZ / "out"
BUILD = RAIZ / "build"


def var_dir(var):
    d = RAIZ / "variantes" / var
    if not d.is_dir():
        raise SystemExit(f"variante não encontrada: {d}")
    return d


def cfg(var):
    """Configuração final da variante (base + variante), lida pelo Node a partir dos próprios .js."""
    vcfg = var_dir(var) / "config.js"
    js = (
        "global.window = global;"
        f"require({json.dumps(str(COMUM / 'config.js'))});"
        + (f"require({json.dumps(str(vcfg))});" if vcfg.exists() else "window.CFG = variante({});")
        + "process.stdout.write(JSON.stringify(window.CFG));"
    )
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise SystemExit("erro lendo config.js:\n" + r.stderr)
    return json.loads(r.stdout)


def base_audio(var):
    """Pasta-base cuja subpasta audio/ tem a narração da variante (a própria variante ou comum/)."""
    v = var_dir(var)
    return v if (v / "audio" / "voz_eleven.mp3").exists() or (v / "audio" / "voz.wav").exists() else COMUM


def pasta_sfx(var):
    p = base_audio(var) / "audio" / "sfx"
    return p if p.is_dir() else COMUM / "audio" / "sfx"
