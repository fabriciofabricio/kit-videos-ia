"""Vídeo-diálogo PS2 (receita do ia5): troca a voz de um papel no audio/voz.wav SEM mexer no tempo (o lip-sync do InfiniteTalk continua valendo).
Uso (na raiz do kit):  python <projeto>/ferramentas/trocar_voz.py tom      (voz = voice_id do papel no dialogo/elenco/<pack>/pack.json)
Para cada fala do papel: TTS com tempo por letra na voz nova -> cada palavra é esticada/encolhida (rubberband, sem mudar
o tom) para cair exatamente no início/fim da palavra antiga (tempos.json) -> volume igualado ao trecho antigo -> colada
no lugar. Guarda o original em audio/voz_antes_<papel>.wav e as falas novas em audio/<papel>_nova/.
"""
import json, re, subprocess, sys, wave
from pathlib import Path
import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
BASE = Path(__file__).resolve().parent.parent   # pasta do projeto (iaN/)
sys.path.insert(0, str(RAIZ / "dialogo" / "ferramentas")); _a = sys.argv; sys.argv = ["x"]
import vozes  # noqa: E402
sys.argv = _a
SR = 48000


def ler(p):
    with wave.open(str(p)) as w:
        assert w.getframerate() == SR and w.getnchannels() == 1
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def gravar(p, x):
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def ff_wav(src, dst, af=None):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), *(["-af", af] if af else []),
                    "-ar", str(SR), "-ac", "1", str(dst)], check=True)


def lufs(x, tmp):
    gravar(tmp, x)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(tmp), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    return float(m[-1]) if m else -70.0


def esticar(x, alvo_n, tmp):
    """Muda a duração de x para alvo_n amostras sem mudar o tom."""
    if alvo_n <= 0:
        return np.zeros(0, np.float32)
    if len(x) < 256:
        return np.interp(np.linspace(0, max(len(x) - 1, 0), alvo_n), np.arange(len(x)), x if len(x) else [0]).astype(np.float32)
    gravar(tmp, x)
    r = len(x) / alvo_n
    out = tmp.with_name("_rb.wav")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(tmp), "-af", f"rubberband=tempo={r:.5f}:pitchq=quality",
                    "-ar", str(SR), "-ac", "1", str(out)], check=True)
    y = ler(out)
    return np.pad(y, (0, max(0, alvo_n - len(y))))[:alvo_n]


def main():
    papel = sys.argv[1]
    rot = json.load(open(BASE / "roteiro.json", encoding="utf-8"))
    pack = json.load(open(RAIZ / "dialogo" / "elenco" / rot["pack"] / "pack.json", encoding="utf-8"))
    voz = pack["papeis"][papel]
    tem = json.load(open(BASE / "tempos.json", encoding="utf-8"))
    falas = [f for f in tem["falas"] if f["papel"] == papel]
    k, rg = vozes.chave(), vozes.regras()
    pasta = BASE / "audio" / f"{papel}_nova"; pasta.mkdir(exist_ok=True)
    tmp = pasta / "_tmp.wav"
    orig_arq = BASE / "audio" / f"voz_antes_{papel}.wav"
    if not orig_arq.exists():
        gravar(orig_arq, ler(BASE / "audio" / "voz.wav"))
    voz_wav = ler(orig_arq).copy()
    print(f"{len(falas)} falas de {papel} -> voz {voz['voice_id']}")
    for f in falas:
        texto = rot["falas"][f["i"] - 1]["texto"]
        mp3 = pasta / f"fala_{f['i']:02d}.mp3"; js = pasta / f"fala_{f['i']:02d}.json"
        if not (mp3.exists() and js.exists()):
            audio, al = vozes.tts(vozes.falado(texto, rg), voz, k)
            mp3.write_bytes(audio); js.write_text(json.dumps(al), encoding="utf-8")
        al = json.loads(js.read_text(encoding="utf-8"))
        nw = vozes.palavras_com_tempo(texto, al)
        ow = f["palavras"]
        if len(nw) != len(ow):
            sys.exit(f"fala {f['i']}: {len(nw)} palavras novas x {len(ow)} antigas")
        ff_wav(mp3, tmp); novo = ler(tmp)
        # fronteiras: início de cada palavra + fim da última (antigas em s absolutos; novas em s do mp3)
        bo = [w["ini"] for w in ow] + [ow[-1]["fim"]]
        bn = [w["ini"] for w in nw] + [min(nw[-1]["fim"], len(novo) / SR)]
        partes = []
        for j in range(len(ow)):
            a, b = int(bn[j] * SR), int(bn[j + 1] * SR)
            alvo = int(round(bo[j + 1] * SR)) - int(round(bo[j] * SR))
            partes.append(esticar(novo[a:b], alvo, tmp))
        seg = np.concatenate(partes)
        # volume igual ao trecho antigo
        i0, i1 = int(round(bo[0] * SR)), int(round(bo[0] * SR)) + len(seg)
        antigo = voz_wav[i0:i1]
        ganho = 10 ** ((lufs(antigo, tmp) - lufs(seg, tmp)) / 20)
        seg = seg * ganho
        # fades curtos nas pontas e cola no lugar (o trecho da fala antiga, com folga, vira silêncio)
        fd = min(int(0.01 * SR), len(seg) // 4)
        seg[:fd] *= np.linspace(0, 1, fd); seg[-fd:] *= np.linspace(1, 0, fd)
        z0, z1 = int(max(0, f["ini"] - 0.02) * SR), int(min(len(voz_wav) / SR, f["fim"] + 0.05) * SR)
        voz_wav[z0:z1] = 0
        voz_wav[i0:i1] = seg[: len(voz_wav[i0:i1])]
        razoes = [(bo[j + 1] - bo[j]) / max(1e-3, bn[j + 1] - bn[j]) for j in range(len(ow))]
        print(f"  fala {f['i']:2d}: {len(ow)} palavras, esticamento {min(razoes):.2f}-{max(razoes):.2f}  ganho {20 * np.log10(ganho):+.1f} dB")
    gravar(BASE / "audio" / "voz.wav", voz_wav)
    tmp.unlink(missing_ok=True); (pasta / "_rb.wav").unlink(missing_ok=True)
    print("voz.wav atualizado (original em", orig_arq.name + ")")


if __name__ == "__main__":
    main()
