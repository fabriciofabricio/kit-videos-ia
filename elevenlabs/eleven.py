"""Gera a narração e os efeitos sonoros pela API do ElevenLabs e coloca os arquivos onde o pipeline usa.

Uso (da raiz do repositório):
  python elevenlabs/eleven.py testar
      confere a API key, os créditos e as 3 vozes do config.json
  python elevenlabs/eleven.py amostras [--refazer]
      gera elevenlabs/amostras/<voz>.mp3 com o texto_amostra do config.json (só as que mudaram)
  python elevenlabs/eleven.py narracao <projeto> --voz grave|media|feminina [--variante <v>] [--texto <arquivo>] [--refazer]
      lê <projeto>/NARRACAO.txt e grava <projeto>/comum/audio/voz_eleven.mp3
      (com --variante: <projeto>/variantes/<v>/audio/voz_eleven.mp3)
      o fazer.py do projeto percebe o mp3 novo e refaz voz, tempos e legendas sozinho
  python elevenlabs/eleven.py pronuncia [--voz media] [--refazer]
      gera elevenlabs/amostras/pronuncia/<grafia>.mp3: a marca falada em cada grafia de teste (para o usuário escolher)
      e atual.mp3 com a regra em uso. A regra (marcas/<marca>/marca.json > pronuncia) é aplicada SOZINHA em toda narração:
      escreva o nome da marca normalmente; a API recebe a grafia falada. Grafias de teste: marca.json > pronuncia_testes.
  python elevenlabs/eleven.py efeitos <projeto> [nome ...] [--refazer]
      gera os efeitos que faltam em sfx-biblioteca/ e copia para <projeto>/comum/audio/sfx/
      sem nomes: usa os do sfx do comum/config.js e os do EFEITOS.txt do projeto

Configuração:
  elevenlabs/config.json  modelo, voice_id e ajustes de cada voz, prompts padrão dos efeitos
  .env (raiz do kit)      ELEVENLABS_API_KEY=...  (ou a variável de ambiente de mesmo nome)
  <projeto>/EFEITOS.txt   opcional, um efeito por linha:  nome | duração em s | prompt em inglês
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

import requests

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
BIBLIOTECA = RAIZ / "sfx-biblioteca"
API = "https://api.elevenlabs.io"
CONF = json.loads((AQUI / "config.json").read_text(encoding="utf-8"))
sys.path.insert(0, str(RAIZ))
from kit.config import env as _env, marca as _marca, pronunciar as _pronunciar  # noqa: E402


def erro(msg):
    raise SystemExit(f"ERRO: {msg}")


def chave():
    k = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not k:
        k = (_env("ELEVENLABS_API_KEY") or "").strip()
    env = AQUI / ".env"
    if not k and env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            if linha.strip().startswith("ELEVENLABS_API_KEY="):
                k = linha.split("=", 1)[1].strip().strip('"').strip("'")
    if not k:
        erro("falta a API key. Coloque ELEVENLABS_API_KEY=... em elevenlabs/.env (veja .env.example).")
    return k


def chama(metodo, caminho, **kw):
    """Chamada à API com 3 tentativas em 429/5xx. Devolve a resposta (bytes em .content)."""
    for tentativa in range(3):
        r = requests.request(metodo, API + caminho, headers={"xi-api-key": chave()}, timeout=180, **kw)
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(3 * (tentativa + 1))
            continue
        break
    if r.status_code == 401:
        erro("API key inválida ou sem permissão para esta ação (401). " + r.text[:300])
    if r.status_code == 402 or (not r.ok and "quota" in r.text.lower()):
        erro("sem créditos no ElevenLabs para esta geração. " + r.text[:300])
    if not r.ok:
        erro(f"{metodo} {caminho} -> {r.status_code}: {r.text[:500]}")
    return r


def voz(nome):
    vozes = CONF["vozes"]
    if nome not in vozes:
        erro(f"voz '{nome}' não existe. Use uma de: {', '.join(vozes)}")
    v = vozes[nome]
    if not v.get("voice_id"):
        erro(f"a voz '{nome}' ainda não tem voice_id em elevenlabs/config.json")
    return v


def garante_voz(nome):
    """Confere se a voz está na conta. Se ela só existe na biblioteca pública, adiciona à conta.
    Devolve o nome da voz no ElevenLabs."""
    v = voz(nome)
    vid = v["voice_id"]
    r = requests.get(f"{API}/v1/voices/{vid}", headers={"xi-api-key": chave()}, timeout=60)
    if r.ok:
        return r.json().get("name")
    if "voice_not_found" not in r.text:
        erro(f"voz {nome} ({vid}) -> {r.status_code}: {r.text[:300]}")
    achadas = chama("GET", "/v1/shared-voices", params={"search": vid, "page_size": 10}).json().get("voices", [])
    publica = next((x for x in achadas if x.get("voice_id") == vid), None)
    if not publica:
        erro(f"a voz {nome} ({vid}) não está na conta nem na biblioteca pública do ElevenLabs. Confira o ID.")
    print(f"  {nome}: adicionando '{publica['name']}' da biblioteca pública à conta...")
    novo = chama("POST", f"/v1/voices/add/{publica['public_owner_id']}/{vid}",
                 json={"new_name": publica["name"]}).json().get("voice_id", vid)
    if novo != vid:
        # a conta deu outro ID para a cópia: grava no config.json para as próximas vezes
        arq = AQUI / "config.json"
        arq.write_text(arq.read_text(encoding="utf-8").replace(vid, novo), encoding="utf-8")
        v["voice_id"] = novo
        print(f"  {nome}: voice_id na conta é {novo} (config.json atualizado)")
    return publica["name"]


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def pronunciar(texto):
    """Troca a grafia da marca pela grafia falada (marcas/<marca>/marca.json > pronuncia). Vale para toda narração."""
    return _pronunciar(texto)


def sha1(texto):
    return hashlib.sha1(texto.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------- testar
def testar():
    r = chama("GET", "/v1/user/subscription")
    s = r.json()
    usado, limite = s.get("character_count", 0), s.get("character_limit", 0)
    print(f"API key ok. Plano {s.get('tier', '?')}: {usado}/{limite} créditos usados ({limite - usado} livres)")
    for nome, v in CONF["vozes"].items():
        if not v.get("voice_id"):
            print(f"  [FALTA] {nome}: sem voice_id no config.json")
            continue
        try:
            print(f"  [OK] {nome}: {garante_voz(nome)} ({v['voice_id']})")
        except SystemExit as e:
            print(f"  [ERRO] {nome}: {e}")


# ---------------------------------------------------------------- narração
def narracao(projeto, nome_voz, variante=None, texto_arq=None, refazer=False):
    projeto = Path(projeto).resolve()
    arq = Path(texto_arq).resolve() if texto_arq else projeto / "NARRACAO.txt"
    if not arq.exists():
        erro(f"não achei o texto da narração: {arq}")
    linhas = [l.rstrip() for l in arq.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#")]
    texto = "\n".join(linhas).strip()
    texto = re.sub(r"\n{2,}", "\n\n", texto)
    if not texto:
        erro(f"{arq} está vazio")
    falado = pronunciar(texto)
    if falado != texto:
        print("pronúncia da marca aplicada (marca.json > pronuncia)")
    texto = falado

    pasta = (projeto / "variantes" / variante / "audio") if variante else (projeto / "comum" / "audio")
    pasta.mkdir(parents=True, exist_ok=True)
    mp3, meta_arq = pasta / "voz_eleven.mp3", pasta / "voz_eleven.json"

    meta_velha = json.loads(meta_arq.read_text(encoding="utf-8")) if meta_arq.exists() else {}
    if not nome_voz:
        nome_voz = meta_velha.get("voz") or erro("diga a voz com --voz grave|media|feminina")
    v = voz(nome_voz)
    pedido = {"voz": nome_voz, "voice_id": v["voice_id"], "modelo": CONF["modelo_voz"],
              "ajustes": v["ajustes"], "texto_sha1": sha1(texto)}
    if mp3.exists() and not refazer and all(meta_velha.get(k) == pedido[k] for k in pedido):
        print(f"narração já está em dia ({mp3}). Use --refazer para gerar outro take.")
        return

    garante_voz(nome_voz)
    pedido["voice_id"] = v["voice_id"]
    print(f"gerando narração: voz {nome_voz} ({v['nome']}), {len(texto)} caracteres...")
    ajustes = dict(v["ajustes"])
    corpo = {"text": texto, "model_id": CONF["modelo_voz"], "voice_settings": ajustes}
    r = chama("POST", f"/v1/text-to-speech/{v['voice_id']}", params={"output_format": CONF["formato"]}, json=corpo)
    if mp3.exists():
        shutil.copy2(mp3, pasta / "voz_eleven_anterior.mp3")
    mp3.write_bytes(r.content)
    pedido.update(caracteres=len(texto), texto=str(arq), gerado_em=datetime.now().isoformat(timespec="seconds"))
    meta_arq.write_text(json.dumps(pedido, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"ok: {mp3}")
    print("próximo passo: python ferramentas/fazer.py <variante> fotos  (refaz voz, tempos e legendas)")


# ---------------------------------------------------------------- pronúncia da marca
def pronuncia(nome_voz="media", refazer=False):
    """Amostras da marca em cada grafia de teste + a regra atual, para o usuário ouvir e aprovar."""
    pr = CONF["pronuncia"]
    pasta = AQUI / "amostras" / "pronuncia"
    pasta.mkdir(parents=True, exist_ok=True)
    v = voz(nome_voz)
    garante_voz(nome_voz)
    m = _marca()
    casos = dict(m.get("pronuncia_testes") or {})
    casos["atual"] = pronunciar(m["nome"])
    for nome, grafia in casos.items():
        mp3 = pasta / f"{nome}_{nome_voz}.mp3"
        if mp3.exists() and not refazer:
            print(f"  {mp3.name}: já existe")
            continue
        texto = pr["teste_frase"].replace("{X}", grafia)
        r = chama("POST", f"/v1/text-to-speech/{v['voice_id']}", params={"output_format": CONF["formato"]},
                  json={"text": texto, "model_id": CONF["modelo_voz"], "voice_settings": v["ajustes"]})
        mp3.write_bytes(r.content)
        print(f"  {mp3.name}: \"{texto}\"")
    print(f"ok: {pasta}")


# ---------------------------------------------------------------- amostras
def amostras(refazer=False):
    """Uma amostra de cada voz em elevenlabs/amostras/<voz>.mp3, para ouvir antes de escolher."""
    pasta = AQUI / "amostras"
    pasta.mkdir(exist_ok=True)
    texto = CONF["texto_amostra"]
    for nome, v in CONF["vozes"].items():
        mp3, meta = pasta / f"{nome}.mp3", pasta / f"{nome}.json"
        pedido = {"voice_id": v.get("voice_id"), "ajustes": v.get("ajustes"), "texto_sha1": sha1(texto)}
        velho = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
        if mp3.exists() and not refazer and all(velho.get(k) == pedido[k] for k in pedido):
            print(f"  {nome}: amostra já está em dia")
            continue
        garante_voz(nome)
        pedido["voice_id"] = v["voice_id"]
        print(f"  {nome}: gerando amostra ({v['nome']})...")
        r = chama("POST", f"/v1/text-to-speech/{v['voice_id']}", params={"output_format": CONF["formato"]},
                  json={"text": texto, "model_id": CONF["modelo_voz"], "voice_settings": v["ajustes"]})
        mp3.write_bytes(r.content)
        meta.write_text(json.dumps(pedido, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"ok: amostras em {pasta}")


# ---------------------------------------------------------------- efeitos
def prompts_do_projeto(projeto):
    """EFEITOS.txt: nome | duração | prompt  (linhas com # são comentário)."""
    p, out = projeto / "EFEITOS.txt", {}
    if p.exists():
        for linha in p.read_text(encoding="utf-8").splitlines():
            if not linha.strip() or linha.lstrip().startswith("#"):
                continue
            partes = [x.strip() for x in linha.split("|")]
            if len(partes) != 3:
                erro(f"linha inválida no EFEITOS.txt (use nome | duração | prompt): {linha}")
            out[partes[0]] = {"duracao": float(partes[1].replace(",", ".")), "prompt": partes[2]}
    return out


def nomes_do_config(projeto):
    cfg = projeto / "comum" / "config.js"
    if not cfg.exists():
        return []
    js = ("global.window = global;"
          f"require({json.dumps(str(cfg))});"
          "const c = window.CFG || (typeof variante === 'function' ? variante({}) : {});"
          "process.stdout.write(JSON.stringify((c.sfx || []).map(s => s[0])));")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        erro("não consegui ler o sfx do comum/config.js:\n" + r.stderr[:500])
    return sorted(set(json.loads(r.stdout)))


def gera_efeito(nome, info, destino):
    alvo = float(info["duracao"])
    dur_api = min(max(alvo, 0.5), 22.0)   # a API aceita de 0,5 a 22 s
    print(f"  gerando {nome} ({alvo:.2f} s): {info['prompt']}")
    r = chama("POST", "/v1/sound-generation", params={"output_format": CONF["formato"]},
              json={"text": info["prompt"], "duration_seconds": dur_api,
                    "prompt_influence": CONF.get("influencia_prompt_efeitos", 0.4)})
    with tempfile.TemporaryDirectory() as tmp:
        bruto = Path(tmp) / "bruto.mp3"
        bruto.write_bytes(r.content)
        fade = min(0.08, alvo / 4)
        filtro = (f"silenceremove=start_periods=1:start_threshold=-50dB,atrim=0:{alvo},"
                  f"afade=t=out:st={max(alvo - fade, 0):.3f}:d={fade:.3f}")
        ffmpeg("-i", bruto, "-af", filtro, "-ac", 1, "-ar", 44100, "-sample_fmt", "s16", destino)


def efeitos(projeto, nomes, refazer=False):
    projeto = Path(projeto).resolve()
    BIBLIOTECA.mkdir(exist_ok=True)
    sfx = projeto / "comum" / "audio" / "sfx"
    sfx.mkdir(parents=True, exist_ok=True)
    proj = prompts_do_projeto(projeto)
    nomes = nomes or sorted(set(nomes_do_config(projeto)) | set(proj))
    if not nomes:
        erro("nenhum efeito pedido: passe os nomes, ou preencha o sfx do comum/config.js ou o EFEITOS.txt")

    sem_prompt = []
    for nome in nomes:
        lib = BIBLIOTECA / f"{nome}.wav"
        info = proj.get(nome) or CONF["efeitos"].get(nome)
        if refazer or not lib.exists():
            if info:
                gera_efeito(nome, info, lib)
            elif (sfx / f"{nome}.wav").exists():
                print(f"  {nome}: já está no projeto (efeito próprio do original), mantido")
                continue
            else:
                sem_prompt.append(nome)
                continue
        else:
            print(f"  {nome}: já está na biblioteca")
        shutil.copy2(lib, sfx / f"{nome}.wav")
    if sem_prompt:
        erro(f"sem prompt para: {', '.join(sem_prompt)}. Adicione no EFEITOS.txt (nome | duração | prompt).")
    print(f"ok: efeitos em {sfx}")


# ---------------------------------------------------------------- linha de comando
def opcao(args, nome, tem_valor=True):
    if nome not in args:
        return None
    i = args.index(nome)
    if not tem_valor:
        args.pop(i)
        return True
    if i + 1 >= len(args):
        erro(f"{nome} precisa de um valor")
    args.pop(i)
    return args.pop(i)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)
    cmd = a.pop(0)
    refazer = bool(opcao(a, "--refazer", False))
    if cmd == "testar":
        testar()
    elif cmd == "amostras":
        amostras(refazer)
    elif cmd == "narracao":
        v, var, txt = opcao(a, "--voz"), opcao(a, "--variante"), opcao(a, "--texto")
        if len(a) != 1:
            erro("uso: narracao <projeto> --voz grave|media|feminina")
        narracao(a[0], v, var, txt, refazer)
    elif cmd == "pronuncia":
        pronuncia(opcao(a, "--voz") or "media", refazer)
    elif cmd == "efeitos":
        if not a:
            erro("uso: efeitos <projeto> [nome ...]")
        efeitos(a[0], a[1:], refazer)
    else:
        erro(f"comando desconhecido: {cmd}. Use testar, amostras, narracao ou efeitos.")
