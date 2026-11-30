"""Vigia a pasta PÚBLICA do Drive onde o Colab grava os clipes e baixa cada um para saida/cenas/ assim que aparece.
Termina quando todas as cenas i2v do cenas.json (com o take do escolhas.json) estiverem baixadas e válidas.
Uso (dentro de ia3/):  python ferramentas/drive_sync.py [--so C40,C42] [--intervalo 240] [--max-horas 6] [--uma-vez]
A pasta vem de cenas.json "drive_saida" (link de compartilhamento "qualquer pessoa com o link").
"""
import hashlib, json, re, subprocess, sys, time
from pathlib import Path

import gdown
import requests

BASE = Path(__file__).resolve().parent.parent
DEST = BASE / "saida" / "cenas"


def arg(nome, padrao):
    return type(padrao)(sys.argv[sys.argv.index(nome) + 1]) if nome in sys.argv else padrao


def listar(pasta_id):
    h = requests.get(f"https://drive.google.com/embeddedfolderview?id={pasta_id}", timeout=60).text
    return dict((nome, fid) for fid, nome in re.findall(r'id="entry-([\w-]+)".*?flip-entry-title">([^<]+)<', h, re.S))


def valido(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip()) > 0.5
    except ValueError:
        return False


def main():
    pj = json.loads((BASE / "cenas.json").read_text(encoding="utf-8"))
    pasta_id = re.search(r"folders/([\w-]+)", pj["drive_saida"]).group(1)
    esc = json.loads((BASE / "escolhas.json").read_text(encoding="utf-8"))
    so = set(arg("--so", "").split(",")) - {""}
    alvo = [f"{c['id']}_t{esc.get(c['id'], 1)}.mp4" for c in pj["cenas"]
            if (c["tipo"] == "i2v" or c.get("anima")) and (not so or c["id"] in so)]
    DEST.mkdir(parents=True, exist_ok=True)
    intervalo, fim = arg("--intervalo", 240), time.time() + arg("--max-horas", 6.0) * 3600
    while True:
        try:
            lista = listar(pasta_id)
        except Exception as e:                      # rede caiu: tenta na próxima rodada
            print("erro ao listar:", e, flush=True); lista = {}
        novos = 0
        for nome in alvo:
            p = DEST / nome
            if p.exists() and valido(p):
                continue
            if nome in lista:
                try:
                    gdown.download(id=lista[nome], output=str(p), quiet=True)
                except Exception as e:
                    print(f"  {nome}: falhou ({e}); tento de novo depois", flush=True)
                if p.exists() and not valido(p):        # ainda subindo para o Drive: apaga e tenta depois
                    p.unlink()
                antiga = DEST / "_substituidas" / f"{p.stem}_v1.mp4"   # versão que estamos refazendo: espera a nova
                if p.exists() and antiga.exists() and hashlib.md5(p.read_bytes()).digest() == hashlib.md5(antiga.read_bytes()).digest():
                    p.unlink()
                if p.exists():
                    novos += 1
        tem = sum((DEST / n).exists() for n in alvo)
        print(time.strftime("%H:%M"), f"no Drive: {len(lista)} arquivos | baixados: {tem}/{len(alvo)} (+{novos})", flush=True)
        if tem == len(alvo):
            print("COMPLETO"); return
        if "--uma-vez" in sys.argv or time.time() > fim:
            print("parou antes de completar; faltam:", [n for n in alvo if not (DEST / n).exists()]); return
        time.sleep(intervalo)


if __name__ == "__main__":
    main()
