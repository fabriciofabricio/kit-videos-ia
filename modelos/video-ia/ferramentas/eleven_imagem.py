"""Gera as imagens de um lote (mesmo formato do gemini/gemini.py: lote-gemini.json) pela API de imagem do ElevenLabs
(/v1/flows/image), com o Nano Banana Pro (gemini-3-pro-image) ou outro modelo. Substitui o chat do Gemini.
Chave no .env da raiz do kit (ELEVENLABS_API_KEY=...). Só com pedido explícito: gasta créditos da API.

Uso (dentro de iaN/):
  python ferramentas/eleven_imagem.py                     # gera o que falta, 1 take
  python ferramentas/eleven_imagem.py --takes 2           # C01 e C01_t2
  python ferramentas/eleven_imagem.py --so R2,C01 --refazer
  python ferramentas/eleven_imagem.py --modelo bytedance-seedream-5-pro --res 2K

Como o chat vira chamada única: cada imagem recebe o "contexto" do chat no início do prompt e, como referências,
os anexos do chat + os anexos da imagem (código já gerado na pasta de saída, ou caminho de arquivo). Por isso, um
prompt que diz "this same dog" precisa da ficha nos anexos. Imagens que dependem de outras são feitas depois delas.
"""
import argparse, base64, json, shutil, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleven_video import chave, saldo, API  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
EXTS = (".png", ".jpg", ".jpeg", ".webp")


def req(metodo, caminho, corpo=None, timeout=120):
    r = urllib.request.Request(API + caminho, method=metodo, headers={"xi-api-key": chave(), "Content-Type": "application/json"},
                               data=json.dumps(corpo).encode() if corpo is not None else None)
    with urllib.request.urlopen(r, timeout=timeout) as f:
        return json.loads(f.read())


def achar(ref, pasta):
    p = Path(ref)
    if p.suffix and (BASE / p).exists():
        return BASE / p
    if p.is_absolute() and p.exists():
        return p
    return next((pasta / (ref + e) for e in EXTS if (pasta / (ref + e)).exists()), None)


def inline(p):
    mime = {"png": "image/png", "webp": "image/webp"}.get(p.suffix.lower().lstrip("."), "image/jpeg")
    return {"type": "inline_base64", "mime_type": mime, "content_base64": base64.b64encode(p.read_bytes()).decode()}


def gerar(job, a):
    cod, prompt, refs, destino = job
    corpo = {"model_id": a.modelo, "prompt": prompt, "aspect_ratio": job_formato(job, a), "resolution": a.res}
    if refs:
        corpo["images"] = [inline(r) for r in refs]
    for tentativa in range(3):
        try:
            g = req("POST", "/flows/image", corpo)
            t0 = time.time()
            while g.get("status") not in ("completed", "failed"):
                time.sleep(5)
                g = req("GET", f"/flows/image/{g['id']}")
                if time.time() - t0 > 600:
                    raise TimeoutError("passou de 10 min")
            if g["status"] == "failed":
                raise RuntimeError(f"{g.get('failure_reason')}: {g.get('error_message')}")
            ext = ".png" if "png" in g.get("content_mime_type", "png") else ".jpg"
            final = destino.with_suffix(ext)
            urllib.request.urlretrieve(g["content_url"], final)
            print(f"ok  {final.name}  ({len(refs)} ref, {time.time() - t0:.0f}s)", flush=True)
            return final
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:400]
            if e.code in (400, 401, 403, 422):
                print(f"ERRO {cod}: HTTP {e.code} {msg}", flush=True); return None
            print(f"tentativa {tentativa + 1} {cod}: HTTP {e.code} {msg}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"tentativa {tentativa + 1} {cod}: {e}", flush=True)
        time.sleep(10)
    print(f"ERRO {cod}: desisti depois de 3 tentativas", flush=True)
    return None


def job_formato(job, a):
    return a._formatos.get(job[0], a._formato_padrao)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lote", nargs="?", default="lote-gemini.json")
    ap.add_argument("--so", help="só estes códigos, separados por vírgula")
    ap.add_argument("--refazer", action="store_true", help="gera de novo; a versão antiga vai para _substituidas/")
    ap.add_argument("--takes", type=int, default=1)
    ap.add_argument("--modelo", default="gemini-3-pro-image")
    ap.add_argument("--res", default="2K", choices=["1K", "2K", "4K"])
    ap.add_argument("--paralelo", type=int, default=4)
    a = ap.parse_args()

    lote_p = BASE / a.lote
    lote = json.loads(lote_p.read_text(encoding="utf-8"))
    pasta = lote_p.parent / lote.get("saida", "imagens")
    pasta.mkdir(parents=True, exist_ok=True)
    so = set(a.so.split(",")) if a.so else None
    a._formato_padrao = lote.get("formato", "9:16")
    a._formatos = {}

    # monta a fila em ordem; imagens que dependem de outras da fila esperam a "onda" seguinte
    pendentes = []
    for chat in lote["chats"]:
        ctx = (chat.get("contexto") or "").replace(" Reply only ok.", "").strip()
        for img in chat["imagens"]:
            cod = img["codigo"]
            if img.get("formato"):
                a._formatos[cod] = img["formato"]
            if so and cod not in so:
                continue
            prompt = (ctx + "\n\n" + img["prompt"]).strip() if ctx else img["prompt"]
            anexos = list(chat.get("anexos") or []) + list(img.get("anexos") or [])
            for t in range(1, a.takes + 1):
                nome = cod if t == 1 else f"{cod}_t{t}"
                existente = achar(nome, pasta)
                if existente and not a.refazer:
                    print(f"já existe {existente.name}"); continue
                if existente:
                    (pasta / "_substituidas").mkdir(exist_ok=True)
                    shutil.move(existente, pasta / "_substituidas" / f"{existente.stem}_{int(time.time())}{existente.suffix}")
                pendentes.append((nome, prompt, anexos, pasta / nome))

    antes = saldo()[0]
    feitos = set()
    while pendentes:
        prontos, esperando = [], []
        em_fila = {p[0] for p in pendentes}
        for nome, prompt, anexos, destino in pendentes:
            if any(x in em_fila and x not in feitos for x in anexos):
                esperando.append((nome, prompt, anexos, destino)); continue
            refs = [achar(x, pasta) for x in anexos]
            if None in refs:
                faltam = [x for x, r in zip(anexos, refs) if r is None]
                print(f"ERRO {nome}: anexo não encontrado: {', '.join(faltam)}"); continue
            prontos.append((nome, prompt, refs, destino))
        if not prontos:
            for p in esperando:
                print(f"ERRO {p[0]}: depende de imagem que falhou")
            break
        print(f"onda: {', '.join(p[0] for p in prontos)}", flush=True)
        with ThreadPoolExecutor(a.paralelo) as ex:
            for job, res in zip(prontos, ex.map(lambda j: gerar(j, a), prontos)):
                if res:
                    feitos.add(job[0])
        pendentes = esperando
    gasto = saldo()[0] - antes
    print(f"créditos gastos: {gasto}")


if __name__ == "__main__":
    main()
