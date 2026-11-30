"""MODELO PADRÃO do formato realista (exemplo = ia6e3, aprovado: diálogo em movimento + coberturas; troque pelo roteiro novo): grava o imagens.json. Fichas R7/R8 vêm do ia6; R8D = Paulo "depois" (nova).
A = diálogo em movimento na academia (lip-sync LTX); B = coberturas com a voz por cima (LTX sem fala)."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
d = json.loads((BASE / "imagens.json").read_text(encoding="utf-8"))
d["_como_usar"] = "ia6e3: python <projeto>/ferramentas/definir_imagens.py && python <projeto>/ferramentas/lote_imagens.py; R8D primeiro, depois A01/B01 (refs), depois o resto."
d["personagens"] = {
    "CL": {"ficha": "R7", "desc": "MESTRE CLAUDIO (48, short silver hair, short trimmed grey beard, fitted black long-sleeve t-shirt)"},
    "PA": {"ficha": "R8", "desc": "PAULO BEFORE (45, tired saggy skin, dark under-eye circles, scruffy stubble, thinning messy hair, olive-green t-shirt)"},
    "PD": {"ficha": "R8D", "desc": "PAULO AFTER (the same man months later: healthy even skin, groomed eyebrows, neatly trimmed beard, fresh haircut, confident)"},
}
d["cenarios"] = {
    "TAT": {"ref": "A01", "desc_ref": "the SAME jiu-jitsu academy training area (same mats, walls and light)",
            "texto": "SETTING: the training area of a BRAZILIAN jiu-jitsu academy: wide blue tatami mats, beige walls with framed competition "
                     "photos and belts hanging, high windows with soft daylight; in the background several students in white and "
                     "blue gis are sparring and rolling on the mats (blurred, in motion). No text, no logos."},
    "VES": {"ref": "B01", "desc_ref": "the SAME locker room (same lockers, bench and light)",
            "texto": "SETTING: the locker room of the same jiu-jitsu academy: grey metal lockers, a long wooden bench, a gym bag, "
                     "white tiles, soft overhead light mixed with daylight. NO mirror in the frame."},
}


def F(c, t, anexos=()):
    return {"codigo": c, "anexos": list(anexos), "texto": t}


d["fichas"] = [
    F("R8D", "Character PAULO AFTER: the SAME man as the attached photo (copy his face structure, eyes, nose, ears and identity "
             "EXACTLY, he must be clearly recognizable as the same person), Brazilian, 45, now months after following a personalized "
             "facial-care protocol: healthier, even skin with real texture, no dark circles, well-groomed natural eyebrows, a neatly "
             "trimmed short beard, a fresh modern short haircut, relaxed confident smile, better posture. Plain navy-blue polo shirt. "
             "FRAMING: chest-up portrait, face LARGE.", ["R8"]),
]


def P(c, q, cen, t):
    return {"codigo": c, "quem": q, "cenario": cen, "texto": t}


OLHA = "his head and eyes clearly turned toward {0}, three-quarter profile, NOT looking at the camera"
d["planos"] = [
    # ---------- A: diálogo em movimento (lip-sync)
    P("A01", ["CL", "PA"], "TAT",
      "Medium-wide shot, both men WALKING side by side toward the camera along the edge of the tatami, mid-stride. MESTRE CLAUDIO "
      "on the LEFT talks to Paulo, " + OLHA.format("Paulo on his left") + ". PAULO on the RIGHT walks and listens with the MOUTH "
      "CLOSED, looking at Claudio. Students sparring on the mats behind them."),
    P("A02", ["PA", "CL"], "TAT",
      "Over-the-shoulder shot from behind MESTRE CLAUDIO (his blurred black shoulder and silver hair in the LEFT foreground, out of "
      "focus). PAULO stands on the edge of the tatami facing Claudio, hopeful, eyebrows raised, talking to him, his face clearly "
      "visible. Students sparring behind Paulo."),
    P("A03", ["PA"], "TAT",
      "Medium close-up of PAULO alone, sitting on a low wooden bench at the side of the tatami, elbows on his knees, looking UP "
      "and to the RIGHT at someone standing off-frame, unsure, talking, " + OLHA.format("the right") + ". Students sparring "
      "blurred behind."),
    P("A04", ["CL"], "TAT",
      "TIGHT CLOSE-UP of MESTRE CLAUDIO alone: only his head, neck and top of shoulders, face LARGE in the upper half, looking DOWN "
      "and to the LEFT at someone sitting off-frame, intense and serious, mid-sentence, " + OLHA.format("the lower left") + ". NO "
      "hands, nobody else, long lens, the mats behind him a soft blur."),
    P("A05", ["CL"], "TAT",
      "Medium shot of MESTRE CLAUDIO alone WALKING slowly along the edge of the tatami from right to left, turning his head toward "
      "the LEFT (toward Paulo off-frame) as he talks, " + OLHA.format("the left") + ". Students sparring behind him."),
    P("A06", ["CL"], "TAT",
      "Medium shot of MESTRE CLAUDIO alone standing on the tatami, his right index finger tapping his own temple (meaning 'think, "
      "understand'), talking to Paulo off-frame on the RIGHT, " + OLHA.format("the right") + ". Students sparring behind."),
    P("A07", ["CL", "PA"], "TAT",
      "Medium two-shot, both standing on the tatami edge in three-quarter view facing each other: MESTRE CLAUDIO on the LEFT rests "
      "his right hand on Paulo's shoulder and talks to him with a reassuring look, " + OLHA.format("Paulo") + ". PAULO on the "
      "RIGHT listens with the MOUTH CLOSED. Students sparring behind."),
    P("A08", ["PA"], "TAT",
      "TIGHT CLOSE-UP of PAULO alone: only head, neck and top of shoulders, face LARGE, skeptical half-smile, one eyebrow raised, "
      "talking to Claudio off-frame on the LEFT, " + OLHA.format("the left") + ". NO hands, nobody else, long lens."),
    P("A09", ["CL"], "TAT",
      "Medium close-up of MESTRE CLAUDIO alone, standing, confident proud smile, talking to Paulo off-frame on the RIGHT, "
      + OLHA.format("the right") + ". Students sparring behind him, slightly out of focus."),
    P("A10", ["CL"], "TAT",
      "Medium shot of MESTRE CLAUDIO alone, standing, extending his open RIGHT hand forward toward Paulo off-frame on the RIGHT, "
      "offering a handshake, smiling, talking, " + OLHA.format("the right") + ". Exactly five fingers."),
    P("A11", ["PA", "CL"], "TAT",
      "Side two-shot: PAULO on the RIGHT and MESTRE CLAUDIO on the LEFT clasp hands in a firm handshake between them (a natural "
      "single handshake, exactly two hands joined), PAULO smiling and talking to Claudio, " + OLHA.format("Claudio") + "; CLAUDIO "
      "smiles with the MOUTH CLOSED. Students sparring behind."),
    P("A12", ["PA"], "TAT",
      "Medium close-up of PAULO alone, smiling, decided, talking. With his right hand he holds his smartphone up at chest height, "
      "next to his face but NOT covering it, the screen facing the camera, big and clearly visible (about a quarter of the image "
      "width). The phone screen faces the camera and is a flat, solid, evenly lit pure chroma green (#00FF00) rectangle, with no "
      "interface, no reflections and no text on it. He looks toward Claudio off-frame on the LEFT, NOT at the camera."),
    # ---------- B: coberturas (voz por cima, ninguém fala)
    P("B01", ["PA"], "VES",
      "PAULO BEFORE sits on the locker-room bench holding his smartphone up at arm's length in his right hand, taking a selfie: "
      "the BACK of the phone faces the camera (we do not see the screen), his face turned toward the phone, serious, mouth closed. "
      "Exactly five fingers, one phone."),
    P("B02", ["PA"], "VES",
      "Over-the-shoulder close shot from behind PAULO BEFORE's right shoulder (his olive t-shirt shoulder and the side of his head "
      "blurred in the foreground): he holds his smartphone in front of him at chest height and looks at it; the FRONT of the phone "
      "faces the camera and its screen is a flat, solid, evenly lit pure chroma green (#00FF00) rectangle, no interface, no text, "
      "no reflections. Thumb on the left edge, exactly five fingers, one phone."),
    P("B03", ["PD"], None,
      "Morning in a simple Brazilian home bathroom with soft warm window light (NO mirror visible): close-up of PAULO AFTER gently "
      "gliding a green jade gua sha stone along his cheekbone, calm, eyes half closed, mouth closed. Exactly five fingers."),
    P("B04", ["PD"], None,
      "A sunny Brazilian backyard barbecue (churrasco): grill smoke, string lights, friends in the blurred background. An old "
      "friend (50s, cap, Brazil-casual) has just hugged PAULO AFTER and now holds him by both shoulders at arm's length, looking "
      "at his face amazed and laughing; Paulo smiles, a bit embarrassed. Both faces visible."),
    P("B05", ["PD"], None,
      "A warm, elegant Brazilian wedding at golden hour, outdoor aisle with flowers: PAULO AFTER in a navy suit walks his "
      "daughter (a bride in her twenties, white dress) down the aisle toward the camera, proud confident smile; guests on both "
      "sides turn to look at him, impressed. Cinematic shallow depth of field."),
    P("B06", ["PA"], "VES",
      "Close-up of PAULO BEFORE's hands tying a brand-new WHITE jiu-jitsu belt around the waist of a white gi; his face is visible "
      "at the top of the frame looking down at the knot, determined, mouth closed. Exactly five fingers on each hand."),
    P("B07", [], None,
      "Inside a sterile modern aesthetic clinic: close-up of a gloved hand pressing a sleek laser device head against the cheek "
      "of an anonymous patient lying down (only the lower half of the face visible, eyes out of frame), a thin red light, white "
      "and chrome machines with cables in the background. Clinical cold light."),
    P("B08", [], None,
      "Extreme close-up of a small medical syringe held upright by a gloved hand, a tiny drop forming at the needle tip, cold "
      "clinical light, white background blur. No text."),
    P("B09", ["PD"], None,
      "Morning in the same simple home bathroom with warm window light (NO mirror visible): PAULO AFTER splashes water on his face "
      "over the sink, eyes closed, fresh, droplets in the air, mouth closed. Exactly five fingers."),
    P("B10", ["PD"], None,
      "A sunny simple Brazilian home kitchen in the morning: in the foreground, hot coffee being poured from a thermos into a "
      "white cup on the counter, steam rising; in the background PAULO AFTER, slightly out of focus, smiling, reaching for the "
      "cup. Warm morning light."),
]
(BASE / "imagens.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"imagens.json: {len(d['fichas'])} fichas, {len(d['planos'])} planos")
