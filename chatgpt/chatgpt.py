"""ChatGPT / Sora pela conta (sem API key), com perfil próprio do Chrome por conta.

Uso (na raiz do projeto):
  python chatgpt/chatgpt.py conta login NOME   abre o Chrome com um perfil só dessa conta; você entra no ChatGPT
                                               (e no Sora) uma vez e fecha a janela. O login fica salvo no perfil.
  python chatgpt/chatgpt.py conta importar NOME cookies.json
                                               alternativa sem logar de novo: importa os cookies do chatgpt.com
                                               exportados do seu Chrome normal pela extensão Cookie-Editor (JSON).
                                               O arquivo é apagado depois de importar.
  python chatgpt/chatgpt.py contas             por conta: quanto sobra de cada limite (imagens etc.), quando volta,
                                               quanto já foi gasto na janela atual e quanto o lote fez em 24 h / 7 dias.
                                               --rapido = última leitura, sem consultar. Não gasta cota.
  python chatgpt/chatgpt.py conta off|on|rm NOME

Dados (SEGREDO, não compartilhe): %USERPROFILE%\\.chatgpt-lote\\ (ou a pasta da variável CHATGPT_LOTE_DADOS)
  contas.json e perfis/NOME/ (o perfil do Chrome logado dá acesso total à conta).
  limites.json (leituras dos limites ao longo do tempo) e historico.csv (uma linha por imagem/vídeo gerado).

Geração de imagem/vídeo em lote: ainda não existe; é montada depois do 1º login (precisa do site logado para testar).
"""
import argparse
import asyncio
import csv
import datetime as dt
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

DADOS = Path(os.environ.get("CHATGPT_LOTE_DADOS") or Path.home() / ".chatgpt-lote")
ARQ_CONTAS = DADOS / "contas.json"
PERFIS = DADOS / "perfis"
SESSAO = "__Secure-next-auth.session-token"   # pode vir dividido em .0 / .1


def ler(path, padrao):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return padrao


def gravar(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")       # nome único: dois processos podem gravar ao mesmo tempo
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def contas_cfg():
    return ler(ARQ_CONTAS, {"contas": []})


def chrome_exe():
    for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        if base:
            p = Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"
            if p.exists():
                return str(p)
    for nome in ("chrome", "google-chrome", "chromium"):
        if shutil.which(nome):
            return shutil.which(nome)
    sys.exit("Chrome não encontrado.")


def porta_livre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# ---------------------------------------------------------------- Chrome COMPARTILHADO entre processos (26/11/2026)
# O Chrome só aceita UMA janela por perfil (--user-data-dir). Antes, um 2º lote no mesmo perfil falhava ("o Chrome fechou
# na hora"), e uma tentativa de "limpar" a janela que sobrou derrubou o lote de outro processo. Agora:
#  - quem chega primeiro abre o Chrome; quem chega depois se CONECTA a ele (mesma porta de depuração) e abre as PRÓPRIAS abas;
#  - cada processo se registra em DADOS/uso/<perfil>.json; o Chrome só é fechado pelo ÚLTIMO cliente vivo;
#  - cliente que morreu sem avisar é descartado pelo PID; a trava de digitação (lote) vale entre processos.
USO = DADOS / "uso"


def pid_vivo(pid):
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)            # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        cod = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(cod))
        k.CloseHandle(h)
        return bool(ok) and cod.value == 259             # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


class TravaArquivo:
    """Trava entre processos (msvcrt/fcntl num arquivo). O sistema solta sozinha se o processo morrer."""
    def __init__(self, path):
        self.path = Path(path)
        self.fh = None

    def tentar(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fh = open(self.path, "a+b")
        try:
            if os.name == "nt":
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            return False
        self.fh = fh
        return True

    def soltar(self):
        if self.fh:
            try:
                if os.name == "nt":
                    import msvcrt
                    self.fh.seek(0)
                    msvcrt.locking(self.fh.fileno(), msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
            self.fh.close()
            self.fh = None

    def __enter__(self):                                   # síncrono (registro: segura por milissegundos)
        while not self.tentar():
            time.sleep(0.2)
        return self

    def __exit__(self, *a):
        self.soltar()

    async def __aenter__(self):                            # assíncrono (digitação do lote: não trava as outras abas)
        while not self.tentar():
            await asyncio.sleep(0.5)
        return self

    async def __aexit__(self, *a):
        self.soltar()


def _reg_arq(perfil):
    return USO / f"{Path(perfil).name}.json"


def _porta_viva(porta):
    import urllib.request
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{porta}/json/version", timeout=3).read()
        return True
    except Exception:
        return False


def _porta_do_perfil(perfil):
    """O Chrome grava a porta de depuração em <perfil>/DevToolsActivePort (1ª linha)."""
    try:
        return int((Path(perfil) / "DevToolsActivePort").read_text().splitlines()[0])
    except Exception:
        return None


def _porta_externa(perfil):
    """Chrome deste perfil aberto por um programa que NÃO usa este registro (ex.: script de outra sessão do Claude, 26/11):
    lê a porta de depuração da linha de comando do processo principal. Só leitura; nunca fecha nada."""
    if os.name != "nt":
        return None
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='chrome.exe'\" | Where-Object { $_.CommandLine -match "
          "'--remote-debugging-port=' -and $_.CommandLine -notmatch '--type=' } | ForEach-Object { $_.CommandLine }")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=60).stdout
    except Exception:
        return None
    import re
    alvo = str(Path(perfil)).lower().rstrip("\\")
    for l in out.splitlines():
        m = re.search(r"--user-data-dir=\"?([^\"]+?)\"?\s+--", l)
        n = re.search(r"--remote-debugging-port=(\d+)", l)
        if m and n and m.group(1).lower().rstrip("\\") == alvo:
            return int(n.group(1))
    return None


def _entrar(perfil, visivel, exclusivo):
    """Dentro da trava do registro: devolve ("conectar", porta) se já há um Chrome vivo deste perfil que serve,
    ("abrir", None) se é preciso abrir um, ou ("esperar", motivo)."""
    reg = ler(_reg_arq(perfil), {})
    clientes = {p: t for p, t in reg.get("clientes", {}).items() if pid_vivo(p)}
    porta = reg.get("porta") or _porta_do_perfil(perfil)
    vivo = bool(porta) and _porta_viva(porta)
    if not vivo:
        externa = _porta_externa(perfil)
        if externa and _porta_viva(externa):
            if exclusivo:
                return "esperar", "outro programa está usando este perfil"
            # programa de fora (não usa este registro; no teste de 26/11 abria e fechava o Chrome a cada imagem): NÃO
            # pegamos carona nele. Usamos um perfil GÊMEO (outro Chrome, mesma conta), semeado com os cookies dele.
            (USO / f"{Path(perfil).name}.externo").write_text(dt.datetime.now().isoformat(timespec="seconds"))
            return "gemeo", externa
        # um programa de fora usou este perfil há pouco (ele reabre o Chrome a toda hora): não tomamos o perfil dele
        marca, gemeo_ok = USO / f"{Path(perfil).name}.externo", USO / f"{Path(perfil).name}@2.logado"
        if "@" not in Path(perfil).name and not exclusivo and marca.exists() and gemeo_ok.exists()                 and time.time() - marca.stat().st_mtime < 2 * 3600:
            return "gemeo", None
        return "abrir", None
    if exclusivo:
        return "esperar", "outro processo está usando este perfil"
    if visivel and reg.get("visivel") is False and clientes:
        return "esperar", "há um Chrome invisível (contas/consulta) aberto neste perfil"
    return "conectar", porta


def _registrar(perfil, **campos):
    arq = _reg_arq(perfil)
    reg = ler(arq, {})
    reg["clientes"] = {p: t for p, t in reg.get("clientes", {}).items() if pid_vivo(p)}
    reg["clientes"][str(os.getpid())] = dt.datetime.now().isoformat(timespec="seconds")
    reg.update(campos)
    gravar(arq, reg)


def _sair(perfil):
    """Tira este processo do registro. Devolve True se ele era o último cliente vivo (então fecha o Chrome)."""
    arq = _reg_arq(perfil)
    reg = ler(arq, {})
    clientes = {p: t for p, t in reg.get("clientes", {}).items() if pid_vivo(p) and p != str(os.getpid())}
    if clientes:
        reg["clientes"] = clientes
        gravar(arq, reg)
        return False
    try:
        arq.unlink()
    except FileNotFoundError:
        pass
    return reg.get("dono") != "externo"                  # Chrome de outro programa: nunca fechamos (é dele)


class _ChromeVivo:
    """Substitui o Popen para quem se conectou a um Chrome aberto por outro processo: poll() = None enquanto conectado."""
    def __init__(self, br):
        self.br = br

    def poll(self):
        return None if self.br.is_connected() else 0


COOKIE_OK = ("name", "value", "domain", "path", "expires", "httpOnly", "secure", "sameSite")


async def _cookies_de(porta):
    """Lê (só leitura) os cookies da conta num Chrome de outro programa, sem abrir aba e sem fechar nada."""
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp(f"http://127.0.0.1:{porta}")
        cks = await b.contexts[0].cookies()
    return [{k: v for k, v in c.items() if k in COOKIE_OK} for c in cks
            if any(d in c.get("domain", "") for d in ("chatgpt.com", "openai.com"))]


async def com_chrome(perfil, urls, visivel, acao, extra=(), exclusivo=False, _semente=None):
    """Roda acao(br, ctx, proc) num Chrome com o perfil: conecta ao que já estiver aberto por OUTRO PROCESSO NOSSO ou abre um.
    Perfil ocupado por um programa de fora -> perfil gêmeo NOME@2 (@3, @4), semeado com os cookies desse programa.
    exclusivo=True (login): espera ninguém mais usar o perfil. No fim, só o último cliente fecha o Chrome."""
    from playwright.async_api import async_playwright
    perfil = Path(perfil)
    trava = TravaArquivo(USO / f"{perfil.name}.lock")
    t_espera = time.time()
    while True:
        with trava:
            modo, info = _entrar(perfil, visivel, exclusivo)
            if modo == "gemeo":
                break
            if modo == "abrir":
                porta = porta_livre()
                args = [chrome_exe(), f"--user-data-dir={perfil}", f"--remote-debugging-port={porta}", "--no-first-run",
                        "--no-default-browser-check", *extra]
                if not visivel:
                    args += ["--headless=new", "--window-size=1280,900"]
                proc = subprocess.Popen(args + urls, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                _registrar(perfil, porta=porta, chrome_pid=proc.pid, visivel=visivel)
                break
            if modo == "conectar":
                porta, proc = info, None
                _registrar(perfil)
                print(f"(Chrome deste perfil já aberto por outro processo: conectando na porta {porta}, com abas próprias)",
                      flush=True)
                break
        if time.time() - t_espera > 600:
            raise RuntimeError(f"esperei 10 min e o perfil continua ocupado: {info}")
        if int(time.time() - t_espera) % 60 < 3:
            print(f"(aguardando: {info})", flush=True)
        await asyncio.sleep(3)
    if modo == "gemeo":
        base, _, num = perfil.name.partition("@")
        n = int(num or 1) + 1
        if n > 4:
            raise RuntimeError("os perfis gêmeos @2..@4 estão todos ocupados por outros programas")
        gemeo = perfil.with_name(f"{base}@{n}")
        print(f"(o perfil {perfil.name} está aberto por outro programa: uso o gêmeo {gemeo.name}, num Chrome separado)", flush=True)
        return await com_chrome(gemeo, urls, visivel, acao, extra, exclusivo, _semente=_semente or info)
    try:
        async with async_playwright() as pw:
            br = None
            for _ in range(80):
                try:
                    br = await pw.chromium.connect_over_cdp(f"http://127.0.0.1:{porta}")
                    break
                except Exception:
                    if proc is not None and proc.poll() is not None:
                        raise RuntimeError("o Chrome fechou na hora (perfil travado por um Chrome que não é do lote? "
                                           "feche a janela desse perfil e rode de novo).")
                    await asyncio.sleep(0.5)
            if br is None:
                raise RuntimeError("não consegui falar com o Chrome")
            if _semente and not sessao_de(await br.contexts[0].cookies()):   # gêmeo ainda sem login: copia a sessão
                origem, cks, erro = perfil.with_name(perfil.name.partition("@")[0]), None, ""
                for _ in range(20):          # o programa de fora reabre o Chrome em outra porta: procura de novo
                    try:
                        cks = await _cookies_de(_semente)
                        break
                    except Exception as e:
                        erro = str(e)[:150]
                        await asyncio.sleep(3)
                        _semente = _porta_externa(origem) or _semente
                if not cks or not sessao_de(cks):
                    raise RuntimeError(f"não consegui copiar o login para {perfil.name} ({erro or 'sem sessão'}); "
                                       f"alternativa: python chatgpt/chatgpt.py conta login {perfil.name}")
                await br.contexts[0].add_cookies(cks)
                print(f"(login copiado para {perfil.name}: {len(cks)} cookies; fica salvo nesse perfil)", flush=True)
            if "@" in perfil.name and sessao_de(await br.contexts[0].cookies()):
                (USO / f"{perfil.name}.logado").write_text(dt.datetime.now().isoformat(timespec="seconds"))
            r = await acao(br, br.contexts[0], proc or _ChromeVivo(br))
            with trava:
                ultimo = _sair(perfil)
            if ultimo and br.is_connected():
                try:
                    cdp = await br.new_browser_cdp_session()
                    await cdp.send("Browser.close")
                except Exception:
                    pass
            elif not ultimo:
                print("(este Chrome é de outro processo ou ainda está em uso: deixei aberto)", flush=True)
            return r
    finally:
        with trava:
            reg = ler(_reg_arq(perfil), {})
            if str(os.getpid()) in reg.get("clientes", {}):   # saiu por erro: tira o registro (não fecha o Chrome dos outros)
                _sair(perfil)
        if proc is not None:
            try:
                proc.wait(15)
            except subprocess.TimeoutExpired:
                if not ler(_reg_arq(perfil), {}).get("clientes"):   # ninguém mais usa: pode fechar
                    proc.kill()


def sessao_de(cookies):
    """Devolve a validade (datetime) do token de sessão do ChatGPT, ou None se não estiver logado."""
    exp = [c.get("expires", -1) for c in cookies
           if c["name"].startswith(SESSAO) and "chatgpt.com" in c["domain"] and c.get("value")]
    if not exp:
        return None
    e = min(exp)
    return dt.datetime.fromtimestamp(e) if e and e > 0 else dt.datetime.max


async def ler_sessao(perfil):
    async def acao(br, ctx, proc):
        return sessao_de(await ctx.cookies())
    return await com_chrome(perfil, ["about:blank"], False, acao)


async def login(perfil):
    async def acao(br, ctx, proc):
        print("Na janela do Chrome que abriu:\n"
              "  1. Entre na sua conta do ChatGPT (aba 1) e espere o chat carregar.\n"
              "  2. Na aba do Sora (aba 2), entre também com a mesma conta e passe pelas telas iniciais.\n"
              "  3. Feche a janela do Chrome. NÃO clique em 'Sair' / 'Log out'.", flush=True)
        ultimo = None
        while proc.poll() is None:           # espera você fechar a janela
            try:
                ultimo = sessao_de(await ctx.cookies()) or ultimo
            except Exception:
                break
            await asyncio.sleep(2)
        return ultimo
    await com_chrome(perfil, ["https://chatgpt.com/", "https://sora.chatgpt.com/"], True, acao, exclusivo=True)
    return await ler_sessao(perfil)          # confere de novo, sem janela, depois de fechar


SAMESITE = {"no_restriction": "None", "none": "None", "lax": "Lax", "strict": "Strict"}


def cookies_exportados(arq):
    """Lê o JSON exportado pela extensão Cookie-Editor (ou EditThisCookie) e converte para o Playwright."""
    bruto = json.loads(Path(arq).read_text(encoding="utf-8-sig"))
    saida = []
    for c in bruto.get("cookies", bruto) if isinstance(bruto, dict) else bruto:
        dom = c.get("domain", "")
        if not any(d in dom for d in ("chatgpt.com", "openai.com")):
            continue
        k = {"name": c["name"], "value": c["value"], "secure": bool(c.get("secure", True)),
             "httpOnly": bool(c.get("httpOnly", False))}
        ss = SAMESITE.get(str(c.get("sameSite") or "").lower())
        if ss:
            k["sameSite"] = ss
        exp = c.get("expirationDate") or c.get("expires")
        if exp and not c.get("session"):
            k["expires"] = float(exp)
        if c["name"].startswith("__Host-") or c.get("hostOnly"):
            k["url"] = f"https://{dom.lstrip('.')}{c.get('path', '/') if not c['name'].startswith('__Host-') else '/'}"
        else:
            k["domain"], k["path"] = dom, c.get("path", "/")
        saida.append(k)
    return saida


async def importar(perfil, cookies):
    async def acao(br, ctx, proc):
        await ctx.add_cookies(cookies)
        await asyncio.sleep(2)                # deixa o Chrome gravar no disco
        return sessao_de(await ctx.cookies())
    await com_chrome(perfil, ["about:blank"], False, acao)
    return await ler_sessao(perfil)


def cmd_conta(args):
    cfg = contas_cfg()
    c = next((x for x in cfg["contas"] if x["nome"] == args.nome), None)
    if args.acao in ("login", "importar"):
        perfil = PERFIS / args.nome
        perfil.mkdir(parents=True, exist_ok=True)
        if args.acao == "importar":
            if not args.arquivo:
                sys.exit("Falta o arquivo: conta importar NOME caminho\\cookies.json")
            cks = cookies_exportados(args.arquivo)
            if not any(k["name"].startswith(SESSAO) for k in cks):
                sys.exit("O arquivo não tem o login do ChatGPT (exporte os cookies com o chatgpt.com aberto e logado).")
            validade = asyncio.run(importar(perfil, cks))
            if validade:
                os.remove(args.arquivo)       # o arquivo é a chave da conta: não deixa solto por aí
                print("Cookies importados; o arquivo exportado foi apagado.")
        else:
            print(f"Abrindo o Chrome com o perfil próprio da conta '{args.nome}' ({perfil}).", flush=True)
            validade = asyncio.run(login(perfil))
        if not validade:
            sys.exit("Não achei o login do ChatGPT nesse perfil. Rode de novo e espere o chat carregar antes de fechar.")
        if c is None:
            c = {"nome": args.nome, "ativa": True}
            cfg["contas"].append(c)
        c["perfil"] = str(perfil)
        c["login_em"] = dt.datetime.now().isoformat(timespec="seconds")
        c["sessao_ate"] = validade.isoformat(timespec="seconds") if validade != dt.datetime.max else ""
        gravar(ARQ_CONTAS, cfg)
        print(f"OK: conta '{args.nome}' salva. Login válido até {c['sessao_ate'] or '(sem data)'}.")
        return
    if c is None:
        sys.exit(f"Conta '{args.nome}' não existe.")
    if args.acao in ("on", "off"):
        c["ativa"] = args.acao == "on"
    elif args.acao == "rm":
        cfg["contas"].remove(c)
        print(f"Removida do cadastro. O perfil continua em {c.get('perfil')} (apague à mão se quiser).")
    gravar(ARQ_CONTAS, cfg)
    print("OK")


# ---------- limites e gasto ----------
ARQ_LIMITES = DADOS / "limites.json"      # última leitura de cada conta + série de leituras (para ver o gasto)
ARQ_HIST = DADOS / "historico.csv"        # uma linha por ação (o lote grava aqui)
NOMES = {"image_gen": "imagens", "deep_research": "deep research", "video_gen": "vídeos", "sora": "sora"}

JS_LIMITES = """async () => {
  const s = await (await fetch('/api/auth/session')).json();
  if (!s || !s.accessToken) return {logado: false};
  const r = await fetch('/backend-api/conversation/init', {method: 'POST',
    headers: {'Authorization': 'Bearer ' + s.accessToken, 'Content-Type': 'application/json'},
    body: JSON.stringify({gizmo_id: null, requested_default_model: null, conversation_id: null,
                          timezone_offset_min: new Date().getTimezoneOffset()})});
  const j = await r.json();
  return {logado: true, status: r.status, plano: (s.account && (s.account.planType || s.account.plan_type)) || null,
          limites: j.limits_progress || [], bloqueados: j.blocked_features || [], modelo: j.default_model_slug || null};
}"""


async def ler_limites(perfil):
    """Pergunta ao ChatGPT quanto sobra de cada recurso (não gasta nada). Funciona sem janela."""
    async def acao(br, ctx, proc):
        pg = await ctx.new_page()                       # aba própria (o Chrome pode ser de outro processo)
        try:
            await pg.goto("https://chatgpt.com/", wait_until="domcontentloaded", timeout=60000)
            await asyncio.sleep(4)
            return await pg.evaluate(JS_LIMITES)
        finally:
            try:
                await pg.close()
            except Exception:
                pass
    return await com_chrome(perfil, ["about:blank"], False, acao)


def local(iso):
    try:
        return dt.datetime.fromisoformat(iso).astimezone().strftime("%d/%m %H:%M")
    except (TypeError, ValueError):
        return "?"


def registrar_limites(nome, r):
    """Guarda a leitura; a série permite ver quanto foi gasto entre duas leituras."""
    dados = ler(ARQ_LIMITES, {})
    d = dados.setdefault(nome, {"serie": []})
    leitura = {"em": dt.datetime.now().isoformat(timespec="seconds"), "plano": r.get("plano"),
               "limites": {x["feature_name"]: {"restam": x.get("remaining"), "volta": x.get("reset_after")}
                           for x in r.get("limites", [])},
               "bloqueados": r.get("bloqueados", [])}
    d["ultima"] = leitura
    d["serie"] = (d["serie"] + [leitura])[-500:]
    gravar(ARQ_LIMITES, dados)
    return leitura


def historico(conta, tipo, lote="", codigo="", resultado="ok", restam="", obs=""):
    """Uma linha por ação. tipo: imagem | video | consulta. Chamado pelo lote a cada geração."""
    novo = not ARQ_HIST.exists()
    ARQ_HIST.parent.mkdir(parents=True, exist_ok=True)
    with ARQ_HIST.open("a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if novo:
            w.writerow(["data", "conta", "tipo", "lote", "codigo", "resultado", "restam_depois", "obs"])
        w.writerow([dt.datetime.now().isoformat(timespec="seconds"), conta, tipo, lote, codigo, resultado, restam, obs])


def contagem(conta, horas):
    if not ARQ_HIST.exists():
        return {}
    desde = dt.datetime.now() - dt.timedelta(hours=horas)
    n = {}
    with ARQ_HIST.open(encoding="utf-8") as f:
        for l in csv.DictReader(f):
            if l["conta"] == conta and l["resultado"] == "ok" and dt.datetime.fromisoformat(l["data"]) >= desde:
                n[l["tipo"]] = n.get(l["tipo"], 0) + 1
    return n


def gasto_na_janela(nome, recurso):
    """Diferença entre a maior leitura de 'restam' desde a última virada do limite e a atual."""
    serie = ler(ARQ_LIMITES, {}).get(nome, {}).get("serie", [])
    vals = [(s["limites"].get(recurso) or {}) for s in serie]
    vals = [v for v in vals if v.get("restam") is not None]
    if len(vals) < 2:
        return None
    atual, pico = vals[-1]["restam"], vals[-1]["restam"]
    for v in reversed(vals[:-1]):
        if v["restam"] < pico:      # antes disso o limite tinha virado
            break
        pico = v["restam"]
    return pico - atual


def cmd_contas(args):
    cfg = contas_cfg()
    if not cfg["contas"]:
        print("Nenhuma conta. Rode: python chatgpt/chatgpt.py conta login NOME")
        return
    dados = ler(ARQ_LIMITES, {})
    for c in cfg["contas"]:
        estado = "ativa" if c.get("ativa", True) else "off"
        if args.rapido:
            leitura = dados.get(c["nome"], {}).get("ultima")
            if not leitura:
                print(f"{c['nome']:20} {estado:6} (sem leitura ainda)")
                continue
            print(f"{c['nome']:20} {estado:6} leitura de {local(leitura['em'])}")
        else:
            try:
                r = asyncio.run(ler_limites(Path(c["perfil"])))
            except RuntimeError as e:
                print(f"{c['nome']:20} {estado:6} ? ({e})")
                continue
            if not r.get("logado"):
                print(f"{c['nome']:20} {estado:6} DESLOGADA: rode conta login/importar {c['nome']}")
                continue
            leitura = registrar_limites(c["nome"], r)
            print(f"{c['nome']:20} {estado:6} logada, plano {leitura['plano']}")
        for rec, v in leitura["limites"].items():
            g = gasto_na_janela(c["nome"], rec)
            gtxt = f", gasto nesta janela: {g}" if g else ""
            print(f"    {NOMES.get(rec, rec):14} restam {v['restam']}, volta {local(v['volta'])}{gtxt}")
        if leitura.get("bloqueados"):
            print(f"    BLOQUEADOS: {leitura['bloqueados']}")
        n24, n7 = contagem(c["nome"], 24), contagem(c["nome"], 24 * 7)
        if n24 or n7:
            print(f"    feitos por nós: 24 h {n24 or '-'} | 7 dias {n7 or '-'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("conta")
    p.add_argument("acao", choices=["login", "importar", "on", "off", "rm"])
    p.add_argument("nome")
    p.add_argument("arquivo", nargs="?", help="só no importar: JSON exportado pelo Cookie-Editor")
    p.set_defaults(f=cmd_conta)
    p = sub.add_parser("contas")
    p.add_argument("--rapido", action="store_true", help="mostra a última leitura, sem consultar o ChatGPT")
    p.set_defaults(f=cmd_contas)
    p = sub.add_parser("lote", help="gera as imagens de um lote (mesmo formato do gemini/gemini.py)")
    p.add_argument("arquivo")
    p.add_argument("--so", help="só estes códigos (C01,C02)")
    p.add_argument("--refazer", action="store_true", help="gera de novo; a antiga vai para _substituidas/")
    p.add_argument("--conta", help="nome da conta (padrão: a 1ª ativa)")
    p.add_argument("--abas", type=int, default=3, help="quantas imagens gerar ao mesmo tempo (abas); padrão 3")
    p.add_argument("--manter-chats", action="store_true", help="não apaga as conversas do ChatGPT depois de salvar")
    p.set_defaults(f=lambda a: __import__("lote_chatgpt").cmd_lote(a))
    args = ap.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
