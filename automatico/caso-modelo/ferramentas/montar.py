"""Monta uma variante (template + comum + variante) e gera fotos de conferência ou o vídeo.

Uso:
  python ferramentas/montar.py <variante> fotos [t1,t2,...]   -> build/<variante>/stills
  python ferramentas/montar.py <variante> rascunho             -> out/<variante>_rascunho.mp4 (rápido)
  python ferramentas/montar.py <variante> final                -> out/<variante>.mp4 (alta qualidade + voz + efeitos)

O template nunca é editado por variante. Ordem das camadas (a de baixo sobrescreve a de cima):
  template/  ->  comum/config.js (config-base.js) + comum/media/  ->  variantes/<v>/config.js + media/
             ->  variantes/<v>/media_trocas/ (imagens do usuário, feitas pelo trocar.py a partir de trocas/)
"""
import shutil
import subprocess
import sys

from projeto import BUILD, COMUM, OUT, RAIZ, base_audio, cfg, var_dir

HF = ["npx", "--yes", "hyperframes@0.8.181"]
SH = sys.platform == "win32"


def monta(var):
    src = var_dir(var)
    c = cfg(var)
    build = BUILD / var
    if build.exists():
        shutil.rmtree(build)
    shutil.copytree(RAIZ / "template", build)
    shutil.copy(COMUM / "config.js", build / "config-base.js")
    if (src / "config.js").exists():
        shutil.copy(src / "config.js", build / "config.js")
    else:
        (build / "config.js").write_text("window.CFG = variante({});\n", encoding="utf-8")
    shutil.copytree(COMUM / "media", build / "media")
    if (src / "media").is_dir():
        shutil.copytree(src / "media", build / "media", dirs_exist_ok=True)
    # imagens trocadas pelo usuário (trocas/ -> ferramentas/trocar.py) ficam por cima de tudo
    if (src / "media_trocas").is_dir():
        shutil.copytree(src / "media_trocas", build / "media", dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns(".*"))
    leg = base_audio(var) / "audio" / "legendas.js"
    if not leg.exists():
        sys.exit(f"faltam as legendas ({leg}): rode ferramentas/fazer.py {var}")
    shutil.copy(leg, build / "media" / "legendas.js")
    for f in ("pessoa_com.png", "pessoa_sem.png"):
        if not (build / "media" / f).exists():
            sys.exit(f"falta media/{f} na variante {var}: rode ferramentas/fazer.py {var}")
    fim = c["T"]["fim"]
    html = (build / "index.html").read_text(encoding="utf-8").replace("{{DURACAO}}", f"{fim}")
    (build / "index.html").write_text(html, encoding="utf-8")
    (build / "hyperframes.json").write_text('{ "paths": { "assets": "media" } }', encoding="utf-8")
    (build / "meta.json").write_text(f'{{ "id": "{var}", "name": "{var}" }}', encoding="utf-8")
    return build, fim


if __name__ == "__main__":
    var, modo = sys.argv[1], sys.argv[2]
    build, fim = monta(var)
    OUT.mkdir(exist_ok=True)
    if modo == "fotos":
        at = sys.argv[3] if len(sys.argv) > 3 else "1,3.5,6,8,9.3,10,13,15,19"
        subprocess.run(HF + ["snapshot", str(build), "--at", at, "--no-end", "-o", str(build / "stills"), "--timeout", "15000"], shell=SH)
    elif modo in ("rascunho", "final"):
        mudo = build / "mudo.mp4"
        q = ["-q", "draft"] if modo == "rascunho" else ["-q", "high"]
        r = subprocess.run(HF + ["render", str(build), "-o", str(mudo), "-f", "30", "-w", "auto", "--quiet"] + q, shell=SH)
        if r.returncode != 0 or not mudo.exists():
            sys.exit("render falhou")
        # voz + efeitos sonoros (sfx do config) -> build/<var>/mix.wav
        subprocess.run([sys.executable, str(RAIZ / "ferramentas" / "mixar.py"), var], check=True)
        nome = f"{var}_rascunho.mp4" if modo == "rascunho" else f"{var}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mudo), "-i", str(build / "mix.wav"),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-af", "apad", "-t", f"{fim}", str(OUT / nome)], check=True)
        print(OUT / nome)
    else:
        sys.exit("modo: fotos | rascunho | final")
