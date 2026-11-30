"""Configuração central do kit: raiz, .env, marca ativa e contas.

Uso em qualquer script do kit (projeto em <raiz>/<projeto>/ferramentas/x.py):
    import sys; from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from kit.config import env, marca, pronunciar

Ordem da marca: <projeto>/marca/marca.json (copiada na criação do projeto) -> marcas/<MARCA do .env>/marca.json.
"""
import json, os, re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
_ENV = None


def env(chave, padrao=None):
    """Lê uma variável do ambiente ou do .env da raiz do kit (nunca imprime o valor)."""
    global _ENV
    if chave in os.environ and os.environ[chave]:
        return os.environ[chave]
    if _ENV is None:
        _ENV = {}
        f = RAIZ / ".env"
        if f.exists():
            for linha in f.read_text(encoding="utf-8-sig").splitlines():
                linha = linha.strip()
                if linha and not linha.startswith("#") and "=" in linha:
                    k, v = linha.split("=", 1)
                    _ENV[k.strip()] = v.strip().strip('"').strip("'")
    return _ENV.get(chave) or padrao


def exigir(chave, dica=""):
    v = env(chave)
    if not v:
        raise SystemExit(f"falta {chave} no .env da raiz do kit. {dica}".strip())
    return v


def pasta_marca(projeto=None):
    if projeto:
        p = Path(projeto) / "marca"
        if (p / "marca.json").exists():
            return p
    slug = env("MARCA")
    if not slug:
        raise SystemExit("nenhuma marca ativa: rode a skill /nova-marca ou ponha MARCA=<pasta> no .env")
    p = RAIZ / "marcas" / slug
    if not (p / "marca.json").exists():
        raise SystemExit(f"marcas/{slug}/marca.json não existe (rode /nova-marca)")
    return p


def marca(projeto=None):
    """Dicionário da marca + caminhos absolutos dos logos."""
    p = pasta_marca(projeto)
    m = json.loads((p / "marca.json").read_text(encoding="utf-8"))
    m["_pasta"] = str(p)
    for k in ("logo", "logo_branco", "logo_escuro"):
        arq = (m.get("arquivos") or {}).get(k)
        m[f"_{k}"] = str(p / arq) if arq else None
    return m


def produto(projeto=None, id=None):
    """Bloco do produto em marca.json > produtos. Ordem: id pedido -> produto_ativo do projeto -> produto_principal -> o único."""
    m = marca(projeto)
    lista = [p for p in (m.get("produtos") or []) if p.get("id") and not p["id"].startswith("id-do-produto")]
    if not lista:
        return None
    alvo = id or m.get("produto_ativo") or m.get("produto_principal")
    for p in lista:
        if p["id"] == alvo:
            return p
    if len(lista) == 1:
        return lista[0]
    raise SystemExit(f"a marca tem {len(lista)} produtos ({', '.join(p['id'] for p in lista)}): diga qual (--produto ID)")


def pronunciar(texto, projeto=None):
    """Troca a grafia da marca pela grafia falada (marca.json > pronuncia). Toda chamada de voz deve passar por aqui."""
    try:
        regras = marca(projeto).get("pronuncia") or []
    except SystemExit:
        regras = []
    for padrao, falado in regras:
        texto = re.sub(padrao, falado, texto, flags=re.I)
    return texto


def conta_google():
    """Nome da conta (perfil do Chrome em ~/.gemini-lote/perfis/NOME) que tem o Colab Pro / Flow."""
    return exigir("CONTA_GOOGLE", "Ex.: CONTA_GOOGLE=principal (o nome que você usou em gemini.py conta login NOME).")


def email_google():
    return env("EMAIL_GOOGLE")


def modelo_rosto():
    """Modelo do MediaPipe (face_landmarker.task). Baixado pelo doutor.py --instalar."""
    p = Path(env("MEDIAPIPE_FACE", str(RAIZ / "modelos" / "mediapipe" / "face_landmarker.task")))
    if not p.exists():
        raise SystemExit(f"falta {p}: rode  python doutor.py --instalar")
    return str(p)
