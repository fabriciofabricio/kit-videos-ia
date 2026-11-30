"""Confere as imagens dos planos ANTES do Colab (lição do ia6: dois defeitos só apareciam depois de gastar GPU).
Uso (na raiz do kit):  python <projeto>/ferramentas/conferir_imagens.py      (precisa do bocas.json: rode o bocas.py antes)
Para cada plano de fala:
  OLHAR  quem fala já olha para a câmera na imagem -> o vídeo vai falar com o espectador e nenhum take corrige
         (ia6: closes do Rafael, N04/N04b). Refazer a imagem: "head and eyes clearly turned toward <X> on the <lado>,
         three-quarter profile, NOT looking at the camera".
  BOCA   ouvinte de boca aberta (sorrisão) -> o LTX tende a fazê-lo "falar" e a nota de ouvinte piora (ia6: Rafael no N01).
         Refazer com "mouth closed" para quem ouve, ou aceitar.
Mede com o MediaPipe no recorte ampliado de cada rosto (posições do bocas.json), como o escolher_takes.py.
"""
import json, sys
from pathlib import Path
import numpy as np
import mediapipe as mp
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from escolher_takes import DET1          # noqa: E402  (mesmo detector e mesmos limites do escolhedor)

BASE = Path(__file__).resolve().parent.parent
W, H = 480, 848                           # mesmo recorte 9:16 do bocas.py


def recorte(src):
    im = Image.open(src).convert("RGB")
    a = W / H; w, h = im.size
    if w / h > a:
        nw = round(h * a); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = round(w / a); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    return im.resize((W * 2, H * 2), Image.LANCZOS)


def rosto(im, cx, cy, rx):
    """(olhar, abertura): olhar = cabeça + íris, 0 = olhando para a câmera; abertura da boca / altura do rosto."""
    Wi, Hi = im.size
    lado = max(0.22, rx * 9) * Wi
    x0, y0 = int(max(0, cx * Wi - lado / 2)), int(max(0, cy * Hi - lado * 0.62))
    x1, y1 = int(min(Wi, x0 + lado)), int(min(Hi, y0 + lado))
    rec = im.crop((x0, y0, x1, y1)).resize((512, int(512 * (y1 - y0) / max(1, x1 - x0))), Image.LANCZOS)
    r = DET1.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(rec)))
    if not r.face_landmarks:
        return None, None
    lm = r.face_landmarks[0]
    cab = (lm[1].x - lm[234].x) / max(1e-6, lm[454].x - lm[234].x) - 0.5
    olho = np.mean([(lm[i].x - (lm[a].x + lm[b].x) / 2) / max(1e-6, abs(lm[b].x - lm[a].x))
                    for i, a, b in ((468, 33, 133), (473, 362, 263))]) if len(lm) > 473 else 0.0
    ab = np.hypot(lm[13].x - lm[14].x, lm[13].y - lm[14].y) / max(1e-6, np.hypot(lm[10].x - lm[152].x, lm[10].y - lm[152].y))
    return abs(cab + olho), ab


def main():
    planos = json.loads((BASE / "planos.json").read_text(encoding="utf-8"))["planos"]
    textos = {q["codigo"]: q["texto"].lower() for q in json.loads((BASE / "imagens.json").read_text(encoding="utf-8")).get("planos", [])}
    bocas = json.loads((BASE / "bocas.json").read_text(encoding="utf-8"))
    avisos, vistos = [], set()
    for p in planos:
        if p["tipo"] != "fala" or p["id"] not in bocas:
            continue
        b = bocas[p["id"]]
        falantes = p.get("falantes") or [k for k in range(len(b)) if k not in p.get("ouvintes", [])]
        chave = (p["img"], tuple(falantes))
        if chave in vistos:
            continue
        vistos.add(chave)
        im = recorte(BASE / "imagens" / f"{p['img']}.jpg")
        # plano por cima do ombro: quem fala olha para alguém de costas perto da câmera; olhar quase na lente é o natural
        ots = "over-the-shoulder" in textos.get(p["img"], "") or "over the shoulder" in textos.get(p["img"], "")
        for k in ([] if ots else falantes[:1]):
            olhar, _ = rosto(im, *b[k][:3])
            if olhar is not None and olhar < 0.15:   # ia6: N04b (o vídeo falava com a câmera) = 0,13; closes bons >= 0,17
                avisos.append(f"OLHAR {p['img']} ({p['id']}): quem fala olha quase para a câmera (desvio {olhar:.2f} < 0,15)")
        for k in p.get("ouvintes", []):
            _, ab = rosto(im, *b[k][:3])
            if ab is not None and ab > 0.06:
                avisos.append(f"BOCA  {p['img']} ({p['id']}): ouvinte {k} de boca aberta ({ab:.2f} > 0,06)")
    print("\n".join(avisos) if avisos else "nenhum aviso: olhares para o lado e ouvintes de boca fechada")
    print(f"\n{len(vistos)} combinações imagem/falante conferidas, {len(avisos)} aviso(s)")


if __name__ == "__main__":
    main()
