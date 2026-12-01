"""Funções comuns da API do ElevenLabs (chave, chamadas, saldo), usadas por eleven_imagem.py e trilha.py.
Chave em .env (raiz do kit) (ELEVENLABS_API_KEY=...).
Uso (dentro do projeto):  python ferramentas/eleven_api.py --saldo
"""
import json, os, sys, urllib.request, urllib.error
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
API = "https://api.elevenlabs.io/v1"


def chave():
    for env in (BASE / ".env", BASE.parent / ".env"):
        if env.exists():
            for linha in env.read_text(encoding="utf-8").splitlines():
                if linha.strip().startswith("ELEVENLABS_API_KEY="):
                    return linha.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get("ELEVENLABS_API_KEY") or sys.exit("sem ELEVENLABS_API_KEY no .env")


def req(metodo, caminho, corpo=None):
    r = urllib.request.Request(API + caminho, method=metodo, headers={"xi-api-key": chave(), "Content-Type": "application/json"},
                               data=json.dumps(corpo).encode() if corpo is not None else None)
    try:
        with urllib.request.urlopen(r, timeout=120) as f:
            return json.loads(f.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"Erro HTTP {e.code} em {caminho}: {e.read().decode(errors='replace')[:1500]}")


def saldo():
    s = req("GET", "/user/subscription")
    return s.get("character_count"), s.get("character_limit"), s.get("tier")


def main():
    usado, limite, plano = saldo()
    print(f"plano {plano}: {usado}/{limite} créditos usados")


if __name__ == "__main__":
    main()
