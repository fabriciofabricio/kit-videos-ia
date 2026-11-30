"""cr06 v2 (podcast no Flow): 4 imagens NOVAS de planos abertos (os dois na mesa, o estúdio inteiro), no ChatGPT.
Mesmo bloco de estilo das imagens do cr06; anexos = fichas R1 (Diogo) e R3 (Caio depois) + Q06 (estúdio) [+ Q04 (foto na TV)].
Saem em cr06/imagens/P01..P04.jpg.   python cr06/flow-v2/definir_imagens.py  ->  cr06/flow-v2/lote-imagens.json
depois: python chatgpt/chatgpt.py lote cr06/flow-v2/lote-imagens.json
"""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
velho = json.loads((AQUI.parent / "lote-imagens.json").read_text(encoding="utf-8"))
q06 = next(i for c in velho["chats"] for i in c["imagens"] if i["codigo"] == "Q06")["prompt"]
ESTILO = q06[q06.index("\nRENDER STYLE"):].replace("35-50mm lens", "24-35mm lens")
CAB = ("attached image 1 = DIOGO the podcast host (34, Brazilian, black cap worn backwards, full dark beard, black hoodie, over-ear "
       "headphones around the neck); attached image 2 = CAIO AFTER (29, Brazilian, defined jawline, clear skin, modern short haircut "
       "with a mid fade, neat short beard, fitted olive overshirt over a white t-shirt); attached image 3 = the SAME podcast studio "
       "(same table, mics, acoustic panels, lamps and neon light).\n")
SET = ("SETTING: a popular Brazilian podcast studio: dark acoustic foam panels, warm practical lamps, a soft purple-and-blue neon glow "
       "(an abstract neon shape, NO letters), two professional broadcast microphones on boom arms, a wooden table with mugs, a laptop "
       "and cables, a big TV monitor on the back wall, a shelf with plants. Real podcast multi-camera production look. ")

IMGS = [
    ("P01", ["R1", "R3", "Q06"],
     "WIDE ESTABLISHING SHOT of the whole podcast set, camera about 4 meters back at table height, centered: the wooden table across "
     "the lower third, CAIO AFTER sitting on the LEFT and DIOGO sitting on the RIGHT, angled toward each other, both visible from the "
     "waist up, each behind his own microphone on a boom arm; the full studio around and above them (panels, lamps, neon, the TV on "
     "the back wall with a dark screen). DIOGO leans forward with an amazed grin, one hand open toward Caio, talking; CAIO listens "
     "with the MOUTH CLOSED and a slightly embarrassed smile. Both faces small but sharp."),
    ("P02", ["R1", "R3", "Q06"],
     "WIDE three-quarter shot from behind CAIO AFTER's left shoulder (his blurred olive shoulder and the back of his head in the LEFT "
     "foreground): across the table DIOGO, seen from the waist up behind his microphone, laughing and pointing to the side at the "
     "producer off-frame on the right, talking, head turned to the right; the studio, the neon and the lamps behind him. Wide enough "
     "to see the table, both microphones and the room."),
    ("P03", ["R1", "R3", "Q06"],
     "WIDE three-quarter shot from behind DIOGO's right shoulder (his blurred black hoodie shoulder, backwards cap and headphones in "
     "the RIGHT foreground): across the table CAIO AFTER, seen from the waist up behind his microphone, talking calmly and gesturing "
     "with one open hand, looking at Diogo, NOT at the camera; the acoustic panels, warm lamps and plants behind him. Wide enough to "
     "see the table, both microphones and the room."),
    ("P04", ["R1", "R3", "Q06", "Q04"],
     "Attached image 4 = the old photo shown on the studio TV. WIDE shot from the side of the table: the big TV monitor on the studio "
     "wall in the upper part of the frame shows the SAME old photo of the chubby young man with glasses as attached image 4; below, "
     "at the table, DIOGO with both hands on his head in disbelief, laughing, looking up at the TV, talking; CAIO AFTER next to him "
     "laughing with the mouth closed, shaking his head, also looking at the TV. Both seen from the waist up, microphones in front."),
]

lote = {"nome": "cr06-v2", "saida": "../imagens", "formato": "9:16", "conversa_por_imagem": True, "modelo": "", "pausa_s": [6, 14],
        "chats": [{"nome": "abertos", "anexos": [], "contexto": "",
                   "imagens": [{"codigo": c, "anexos": a, "prompt": CAB + SET + p + ESTILO} for c, a, p in IMGS]}]}
(AQUI / "lote-imagens.json").write_text(json.dumps(lote, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(IMGS)} imagens -> lote-imagens.json")
