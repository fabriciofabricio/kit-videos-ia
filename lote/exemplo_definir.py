"""EXEMPLO REAL (projeto cr01 de origem; copie para <projeto>/definir.py e troque roteiro, elenco, imagens e planos).
cr01 — NOVELA "O Noivado" (fotorrealista, drama de novela; a propaganda só aparece no fim).
Jantar de noivado do Bruno com a Camila. O irmão esquecido, Lucas (ex da Camila), chega transformado. Clímax: a Camila
balança; ele deseja felicidades e vai embora. Virada final: lá fora, o Lucas olha para a câmera e conta o que mudou.
python cr01/definir.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lote"))
from lib import *

P = Projeto(__file__, "Novela O Noivado", ritmo=1.08, pausa=0.3)
P.papel("vera", "Dona Vera", "edna", 0.35, 0.5)
P.papel("bruno", "Bruno", "marcelo", 0.33, 0.55)
P.papel("camila", "Camila", "roberta", 0.3, 0.55)
P.papel("lucas", "Lucas", "rafaeld", 0.38, 0.45)

P.falas(
    ("vera", "Família, silêncio! O Bruno e a Camila têm uma notícia pra dar."),       # 1
    ("bruno", "A gente vai casar. Em março."),                                         # 2
    ("vera", "Ai, meu Deus! Que coisa mais linda!", 0.9),                              # 3
    ("camila", "Lucas...?"),                                                           # 4
    ("vera", "Meu filho... é você mesmo?"),                                            # 5
    ("bruno", "Olha só quem lembrou que tem família."),                                # 6
    ("lucas", "Vim dar os parabéns, irmão. Só isso."),                                 # 7
    ("camila", "Você tá... diferente."),                                               # 8
    ("lucas", "Dois anos atrás, você me disse que eu tinha me largado. Que não dava mais."),  # 9
    ("lucas", "Você tinha razão."),                                                    # 10
    ("bruno", "E agora vai fazer cena no meu noivado?"),                               # 11
    ("lucas", "Cena nenhuma. Eu só aprendi a cuidar de mim."),                         # 12
    ("camila", "Lucas, espera... a gente precisa conversar."),                         # 13
    ("lucas", "Felicidades pros dois.", 1.2),                                          # 14
    ("lucas", "Quer saber o que mudou? Eu fiz a minha análise facial na Faciality."),  # 15
    ("lucas", "Seis fotos do rosto, e um plano feito pros meus traços. Sem cirurgia."),  # 16
    ("lucas", "Mais de oitenta mil pessoas já fizeram. O link tá aqui embaixo."),      # 17
)

# ------------------------------------------------------------------ fichas
P.personagem("VE", "R1", "DONA VERA (62, Brazilian mother, short silver-blonde bob, pearl necklace, elegant emerald-green blouse)")
P.personagem("BR", "R2", "BRUNO (36, Brazilian, slicked-back dark hair, clean-shaven, crisp light-blue dress shirt with the top button "
                         "open, expensive watch, smug)")
P.personagem("CA", "R3", "CAMILA (31, Brazilian, long wavy dark-brown hair, wine-red satin dress, small gold earrings, a diamond "
                         "engagement ring)")
P.personagem("LA", "R4", "LUCAS BEFORE (28, same face as Lucas, overweight-ish puffy face, messy overgrown hair, patchy scraggly beard, "
                         "dark circles, faded grey hoodie)")
P.personagem("LU", "R5", "LUCAS AFTER (30, Brazilian, sharp defined jawline, fresh textured haircut with a low fade, neatly groomed short "
                         "beard, clear healthy skin, fitted black blazer over a black t-shirt, calm confident gaze)")
P.ficha("R1", "Character DONA VERA: a 62-year-old upper-middle-class Brazilian mother, warm light-tan skin with real age lines, short "
              "silver-blonde bob, kind but dramatic eyes, subtle makeup, pearl necklace, elegant emerald-green silk blouse.")
P.ficha("R2", "Character BRUNO: a 36-year-old Brazilian man, the successful older brother, tanned skin, slicked-back dark hair, "
              "clean-shaven, raised eyebrow, a smug arrogant half-smile, crisp light-blue dress shirt with the top button open, "
              "expensive steel watch.")
P.ficha("R3", "Character CAMILA: a 31-year-old Brazilian woman, light-brown skin, long wavy dark-brown hair, hazel eyes, elegant natural "
              "makeup, wine-red satin dress with thin straps, small gold earrings.")
P.ficha("R4", "Character LUCAS BEFORE (two years ago, at his lowest): a 28-year-old Brazilian man, light-brown skin, a puffy rounded face, "
              "oily skin, deep dark circles under tired eyes, overgrown messy dark hair falling on the forehead with no haircut style, a "
              "patchy scraggly beard with gaps, slouched, wearing a faded grey hoodie with a small stain. Sad, insecure expression. "
              "Relatable, not a caricature.")
P.ficha("R5", "Character LUCAS AFTER: the SAME man as the attached photo (copy his eyes, nose, ears, skin tone and identity EXACTLY, he "
              "must be clearly recognizable), two years later after following a personalized facial-care plan: leaner face with a sharp "
              "defined jawline and visible cheekbones, clear healthy skin with real texture, no dark circles, groomed eyebrows, a premium "
              "modern textured haircut with a clean low fade, a dense neatly groomed short beard with sharp lines, upright posture, a "
              "calm confident magnetic gaze, the hint of a half-smile. Fitted black blazer over a plain black t-shirt. He looks like the "
              "most attractive version of himself, a man who turns heads, but obviously the same person.", ["R4"])

# ------------------------------------------------------------------ cenários
P.cenario("SALA", "N01", "the SAME elegant dining room (same table, chandelier, candles and light)",
          "SETTING: the elegant dining room of an upper-middle-class Brazilian house at night, a long wooden table set for a family "
          "dinner with white tablecloth, wine glasses, candles and flowers, a crystal chandelier with warm light, dark wood and cream "
          "walls, a wide doorway to the front hall in the background. Dramatic warm telenovela lighting.")
P.cenario("RUA", "N18", "the SAME street in front of the house at night (same car, gate and light)",
          "SETTING: the quiet residential street in front of the same house at night, a big gate with warm lamps, a parked dark sedan, "
          "street lights making soft bokeh, light mist. Cinematic night lighting, teal and amber.")

LU, BR, CA, VE = ("the confident man in the black blazer", "the man in the light-blue dress shirt", "the woman in the wine-red dress",
                  "the older woman in the emerald-green blouse")
P.img("N01", ["VE", "BR", "CA"], "SALA",
      "Medium shot at the head of the dinner table: DONA VERA stands holding a wine glass and taps it with a spoon, smiling proudly, "
      "talking to the family, " + OLHA.format("the guests seated on the right side of the table") + ". BRUNO and CAMILA sit behind "
      "her, blurred, smiling with mouths closed. Other relatives' shoulders blurred in the foreground.")
P.img("N02", ["BR", "CA"], "SALA",
      "Medium two-shot: BRUNO stands with one arm around CAMILA's waist, announcing proudly, " + OLHA.format("his mother on the left")
      + ". CAMILA stands next to him on the right with a polite smile and the MOUTH CLOSED, her hand with the engagement ring resting "
      "on his chest.")
P.img("N03", ["VE"], "SALA",
      "Medium close-up of DONA VERA alone, both hands pressed to her chest, eyes shining with happy tears, " + OLHA.format("the couple on "
      "the right") + ", mouth open in an emotional exclamation.")
P.img("N04", ["LU"], "SALA",
      "Wide shot from inside the dining room toward the wide doorway of the front hall: the front door has just opened and LUCAS AFTER "
      "stands in the doorway, full figure, backlit by the warm hall light, hands relaxed, looking calmly toward the table. The table "
      "with candles in the blurred foreground. Dramatic silhouette with his face still visible.")
P.img("N05", ["CA"], "SALA",
      CLOSE + ": CAMILA frozen in shock, lips slightly parted as she whispers a name, eyes wide and starting to shine, "
      + OLHA.format("the doorway on the left") + ". Candle bokeh behind her.")
P.img("N06", ["VE", "LU"], "SALA",
      "Over-the-shoulder shot from behind LUCAS AFTER (his blurred black blazer shoulder and the back of his head in the LEFT "
      "foreground): DONA VERA walks up to him, one hand over her mouth, the other reaching toward his face, eyes full of tears, "
      "talking to him, " + OLHA.format("Lucas on the left") + ".")
P.img("N07", ["BR"], "SALA",
      "Medium close-up of BRUNO alone, seated at the table, leaning back with a wine glass in his hand, sarcastic smirk, one eyebrow "
      "raised, talking, " + OLHA.format("the doorway on the right") + ". Candles blurred in front.")
P.img("N08", ["LU"], "SALA",
      "Medium close-up of LUCAS AFTER alone, standing at the entrance of the dining room, calm, a slight polite smile, talking, "
      + OLHA.format("his brother seated on the left") + ". Warm hall light behind him, the chandelier glow on his face.")
P.img("N09", ["CA"], "SALA",
      CLOSE + ": CAMILA, seated, eyes wet and shining, nervous, talking softly, " + OLHA.format("Lucas standing on the right")
      + ", her face in warm candle light.")
P.img("N10", ["LU", "CA"], "SALA",
      "Over-the-shoulder shot from behind CAMILA (her blurred dark wavy hair and bare shoulder in the RIGHT foreground, out of focus): "
      "LUCAS AFTER stands a few steps away looking down at her, serious and calm, talking to her, " + OLHA.format("Camila on the right")
      + ".")
P.img("N11", ["LA", "CA"], None,
      "FLASHBACK, two years earlier, slightly desaturated cold tones: a small messy dark bedroom at night, LUCAS BEFORE sits on the "
      "edge of an unmade bed in his grey hoodie, head down, lit by a dim lamp; in the doorway CAMILA (casual clothes, a sweater) "
      "stands with a packed suitcase, turned three-quarters toward him, sad and decided, about to leave. Both mouths closed.")
P.img("N12", ["LU"], "SALA",
      CLOSE + ": LUCAS AFTER, a faint sad half-smile, eyes calm and steady, talking softly, " + OLHA.format("the lower right")
      + ". Warm chandelier light, background a soft blur.")
P.img("N13", ["BR"], "SALA",
      "Medium shot of BRUNO alone standing up abruptly from the table, both fists on the tablecloth, wine glass tipping, angry "
      "face, talking aggressively, " + OLHA.format("Lucas on the right") + ".")
P.img("N14", ["LU", "BR"], "SALA",
      "Over-the-shoulder shot from behind BRUNO (his blurred light-blue shirt shoulder and slicked hair in the LEFT foreground): "
      "LUCAS AFTER stands calm and composed, hands in his pockets, talking to him, " + OLHA.format("Bruno on the left") + ".")
P.img("N15", ["CA"], "SALA",
      "Medium close-up of CAMILA alone, she has stood up from the table, one hand reaching forward, eyes full of tears, pleading, "
      "talking, " + OLHA.format("Lucas on the right") + ".")
P.img("N16", ["LU"], "SALA",
      "Medium shot of LUCAS AFTER at the doorway of the front hall, he has turned to leave and looks back over his shoulder toward "
      "the table, calm, a small farewell smile, talking, " + OLHA.format("the table behind him on the left") + ".")
P.img("N17", ["CA"], "SALA",
      "Extreme close-up of CAMILA's hand on the white tablecloth next to a wine glass, the diamond engagement ring on her finger, "
      "a single tear drop falls on the back of her hand; her blurred face at the top of the frame looking down. Candle light.")
P.img("N18", ["LU"], "RUA",
      "Medium shot of LUCAS AFTER outside at night, leaning against the dark sedan in front of the house, relaxed, looking DIRECTLY "
      "INTO THE CAMERA with a confident knowing half-smile, talking to the viewer.")
P.img("N19", ["LU"], "RUA",
      "Medium close-up of LUCAS AFTER outside at night by the car, with his right hand he holds his smartphone up at chest height, "
      "next to his face but NOT covering it, the screen facing the camera, big and clearly visible (about a quarter of the image "
      "width); he looks at the camera with a slight smile. " + VERDE)
P.img("N20", ["LU"], "RUA",
      "Medium shot of LUCAS AFTER at night opening the door of the dark sedan, looking back INTO THE CAMERA with a confident smile, "
      "talking to the viewer, the house gate lights behind him.")

# ------------------------------------------------------------------ planos
P.fala("C01", "N01", 1, "the older woman in the emerald-green blouse standing on the left", calados="the couple seated behind her on the right",
       acao="She taps the glass with the spoon once and smiles as she talks.", camera="slow push-in.")
P.fala("C02", "N02", 2, BR + " on the left", calados=CA + " on the right",
       acao="He pulls her closer proudly as he announces.", camera="slow push-in.")
P.fala("C03", "N03", 3, VE, acao="She presses her hands to her chest, overwhelmed with joy.", camera="gentle handheld.")
P.acao("C04", "N04", 1.8, "The man in the doorway takes one slow step forward into the light, calm and confident; the curtains move "
       "slightly. Silence.", "slow dramatic push-in toward the doorway.")
P.fala("C05", "N05", 4, CA, acao="Her eyes widen and fill with tears as she whispers.", camera="very slow dramatic push-in.")
P.fala("C06", "N06", 5, VE + " facing the camera", acao="She reaches up and gently touches his face, crying.", camera="slow push-in.")
P.fala("C07", "N07", 6, BR, acao="He swirls the wine glass, sarcastic.", camera="slow push-in.")
P.fala("C08", "N08", 7, LU, acao="He nods slightly, calm. He stays alone in the frame.", camera="static camera.")
P.fala("C09", "N09", 8, CA, acao="She swallows, nervous, eyes shining.", camera="very slow push-in.")
P.fala("C10", "N10", 9, LU + " facing the camera", pal=[0, 3], acao="He looks down at her, steady.", camera="slow push-in.")
P.cob("C11", "N11", 9, "The woman in the doorway looks at the man one last time, turns and walks out with the suitcase; he stays "
      "sitting with his head down. Slow, sad.", "static camera, slight slow push-in.", pal=[3, None])
P.fala("C12", "N12", 10, LU, acao="A faint sad smile.", camera="very slow push-in.")
P.fala("C13", "N13", 11, BR, acao="He leans over the table, furious.", camera="quick slight push-in.")
P.fala("C14", "N14", 12, LU + " facing the camera", acao="He stays calm, hands in his pockets.", camera="slow push-in.")
P.fala("C15", "N15", 13, CA, acao="She reaches out, pleading.", camera="slow push-in.")
P.fala("C16", "N16", 14, LU, take=1, take_motivo="t1: fala olhando a mesa e só vira para sair no fim", acao="He looks back over his shoulder, then turns his head forward to leave.", camera="static.")
P.acao("C17", "N17", 2.0, "A tear falls on the back of her hand next to the engagement ring; her fingers tremble slightly.",
       "very slow push-in.")
P.fala("C18", "N18", 15, LU + ", talking directly to the camera", camera="slow push-in.")
P.cob("C19", "N19", 16, "He holds the phone steady showing the screen to the camera and smiles; the phone screen stays a flat green "
      "rectangle.", "slow push-in.", tela="analise")
P.fala("C20", "N20", 17, LU + ", talking directly to the camera", acao="He opens the car door and smiles at the camera.",
       camera="slow push-in.")

# ------------------------------------------------------------------ som e montagem
P.trilha(["instrumental", "dramatic Brazilian telenovela score", "emotional strings and piano", "suspense pulses", "cinematic",
          "70 bpm"], ("vocals", "singing", "lyrics", "happy pop", "EDM"), entra="C01", volume=0.12)
P.sfx("sfx_campainha", "Elegant house doorbell ding-dong, then a heavy front door opening", 2.5)
P.sfx("sfx_tcham", "Dramatic telenovela suspense sting: orchestra hit with deep boom and rising strings", 2.2)
P.sfx("amb_jantar", "Quiet elegant family dinner room tone: soft cutlery clinks, distant murmur, no clear words, loopable", 20)
P.sfx("amb_rua", "Quiet residential street at night: distant traffic, crickets, light breeze, loopable", 15)
P.efeito("sfx_campainha.mp3", "C04", -0.6, 0.45)
P.efeito("sfx_tcham.mp3", "C05", -0.1, 0.5)
P.efeito("sfx_tcham.mp3", "C17", 0.0, 0.4)
P.efeito("sfx_whoosh.mp3", "C11", -0.08, 0.25)
P.efeito("sfx_whoosh.mp3", "C18", -0.08, 0.25)
P.ambiente("amb_jantar.mp3", "C01", "C17", 0.14)
P.ambiente("amb_rua.mp3", "C18", "C20", 0.18)
P.gravar()
