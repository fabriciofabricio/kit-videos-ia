"""Vídeo-diálogo PS2 (receita do ia5): acha as bocas de cada plano de fala/reação (MediaPipe FaceLandmarker) no mesmo recorte 480x848 do Colab.
Uso (na raiz do kit):  python <projeto>/ferramentas/bocas.py   -> <projeto>/bocas.json + <projeto>/revisao_bocas_ids.jpg (bocas numeradas)
bocas.json: {plano: [[cx, cy, rx, ry], ...]} em fração do quadro (0-1), ordenadas da esquerda para a direita.
No planos.json, "falante": índice da boca de quem fala (as outras são congeladas na montagem); reação = todas congeladas.
"""
import json, sys
from pathlib import Path
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); from kit.config import modelo_rosto
MODELO = modelo_rosto()
W, H = 480, 848
LABIOS = [61, 291, 0, 17, 13, 14, 78, 308, 152, 148, 377]   # cantos, lábios, queixo (a região inclui o queixo que mexe)


def recorte(src):
    im = Image.open(src).convert("RGB")
    a = W / H; w, h = im.size
    if w / h > a:
        nw = round(h * a); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = round(w / a); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    return im.resize((W * 2, H * 2), Image.LANCZOS)


def main():
    det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=mpt.BaseOptions(model_asset_path=MODELO), num_faces=4, min_face_detection_confidence=0.3))
    planos = json.loads((BASE / "planos.json").read_text(encoding="utf-8"))["planos"]
    res, cards = {}, []
    f = ImageFont.truetype("arialbd.ttf", 40)
    for p in planos:
        if p["tipo"] not in ("fala", "reacao"):
            continue
        im = recorte(BASE / "imagens" / f"{p['img']}.jpg")
        import numpy as np
        bocas = []
        # imagem inteira + pedaços sobrepostos ampliados (rostos pequenos dos planos abertos)
        janelas = [(0, 0, 1, 1)] + [(x, y, 0.6, 0.45) for y in (0, 0.275, 0.55) for x in (0, 0.4)]
        for (x0, y0, ww, hh) in janelas:
            box = (int(x0 * im.width), int(y0 * im.height), int((x0 + ww) * im.width), int((y0 + hh) * im.height))
            pedaco = im.crop(box).resize((box[2] - box[0], box[3] - box[1]) if ww == 1 else (1200, int(1200 * (box[3] - box[1]) / (box[2] - box[0]))))
            r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(pedaco)))
            for lm in r.face_landmarks:
                xs = [x0 + lm[i].x * ww for i in LABIOS]; ys = [y0 + lm[i].y * hh for i in LABIOS]
                cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
                rx, ry = (max(xs) - min(xs)) / 2 * 1.5, (max(ys) - min(ys)) / 2 * 1.35
                if any(abs(cx - b[0]) < 0.06 and abs(cy - b[1]) < 0.05 for b in bocas):
                    continue
                bocas.append([round(cx, 4), round(cy, 4), round(max(rx, 0.015), 4), round(max(ry, 0.012), 4)])
        bocas.sort(key=lambda b: b[0])
        res[p["id"]] = bocas
        d = ImageDraw.Draw(im)
        for k, (cx, cy, rx, ry) in enumerate(bocas):
            X, Y, RX, RY = cx * im.width, cy * im.height, rx * im.width, ry * im.height
            d.ellipse([X - RX, Y - RY, X + RX, Y + RY], outline="red", width=5)
            d.text((X + RX + 6, Y - 20), str(k), fill="yellow", font=f, stroke_width=3, stroke_fill="black")
        d.text((10, 10), f"{p['id']} {p['tipo']} fala {p.get('fala', '-')}", fill="yellow", font=f, stroke_width=3, stroke_fill="black")
        cards.append(im.resize((240, 424)))
    (BASE / "bocas.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    cols = 9
    folha = Image.new("RGB", (240 * cols, 424 * ((len(cards) + cols - 1) // cols)))
    for k, c in enumerate(cards):
        folha.paste(c, ((k % cols) * 240, (k // cols) * 424))
    folha.save(BASE / "revisao_bocas_ids.jpg", quality=85)
    print({k: len(v) for k, v in res.items()})


if __name__ == "__main__":
    main()
