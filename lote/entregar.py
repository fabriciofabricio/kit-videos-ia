"""python lote/entregar.py crNN  -> copia crNN/render/final.mp4 para entregas/<data de hoje>_crNN_<nome>.mp4 + .txt do post."""
import shutil, subprocess, sys
from datetime import date
from pathlib import Path
from posts import POSTS, TAGS

RAIZ = Path(__file__).resolve().parent.parent
p = sys.argv[1]
nome, txt = POSTS[p]
src = RAIZ / p / "render" / "final.mp4"
dst = RAIZ / "entregas" / f"{date.today().isoformat()}_{p}_{nome}.mp4"
dst.parent.mkdir(exist_ok=True)
shutil.copy2(src, dst)
dst.with_suffix(".txt").write_text(txt + "\n\n" + TAGS + "\n", encoding="utf-8")
d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(dst)],
                   capture_output=True, text=True).stdout.strip()
print(f"entregue: {dst.name} ({float(d):.1f} s)")
