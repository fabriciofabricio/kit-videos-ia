"""O que fazer agora? Diagnóstico rápido (sem internet, sem mostrar chaves) + modo ativo + vídeos em andamento + 1 próximo passo.

  python proximo.py            # o Claude roda no começo de cada sessão (gasta bem menos que ler os guias)
  python proximo.py --regras   # inclui as regras completas do modo ativo
"""
import json, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
from kit import modo as M, estado as E  # noqa: E402
from kit.config import env  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    regras = "--regras" in sys.argv
    falta, passo = [], None

    # 1. configuração (só presença; nunca o valor)
    if not (RAIZ / ".env").exists():
        falta.append("❌ kit não configurado (sem .env)")
        passo = "digite /configurar (o Claude guia passo a passo, ~1 h na primeira vez)"
    elif not env("ELEVENLABS_API_KEY"):
        falta.append("❌ falta a chave do ElevenLabs no .env")
        passo = passo or "digite /configurar e siga a parte do ElevenLabs"
    if not (RAIZ / "preferencias.json").exists():
        falta.append("⚠️ modo de trabalho ainda não escolhido (usando: pede + economia ligada)")
        passo = passo or "digite /modo para escolher como o Claude trabalha e quanto limite gasta"

    # 2. marca
    slug = env("MARCA")
    mj = RAIZ / "marcas" / (slug or "_") / "marca.json"
    if not slug or not mj.exists():
        falta.append("❌ nenhuma marca ativa")
        passo = passo or "digite /nova-marca e mande o link da landing page do produto"
        marca_txt = "—"
    else:
        m = json.loads(mj.read_text(encoding="utf-8"))
        prods = [p for p in (m.get("produtos") or []) if p.get("id") and not p["id"].startswith("id-do-produto")]
        marca_txt = f"{m.get('nome', slug)} ({len(prods)} produto{'s' if len(prods) != 1 else ''})"
        if not prods:
            falta.append("⚠️ a marca não tem produto cadastrado")
            passo = passo or "digite /nova-marca e mande o link da landing page do produto"

    # 3. saída
    print(M.resumo(com_regras=regras))
    print(f"Kit: {'✅ configurado' if not falta else ' · '.join(falta)} · Marca ativa: {marca_txt}")
    andamento = []
    for d in E.todos():
        _, linhas = E.carregar(d)
        formato, etapas = E.info(linhas)
        prox = next((e for e in etapas if not e["feita"]), None)
        if prox:
            andamento.append((d, formato, prox, len(etapas)))
    if andamento:
        print("Vídeos em andamento:")
        for d, formato, prox, total in andamento[:5]:
            nome = d.relative_to(RAIZ).as_posix()
            mod = E.modelo(formato, prox["n"], d)
            mod = f" [{mod[0]}]" if mod else ""
            print(f"  {nome} ({formato}) — etapa {prox['n']} de {total}: {prox['nome']}{mod}  →  /continuar {nome}")
        passo = passo or f"retomar o {andamento[0][0].name}: /continuar {andamento[0][0].relative_to(RAIZ).as_posix()}"
    passo = passo or "fazer um vídeo: /novo-video (abre a galeria com os exemplos de cada formato)"
    print(f"Próximo passo: {passo}")
    print("Algo estranho? python doutor.py  ·  Trocar o modo: /modo")


if __name__ == "__main__":
    main()
