"""MODELO PADRÃO do formato realista (exemplo = ia6e3, aprovado: diálogo em movimento + coberturas; troque pelo roteiro novo): grava o planos.json. Rodar de novo regrava (mantém a cartela).
Fala = diálogo em movimento (lip-sync LTX, campos acao/camera). Cobertura = tipo "acao" + motor "ltx": a voz do plano
continua por cima, o LTX recebe silêncio (ninguém mexe a boca) e anima a ação descrita em "movimento"."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
d = json.loads((BASE / "planos.json").read_text(encoding="utf-8"))
CL, PA = "the silver-haired man in the black long-sleeve shirt", "the man in the olive-green t-shirt"


def F(i, img, fala, quem, pal=None, **kw):
    p = {"id": i, "img": img, "tipo": "fala", "fala": fala, "quem": quem, **kw}
    if pal:
        p["palavras"] = pal
    return p


def C(i, img, fala, movimento, camera, pal=None, **kw):
    p = {"id": i, "img": img, "tipo": "acao", "motor": "ltx", "fala": fala, "movimento": movimento, "camera": camera, **kw}
    p["palavras"] = pal or [0, None]
    return p


planos = [
    F("E01", "A01", 1, CL + " on the left", calados="the man in the olive-green t-shirt on the right",
      acao="Both men keep walking slowly toward the camera side by side; the speaker gestures with his right hand as he talks.",
      camera="smooth steady backward tracking shot (dolly out), keeping both men framed as they walk."),
    C("E02", "B01", 2, "The man takes selfies of his own face from different angles: he slowly turns his head from facing the "
      "phone to show his left profile, then turns back and shows his right profile, adjusting the phone in his hand.",
      "slow push-in."),
    C("E03", "B02", 3, "The man looks at his phone screen with growing interest, his thumb scrolls slowly, he tilts his head; "
      "the phone stays steady and its screen stays a flat green rectangle.", "very slow push-in toward the phone.",
      tela="analise"),
    C("E04", "B03", 4, "He glides the jade stone slowly along his cheekbone two times, then opens his eyes and touches his jaw "
      "with his fingertips, quietly satisfied.", "slow push-in."),
    C("E05", "B04", 5, "The friend shakes Paulo gently by the shoulders, laughing silently in disbelief and pointing at his face; "
      "Paulo smiles and shrugs, a little embarrassed. Closed-mouth smiles, nobody talks.", "slight natural handheld movement."),
    F("E06", "A02", 6, PA + " facing the camera", acao="He gestures with one open hand as he asks, hopeful.",
      camera="slow push-in."),
    C("E07", "B05", 7, "Paulo walks his daughter slowly down the aisle toward the camera, proud and confident; guests turn their "
      "heads to look at him, impressed; flower petals drift in the air.", "slow backward tracking shot, gentle slow motion."),
    F("E08", "A03", 8, PA + " sitting on the bench", acao="He rubs his hands together nervously as he talks.",
      camera="slow push-in."),
    F("E09", "A04", 9, CL, [0, 6], camera="slow push-in toward his face."),
    F("E10", "A05", 9, CL + " walking", [6, None],
      acao="He keeps walking slowly from right to left along the edge of the mat, turning his head to the left as he talks.",
      camera="smooth lateral tracking shot following him."),
    F("E11", "A06", 10, CL, [0, 6], acao="He taps his temple with his index finger on the key words.", camera="slow push-in."),
    C("E12", "B06", 10, "His hands pull the new white belt tight into a knot, then he lifts his head and looks straight ahead, "
      "determined.", "slow tilt up from the knot to his face.", [6, None]),
    C("E13", "B07", 11, "The laser device glides slowly across the cheek, its thin red light pulsing.", "slow push-in."),
    C("E14", "B08", 12, "A gloved finger flicks the syringe; the tiny drop at the needle tip trembles and falls.", "static macro shot."),
    F("E15", "A07", 13, CL + " on the left", [0, 14], calados="the man in the olive-green t-shirt on the right",
      acao="He gives Paulo's shoulder a friendly squeeze as he talks.", camera="slow push-in."),
    C("E16", "B09", 13, "He splashes water on his face twice, then straightens up with his eyes closed, fresh, water dripping.",
      "slight slow push-in.", [14, None]),
    C("E17", "B10", 14, "Coffee pours into the cup with rising steam; in the background the man reaches for the cup, smiling.",
      "static shot, shallow focus."),
    F("E18", "A08", 15, PA, camera="subtle natural handheld movement."),
    F("E19", "A09", 16, CL, [0, 10], acao="He nods confidently as he talks.", camera="slow arc around him."),
    F("E20", "A10", 16, CL, [10, None], acao="He keeps his open hand extended toward Paulo, waiting for the handshake.",
      camera="slow push-in."),
    F("E21", "A11", 17, PA + " on the right", [0, 1], calados="the silver-haired man in the black shirt on the left",
      acao="They shake hands firmly once.", camera="static."),
    F("E22", "A12", 17, PA, [1, None], tela="analise",
      acao="He shows the phone, moving it slightly as he talks; the screen keeps facing the camera and stays flat green.",
      camera="slow push-in."),
]
# quem ouve nos planos com 2 rostos de frente (índices do bocas.json, esquerda -> direita; conferir revisao_bocas_ids.jpg)
EXTRA = {"E01": {"ouvintes": [1], "falantes": [0]}, "E15": {"ouvintes": [1], "falantes": [0]},
         "E21": {"ouvintes": [0], "falantes": [1]}, "E22": {"falantes": [1]}, "E18": {"falantes": [1]}}
# takes escolhidos a olho (a nota não vê estranho entrando no quadro nem olhar de perfil; folhas revisao_t1/t2.jpg)
TAKES = {"E01": (1, "fala virando para o Paulo, andando"), "E15": (3, "melhor sincronia, olha o Paulo"),
         "E21": (1, "olha o Cláudio no trecho usado"), "E08": (2, "melhor sincronia"), "E10": (1, "andando, sem defeito"),
         "E11": (1, "no t2 um estranho aparece na borda"), "E20": (1, "no t2 um estranho aperta a mão"),
         "E22": (1, "no t2 o celular começa torto"), "E03": (1, "no t2 o polegar cobre a tela do app")}
for p in planos:
    p.update(EXTRA.get(p["id"], {}))
    if p["id"] in TAKES:
        p["take"], p["take_motivo"] = TAKES[p["id"]]
d["planos"] = planos
d["estilo_video"] = (", photorealistic live-action TV commercial footage of real people, natural realistic motion, "
                     "natural skin texture, cinematic camera movement")
d["motor_falas"] = "ltx"
d["takes_um_rosto"], d["takes_varios_rostos"], d["takes_cobertura"] = 2, 4, 2
d["pilotos"] = []
ACAD = "amb_academia.mp3"
d["montagem"] = {
    "cartela": d["montagem"].get("cartela", {}), "legenda": "caixa", "fps": 24, "cor_quente": [],
    "trilha": {"arquivo": "trilha.mp3", "volume": 0.09, "entra": "E01", "lenta": None, "para": None, "volta": None},
    "efeitos": [{"arquivo": "sfx_whoosh.mp3", "plano": e, "desloc": -0.08, "volume": 0.22} for e in ("E02", "E07", "E12", "E13", "E16")]
               + [{"arquivo": "sfx_sting.mp3", "plano": "cartela", "desloc": 0.0, "volume": 0.4}],
    "ambiente": [{"arquivo": ACAD, "de": a, "ate": b, "volume": 0.18}
                 for a, b in (("E01", "E01"), ("E06", "E06"), ("E08", "E11"), ("E15", "E15"), ("E18", "E22"))],
}
d["audio_extra"] = {
    "trilha": ["instrumental", "modern upbeat motivational commercial", "light hip-hop groove", "warm acoustic guitar",
               "soft punchy drums", "positive and confident", "100 bpm"],
    "trilha_evitar": ["vocals", "singing", "lyrics", "dark", "aggressive", "EDM drop", "sad"],
    "trilha_ms": 75000,
    "efeitos": {
        "amb_academia": ["Ambience of a jiu-jitsu gym training area: bodies hitting the mats, gi fabric rustling, light breathing, "
                         "distant muffled instructions, no clear words, steady, loopable", 22],
        "sfx_whoosh": ["Short soft whoosh transition", 0.6],
        "sfx_sting": ["Short bright positive logo sting, soft chime and pop", 1.5]},
}
(BASE / "planos.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(planos), "planos")
