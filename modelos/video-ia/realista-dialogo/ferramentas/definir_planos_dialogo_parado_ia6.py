"""MODELO (exemplo = ia6; troque a lista L e o EXTRA pelo roteiro novo): grava o planos.json (plano a plano das 37 falas). Rodar de novo regrava a lista de planos (mantém montagem/audio_extra)."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
d = json.loads((BASE / "planos.json").read_text(encoding="utf-8"))
RA, MA, JU = "the well-groomed man in the burgundy jersey", "the tired man in the charcoal t-shirt", "the woman with wavy brown hair"
LE, FE, RI = "the clean-shaven fit man with swept-back dark hair", "the bearded man", "the chubby bald man"
CL, PA = "the silver-haired man in the black long-sleeve shirt", "the man in the olive-green t-shirt"
L = [  # id, imagem, fala, quem, palavras
    ("S01", "N01", 1, MA + " on the right covering the woman's eyes", None),
    ("S02", "N02", 2, JU + " whose eyes are covered", None),
    ("S03", "N03", 3, MA + " on the left", None), ("S04", "N04", 4, RA, None), ("S05", "N05", 5, MA, None),
    ("S06", "N03", 6, JU + " in the white t-shirt on the right", None),
    ("S07", "N04", 7, RA, [0, 13]), ("S07b", "N04b", 7, RA, [13, None]),
    ("S08", "N05", 8, MA, None),
    ("S09", "N04", 9, RA, [0, 13]), ("S09b", "N04b", 9, RA, [13, None]),
    ("S10", "N06", 10, JU, None), ("S11", "N03", 11, MA + " on the left", None),
    ("S12", "N10", 12, FE + " on the left", None), ("S13", "N11", 13, RI + " on the left", None),
    ("S14", "N10", 14, RI + " on the right", None), ("S15", "N12", 15, FE, None), ("S16", "N13", 16, FE + " standing", None),
    ("S17", "N14", 17, LE, None), ("S18", "N14b", 18, LE, None), ("S19", "N14", 19, LE, None), ("S20", "N14b", 20, LE, None),
    ("S21", "N20b", 21, CL, None), ("S22", "N20", 22, CL, None), ("S23", "N20b", 23, CL, None), ("S24", "N20", 24, CL, None),
    ("S25", "N20b", 25, CL, None), ("S26", "N21", 26, PA + " on the right", None), ("S27", "N20", 27, CL, None),
    ("S28", "N22", 28, PA, None), ("S29", "N20", 29, CL, [0, 6]), ("S29b", "N20b", 29, CL, [6, None]),
    ("S30", "N20", 30, CL, None), ("S31", "N22", 31, PA, None), ("S32", "N21", 32, PA + " on the right", None),
    ("S33", "N20", 33, CL, [0, 14]), ("S33b", "N20b", 33, CL, [14, None]), ("S34", "N20", 34, CL, None),
    ("S35", "N22", 35, PA, None), ("S36", "N20b", 36, CL, None), ("S37", "N21", 37, PA + " on the right", None),
]
planos = []
for i, img, fala, quem, pal in L:
    p = {"id": i, "img": img, "tipo": "fala", "fala": fala, "quem": quem}
    if pal:
        p["palavras"] = pal
    planos.append(p)
# quem ouve em planos com vários rostos (índices do bocas.json, da esquerda p/ a direita; ver revisao_bocas_ids.jpg)
# "calados" = quem aparece de frente e NÃO fala (vai no prompt do LTX-2.5, que sozinho escolhia o falante errado no piloto)
BURG, CHAR = "the smiling man in the burgundy jersey on the left", "the tired man in the charcoal t-shirt on the left"
EXTRA = {
    "S01": {"ouvintes": [0, 1, 2], "falantes": [3], "calados": BURG + " and the woman whose eyes are covered",
            "take": 4, "take_motivo": "a mão fica nos olhos; no t8 (InfiniteTalk) a mão saía"},
    "S02": {"take": 2, "take_motivo": "a mão fica nos olhos; no t6 (InfiniteTalk) a mão sumia no fim"},
    "S03": {"ouvintes": [1], "falantes": [0], "calados": "the woman in the white t-shirt on the right"},
    "S06": {"ouvintes": [0], "falantes": [1], "calados": CHAR},
    "S11": {"ouvintes": [1], "falantes": [0], "calados": "the woman in the white t-shirt on the right"},
    "S12": {"ouvintes": [1], "falantes": [0], "calados": "the chubby bald man on the right"},
    "S13": {"ouvintes": [1], "falantes": [0], "calados": "the fit man with swept-back hair on the upper bench on the right"},
    "S14": {"ouvintes": [0], "falantes": [1], "calados": "the bearded man on the left"},
    "S16": {"ouvintes": [0], "falantes": [2], "calados": "the chubby bald man sitting in the background on the left"},
    "S26": {"ouvintes": [0], "falantes": [1], "calados": "the silver-haired man in the black long-sleeve shirt on the left"},
    "S32": {"ouvintes": [0], "falantes": [1], "calados": "the silver-haired man in the black long-sleeve shirt on the left"},
    "S37": {"ouvintes": [0], "falantes": [1], "calados": "the silver-haired man in the black long-sleeve shirt on the left"},
}
for p in planos:
    p.update(EXTRA.get(p["id"], {}))
d["planos"] = planos
d["estilo_video"] = (", photorealistic live-action TV commercial footage of real people, natural subtle realistic motion, "
                     "natural skin texture, static camera with a very subtle natural handheld drift")
d["motor_falas"] = "ltx"          # piloto 26/11: LTX-2.5 A2V mais vivo, 704x1280 e ~4x mais rápido que o InfiniteTalk
d["takes_varios_rostos"] = 4      # planos com "ouvintes": 4 takes no LTX (ia6: 3 não bastaram em 3 de 11 planos)
d["takes_um_rosto"] = 2           # closes: 2 takes já na 1ª rodada (ia6: ~1 em 4 precisou de rodada extra)
d["pilotos"] = ["S01", "S20"]
d["montagem"] = {"cartela": {**d["montagem"].get("cartela", {}), "detalhe": "Mais de 80 mil pessoas já fizeram"}}
d["audio_extra"] = {"trilha": None, "efeitos": {
    "amb_estadio": ["Ambience of a Brazilian football stadium crowd from inside the stands: distant constant crowd murmur and cheering, "
                    "faint chants, no announcer, no music, steady, loopable", 22],
    "amb_sauna": ["Quiet dry sauna room tone: soft low hum, very faint crackle of the sauna heater, occasional subtle wood creak, "
                  "steady, loopable, no voices", 22],
    "amb_escritorio": ["Quiet small office room tone in a martial arts gym: soft air conditioner hum, very distant muffled training "
                       "sounds and mats, steady, loopable, no clear voices", 22],
    "sfx_sting": ["Short bright positive logo sting, soft chime and pop", 1.5]}}
d["montagem"]["legenda"] = "caixa"
d["montagem"]["fps"] = 24
d["montagem"]["efeitos"] = [{"arquivo": "sfx_sting.mp3", "plano": "cartela", "desloc": 0.0, "volume": 0.4}]
d["montagem"]["trilha"] = None
d["montagem"]["cor_quente"] = []
d["montagem"]["ambiente"] = [{"arquivo": "amb_estadio.mp3", "de": "S01", "ate": "S11", "volume": 0.22},
                             {"arquivo": "amb_sauna.mp3", "de": "S12", "ate": "S20", "volume": 0.25},
                             {"arquivo": "amb_escritorio.mp3", "de": "S21", "ate": "S37", "volume": 0.2}]
(BASE / "planos.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(planos), "planos")
