"""MODELO (exemplo = ia6; troque fichas/cenários/planos pelo roteiro novo; mantenha os blocos de estilo): grava o imagens.json fotorrealista (estilo, fichas R1-R8, cenários e planos). Rodar de novo regrava tudo."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
d = json.loads((BASE / "imagens.json").read_text(encoding="utf-8"))
d["_como_usar"] = ("ia6 fotorrealista. python <projeto>/ferramentas/definir_imagens.py && python <projeto>/ferramentas/lote_imagens.py; "
                   "chatgpt.py lote --so R1..R8; depois as refs de cenário N01,N10,N21; depois o resto.")
d["estilo_cena"] = (
    "RENDER STYLE (most important): an ULTRA-PHOTOREALISTIC still frame from a high-end live-action TV commercial, shot on an "
    "ARRI Alexa cinema camera with a 35-50mm lens. Real people with natural skin texture: visible pores, fine lines, slight "
    "redness, peach fuzz, realistic subsurface scattering, natural catchlights in the eyes, individual hair strands. Natural "
    "motivated lighting, shallow depth of field with soft creamy background bokeh, realistic color grading, very subtle film "
    "grain. It must look like a real photograph of real people, NOT CGI, NOT a 3D render, NOT an illustration, NOT airbrushed, "
    "no plastic or waxy skin, no over-sharpening.\n"
    "Characters must look exactly like their attached reference photos (same face, age, hair, beard, skin, body and clothes). "
    "Only the people described are in sharp focus; background people (if any) are blurred and nobody else stands between the "
    "camera and the main characters. Natural anatomy: exactly five fingers per hand. Keep faces and the key action in the upper "
    "two thirds of the frame. No text, no letters, no logos, no team crests, no readable signs, no watermark. Vertical 9:16.")
d["estilo_ficha"] = (
    "an ULTRA-PHOTOREALISTIC studio portrait photograph of a real person, shot on a full-frame camera with an 85mm lens, soft "
    "even key light. Natural skin texture with visible pores and the real marks of the person's age and lifestyle (as "
    "described), individual hair strands, natural eyes with catchlights. NOT CGI, NOT a 3D render, NOT an illustration, NOT "
    "airbrushed, no beauty filter.")
d["folha_ficha"] = ("CHARACTER REFERENCE PHOTO: waist-up, facing the camera, neutral relaxed expression with a hint of personality, "
                    "centered, plain light-grey seamless background. No text, no letters, no logos, no watermark. Vertical 9:16.")
d["personagens"] = {
    "RA": {"ficha": "R1", "desc": "RAFAEL (42, very well-kept, short trimmed beard, plain burgundy jersey)"},
    "MA": {"ficha": "R2", "desc": "MARCOS (42 looking 52, puffy tired face, grey stubble, loose charcoal t-shirt, belly)"},
    "JU": {"ficha": "R3", "desc": "JULIANA (about 40, shoulder-length wavy brown hair, white t-shirt)"},
    "LE": {"ficha": "R4", "desc": "LEO (45, well-kept, dark-brown hair swept back, clean-shaven, lean fit, white towel around the waist)"},
    "FE": {"ficha": "R5", "desc": "FERNANDO (44, full messy beard, reddish oily skin, white towel around the waist)"},
    "RI": {"ficha": "R6", "desc": "RICARDO (46, chubby, bald on top with short sides, white towel around the waist)"},
    "CL": {"ficha": "R7", "desc": "MESTRE CLAUDIO (48, silver hair, short trimmed grey beard, black long-sleeve t-shirt)"},
    "PA": {"ficha": "R8", "desc": "PAULO (45, tired saggy skin, scruffy stubble, thinning hair, olive-green t-shirt)"},
}
d["cenarios"] = {
    "EST": {"ref": "N01", "desc_ref": "the SAME stadium stand (keep the place, crowd colors and sunlight identical)",
            "texto": "SETTING: the packed stands of a BRAZILIAN football stadium on a sunny afternoon, rows of green stadium seats, "
                     "a blurred crowd of fans standing and cheering in plain jerseys of mixed colors (no crests, no logos, no text), "
                     "warm golden afternoon sunlight, the pitch out of frame."},
    "SAU": {"ref": "N10", "desc_ref": "the SAME sauna (keep the wood, benches and warm light identical)",
            "texto": "SETTING: the dry sauna of a Brazilian gym, entirely made of light pine wood planks, two levels of wooden "
                     "benches, two warm wall sconces with wooden slats, soft warm amber light, a little haze in the air, the men's "
                     "skin slightly glistening with sweat."},
    "ESC": {"ref": "N21", "desc_ref": "the SAME jiu-jitsu academy office (keep the room, objects and light identical)",
            "texto": "SETTING: the small office of a BRAZILIAN jiu-jitsu academy: beige walls, a wooden shelf with trophies and "
                     "medals, framed photos of competitions and several belts (white, blue, purple, brown, black) hanging on the "
                     "wall, a simple wooden desk with a laptop and papers, an open doorway in the background showing the blue "
                     "tatami mats of the training room (no glass between the camera and the people), soft daylight mixed with "
                     "warm interior light."},
}


def F(c, t):
    return {"codigo": c, "anexos": [], "texto": t}


d["fichas"] = [
    F("R1", "Character RAFAEL, Brazilian man, 42 years old but strikingly well-kept, could pass for early 30s while still "
            "believable as 42: smooth even healthy skin with real texture, well-groomed natural eyebrows, defined jawline, short "
            "neatly trimmed dark beard, dark-brown hair in a modern short textured cut, bright confident easy smile, fit build. "
            "Plain burgundy football jersey with no crest and no logo."),
    F("R2", "Character MARCOS, Brazilian man, 42 years old but looks 52: puffy round face, double chin, deep dark under-eye bags, "
            "dull uneven skin with sun spots and enlarged pores, bushy unkempt eyebrows, receding hairline with short greying dark "
            "hair, two-day grey stubble, tired eyes, likeable everyman. Loose charcoal-grey t-shirt over a noticeable belly."),
    F("R3", "Character JULIANA, Brazilian woman, about 40, attractive and natural: shoulder-length wavy chestnut-brown hair, warm "
            "brown eyes, light tan skin with real texture, minimal makeup, playful teasing look. Plain white fitted t-shirt and "
            "blue jeans."),
    {"codigo": "R4", "anexos": ["R4_v1"], "texto": "Character LEO: the SAME man as the attached photo (copy his face, hair, skin and "
            "body EXACTLY), Brazilian, 45 years old and very well-kept, clean-shaven, dark-brown hair swept back, calm confident look. "
            "Shirtless with a white towel around his waist (as in a sauna). FRAMING: chest-up portrait, his face LARGE in the upper "
            "half of the image (not full body)."},
    F("R5", "Character FERNANDO, Brazilian man, 44: full dark messy beard, reddish irritated oily skin with visible pores and a few "
            "blemishes, dark under-eye circles, thick unruly misaligned eyebrows, messy dark hair, hairy chest, average slightly "
            "soft build, frustrated tired look. Shirtless with only a white towel wrapped around his waist (as in a sauna), shown "
            "from mid-thigh up."),
    F("R6", "Character RICARDO, Brazilian man, 46: chubby with a round belly, bald on top with short dark hair on the sides, round "
            "friendly face, light stubble, mischievous grin, jokester. Shirtless with only a white towel wrapped around his waist "
            "(as in a sauna), shown from mid-thigh up."),
    F("R7", "Character MESTRE CLAUDIO, Brazilian man, 48, jiu-jitsu master: short silver-grey hair, short neatly trimmed grey "
            "beard, excellent skin for his age with natural texture and a few laugh lines, strong jaw, intense calm confident eyes, "
            "athletic build. Fitted plain black long-sleeve t-shirt."),
    F("R8", "Character PAULO, Brazilian man, 45: tired saggy skin, dark under-eye circles, sallow complexion, scruffy uneven "
            "stubble, thinning dark hair, slightly heavy build, insecure but hopeful expression. Plain olive-green t-shirt and "
            "khaki pants."),
]


def P(c, q, cen, t):
    return {"codigo": c, "quem": q, "cenario": cen, "texto": t}


d["planos"] = [
    P("N01", ["RA", "JU", "MA"], "EST",
      "Medium shot in the stands. On the LEFT, RAFAEL stands cheering, one arm raised holding a plain burgundy scarf, big smile, "
      "looking toward the pitch (off-frame left). In the CENTER-RIGHT foreground JULIANA stands turned toward Rafael, staring at "
      "him with a dreamy smile. Right behind her, MARCOS reaches around and covers Juliana's eyes with his right hand (his palm "
      "over her eyes, fingers together, natural hand), annoyed, looking at her. All three faces clearly visible."),
    P("N02", ["JU", "MA"], "EST",
      "Close-up of JULIANA, face in the upper third: MARCOS's hand covers her eyes from behind (only his hand, forearm and a "
      "blurred part of his shoulder visible), she smirks and talks, chin slightly raised, cheeky. Blurred crowd behind."),
    P("N03", ["MA", "JU", "RA"], "EST",
      "Over-the-shoulder shot from behind RAFAEL: his burgundy-jersey shoulder and the back of his head blurred in the left "
      "foreground. MARCOS and JULIANA stand side by side facing the camera, looking at Rafael; Marcos talks to him, perplexed and "
      "envious; Juliana next to him, amused. Both faces clearly visible."),
    P("N04", ["RA"], "EST",
      "Medium close-up of RAFAEL alone, chest up, turned to the right toward someone off-frame, relaxed friendly smile, talking, "
      "the burgundy scarf over his shoulder. Blurred crowd behind."),
    P("N04b", ["RA"], "EST",
      "Close-up of RAFAEL alone, face filling the upper half, slight three-quarter angle looking just off-camera to the right, "
      "confident and kind, talking. Shallow depth of field, blurred crowd."),
    P("N05", ["MA"], "EST",
      "Close-up of MARCOS alone, face in the upper half, looking just off-camera to the left at someone, half incredulous half "
      "desperate, talking. Blurred crowd."),
    P("N06", ["JU", "MA"], "EST",
      "Medium close-up of JULIANA looking to the side at MARCOS (his blurred shoulder and part of his face in the right "
      "foreground), raising an eyebrow, teasing smile, talking to him."),
    P("N10", ["FE", "RI"], "SAU",
      "Wide shot of the sauna: FERNANDO and RICARDO sit side by side on the lower wooden bench, white towels around their waists, "
      "feet on the floor. Fernando, on the LEFT, slumps back exhausted, talking; Ricardo, on the RIGHT, looks at him smirking. "
      "Nobody else."),
    P("N11", ["RI", "LE"], "SAU",
      "Medium shot: RICARDO sits on the lower bench on the LEFT, pointing with his thumb toward LEO and grinning, talking. LEO sits "
      "on the upper bench on the RIGHT, relaxed, back against the wall, calm, eyes half closed, his face clearly visible. Nobody else."),
    P("N12", ["FE"], "SAU",
      "Close-up of FERNANDO alone, sweaty bearded face in the upper half, frustrated, talking, warm sconce light behind him."),
    P("N13", ["FE", "RI", "LE"], "SAU",
      "Over-the-shoulder shot from behind LEO, who is seated in the RIGHT foreground (his blurred bare shoulder and the side of his "
      "head, out of focus). FERNANDO stands in the middle, towel around his waist, seen down to the knees, facing Leo and talking "
      "to him, hands open, frustrated. RICARDO sits on the bench in the background on the left, watching. Fernando's face clearly "
      "visible."),
    P("N14", ["LE"], "SAU",
      "Close-up of LEO alone, seated, face in the upper half, looking UP and slightly to the left at someone standing "
      "(off-frame), calm knowing half-smile, talking. Warm wood behind."),
    P("N14b", ["LE"], "SAU",
      "Medium close-up of LEO alone, chest up, seated, leaning forward with his forearms on his knees, looking up to the left, "
      "explaining calmly, talking. Warm sconce light, wood planks behind."),
    P("N20", ["CL"], "ESC",
      "TIGHT CLOSE-UP of MESTRE CLAUDIO alone: only his head, neck and the top of his shoulders are in frame, his face LARGE "
      "and filling the upper half of the image, eyes at about one third from the top. He looks just off-camera to the right at "
      "Paulo, serious and convincing, mid-sentence. NO hands in the frame, nobody else in the frame (no shoulder, no other "
      "person). Long lens, very shallow depth of field: the wall with belts behind him is a soft blur."),
    P("N20b", ["CL", "PA"], "ESC",
      "Over-the-shoulder medium shot from behind PAULO (his blurred olive-green shoulder and the back of his head in the right "
      "foreground, out of focus). MESTRE CLAUDIO sits facing the camera, forearms on his knees, firm and confident, explaining, "
      "talking to Paulo. Claudio's face clearly visible."),
    P("N21", ["CL", "PA"], "ESC",
      "Wide shot of the office: MESTRE CLAUDIO and PAULO sit in two chairs facing each other at an angle near the wooden desk, "
      "three-quarter views; Claudio on the LEFT, Paulo on the RIGHT, Paulo leans forward talking, unsure. Both faces visible. The "
      "trophy shelf, belts on the wall and the open doorway to the blue tatami behind them. Nobody else."),
    P("N22", ["PA", "CL"], "ESC",
      "Over-the-shoulder close shot from behind MESTRE CLAUDIO (his blurred black-sleeved shoulder and silver hair in the left "
      "foreground). PAULO sits facing the camera, face in the upper half, hesitant, talking to Claudio. Paulo's face clearly visible."),
]
(BASE / "imagens.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"imagens.json: {len(d['fichas'])} fichas, {len(d['planos'])} planos")
