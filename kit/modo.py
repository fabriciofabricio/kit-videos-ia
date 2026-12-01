"""Modo de trabalho do Claude: autonomia (guiado | pede | automatico) e economia de limite (sim | nao).

Uso:
  python kit/modo.py                          # mostra o modo ativo e as regras que o Claude segue
  python kit/modo.py pede                     # troca a autonomia padrão
  python kit/modo.py --economia sim           # liga a economia de limite
  python kit/modo.py --plano pro              # ajusta a economia pelo plano do Claude (pro -> sim; max5/max20 -> nao)
  python kit/modo.py --projeto ia3            # modo efetivo de um vídeo (o ESTADO.md do vídeo pode sobrepor o padrão)

O padrão fica em preferencias.json na raiz (fora do git; não é segredo). As regras vêm de docs/MODOS.md (## Regras: ...).
"""
import argparse, json, re, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PREF = RAIZ / "preferencias.json"
DOC = RAIZ / "docs" / "MODOS.md"
AUTONOMIAS = {
    "guiado": "GUIADO (explica cada etapa e espera o ok)",
    "pede": "PEDE (trabalha sozinho e para só nas decisões)",
    "automatico": "AUTOMÁTICO (vai até o vídeo pronto; para só se travar ou passar do teto)",
}
SINONIMOS = {"automático": "automatico", "auto": "automatico", "autonomia": "automatico", "passo-a-passo": "pede",
             "passo": "pede", "normal": "pede", "guia": "guiado", "iniciante": "guiado"}
PADRAO = {"autonomia": "pede", "economia": "sim", "plano": "?"}


def normalizar(autonomia):
    a = (autonomia or "").strip().lower()
    a = SINONIMOS.get(a, a)
    if a not in AUTONOMIAS:
        raise SystemExit(f"modo '{autonomia}' não existe: use guiado, pede ou automatico")
    return a


def sim_nao(v):
    return "sim" if str(v).strip().lower() in ("sim", "s", "1", "true", "on", "ligada", "ligado", "yes") else "nao"


def ler():
    p = dict(PADRAO)
    if PREF.exists():
        try:
            p.update(json.loads(PREF.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            pass
    return p


def gravar(p):
    PREF.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")


def efetivo(projeto=None):
    """Modo valendo agora: o do ESTADO.md do vídeo (se houver) por cima do padrão."""
    p = ler()
    origem = "padrão do kit" if PREF.exists() else "padrão de fábrica (rode /modo para escolher)"
    if projeto:
        est = Path(projeto)
        est = (est if est.is_absolute() else RAIZ / est) / "ESTADO.md"
        if est.exists():
            m = re.search(r"Modo:\s*(\w+)\s*·\s*Economia:\s*(\w+)", est.read_text(encoding="utf-8"))
            if m:
                p["autonomia"], p["economia"] = normalizar(m.group(1)), sim_nao(m.group(2))
                origem = f"definido no {Path(projeto).name}/ESTADO.md"
    return p, origem


def regras(nome):
    """Corpo da seção '## Regras: <nome>' do docs/MODOS.md."""
    if not DOC.exists():
        return ""
    texto = DOC.read_text(encoding="utf-8")
    m = re.search(rf"^## Regras: {re.escape(nome)}\s*\n(.*?)(?=^## |\Z)", texto, flags=re.M | re.S)
    return m.group(1).strip() if m else ""


def resumo(projeto=None, com_regras=True):
    p, origem = efetivo(projeto)
    eco = p["economia"] == "sim"
    linhas = [f"Modo: {AUTONOMIAS[p['autonomia']]} · Economia de limite: {'LIGADA' if eco else 'desligada'}"
              f"{' (plano ' + p['plano'] + ')' if p.get('plano') not in (None, '?') else ''} · {origem}"]
    if com_regras:
        linhas.append(f"Regras do modo {p['autonomia']}:")
        linhas.append(regras(p["autonomia"]))
        linhas.append(f"Regras de {'economia' if eco else 'leitura (completo)'}:")
        linhas.append(regras("economia" if eco else "completo"))
    return "\n".join(l for l in linhas if l)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="modo de trabalho do Claude no kit")
    ap.add_argument("autonomia", nargs="?", help="guiado | pede | automatico")
    ap.add_argument("--economia", help="sim | nao")
    ap.add_argument("--plano", choices=["pro", "max5", "max20", "outro"], help="plano do Claude (ajusta a economia)")
    ap.add_argument("--projeto", help="pasta do vídeo (mostra o modo efetivo dele)")
    ap.add_argument("--curto", action="store_true", help="só a linha do modo, sem as regras")
    a = ap.parse_args()
    if a.autonomia or a.economia or a.plano:
        p = ler()
        if a.autonomia:
            p["autonomia"] = normalizar(a.autonomia)
        if a.plano:
            p["plano"] = a.plano
            if not a.economia:
                p["economia"] = "sim" if a.plano == "pro" else "nao"
        if a.economia:
            p["economia"] = sim_nao(a.economia)
        gravar(p)
        print("gravado em preferencias.json")
    print(resumo(a.projeto, com_regras=not a.curto))


if __name__ == "__main__":
    main()
