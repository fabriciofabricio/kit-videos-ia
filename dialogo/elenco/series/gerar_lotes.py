# -*- coding: utf-8 -*-
"""Monta os lotes do ChatGPT para o banco de personagens de séries (South Park, Family Guy, Rick and Morty).

    python dialogo/elenco/series/gerar_lotes.py
    python chatgpt/chatgpt.py lote dialogo/elenco/series/lote-1-fichas.json      # 18 fichas (neutro, boca fechada) -> aprovar
    python chatgpt/chatgpt.py lote dialogo/elenco/series/lote-2-emocoes.json     # 5 emoções de boca fechada, ficha anexada
    python chatgpt/chatgpt.py lote dialogo/elenco/series/lote-3-bocas.json       # boca aberta de cada emoção, versão fechada anexada

Saída: <serie>/<personagem>/<emocao>-<boca>.jpg (1024x1536, fundo branco; recortar com rembg depois).
Referência de cada personagem: referencias/personagens-desenhos/<serie>/<personagem>/FOLHA.jpg
Cada rodada depende da anterior (o lote resolve os anexos na hora): rode uma de cada vez.
"""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REF = AQUI.parents[2] / "referencias" / "personagens-desenhos"

SERIES = {
    "south-park": ("South Park", "the South Park cutout construction-paper look: simple flat shapes, flat colors, "
                   "round head, small stubby body, minimal detail, no gradients", {
        "stan-marsh": ("Stan Marsh", "4th-grade boy, blue beanie with red pom-pom and red brim, brown jacket, blue pants, red mittens"),
        "kyle-broflovski": ("Kyle Broflovski", "4th-grade boy, green ushanka hat, orange jacket, dark green pants, green mittens"),
        "eric-cartman": ("Eric Cartman", "chubby 4th-grade boy, cyan beanie with yellow pom-pom and yellow brim, red jacket, "
                         "brown pants, yellow mittens"),
        "kenny-mccormick": ("Kenny McCormick", "4th-grade boy in an orange parka with the hood pulled tight, only his eyes "
                            "visible, his mouth always hidden by the hood, brown mittens"),
        "butters-stotch": ("Butters Stotch", "4th-grade boy, blond hair with a flip, light teal shirt, green pants"),
        "randy-marsh": ("Randy Marsh", "ADULT man, Stan's father, short dark brown hair, thick dark mustache, his classic "
                        "everyday adult look (not a child version)"),
    }),
    "family-guy": ("Family Guy", "the Family Guy official 2D style: clean black outlines, flat colors, simple shading", {
        "peter-griffin": ("Peter Griffin", "heavyset man, round glasses, white shirt, green pants, big chin"),
        "lois-griffin": ("Lois Griffin", "woman with red hair, green shirt, tan pants"),
        "stewie-griffin": ("Stewie Griffin", "baby with a football-shaped head, red overalls over a yellow shirt"),
        "brian-griffin": ("Brian Griffin", "white anthropomorphic dog standing upright on two legs, red collar"),
        "meg-griffin": ("Meg Griffin", "teenage girl, pink beanie, round glasses"),
        "chris-griffin": ("Chris Griffin", "chubby teenage boy, his classic standard outfit"),
        "glenn-quagmire": ("Glenn Quagmire", "man with a huge chin, Hawaiian shirt, his classic standard look"),
    }),
    "rick-and-morty": ("Rick and Morty", "the Rick and Morty official 2D style: clean black outlines, flat colors, "
                       "slightly wobbly lines, simple shading", {
        "rick-sanchez": ("Rick Sanchez", "old scientist, spiky light-blue-grey hair, unibrow, white lab coat over a light "
                         "blue shirt, brown pants"),
        "morty-smith": ("Morty Smith", "14-year-old boy, brown hair, yellow t-shirt, blue pants"),
        "summer-smith": ("Summer Smith", "teenage girl, orange-red hair in a ponytail, pink top"),
        "beth-smith": ("Beth Smith", "woman with short blonde hair, her classic standard outfit"),
        "jerry-smith": ("Jerry Smith", "insecure dad, brown hair, his classic standard outfit"),
    }),
}

EMOCOES = {
    "neutro": "neutral calm expression",
    "feliz": "HAPPY: big cheerful smile, happy eyes",
    "bravo": "ANGRY: furrowed eyebrows angled down, angry glaring eyes, tense frown",
    "triste": "SAD: eyebrows raised in the middle, droopy eyes, downturned mouth",
    "surpreso": "SURPRISED: eyes wide open, eyebrows raised high, shocked look",
    "desconfiado": "SUSPICIOUS/SKEPTICAL: one eyebrow raised, squinted eyes, mouth in a lopsided smirk",
}

FUNDO = ("BACKGROUND: plain flat pure white background, no floor, no cast shadow, no scenery, no text, no logos, "
         "no watermark. Only this one character, nothing in the hands.")


def ref(serie, pers):
    # FOLHA.jpg = 6 miniaturas da busca (o CDN da Fandom bloqueia download automático com Cloudflare)
    f = REF / serie / pers / "FOLHA.jpg"
    return Path("../../..") / f.relative_to(AQUI.parents[2]) if f.exists() else None


def boca_fechada(pers):
    return ("the mouth stays hidden behind the parka hood" if pers == "kenny-mccormick" else "MOUTH CLOSED")


def boca_aberta(pers):
    if pers == "kenny-mccormick":
        return ("he is TALKING: the mouth stays hidden by the hood, but the hood's face opening squeezes and bulges "
                "slightly around the mouth area, as when he talks muffled in the show")
    return "MOUTH OPEN mid-word as if talking (medium open, as the show draws it when the character speaks)"


def lote(nome, imagens):
    return {"nome": f"series-{nome}", "saida": ".", "formato": "2:3", "conversa_por_imagem": True, "modelo": "",
            "pausa_s": [10, 25], "chats": [{"nome": nome, "anexos": [], "contexto": "", "imagens": imagens}]}


l1, l2, l3 = [], [], []
for serie, (titulo, estilo, pers_d) in SERIES.items():
    for pers, (nome, desc) in pers_d.items():
        (AQUI / serie / pers).mkdir(parents=True, exist_ok=True)
        base = f"{serie}/{pers}"
        r = ref(serie, pers)
        l1.append({"codigo": f"{base}/neutro-fechada", "anexos": [r.as_posix()] if r else [], "prompt": (
            f"The attached image is a sheet of numbered reference pictures of {nome}, only to show who the character is "
            f"and his/her classic official look (design, colors, clothes, proportions). Some pictures may be fan art, "
            f"toys or group shots: ignore those, follow only the official show look and ignore the numbers.\nDraw {nome} from {titulo} ({desc}), in the exact official art style of {titulo}: "
            f"{estilo}.\nPOSE: standing, FULL BODY from the top of the head to the feet, facing the viewer straight on "
            f"(front view), arms relaxed at the sides, {EMOCOES['neutro']}, {boca_fechada(pers)}, eyes looking at the "
            f"viewer.\nFRAMING: vertical image, character centered, occupying about 85% of the image height, empty "
            f"margin around, feet fully visible.\n{FUNDO}")})
        mesma = (f"The attached image is {nome} from {titulo}. Redraw EXACTLY this same image: same character, same art "
                 f"style, same body pose, same arms, same position and size in the frame, same framing, same white "
                 f"background. ")
        for emo, txt in EMOCOES.items():
            if emo != "neutro":
                l2.append({"codigo": f"{base}/{emo}-fechada", "anexos": [f"{base}/neutro-fechada"], "prompt": (
                    mesma + f"Change ONLY the face (eyes, eyebrows, mouth) to this emotion: {txt}. "
                    f"{boca_fechada(pers)}.\n{FUNDO}")})
            l3.append({"codigo": f"{base}/{emo}-aberta", "anexos": [f"{base}/{emo}-fechada"], "prompt": (
                mesma + f"Keep the same facial expression ({txt}) and change ONLY the mouth: {boca_aberta(pers)}. "
                f"Everything else must stay identical so the two images can be swapped to animate speech.\n{FUNDO}")})

for arq, nome, imgs in [("lote-1-fichas.json", "fichas", l1), ("lote-2-emocoes.json", "emocoes", l2),
                        ("lote-3-bocas.json", "bocas", l3)]:
    (AQUI / arq).write_text(json.dumps(lote(nome, imgs), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{arq}: {len(imgs)} imagens")
