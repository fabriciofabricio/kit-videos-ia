"""Faz tudo de uma variante com um comando, refazendo só o que mudou.

Uso:
  python ferramentas/fazer.py <variante>                 vídeo final + verificação + folha de conferência
  python ferramentas/fazer.py <variante> fotos [t1,...]  só as fotos de conferência (rápido, para ajustar)
  python ferramentas/fazer.py <variante> rascunho        vídeo rápido em baixa qualidade
  python ferramentas/fazer.py --todas                    vídeo final de todas as variantes

Passos (cada um só roda se precisar):
  1. Voz: se a narração (audio/voz_eleven.mp3) for mais nova que voz.wav -> trata, transcreve (Whisper),
     encaixa os começos de frase no áudio real e insere a pausa de suspense (audio.pausa no config).
     ATENÇÃO: narração nova muda os tempos; ajuste T, sfx e citacaoPalavras no comum/config.js.
  2. Legendas: se palavras.json ou o config mudaram.
  3. Fotos: se fotos.json ou as fotos originais mudaram (ferramentas/enquadrar.py).
     Trocas: se alguma foto entrou, saiu ou mudou em trocas/ (ferramentas/trocar.py + mapa_trocas.py).
     Variações: se alguma imagem mudou em variacoes/ (ferramentas/variacoes.py alinhar + morph).
  4. Render (montar.py) e, no final, verificação (verificar.py).
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from projeto import COMUM, RAIZ, base_audio, cfg, var_dir

PY = sys.executable
F = RAIZ / "ferramentas"


def roda(*args):
    print("->", " ".join(str(a) for a in args))
    subprocess.run([PY, *map(str, args)], check=True, cwd=RAIZ)


def mtime(p):
    p = Path(p)
    return p.stat().st_mtime if p.exists() else 0


def mais_novo(destinos, fontes):
    """True se algum destino não existe ou é mais velho que alguma fonte."""
    d = min((mtime(x) for x in destinos), default=0)
    return d == 0 or any(mtime(f) > d for f in fontes)


def assinatura_trocas(var):
    """Nome, tamanho e data das fotos de troca, do trocas.json e das imagens que elas substituem."""
    V = var_dir(var)
    pastas = [RAIZ / "trocas", V / "trocas"]
    fotos = [f for p in pastas if p.is_dir() for f in sorted(p.iterdir())
             if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".json") and f.stem.upper() != "MAPA"]
    if not any(f.suffix.lower() != ".json" for f in fotos):
        return ""
    bases = [p / f"{f.stem}.png" for f in fotos for p in (V / "media", COMUM / "media")]
    return "\n".join(f"{f}|{f.stat().st_size}|{f.stat().st_mtime}" for f in fotos + bases if f.exists())


def faz(var, modo="final", tempos=None):
    V = var_dir(var)
    c = cfg(var)
    base = base_audio(var); A = base / "audio"
    configs = [COMUM / "config.js", V / "config.js"]

    # 1. voz (decide pelo conteúdo do mp3, guardado em voz_eleven.sha1; a data do arquivo muda no git clone)
    mp3 = A / "voz_eleven.mp3"
    selo = A / "voz_eleven.sha1"
    if mp3.exists():
        h = hashlib.sha1(mp3.read_bytes()).hexdigest()
        feito = (A / "voz.wav").exists() and selo.exists() and selo.read_text().strip() == h
    if mp3.exists() and not feito:
        print(f"[voz] narração nova em {mp3}")
        roda(F / "gerar_voz.py", base, "--arquivo", mp3)
        pausa = c.get("audio", {}).get("pausa")
        roda(F / "ajustar_tempos.py", base, *(["--pausa", *map(str, pausa)] if pausa else []))
        selo.write_text(h)
        print("[voz] ATENÇÃO: confira os tempos (T, sfx, citacaoPalavras) contra audio/palavras.json")
    # 2. legendas
    if mais_novo([A / "legendas.js"], [A / "palavras.json", *configs]):
        roda(F / "gerar_legendas.py", var)
    # 3. fotos
    fj = V / "fotos.json"
    if fj.exists():
        info = json.loads(fj.read_text(encoding="utf-8"))
        fontes = [fj] + [RAIZ / info[k] for k in ("com", "sem") if k in info] + ([RAIZ / info["script"]] if "script" in info else [])
        if mais_novo([V / "media" / "pessoa_com.png", V / "media" / "pessoa_sem.png"], fontes):
            roda(F / "enquadrar.py", var)
    # 3b. trocas de imagem (trocas/ e variantes/<v>/trocas/): refaz se alguma foto entrou, saiu ou mudou
    sel = V / "media_trocas" / ".assinatura"
    if assinatura_trocas(var) != (sel.read_text(encoding="utf-8") if sel.exists() else ""):
        roda(F / "trocar.py", var)
        roda(F / "mapa_trocas.py", var)
        if (V / "media_trocas").is_dir():
            sel.write_text(assinatura_trocas(var), encoding="utf-8")
    # 3c. variações da mesma pessoa (variacoes/): alinha e refaz o morph se alguma imagem entrou, saiu ou mudou
    pv = V / "variacoes" if (V / "variacoes").is_dir() else RAIZ / "variacoes"
    if (pv / "variacoes.json").exists() and any(pv.glob("base.*")):
        sel = V / "media" / ".variacoes"
        ass = "\n".join(f"{f.name}|{f.stat().st_size}|{f.stat().st_mtime}" for f in sorted(pv.iterdir())
                        if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".json") and f.stem != "CONFERENCIA")
        if ass != (sel.read_text(encoding="utf-8") if sel.exists() else ""):
            roda(F / "variacoes.py", "alinhar", var)
            roda(F / "variacoes.py", "morph", var)
            sel.write_text(ass, encoding="utf-8")
    # 4. render
    if modo == "fotos":
        roda(F / "montar.py", var, "fotos", *( [tempos] if tempos else []))
        print(f"fotos em build/{var}/stills/")
    else:
        roda(F / "montar.py", var, modo)
        if modo == "final":
            subprocess.run([PY, str(F / "verificar.py"), var], cwd=RAIZ)


if __name__ == "__main__":
    if sys.argv[1] == "--todas":
        for d in sorted((RAIZ / "variantes").iterdir()):
            if d.is_dir():
                faz(d.name)
    else:
        faz(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "final", sys.argv[3] if len(sys.argv) > 3 else None)
