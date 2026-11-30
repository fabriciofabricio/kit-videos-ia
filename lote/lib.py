"""Biblioteca comum dos 10 criativos (27/11/2026): cada crNN/definir.py descreve roteiro, elenco, imagens e planos em Python
e esta lib grava roteiro.json, dialogo/elenco/crNN/pack.json, imagens.json e planos.json no formato do kit realista (ia6e3).
Uso no definir.py:  from lib import *  ;  P = Projeto(__file__, "Título") ; ... ; P.gravar()
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# ------------------------------------------------------------------ vozes (ElevenLabs, biblioteca shared-voices pt-BR)
VOZ = {
    "ale": ("Ale Garcia - Laid-back", "kd1lRcSdRGIfyKxQKjmH"),
    "mario": ("Mário - Excited", "YU8EsJtXFMyKMxYtheDk"),
    "marcelo": ("Marcelo Costa - Articulate", "bJrNspxJVFovUxNBQ0wh"),
    "lendario": ("Lendário - Cheerful", "4za2kOXGgUd57HRSQ1fn"),
    "zozo": ("Zozo", "4dlXQwYXFHlCAUmQAu9j"),
    "cicero": ("Cicero - Social media", "gQJqL7rj9lsYx2OWVsN9"),
    "marlon": ("Marlon - Brazilian Male", "9LWmGINqYoKmErmJofDu"),
    "rodrigo": ("Rodrigo Gusmody - Natural, Direct", "DWxl3mctob2wqNsTfJWe"),
    "lopes": ("Lopes - Calm, Direct & Friendly", "IdgdGfA5Cc6vhJIKIp5r"),
    "thiago": ("Thiago - Conversational", "SY4mLSy0fcJtGLQQ7CWp"),
    "rafaeld": ("Rafael - Resonant, Solemn & Dramatic", "SCTYZgYWRghAZE0mP4k6"),
    "wanderson": ("Wanderson - Calm & Engaging Narrator", "mjTlh9WZkFQGbv3JBVSP"),
    "lecio": ("Lecio - Narration, Podcast", "hhrmk2WJxNWyi9iMaMFt"),
    "cleber": ("Cleber Santos - Clear & Engaging", "aNO16hzVi4q4QlUswT5o"),
    "will": ("Will Brian - Conversational & Expressive", "6TTixGON25Rq6y6JrW7V"),
    "moutella": ("Moutella - Brazilian Mentor", "X3j2R63Qu4Gdv6dsU2hB"),
    "adrianof": ("Adriano Ferreira", "CPYJeGOY3LvpmBJRlYK9"),
    "adrianod": ("Adriano - Deep, Gravelly", "hwnuNyWkl9DjdTFykrN6"),
    "jairo": ("Jairo Moraes", "362PVGN0qz9gh4Hb4qdA"),
    "dani": ("Dani - Warm carioca", "PznTnBc8X6pvixs9UkQm"),
    "fernanda": ("fernanda", "8i4klhkvb6TidTCzvuft"),
    "raquel": ("Raquel - Expressive and Energetic", "GDzHdQOi6jjf8zaXhCYD"),
    "roberta": ("Roberta - Smooth and Confident", "RGymW84CSmfVugnA5tvA"),
    "bia": ("Bia - Direct and Assertive", "Eyspt3SYhZzXd1Jd3J8O"),
    "edna": ("Edna - Warm, Motherly and Calm", "FrCDCQwye0euHmliGxP9"),
    "elena": ("Elena Vinter - Sofisticada", "S4M4JhZIzYGUlDsYIOow"),
    "amanda": ("Amandoca - Fun, Breathy and Vibrant", "r2fkFV8WAqXq2AqBpgJT"),
}

# ------------------------------------------------------------------ estilos de imagem
REAL_CENA = ("RENDER STYLE (most important): an ULTRA-PHOTOREALISTIC still frame from a high-end live-action Brazilian TV production, "
             "shot on an ARRI Alexa cinema camera with a 35-50mm lens. Real people with natural skin texture: visible pores, fine lines, "
             "slight redness, peach fuzz, realistic subsurface scattering, natural catchlights in the eyes, individual hair strands. "
             "Natural motivated lighting, shallow depth of field with soft creamy background bokeh, realistic color grading, very subtle "
             "film grain. It must look like a real photograph of real people, NOT CGI, NOT a 3D render, NOT an illustration, NOT "
             "airbrushed, no plastic or waxy skin, no over-sharpening.\nCharacters must look exactly like their attached reference photos "
             "(same face, age, hair, beard, skin, body and clothes). Only the people described are in sharp focus; background people (if "
             "any) are blurred and nobody else stands between the camera and the main characters. Natural anatomy: exactly five fingers "
             "per hand. Keep faces and the key action in the upper two thirds of the frame and inside the central 85% of the width. "
             "No text, no letters, no logos, no readable signs, no watermark. Vertical 9:16.")
REAL_FICHA = ("an ULTRA-PHOTOREALISTIC studio portrait photograph of a real person, shot on a full-frame camera with an 85mm lens, soft "
              "even key light. Natural skin texture with visible pores and the real marks of the person's age and lifestyle (as "
              "described), individual hair strands, natural eyes with catchlights. NOT CGI, NOT a 3D render, NOT an illustration, NOT "
              "airbrushed, no beauty filter.")
REAL_FOLHA = ("CHARACTER REFERENCE PHOTO: chest-up portrait, face LARGE, facing the camera, neutral relaxed expression with a hint of "
              "personality, centered, plain light-grey seamless background. No text, no letters, no logos, no watermark. Vertical 9:16.")
REAL_VIDEO = (", photorealistic live-action footage of real people, natural realistic motion, natural skin texture, cinematic camera "
              "movement")

PS2_CENA = json.loads((RAIZ / "modelos/video-ia/ps2-dialogo/modelos/imagens.json").read_text(encoding="utf-8"))["estilo_cena"]
PS2_FICHA = json.loads((RAIZ / "modelos/video-ia/ps2-dialogo/modelos/imagens.json").read_text(encoding="utf-8"))["estilo_ficha"]
PS2_FOLHA = ("CHARACTER REFERENCE SHEET: chest-up, face large, facing the camera, centered, plain light-grey background. No text, no "
             "letters, no logos, no watermark. Vertical 9:16.")
PS2_VIDEO = (", PlayStation 2-era low-poly game cutscene animation, simple stiff early-2000s game-engine motion, the same low-poly "
             "graphics as the image")

PIXAR_CENA = ("RENDER STYLE (most important): a frame from a premium 3D animated feature film (Pixar-like): stylized but believable "
              "proportions, large expressive eyes, soft subsurface skin, detailed hair, rich cinematic lighting with warm key light and "
              "soft rim light, shallow depth of field, vibrant but natural colors, high detail.\nCharacters must look exactly like their "
              "attached character sheets (same face, hair, skin, body and clothes). Only the people described are in the image. Exactly "
              "five fingers per hand. Keep faces and the key action in the upper two thirds of the frame and inside the central 85% of "
              "the width. No text, no letters, no logos, no readable signs, no watermark. Vertical 9:16.")
PIXAR_FICHA = ("a character reference portrait in a premium 3D animated feature film style (Pixar-like): stylized but believable "
               "proportions, large expressive eyes, soft subsurface skin, detailed hair strands, warm cinematic lighting.")
PIXAR_FOLHA = ("CHARACTER REFERENCE SHEET: chest-up, face large, front view, centered, looking at the camera, plain flat warm "
               "beige-gray studio background, soft even light. No text. Vertical 9:16.")
PIXAR_VIDEO = (", premium 3D animated feature film (Pixar-like) animation, smooth expressive character animation, the same 3D style as "
               "the image")

ESTILOS = {"real": (REAL_CENA, REAL_FICHA, REAL_FOLHA, REAL_VIDEO), "ps2": (PS2_CENA, PS2_FICHA, PS2_FOLHA, PS2_VIDEO),
           "pixar": (PIXAR_CENA, PIXAR_FICHA, PIXAR_FOLHA, PIXAR_VIDEO)}

OLHA = "head and eyes clearly turned toward {0}, three-quarter profile, NOT looking at the camera"
CLOSE = "TIGHT CLOSE-UP: only head, neck and top of shoulders, face LARGE in the upper half, NO hands, nobody else, long lens"
VERDE = ("The phone screen faces the camera and is a flat, solid, evenly lit pure chroma green (#00FF00) rectangle, with no "
         "interface, no reflections and no text on it. ONE single phone, held naturally in one hand, exactly five fingers.")

CARTELA = None   # None = a cartela vem de marcas/<marca>/marca.json (bloco "cartela"); o montar.py resolve
SFX_PADRAO = {"sfx_whoosh": ["Short soft whoosh transition", 0.6],
              "sfx_sting": ["Short bright positive logo sting, soft chime and pop", 1.5]}


class Projeto:
    def __init__(self, arquivo, titulo, estilo="real", ritmo=1.1, pausa=0.25):
        self.base = Path(arquivo).resolve().parent
        self.nome = self.base.name
        self.titulo, self.estilo, self.ritmo, self.pausa = titulo, estilo, ritmo, pausa
        self.papeis, self.falas_ = {}, []
        self.pers, self.cen, self.fichas_, self.imgs = {}, {}, [], []
        self.planos_ = []
        self.montagem = {"cartela": dict(CARTELA) if CARTELA else None, "legenda": "caixa", "fps": 24, "cor_quente": [], "efeitos": [], "ambiente": []}
        self.audio_extra = {"trilha": None, "efeitos": dict(SFX_PADRAO)}
        self.cfg = {"motor_falas": "ltx", "takes_um_rosto": 2, "takes_varios_rostos": 2, "takes_cobertura": 1, "pilotos": []}

    # ---- elenco e roteiro
    def papel(self, chave, nome, voz, stability=0.33, style=0.5, speed=1.0):
        v = VOZ[voz]
        self.papeis[chave] = {"nome": nome, "voz": v[0], "voice_id": v[1], "ajustes": {
            "stability": stability, "similarity_boost": 0.8, "style": style, "use_speaker_boost": True, "speed": speed}}

    def falas(self, *linhas):
        """('papel', 'texto') ou ('papel', 'texto', pausa_depois). Devolve o número da 1ª fala adicionada."""
        n0 = len(self.falas_) + 1
        for l in linhas:
            f = {"papel": l[0], "texto": l[1]}
            if len(l) > 2:
                f["pausa_depois"] = l[2]
            self.falas_.append(f)
        return n0

    # ---- imagens
    def personagem(self, k, ficha, desc):
        self.pers[k] = {"ficha": ficha, "desc": desc}

    def cenario(self, k, ref, desc_ref, texto):
        self.cen[k] = {"ref": ref, "desc_ref": desc_ref, "texto": texto}

    def ficha(self, cod, texto, anexos=()):
        self.fichas_.append({"codigo": cod, "anexos": list(anexos), "texto": texto})

    def img(self, cod, quem, cen, texto):
        self.imgs.append({"codigo": cod, "quem": list(quem), "cenario": cen, "texto": texto})

    # ---- planos de vídeo
    def fala(self, i, img, fala, quem, pal=None, **kw):
        p = {"id": i, "img": img, "tipo": "fala", "fala": fala, "quem": quem, **kw}
        if pal:
            p["palavras"] = pal
        q = quem.lower()
        if "camera" in q and "facing the camera" not in q and "takes" not in kw and not kw.get("calados"):
            p["takes"] = 1               # fala direto para a câmera: o LTX não tem para onde "virar"; 1 take basta
        if kw.get("calados") and "ouvintes" not in kw:
            p["ouvintes"] = [1]          # só para contar como "vários rostos" (takes); o LTX usa o texto de "calados"
        self.planos_.append(p)

    def cob(self, i, img, fala, movimento, camera="slow push-in.", pal=None, **kw):
        """Cobertura com a voz por cima (LTX recebe silêncio)."""
        self.planos_.append({"id": i, "img": img, "tipo": "acao", "motor": kw.pop("motor", "ltx"), "fala": fala,
                             "movimento": movimento, "camera": camera, "palavras": pal or [0, None], **kw})

    def acao(self, i, img, dur, movimento, camera="slow push-in.", **kw):
        """Plano sem voz (silêncio na voz; trilha/efeitos continuam)."""
        self.planos_.append({"id": i, "img": img, "tipo": "acao", "motor": kw.pop("motor", "ltx"), "dur": dur,
                             "movimento": movimento, "camera": camera, **kw})

    def efeito(self, arquivo, plano, desloc=0.0, volume=0.3):
        self.montagem["efeitos"].append({"arquivo": arquivo, "plano": plano, "desloc": desloc, "volume": volume})

    def ambiente(self, arquivo, de, ate, volume=0.18):
        self.montagem["ambiente"].append({"arquivo": arquivo, "de": de, "ate": ate, "volume": volume})

    def trilha(self, estilos, evitar=("vocals", "singing", "lyrics"), entra=None, volume=0.1, ms=75000, lenta=None, para=None,
               volta=None):
        self.audio_extra.update({"trilha": list(estilos), "trilha_evitar": list(evitar), "trilha_ms": ms})
        self.montagem["trilha"] = {"arquivo": "trilha.mp3", "volume": volume, "entra": entra or self.planos_[0]["id"],
                                   "lenta": lenta, "para": para, "volta": volta}

    def sfx(self, nome, texto, dur):
        self.audio_extra["efeitos"][nome] = [texto, dur]

    # ---- gravar
    def gravar(self):
        cena, ficha, folha, video = ESTILOS[self.estilo]
        b = self.base
        (b / "roteiro.json").write_text(json.dumps({"titulo": f"{self.nome} - {self.titulo}", "pack": self.nome, "ritmo": self.ritmo,
                                                    "falas": self.falas_}, ensure_ascii=False, indent=1), encoding="utf-8")
        pk = RAIZ / "dialogo" / "elenco" / self.nome
        pk.mkdir(parents=True, exist_ok=True)
        (pk / "pack.json").write_text(json.dumps({"nome": self.nome, "estilo": self.titulo, "papeis": self.papeis},
                                                 ensure_ascii=False, indent=2), encoding="utf-8")
        (b / "imagens.json").write_text(json.dumps({
            "_como_usar": f"gerado por {self.nome}/definir.py", "estilo_cena": cena, "estilo_ficha": ficha, "folha_ficha": folha,
            "personagens": self.pers, "cenarios": self.cen, "fichas": self.fichas_, "planos": self.imgs}, ensure_ascii=False, indent=1),
            encoding="utf-8")
        if not any(e["plano"] == "cartela" for e in self.montagem["efeitos"]):
            self.efeito("sfx_sting.mp3", "cartela", 0.0, 0.4)
        d = {"_como_ler": f"gerado por {self.nome}/definir.py", "montagem": self.montagem, "audio_extra": self.audio_extra,
             "planos": self.planos_, "estilo_video": video, **self.cfg}
        (b / "planos.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        nimg = {p["img"] for p in self.planos_}
        faltam = sorted(nimg - {i["codigo"] for i in self.imgs})
        print(f"{self.nome}: {len(self.falas_)} falas, {len(self.fichas_)} fichas, {len(self.imgs)} imagens, {len(self.planos_)} planos"
              + (f"  FALTAM imagens: {faltam}" if faltam else ""))
        palavras = sum(len(f["texto"].split()) for f in self.falas_)
        print(f"  {palavras} palavras ~ {palavras / 180 * 60 / self.ritmo * 1.1:.0f} s de fala")
