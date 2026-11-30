"""Gera material de revisão a partir de saida/:
  revisao/comparar_cenas.mp4  — versão 1 | versão 2 de cada cena, lado a lado, com a narração do trecho
  revisao/doutor_com_audio.mp4 — o doutor (fundo verde) com a narração, para conferir o lip-sync
Uso (dentro de ia1/):  python ferramentas/revisao.py
"""
import json, subprocess, tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
SAIDA, REV = BASE / "saida", BASE / "revisao"
AUDIO = BASE / "audio" / "narracao.mp3"
if not AUDIO.exists():          # vídeo sem narração (ia2): revisa com a trilha
    AUDIO = BASE / "audio" / "trilha.mp3"
FONTE = "C\\:/Windows/Fonts/arialbd.ttf"


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout)


def rotulo(txt):
    return (f"drawtext=fontfile='{FONTE}':text='{txt}':x=(w-tw)/2:y=18:fontsize=34:fontcolor=white:"
            f"box=1:boxcolor=black@0.6:boxborderw=10")


def comparar():
    cenas = json.loads((BASE / "cenas.json").read_text(encoding="utf-8"))["cenas"]
    tmp = Path(tempfile.mkdtemp())
    lista = []
    for c in cenas:
        t1, t2 = SAIDA / "cenas" / f"{c['id']}_t1.mp4", SAIDA / "cenas" / f"{c['id']}_t2.mp4"
        if not (t1.exists() and t2.exists()):
            continue
        d = max(dur(t1), dur(t2), c["fim"] - c["inicio"])
        seg = tmp / f"{c['id']}.mp4"
        fc = (f"[0:v]tpad=stop_mode=clone:stop_duration=10,fps=16,{rotulo(c['id'] + '  versao 1')}[a];"
              f"[1:v]tpad=stop_mode=clone:stop_duration=10,fps=16,{rotulo(c['id'] + '  versao 2')}[b];"
              f"[a][b]hstack,pad=iw+0:ih[v];[2:a]apad[s]")
        ff("-i", t1, "-i", t2, "-ss", f"{c['inicio']:.2f}", "-t", f"{d:.2f}", "-i", AUDIO,
           "-filter_complex", fc, "-map", "[v]", "-map", "[s]", "-t", f"{d:.2f}",
           "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100", "-ac", "2", seg)
        lista.append(seg)
        print(c["id"], f"{d:.1f}s")
    txt = tmp / "lista.txt"
    txt.write_text("".join(f"file '{p.as_posix()}'\n" for p in lista), encoding="utf-8")
    ff("-f", "concat", "-safe", "0", "-i", txt, "-c", "copy", REV / "comparar_cenas.mp4")
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()


def doutor():
    ff("-i", SAIDA / "doutor.mp4", "-i", AUDIO, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
       "-shortest", REV / "doutor_com_audio.mp4")


if __name__ == "__main__":
    REV.mkdir(exist_ok=True)
    comparar()
    if (SAIDA / "doutor.mp4").exists():
        doutor()
    print("pronto:", REV)
