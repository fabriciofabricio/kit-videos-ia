"""Gera a trilha instrumental pela API de música do ElevenLabs (composition_plan com seções nos tempos dos cortes).
Uso (dentro de ia2/):  python ferramentas/trilha.py [--versoes 2] [--refazer]
Saída: audio/trilha_v1.mp3, trilha_v2.mp3 ...  (a escolhida vira audio/trilha.mp3)
"""
import argparse, json, sys, urllib.request, urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleven_video import chave, saldo, API  # noqa: E402

BASE = Path(__file__).resolve().parent.parent

PLANO = {
    "positive_global_styles": ["instrumental", "cinematic feel-good", "light Brazilian bossa nova acoustic guitar touch",
                               "warm", "modern ad music", "88 bpm then 112 bpm"],
    "negative_global_styles": ["vocals", "singing", "lyrics", "dark", "aggressive", "heavy drums"],
    "sections": [
        {"section_name": "Curious start", "duration_ms": 10570, "lines": [],
         "positive_local_styles": ["soft and slightly melancholic", "plucked nylon guitar and gentle felt piano", "playful curiosity",
                                   "small soft rise at the end"],
         "negative_local_styles": ["drums", "loud"]},
        {"section_name": "Glow-up montage", "duration_ms": 5230, "lines": [],
         "positive_local_styles": ["upbeat training montage", "light shaker and claps", "building energy", "rising strings"],
         "negative_local_styles": ["slow"]},
        {"section_name": "Triumph", "duration_ms": 7200, "lines": [],
         "positive_local_styles": ["triumphant warm feel-good release", "full but gentle", "confident groove",
                                   "clean ending on the last chord"],
         "negative_local_styles": ["fade to silence early"]},
    ],
}


def gerar(destino):
    r = urllib.request.Request(API + "/music?output_format=mp3_44100_192", method="POST",
                               headers={"xi-api-key": chave(), "Content-Type": "application/json"},
                               data=json.dumps({"composition_plan": PLANO, "model_id": "music_v1"}).encode())
    try:
        with urllib.request.urlopen(r, timeout=300) as f:
            destino.write_bytes(f.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"Erro HTTP {e.code}: {e.read().decode(errors='replace')[:1500]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--versoes", type=int, default=2)
    ap.add_argument("--refazer", action="store_true")
    a = ap.parse_args()
    (BASE / "audio").mkdir(exist_ok=True)
    antes = saldo()[0]
    for v in range(1, a.versoes + 1):
        d = BASE / "audio" / f"trilha_v{v}.mp3"
        if d.exists() and not a.refazer:
            print(d.name, "já existe"); continue
        gerar(d)
        print(d, f"{d.stat().st_size / 1e3:.0f} kB")
    print("créditos gastos:", saldo()[0] - antes)


if __name__ == "__main__":
    main()
