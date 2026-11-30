"""python lote/folha_final.py crNN [--fim]  -> crNN/revisao_final.jpg: um quadro do meio (ou do fim, --fim) de cada plano do
render/final.mp4, com o id do plano, 6 por linha (conferir olhar, estranhos no quadro, app no celular, legenda)."""
import subprocess, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
proj = sys.argv[1]
sys.path.insert(0, str(RAIZ / proj / "ferramentas"))
from linha import carregar  # noqa: E402

planos, *_ = carregar()
fim = "--fim" in sys.argv
tmp = RAIZ / proj / "render" / "_q"; tmp.mkdir(exist_ok=True)
ims = []
for p in planos:
    t = p["ini"] + (p["dur"] - 0.15 if fim else p["dur"] / 2)
    o = tmp / f"{p['id']}.jpg"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(RAIZ / proj / "render" / "final.mp4"),
                    "-frames:v", "1", "-vf", f"scale=216:384,drawtext=fontfile=modelos/video-ia/fontes/segoeui.ttf:text={p['id']}:"
                    "fontcolor=yellow:fontsize=26:x=6:y=6:box=1:boxcolor=black@0.6", str(o)], check=True, cwd=RAIZ)
    ims.append(str(o))
BASH = r"C:\Program Files\Git\usr\bin\bash.exe"     # "bash" sozinho cai no WSL
subprocess.run([BASH, "lote/folha.sh", f"{proj}/revisao_final{'_fim' if fim else ''}.jpg",
                *[Path(i).relative_to(RAIZ).as_posix() for i in ims]], check=True, cwd=RAIZ)
print(f"{proj}/revisao_final{'_fim' if fim else ''}.jpg")
