"""ESTADO.md de cada vídeo: em que etapa está, o modo do vídeo e as decisões. Serve para retomar depois de um /clear
(ou de o limite acabar) sem reler a conversa: o Claude roda `ver` e lê só o trecho da receita da etapa atual.

Uso:
  python kit/estado.py criar ia3 --formato narracao [--titulo "Nome"] [--modo pede] [--economia sim]
  python kit/estado.py ver ia3              # etapa atual, próxima, linhas da receita a ler, últimas decisões
  python kit/estado.py feita ia3 6 "fichas R1/R2 aprovadas (ChatGPT)"
  python kit/estado.py nota ia3 "teto Flow: 300 créditos"
  python kit/estado.py modo ia3 automatico [--economia nao]
  python kit/estado.py lista                # todos os vídeos com ESTADO.md e onde cada um parou
"""
import argparse, datetime, re, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from kit import modo as M  # noqa: E402

SK = ".claude/skills"
# formato -> (receita, [(etapa, regex do título da seção na receita)])
ETAPAS = {
    "narracao": ("docs/PROCESSO-VIDEO-IA.md", [
        ("Criar a pasta do projeto", r"^## Etapa 1\b"), ("Analisar a referência", r"^## Etapa 2\b"),
        ("Roteiro e lista de cenas", r"^## Etapa 3\b"), ("Narração", r"^## Etapa 4\b"),
        ("Alinhar a narração", r"^## Etapa 5\b"), ("Fichas R1/R2 + apresentador D1 (parar no ok)", r"^## Etapa 6\b"),
        ("Imagens das cenas", r"^## Etapa 6\b"), ("Animar no Colab", r"^## Etapa 7\b"), ("Trazer a saída", r"^## Etapa 8\b"),
        ("Revisar os takes", r"^## Etapa 9\b"), ("Refazer cenas ruins", r"^## Etapa 10\b"),
        ("Montagem e legenda", r"^## Etapa 11\b"), ("Entrega", r"^## Etapa 12\b")]),
    "recriacao": ("docs/PROCESSO-VIDEO-RECRIACAO.md", [
        ("Analisar a referência", r"^## 1\."), ("Perguntas iniciais", r"^## 2\."), ("Criar o projeto", r"^## 3\."),
        ("Marca e tela", r"^## 4\."), ("Fichas R1/R2 (parar no ok)", r"^## 5\."), ("Cenas", r"^## 6\."),
        ("Trilha", r"^## 7\."), ("Colab", r"^## 8\."), ("Escolher os takes", r"^## 9\."), ("Montagem", r"^## 10\."),
        ("Entrega", r"^## 11\.")]),
    "cantado": ("docs/PROCESSO-VIDEO-CANTADO.md", [
        ("Analisar a referência", r"^## 1\."), ("Adaptar a história ao produto", r"^## 2\."),
        ("Música no Suno", r"^## 3\."), ("Cenas sobre a letra", r"^## 4\."), ("Fichas e imagens (fichas: parar no ok)", r"^## 5\."),
        ("Animar no Colab", r"^## 6\."), ("Telas do app e da marca", r"^## 7\."), ("Montagem", r"^## 8\."),
        ("Entrega", r"^## 9\.")]),
    "ps2": ("docs/PROCESSO-VIDEO-PS2-DIALOGO.md", [
        ("Roteiro", r"^### 2\.1\b"), ("Personagens e imagens (fichas: parar no ok)", r"^### 2\.2\b"),
        ("Vozes", r"^### 2\.3\b"), ("Lip-sync no Colab", r"^### 2\.4\b"), ("Ações", r"^### 2\.5 "),
        ("Celular com o app (CTA)", r"^### 2\.5b"), ("Montagem", r"^### 2\.6\b"), ("Entrega", r"^### 2\.6\b")]),
    "realista": ("docs/PROCESSO-VIDEO-REALISTA-DIALOGO.md", [
        ("Roteiro, produto e vozes", r"^## 2\."), ("Fichas dos personagens (parar no ok)", r"^## 3\."),
        ("Imagens dos planos", r"^## 3\."), ("Planos", r"^## 4\."), ("Colab (LTX-2.5)", r"^## 5\."),
        ("Escolher os takes", r"^## 6\."), ("Montagem e entrega", r"^## 7\.")]),
    "automatico": (f"{SK}/video-automatico/SKILL.md", [
        ("Perfil e pré-seleção dos moldes", r"^## 3\."), ("Escolha do molde", r"^## 3\."),
        ("Estudar o original", r"^## 3\."), ("Roteiro pt-BR", r"^## 3\."), ("Narração", r"^## 3\."),
        ("Foto e imagem", r"^## 3\."), ("Montagem e render", r"^## 3\."), ("Conferência e entrega", r"^## 3\.")]),
    "conspira": (f"{SK}/video-conspira/SKILL.md", [
        ("Elenco e direitos", r"^## 0\."), ("Roteiro", r"^## 2\."), ("Ganchos", r"^## 2\."), ("Vozes", r"^## 2\."),
        ("Montar e quadros de teste", r"^## 2\."), ("Render e entrega", r"^## 2\.")]),
    "lote": (f"{SK}/lote-criativos/SKILL.md", [
        ("Planejar (uma rodada de perguntas)", r"^## 1\."), ("Projetos: roteiro, vozes, imagens", r"^## 2\."),
        ("Colab de todos os projetos", r"^## 3\."), ("Conferir e montar", r"^## 4\."), ("Entrega", r"^## 6\.")]),
    "novo-formato": (f"{SK}/novo-formato/SKILL.md", [
        ("Entender a referência", r"^## 1\."), ("Montar a receita", r"^## 2\."), ("Projeto de teste", r"^## 3\."),
        ("Registrar o formato", r"^## 4\.")]),
}
# Modelo por etapa (vale com a economia ligada; sem economia, qualquer modelo serve). O resto é Sonnet: executar a
# receita, rodar scripts e montar não perde qualidade. Opus onde a qualidade aparece no vídeo: texto criativo e decisões
# de gosto. OPUS_AUTO = etapas em que, no modo automático, o próprio Claude julga imagens/takes (no pede, a pessoa julga).
TEXTO, JULGAR = "texto criativo (roteiro/falas/letra)", "o Claude julga imagens e takes sozinho"
OPUS = {
    "narracao": {3: TEXTO}, "cantado": {2: TEXTO, 3: TEXTO}, "ps2": {1: TEXTO}, "realista": {1: TEXTO},
    "automatico": {2: "escolher o molde que encaixa", 4: TEXTO, 8: "conferir o vídeo contra o original"},
    "conspira": {2: TEXTO}, "lote": {1: "planejar os estilos e ângulos", 2: TEXTO},
    "novo-formato": {1: "estudar a referência", 2: "desenhar a receita"},
}
OPUS_AUTO = {
    "narracao": {6: JULGAR, 7: JULGAR, 10: JULGAR}, "recriacao": {5: JULGAR, 6: JULGAR, 9: JULGAR},
    "cantado": {5: JULGAR}, "ps2": {2: JULGAR}, "realista": {2: JULGAR, 3: JULGAR, 6: JULGAR},
    "automatico": {6: JULGAR}, "lote": {4: JULGAR},
}
RX_ETAPA = re.compile(r"^- \[( |x)\] (\d+)\. (.+?)(?:  ✓ (.*))?$")


def pasta(nome):
    p = Path(nome)
    return p if p.is_absolute() else RAIZ / p


def hoje():
    return datetime.date.today().isoformat()


def criar(nome, formato, titulo="", modo=None, economia=None):
    if formato not in ETAPAS:
        raise SystemExit(f"formato '{formato}' sem etapas definidas: {', '.join(ETAPAS)}")
    d = pasta(nome)
    d.mkdir(parents=True, exist_ok=True)
    arq = d / "ESTADO.md"
    if arq.exists():
        return arq
    pref = M.ler()
    aut = M.normalizar(modo or pref["autonomia"])
    eco = M.sim_nao(economia if economia is not None else pref["economia"])
    receita, etapas = ETAPAS[formato]
    linhas = [f"# Estado do vídeo {d.name}{' — ' + titulo if titulo else ''}",
              f"Formato: {formato} · Receita: {receita}",
              f"Modo: {aut} · Economia: {eco}",
              f"Criado: {hoje()}", "", "## Etapas"]
    linhas += [f"- [ ] {i}. {e}" for i, (e, _) in enumerate(etapas, 1)]
    linhas += ["", "## Decisões e notas", ""]
    arq.write_text("\n".join(linhas), encoding="utf-8")
    return arq


def carregar(nome):
    arq = pasta(nome) / "ESTADO.md"
    if not arq.exists():
        raise SystemExit(f"{arq} não existe: crie com  python kit/estado.py criar {nome} --formato <formato>")
    return arq, arq.read_text(encoding="utf-8").splitlines()


def info(linhas):
    formato = re.search(r"Formato:\s*(\S+)", "\n".join(linhas))
    formato = formato.group(1) if formato else ""
    etapas = []
    for i, l in enumerate(linhas):
        m = RX_ETAPA.match(l)
        if m:
            etapas.append({"linha": i, "feita": m.group(1) == "x", "n": int(m.group(2)), "nome": m.group(3),
                           "resumo": m.group(4) or ""})
    return formato, etapas


def modelo(formato, n, projeto=None):
    """('Opus'|'Sonnet', motivo) recomendado para a etapa n, ou None se a economia está desligada (qualquer modelo serve)."""
    p, _ = M.efetivo(projeto)
    if p["economia"] != "sim":
        return None
    if n in OPUS.get(formato, {}):
        return "Opus", OPUS[formato][n]
    if p["autonomia"] == "automatico" and n in OPUS_AUTO.get(formato, {}):
        return "Opus", OPUS_AUTO[formato][n]
    return "Sonnet", "executar a receita (sem perda de qualidade, gasta bem menos)"


def linha_modelo(formato, n, projeto=None):
    r = modelo(formato, n, projeto)
    if not r:
        return ""
    nome, motivo = r
    return f"Modelo desta etapa: {nome} ({motivo}). Se a sessão estiver em outro, peça antes de começar: /model {nome.lower()}"


def trecho(formato, n):
    """(arquivo, linha_ini, linha_fim) da seção da receita que explica a etapa n (1-based)."""
    if formato not in ETAPAS:
        return None
    receita, lista = ETAPAS[formato]
    if not 1 <= n <= len(lista):
        return None
    arq = RAIZ / receita
    if not arq.exists():
        return (receita, None, None)
    txt = arq.read_text(encoding="utf-8").splitlines()
    rx = re.compile(lista[n - 1][1])
    for i, l in enumerate(txt):
        if rx.match(l):
            nivel = len(l) - len(l.lstrip("#"))
            fim = len(txt)
            for j in range(i + 1, len(txt)):
                h = txt[j]
                if h.startswith("#") and len(h) - len(h.lstrip("#")) <= nivel:
                    fim = j
                    break
            return (receita, i + 1, fim)
    return (receita, None, None)


def ver(nome, curto=False):
    arq, linhas = carregar(nome)
    formato, etapas = info(linhas)
    feitas = sum(e["feita"] for e in etapas)
    prox = next((e for e in etapas if not e["feita"]), None)
    out = [f"{pasta(nome).name} ({formato}) — {feitas} de {len(etapas)} etapas feitas"]
    if not curto:
        out.append(M.resumo(nome, com_regras=False))
        ult = [e for e in etapas if e["feita"]][-1:]
        for e in ult:
            out.append(f"Última feita: {e['n']}. {e['nome']}{'  ✓ ' + e['resumo'] if e['resumo'] else ''}")
    if prox:
        t = trecho(formato, prox["n"])
        onde = ""
        if t and t[1]:
            onde = f" — leia só {t[0]} linhas {t[1]}-{t[2]}"
        elif t:
            onde = f" — receita: {t[0]}"
        out.append(f"Próxima: etapa {prox['n']} de {len(etapas)}: {prox['nome']}{onde}")
        lm = linha_modelo(formato, prox["n"], nome)
        if lm:
            out.append(lm)
    else:
        out.append("Vídeo concluído.")
    if not curto:
        try:
            i = linhas.index("## Decisões e notas")
            notas = [l for l in linhas[i + 1:] if l.strip()]
            if notas:
                out.append("Decisões (últimas):")
                out += ["  " + l for l in notas[-6:]]
        except ValueError:
            pass
    return "\n".join(out)


def feita(nome, n, resumo=""):
    arq, linhas = carregar(nome)
    _, etapas = info(linhas)
    alvo = next((e for e in etapas if e["n"] == n), None)
    if not alvo:
        raise SystemExit(f"etapa {n} não existe em {arq}")
    linhas[alvo["linha"]] = f"- [x] {n}. {alvo['nome']}" + (f"  ✓ {resumo}" if resumo else "")
    arq.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def nota(nome, texto):
    arq, linhas = carregar(nome)
    if "## Decisões e notas" not in linhas:
        linhas += ["", "## Decisões e notas"]
    while linhas and not linhas[-1].strip():
        linhas.pop()
    linhas.append(f"- {hoje()}: {texto}")
    arq.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def trocar_modo(nome, autonomia, economia=None):
    arq, linhas = carregar(nome)
    texto = "\n".join(linhas)
    m = re.search(r"Modo:\s*(\w+)\s*·\s*Economia:\s*(\w+)", texto)
    eco = M.sim_nao(economia) if economia is not None else (m.group(2) if m else M.ler()["economia"])
    nova = f"Modo: {M.normalizar(autonomia)} · Economia: {eco}"
    texto = texto.replace(m.group(0), nova) if m else texto.replace("\n## Etapas", f"{nova}\n\n## Etapas", 1)
    arq.write_text(texto + "\n", encoding="utf-8")


def todos():
    """Pastas com ESTADO.md: raiz (ia*, cr*, lote-*), automatico/*, dialogo/*."""
    achados = []
    for base in (RAIZ, RAIZ / "automatico", RAIZ / "dialogo"):
        if base.exists():
            for d in base.iterdir():
                if d.is_dir() and (d / "ESTADO.md").exists():
                    achados.append(d)
    return sorted(achados, key=lambda d: (d / "ESTADO.md").stat().st_mtime, reverse=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="estado de cada vídeo (ESTADO.md)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("criar"); c.add_argument("pasta"); c.add_argument("--formato", required=True, choices=list(ETAPAS))
    c.add_argument("--titulo", default=""); c.add_argument("--modo"); c.add_argument("--economia")
    v = sub.add_parser("ver"); v.add_argument("pasta"); v.add_argument("--curto", action="store_true")
    f = sub.add_parser("feita"); f.add_argument("pasta"); f.add_argument("n", type=int); f.add_argument("resumo", nargs="?", default="")
    n = sub.add_parser("nota"); n.add_argument("pasta"); n.add_argument("texto")
    m = sub.add_parser("modo"); m.add_argument("pasta"); m.add_argument("autonomia"); m.add_argument("--economia")
    sub.add_parser("lista")
    a = ap.parse_args()
    if a.cmd == "criar":
        print(f"criado {criar(a.pasta, a.formato, a.titulo, a.modo, a.economia).relative_to(RAIZ)}")
        print(ver(a.pasta, curto=True))
    elif a.cmd == "ver":
        print(ver(a.pasta, a.curto))
    elif a.cmd == "feita":
        feita(a.pasta, a.n, a.resumo); print(ver(a.pasta, curto=True))
    elif a.cmd == "nota":
        nota(a.pasta, a.texto); print("ok")
    elif a.cmd == "modo":
        trocar_modo(a.pasta, a.autonomia, a.economia); print(M.resumo(a.pasta, com_regras=False))
    elif a.cmd == "lista":
        ds = todos()
        print("\n".join(ver(d, curto=True) for d in ds) if ds else "nenhum vídeo com ESTADO.md")


if __name__ == "__main__":
    main()
