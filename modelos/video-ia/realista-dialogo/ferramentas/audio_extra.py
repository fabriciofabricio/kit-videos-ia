"""Vídeo-diálogo PS2 (receita do ia5): trilha (ElevenLabs Music) e efeitos sonoros (ElevenLabs Sound Effects).
Uso (na raiz do kit): python <projeto>/ferramentas/audio_extra.py [--refazer]   -> <projeto>/audio/trilha.mp3, sfx_*.mp3
O estilo da trilha e a lista de efeitos vêm do bloco "audio_extra" do planos.json (padrão = ia5: jukebox anos 50).
Crédito desprezível. A trilha sai com ~50 s "loopável": o montar.py usa só os trechos das deixas (entra/lenta/para/volta).
"""
import json, sys, urllib.request
from pathlib import Path
BASE = Path(__file__).resolve().parent.parent
API = "https://api.elevenlabs.io/v1"
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); from kit.config import exigir
K = exigir("ELEVENLABS_API_KEY")
PADRAO = {
    "trilha": ["instrumental", "1950s American diner jukebox", "doo-wop rock and roll", "warm vintage",
               "upright bass, light brushed drums, clean electric guitar, piano", "playful romantic comedy", "120 bpm"],
    "trilha_evitar": ["vocals", "singing", "lyrics", "modern", "electronic", "dark"],
    "efeitos": {
        "sfx_tesoura": ["Close-up barber scissors snipping hair quickly, three crisp snips", 1.5],
        "sfx_disco": ["Vinyl record scratch, music abruptly stops, comedic", 1.0],
        "sfx_whoosh": ["Short soft whoosh transition", 0.6],
        "sfx_sting": ["Short bright positive logo sting, soft chime and pop", 1.5],
    },
}
cfg = {**PADRAO, **json.loads((BASE / "planos.json").read_text(encoding="utf-8")).get("audio_extra", {})}


def post(rota, corpo, destino):
    if destino.exists() and "--refazer" not in sys.argv:
        print(destino.name, "já existe"); return
    r = urllib.request.Request(API + rota, method="POST", data=json.dumps(corpo).encode(),
                               headers={"xi-api-key": K, "Content-Type": "application/json"})
    destino.write_bytes(urllib.request.urlopen(r, timeout=300).read())
    print(destino.name, f"{destino.stat().st_size / 1e3:.0f} kB")


A = BASE / "audio"; A.mkdir(exist_ok=True)
if cfg.get("trilha"):   # "trilha": null no planos.json = sem música (ia6: só som ambiente, como a referência)
  post("/music?output_format=mp3_44100_192", {"model_id": "music_v1", "composition_plan": {
    "positive_global_styles": cfg["trilha"], "negative_global_styles": cfg["trilha_evitar"],
    "sections": [{"section_name": "Groove", "duration_ms": int(cfg.get("trilha_ms", 50000)), "lines": [],
                  "positive_local_styles": ["steady easygoing groove", "loopable", "no big build"],
                  "negative_local_styles": ["fade out", "silence"]}]}}, A / "trilha.mp3")
for n, (txt, d) in cfg["efeitos"].items():
    post("/sound-generation?output_format=mp3_44100_128", {"text": txt, "duration_seconds": d, "prompt_influence": 0.5}, A / f"{n}.mp3")
