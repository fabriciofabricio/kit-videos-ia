"""Alinha a narração (ElevenLabs) ao roteiro do cenas.json.

Saídas:
  audio/palavras.json  -> cada palavra DO ROTEIRO com inicio/fim (s) para a legenda
  audio/whisper.txt    -> o que o Whisper ouviu (para conferir erros de leitura)
  cenas.json           -> preenche inicio/fim de cada cena
Uso (dentro de ia1/):  python ferramentas/alinhar.py
"""
import difflib, json, re, sys, unicodedata
from pathlib import Path
from faster_whisper import WhisperModel

BASE = Path(__file__).resolve().parent.parent
AUDIO = BASE / "audio" / "narracao.mp3"


def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    w = "".join(c for c in w if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", w)


def main():
    cenas = json.loads((BASE / "cenas.json").read_text(encoding="utf-8"))
    # palavras do roteiro, com a cena de cada uma
    roteiro = []
    for c in cenas["cenas"]:
        for w in c["fala"].split():
            if norm(w):
                roteiro.append({"w": w, "cena": c["id"]})

    model = WhisperModel(sys.argv[1] if len(sys.argv) > 1 else "medium", device="cpu", compute_type="int8")
    segs, info = model.transcribe(str(AUDIO), language="pt", word_timestamps=True,
                                  initial_prompt=cenas.get("vocabulario") or None)
    ouvidas = []
    linhas = []
    for s in segs:
        linhas.append(f"[{s.start:6.2f}-{s.end:6.2f}] {s.text.strip()}")
        for w in s.words:
            if norm(w.word):
                ouvidas.append({"w": w.word.strip(), "ini": w.start, "fim": w.end})
    dur = info.duration
    (BASE / "audio" / "whisper.txt").write_text("\n".join(linhas), encoding="utf-8")

    a = [norm(x["w"]) for x in roteiro]
    b = [norm(x["w"]) for x in ouvidas]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    casou = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                roteiro[i1 + k]["ini"] = ouvidas[j1 + k]["ini"]
                roteiro[i1 + k]["fim"] = ouvidas[j1 + k]["fim"]
                casou += 1
        elif tag == "replace" and j2 > j1:
            # distribui o trecho ouvido pelas palavras do roteiro
            t0, t1 = ouvidas[j1]["ini"], ouvidas[j2 - 1]["fim"]
            n = i2 - i1
            for k in range(n):
                roteiro[i1 + k]["ini"] = t0 + (t1 - t0) * k / n
                roteiro[i1 + k]["fim"] = t0 + (t1 - t0) * (k + 1) / n
        if tag != "equal":
            print(f"  diferenca {tag}: roteiro='{' '.join(x['w'] for x in roteiro[i1:i2])}'  ouvido='{' '.join(x['w'] for x in ouvidas[j1:j2])}'")
    # interpola palavras sem tempo (deletadas na fala)
    for i, r in enumerate(roteiro):
        if "ini" not in r:
            prev = next((roteiro[k]["fim"] for k in range(i - 1, -1, -1) if "fim" in roteiro[k]), 0.0)
            nxt = next((roteiro[k]["ini"] for k in range(i + 1, len(roteiro)) if "ini" in roteiro[k]), dur)
            r["ini"], r["fim"] = prev, max(prev, min(nxt, prev + 0.05))
    print(f"palavras do roteiro: {len(roteiro)} | casaram exatamente: {casou} ({100 * casou / len(roteiro):.0f}%) | duracao: {dur:.2f}s")

    (BASE / "audio" / "palavras.json").write_text(
        json.dumps([{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()} for r in roteiro],
                   ensure_ascii=False, indent=1), encoding="utf-8")

    # tempos das cenas: começa na 1a palavra, termina onde a próxima começa
    ids = [c["id"] for c in cenas["cenas"]]
    inicios = {cid: min(r["ini"] for r in roteiro if r["cena"] == cid) for cid in ids}
    for n, c in enumerate(cenas["cenas"]):
        ini = 0.0 if n == 0 else inicios[c["id"]] - 0.08
        fim = (inicios[ids[n + 1]] - 0.08) if n + 1 < len(ids) else dur
        c["inicio"], c["fim"] = round(ini, 2), round(fim, 2)
        print(f"{c['id']}  {c['inicio']:7.2f} -> {c['fim']:7.2f}  ({c['fim'] - c['inicio']:4.1f}s)")
    (BASE / "cenas.json").write_text(json.dumps(cenas, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
