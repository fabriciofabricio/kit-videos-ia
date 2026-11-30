"""Gera imagens em lote pelo chat do Gemini (gemini.google.com), sem API key, com várias contas.

Usa a biblioteca não oficial gemini-webapi (cookies da conta). Quando o limite de uma conta acaba,
troca sozinho para a próxima e anota quando o limite volta (janela de 5 h e semanal) em limites.json.

Comandos:
  python gemini.py conta login NOME      cadastra/renova uma conta pelo perfil próprio do Chrome (RECOMENDADO):
                                          abre o Chrome, você entra na conta uma vez; depois os cookies são
                                          renovados sozinhos, sem janela, a partir desse perfil
  python gemini.py conta add NOME        cadastra colando cookies (desde 11/2026 o Google exige o conjunto
                                          completo; só 1PSID+1PSIDTS cai na tela de login)
  python gemini.py conta off|on|rm NOME   desliga, religa ou apaga uma conta
  python gemini.py contas [--rapido]      tabela de limites: uso, quando volta, imagens feitas
  python gemini.py modelos NOME           modelos que a conta enxerga (para o campo "modelo")
  python gemini.py lote caminho/lote-gemini.json [--so C01,C05] [--refazer] [--takes 2]
                                          [--conta NOME] [--esperar]

Dados (compartilhados por todas as cópias deste script, fora de qualquer projeto/git):
  %USERPROFILE%\\.gemini-lote\\ (ou a pasta da variável GEMINI_LOTE_DADOS):
  contas.json (SEGREDO: cookies = acesso à conta Google), limites.json, historico.csv (uma linha por imagem),
  cache/ (cookies renovados pela biblioteca), perfis/NOME/ (perfil do Chrome de cada conta: SEGREDO também).
Cópias idênticas deste arquivo: gemini/gemini.py e (cópia única neste kit).

Lote: ver LEIA-ME.md ao lado. Campos extras: "nome" (aparece no histórico), "formato": "livre" (não confere
a orientação), "conversa_por_imagem": true (conversa nova para cada imagem e cada take).
"""
import argparse
import asyncio
import csv
import getpass
import json
import os
import random
import re
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

DADOS = Path(os.environ.get("GEMINI_LOTE_DADOS") or Path.home() / ".gemini-lote")
DADOS.mkdir(parents=True, exist_ok=True)
ARQ_CONTAS = DADOS / "contas.json"
ARQ_LIMITES = DADOS / "limites.json"
ARQ_HIST = DADOS / "historico.csv"
CMD = f"python \"{Path(__file__).resolve()}\""
os.environ.setdefault("NODE_NO_WARNINGS", "1")  # aviso do driver do Playwright
os.environ.setdefault("GEMINI_COOKIE_PATH", str(DADOS / "cache"))  # antes de importar a biblioteca

from gemini_webapi import GeminiClient, GeneratedImage, set_log_level  # noqa: E402
from gemini_webapi.constants import AccountStatus  # noqa: E402
from gemini_webapi.exceptions import (  # noqa: E402
    APIError, AuthError, GeminiError, TemporarilyBlockedError, UsageLimitExceededError,
)
from gemini_webapi.constants import GRPC  # noqa: E402
from gemini_webapi.types import RPCData  # noqa: E402
from curl_cffi.requests import Cookies  # noqa: E402
from PIL import Image as PILImage  # noqa: E402

# ---------- remendo da gemini-webapi 2.1.1 (issue #381 do GitHub, nov/2026) ----------
# 1) só 1PSID+1PSIDTS cai na tela de login do Google: o init "funciona" com build_label do identityfrontend e
#    toda chamada volta 400 -> tratar como AuthError; 2) GET_USER_STATUS agora vai com payload "[1]";
# 3) depois de um 400 dentro do init a biblioteca entra em deadlock -> init sempre com asyncio.wait_for.
_batch_original = GeminiClient._batch_execute


async def _batch_remendado(self, payloads, *args, **kwargs):
    if "identityfrontend" in (self.build_label or ""):
        raise AuthError("o Google mandou para a tela de login: cookies incompletos ou vencidos "
                        "(rode: conta login NOME)")
    payloads = [RPCData(rpcid=p.rpcid, payload="[1]", identifier=p.identifier)
                if p.rpcid == GRPC.GET_USER_STATUS and p.payload == "[]" else p for p in payloads]
    return await _batch_original(self, payloads, *args, **kwargs)


GeminiClient._batch_execute = _batch_remendado
INIT_MAX_S = 120
PERFIS = DADOS / "perfis"
RENOVAR_COOKIES_MIN = 30   # conta com perfil: tira cookies frescos se os salvos tiverem mais que isso

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

BLOQUEIO_PADRAO_H = 5          # se o Gemini não disser quando volta
DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
EXTS = (".png", ".jpg", ".jpeg", ".webp")
RE_LIMITE = re.compile(
    r"(reached|hit|atingiu|alcançou|chegou ao).{0,60}(limit|limite)"
    r"|(limit|limite).{0,40}(image|imagen)"
    r"|try again (later|tomorrow)|tente (novamente )?(mais tarde|amanhã)"
    r"|(can't|cannot|não (posso|consigo)).{0,30}(create|generate|criar|gerar).{0,20}(more|mais)"
    r"|(limit|limite).{0,25}(resets?|reinicia|renova|volta)|as soon as your limit|check your usage",
    re.I | re.S,
)
RE_SESSAO = re.compile(r"UNAUTHENTICATED|not authenticated|cookies have expired|Permission denied", re.I)
CORRECAO_FORMATO = "Same image, but in {fmt} {orient} format. Keep everything else identical."


class Esgotou(Exception):
    """A conta atual bateu o limite."""


# ---------- utilidades ----------
def agora():
    return datetime.now().astimezone()


def ler(path, padrao):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return padrao


def gravar(path, obj):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def dt(iso):
    if not iso:
        return None
    try:
        return datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return None


def quando(iso):
    d = dt(iso)
    if not d:
        return "-"
    d = d.astimezone()
    hoje = agora().date()
    if d.date() == hoje:
        return f"hoje {d:%H:%M}"
    if d.date() == hoje + timedelta(days=1):
        return f"amanhã {d:%H:%M}"
    return f"{DIAS[d.weekday()]} {d:%d/%m %H:%M}"


def ts_iso(ts):
    try:
        return datetime.fromtimestamp(float(ts)).astimezone().isoformat(timespec="seconds")
    except (TypeError, ValueError, OSError, OverflowError):
        return None


def contas_cfg():
    return ler(ARQ_CONTAS, {"contas": []})


def contas_ativas():
    return [c for c in contas_cfg()["contas"] if c.get("ativa", True)]


def bloqueada_ate(nome):
    d = dt(ler(ARQ_LIMITES, {}).get(nome, {}).get("bloqueada_ate"))
    return d if d and d > agora() else None


def historico(linha):
    novo = not ARQ_HIST.exists()
    with ARQ_HIST.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if novo:
            w.writerow(["data_hora", "conta", "lote", "codigo", "arquivo", "largura", "altura",
                        "segundos", "resultado"])
        w.writerow(linha)


def contagem_hist(nome, horas):
    if not ARQ_HIST.exists():
        return 0
    corte = agora() - timedelta(hours=horas)
    n = 0
    with ARQ_HIST.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            d = dt(r.get("data_hora"))
            if r.get("conta") == nome and r.get("resultado", "").startswith("ok") and d and d >= corte:
                n += 1
    return n


# ---------- limites ----------
def registrar_limites(nome, cli, esgotou=False, motivo=""):
    """Grava em limites.json o uso e o horário de volta de cada janela; se esgotou, marca o bloqueio."""
    lim = ler(ARQ_LIMITES, {})
    rec = lim.get(nome, {})
    rec["atualizado"] = agora().isoformat(timespec="seconds")
    rec["status"] = cli.account_status.name
    ui = cli.usage_info or {}
    rec["plano"] = (ui.get("tier") or {}).get("label") or rec.get("plano")
    candidatos = []          # horários de volta das janelas esgotadas
    for chave, rot in (("current_5h", "janela_5h"), ("weekly", "semanal")):
        m = ui.get(chave)
        if m:
            rec[rot] = {"uso": m.get("usage_percentage"), "volta": m.get("reset_at")}
            if (m.get("usage_percentage") or 0) >= 100 and m.get("reset_at"):
                candidatos.append(m["reset_at"])
    cotas = []
    for k, q in (cli.quotas or {}).items():
        if k in ("usage_info", "extra") or not isinstance(q, dict):
            continue
        volta = ts_iso(q.get("reset_time"))
        cotas.append({"cota": q.get("label") or k, "uso": q.get("usage_percentage"),
                      "restante": q.get("remaining"), "total": q.get("total"), "volta": volta})
        cheia = (q.get("usage_percentage") or 0) >= 100 or (q.get("total") and q.get("remaining") == 0)
        if cheia and volta:
            candidatos.append(volta)
    extra = ((cli.quotas or {}).get("extra") or {}).get("default")
    if extra:
        rec["extra"] = {"bloqueada": bool(extra.get("is_blocked")), "uso": extra.get("usage_percentage"),
                        "volta": ts_iso(extra.get("reset_time"))}
        if extra.get("is_blocked") and rec["extra"]["volta"]:
            candidatos.append(rec["extra"]["volta"])
    rec["cotas"] = cotas

    futuros = [d for d in (dt(c) for c in candidatos) if d and d > agora()]
    if esgotou and not futuros:
        v5 = dt((rec.get("janela_5h") or {}).get("volta"))
        futuros = [v5] if v5 and v5 > agora() else [agora() + timedelta(hours=BLOQUEIO_PADRAO_H)]
        rec["estimado"] = v5 is None or v5 <= agora()
    else:
        rec["estimado"] = False
    if futuros:
        rec["bloqueada_ate"] = max(futuros).isoformat(timespec="seconds")
        rec["motivo"] = (motivo or "limite")[:200]
        rec.setdefault("eventos", []).append({"quando": rec["atualizado"], "volta": rec["bloqueada_ate"],
                                              "motivo": rec["motivo"]})
        rec["eventos"] = rec["eventos"][-30:]
    elif not bloqueada_ate(nome):
        rec["bloqueada_ate"] = None
        rec["motivo"] = ""
    lim[nome] = rec
    gravar(ARQ_LIMITES, lim)
    return rec


def marcar(nome, **campos):
    lim = ler(ARQ_LIMITES, {})
    lim.setdefault(nome, {}).update(campos, atualizado=agora().isoformat(timespec="seconds"))
    gravar(ARQ_LIMITES, lim)


# ---------- cookies: perfil próprio do Chrome por conta ----------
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


async def cookies_do_perfil(perfil, visivel=False, espera_max=900):
    """Abre o Chrome com o perfil da conta (com janela no login; sem janela na renovação), espera o Gemini
    carregar logado e devolve os cookies do Google com o domínio de cada um: [[domínio, nome, valor], ...]."""
    from playwright.async_api import async_playwright
    porta = porta_livre()
    args = [chrome_exe(), f"--user-data-dir={perfil}", f"--remote-debugging-port={porta}", "--no-first-run",
            "--no-default-browser-check"]
    if not visivel:
        args += ["--headless=new", "--window-size=1280,900"]
    proc = subprocess.Popen(args + ["https://gemini.google.com/app"], stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    try:
        async with async_playwright() as pw:
            br = None
            for _ in range(80):
                try:
                    br = await pw.chromium.connect_over_cdp(f"http://127.0.0.1:{porta}")
                    break
                except Exception:
                    if proc.poll() is not None:
                        raise RuntimeError("o Chrome fechou na hora. Se a janela desse perfil já estiver aberta, "
                                           "feche-a e rode de novo.")
                    await asyncio.sleep(0.5)
            if br is None:
                raise RuntimeError("não consegui falar com o Chrome")
            ctx = br.contexts[0]
            t0, avisou = time.time(), False
            while True:
                cks = await ctx.cookies()
                nomes = {c["name"] for c in cks}
                no_app = any(pg.url.startswith("https://gemini.google.com/app") for pg in ctx.pages)
                if {"SID", "__Secure-1PSID"} <= nomes and no_app:
                    await asyncio.sleep(4)          # deixa o Gemini terminar de gravar OSID etc.
                    cks = await ctx.cookies()
                    break
                if visivel and not avisou:
                    print("Na janela do Chrome que abriu: entre na conta Google e espere o Gemini abrir. "
                          "Não clique em Sair depois.", flush=True)
                    avisou = True
                if time.time() - t0 > (espera_max if visivel else 45):
                    raise AuthError("o perfil não está logado no Gemini (rode: conta login NOME)")
                await asyncio.sleep(2)
            try:
                cdp = await br.new_browser_cdp_session()
                await cdp.send("Browser.close")
            except Exception:
                pass
    finally:
        try:
            proc.wait(15)
        except subprocess.TimeoutExpired:
            proc.kill()
    return [[c["domain"], c["name"], c["value"]] for c in cks if "google" in c["domain"]]


def guardar_cookies(nome, cookies):
    cfg = contas_cfg()
    c = next((x for x in cfg["contas"] if x["nome"] == nome), None)
    if c is None:
        return None
    c["cookies"] = cookies
    c["cookies_em"] = agora().isoformat(timespec="seconds")
    for _, n, v in cookies:
        if n == "__Secure-1PSID":
            c["psid"] = v
        elif n == "__Secure-1PSIDTS":
            c["psidts"] = v
    gravar(ARQ_CONTAS, cfg)
    return c


async def renovar_se_preciso(conta, forcar=False):
    if not conta.get("perfil"):
        return conta
    idade = agora() - (dt(conta.get("cookies_em")) or agora() - timedelta(days=9))
    if not forcar and idade < timedelta(minutes=RENOVAR_COOKIES_MIN):
        return conta
    try:
        cks = await cookies_do_perfil(conta["perfil"])
        return guardar_cookies(conta["nome"], cks) or conta
    except Exception as e:
        print(f"  aviso: não renovei os cookies de {conta['nome']} pelo perfil ({e}); uso os salvos", flush=True)
        return conta


def novo_cliente(conta):
    cks = conta.get("cookies") or []
    psid = conta.get("psid") or next((v for _, n, v in cks if n == "__Secure-1PSID"), "")
    psidts = conta.get("psidts") or next((v for _, n, v in cks if n == "__Secure-1PSIDTS"), "")
    cli = GeminiClient(psid, psidts or None)
    if cks:
        jar = Cookies()
        for dom, nome, valor in cks:
            jar.set(nome, valor, domain=dom, path="/", secure=True)
        cli.cookies = jar
    return cli


async def iniciar(cli, **kw):
    try:
        await asyncio.wait_for(cli.init(**kw), INIT_MAX_S)
    except asyncio.TimeoutError:
        try:
            await cli.close()
        except Exception:
            pass
        raise AuthError(f"o login não respondeu em {INIT_MAX_S}s (cookies incompletos ou vencidos?)") from None


async def abrir(conta):
    conta = await renovar_se_preciso(conta)
    cli = novo_cliente(conta)
    try:
        await iniciar(cli, timeout=300, auto_refresh=True)
    except (AuthError, APIError) as e:
        marcar(conta["nome"], status="COOKIES_INVALIDOS", motivo=str(e)[:200])
        raise
    if cli.account_status != AccountStatus.AVAILABLE:
        st = cli.account_status
        await cli.close()
        marcar(conta["nome"], status=st.name, motivo=st.description)
        raise AuthError(f"{st.name}: {st.description}")
    registrar_limites(conta["nome"], cli)
    return cli


async def atualizar_conta(conta, esgotou=False, motivo=""):
    """Abre um cliente novo só para reler os limites (o cliente que bateu o limite é fechado pela biblioteca)."""
    cli = novo_cliente(conta)
    try:
        await iniciar(cli, timeout=120, auto_refresh=False)
        return registrar_limites(conta["nome"], cli, esgotou=esgotou, motivo=motivo)
    except Exception as e:
        if esgotou:
            marcar(conta["nome"], bloqueada_ate=(agora() + timedelta(hours=BLOQUEIO_PADRAO_H)).isoformat(
                timespec="seconds"), motivo=f"{motivo} (volta estimada; erro ao ler limites: {e})"[:200],
                estimado=True)
        raise
    finally:
        await cli.close()


# ---------- comandos de conta ----------
def cmd_conta(args):
    cfg = contas_cfg()
    achada = next((c for c in cfg["contas"] if c["nome"] == args.nome), None)
    if args.acao == "login":
        perfil = Path(achada["perfil"]) if achada and achada.get("perfil") else PERFIS / args.nome
        perfil.mkdir(parents=True, exist_ok=True)
        print(f"Abrindo o Chrome com o perfil próprio da conta '{args.nome}' ({perfil}).", flush=True)
        try:
            cks = asyncio.run(cookies_do_perfil(perfil, visivel=True))
        except Exception as e:
            sys.exit(f"Não deu: {e}")
        conta = {"nome": args.nome, "perfil": str(perfil), "cookies": cks, "ativa": True,
                 "cookies_em": agora().isoformat(timespec="seconds"),
                 "psid": next((v for _, n, v in cks if n == "__Secure-1PSID"), ""),
                 "psidts": next((v for _, n, v in cks if n == "__Secure-1PSIDTS"), "")}
        print(f"{len(cks)} cookies lidos do perfil. Testando o login no Gemini...", flush=True)
    elif args.acao == "add":
        print("Cole os cookies da conta (o texto não aparece enquanto você cola). Veja o LEIA-ME.md ao lado do gemini.py.")
        psid = (args.psid or getpass.getpass("__Secure-1PSID: ")).strip()
        psidts = (args.psidts or getpass.getpass("__Secure-1PSIDTS (Enter se não tiver): ")).strip()
        if not psid:
            sys.exit("__Secure-1PSID vazio.")
        conta = {"nome": args.nome, "psid": psid, "psidts": psidts, "ativa": True}
    if args.acao in ("login", "add"):
        async def testar():
            cli = await abrir(conta)
            try:
                return registrar_limites(args.nome, cli), [m.display_name for m in cli.list_models() or []]
            finally:
                await cli.close()
        try:
            rec, modelos = asyncio.run(testar())
        except Exception as e:
            if not achada:
                lim = ler(ARQ_LIMITES, {})
                lim.pop(args.nome, None)
                gravar(ARQ_LIMITES, lim)
            sys.exit(f"Não consegui entrar com esses cookies: {e}")
        if achada:
            achada.update(conta)
        else:
            cfg["contas"].append(conta)
        gravar(ARQ_CONTAS, cfg)
        print(f"ok: conta '{args.nome}' salva. Plano: {rec.get('plano')}. Modelos: {', '.join(modelos)}")
        return
    if not achada:
        sys.exit(f"conta '{args.nome}' não existe")
    if args.acao == "rm":
        cfg["contas"].remove(achada)
        lim = ler(ARQ_LIMITES, {})
        lim.pop(args.nome, None)
        gravar(ARQ_LIMITES, lim)
    else:
        achada["ativa"] = args.acao == "on"
    gravar(ARQ_CONTAS, cfg)
    print(f"ok: {args.nome} -> {args.acao}")


def cmd_contas(args):
    contas = contas_cfg()["contas"]
    if not contas:
        sys.exit(f"Nenhuma conta. Use: {CMD} conta add NOME")
    if not args.rapido:
        async def tudo():
            for c in contas:
                if not c.get("ativa", True):
                    continue
                try:
                    await atualizar_conta(c)
                except Exception as e:
                    print(f"  {c['nome']}: erro ao ler limites ({e})")
        asyncio.run(tudo())
    lim = ler(ARQ_LIMITES, {})
    cab = ["Conta", "Plano", "Situação", "5h uso", "5h volta", "Semana uso", "Semana volta",
           "Imgs 5h", "Imgs 7d"]
    linhas = []
    for c in contas:
        r = lim.get(c["nome"], {})
        b = bloqueada_ate(c["nome"])
        if not c.get("ativa", True):
            sit = "desligada"
        elif r.get("status") not in (None, "AVAILABLE"):
            sit = r["status"]
        elif b:
            sit = f"LIMITE até {quando(b.isoformat())}" + (" (estimado)" if r.get("estimado") else "")
        else:
            sit = "livre"
        j5, js = r.get("janela_5h") or {}, r.get("semanal") or {}
        pct = lambda v: "-" if v is None else f"{v}%"  # noqa: E731
        linhas.append([c["nome"], r.get("plano") or "-", sit, pct(j5.get("uso")), quando(j5.get("volta")),
                       pct(js.get("uso")), quando(js.get("volta")), str(contagem_hist(c["nome"], 5)),
                       str(contagem_hist(c["nome"], 24 * 7))])
    larg = [max(len(x[i]) for x in [cab] + linhas) for i in range(len(cab))]
    for ln in [cab] + linhas:
        print("  ".join(v.ljust(larg[i]) for i, v in enumerate(ln)))
    print(f"\n(atualizado {quando(agora().isoformat())}; detalhes e histórico de bloqueios em {ARQ_LIMITES})")


def cmd_modelos(args):
    conta = next((c for c in contas_cfg()["contas"] if c["nome"] == args.nome), None)
    if not conta:
        sys.exit(f"conta '{args.nome}' não existe")

    async def run():
        cli = await abrir(conta)
        try:
            for m in cli.list_models() or []:
                print(f"- {m.display_name!r}  (nome: {m.model_name}; {m.description})")
        finally:
            await cli.close()
    asyncio.run(run())


# ---------- lote ----------
def orientacao(fmt):
    w, h = (float(x) for x in fmt.split(":"))
    return "vertical" if w < h else "horizontal" if w > h else "quadrada"


def confere_formato(path, fmt):
    with PILImage.open(path) as im:
        w, h = im.size
    if not fmt or fmt == "livre":
        return True, w, h
    o = orientacao(fmt)
    ok = (o == "vertical" and h > w * 1.05) or (o == "horizontal" and w > h * 1.05) or \
         (o == "quadrada" and abs(w - h) <= 0.05 * max(w, h))
    return ok, w, h


class Lote:
    def __init__(self, path, args):
        self.path = Path(path).resolve()
        self.base = self.path.parent
        self.cfg = json.loads(self.path.read_text(encoding="utf-8"))
        self.nome = self.cfg.get("nome") or self.path.parent.name
        self.saida = (self.base / self.cfg.get("saida", "imagens")).resolve()
        self.saida.mkdir(parents=True, exist_ok=True)
        self.args = args
        self.cli = None
        self.conta = None
        self.chat = None
        self.chat_nome = None
        self.trocas = 0
        self.caidas = set()          # contas cuja sessão caiu neste lote (não volta a usar nesta rodada)
        self.falhas = []
        self.feitas = 0

    # --- arquivos ---
    def existente(self, nome):
        for e in EXTS:
            p = self.saida / f"{nome}{e}"
            if p.exists():
                return p
        return None

    def resolver(self, anexos):
        out = []
        for a in anexos or []:
            p = Path(a)
            cand = [p] if p.is_absolute() else [self.base / p, self.saida / p]
            achado = next((c for c in cand if c.is_file()), None) or self.existente(a)
            if not achado:
                raise FileNotFoundError(f"anexo não encontrado: {a} (procurei em {self.saida} e {self.base})")
            out.append(str(achado))
        return out

    # --- contas ---
    async def garantir_cliente(self):
        while self.cli is None:
            ordem = contas_ativas()
            if self.args.conta:
                ordem = sorted(ordem, key=lambda c: c["nome"] != self.args.conta)
            for c in ordem:
                if bloqueada_ate(c["nome"]) or c["nome"] in self.caidas:
                    continue
                try:
                    cli = await abrir(c)
                except Exception as e:
                    print(f"  ! conta {c['nome']} indisponível: {e}")
                    continue
                if bloqueada_ate(c["nome"]):           # abriu, mas os limites dizem que está cheia
                    await cli.close()
                    continue
                self.cli, self.conta = cli, c
                self.chat = self.chat_nome = None
                r = ler(ARQ_LIMITES, {}).get(c["nome"], {})
                j5 = r.get("janela_5h") or {}
                print(f"  > usando a conta {c['nome']} (plano {r.get('plano')}, 5h: {j5.get('uso')}% "
                      f"usado, volta {quando(j5.get('volta'))})")
                return
            proximas = sorted((b, c["nome"]) for c in contas_ativas() if (b := bloqueada_ate(c["nome"])))
            if not proximas:
                self.resumo()
                caidas = f" A sessão caiu em: {', '.join(sorted(self.caidas))} (rode: {CMD} conta login NOME)." if self.caidas else ""
                sys.exit(f"Nenhuma conta utilizável (cookies inválidos?).{caidas} Rode: {CMD} contas")
            b, nome = proximas[0]
            msg = f"Todas as contas no limite. A primeira a voltar: {nome}, {quando(b.isoformat())}."
            if not self.args.esperar:
                self.resumo()
                sys.exit(msg + " Rode de novo depois (ou use --esperar).")
            espera = max(60, (b - agora()).total_seconds() + 60)
            print(f"  ... {msg} Esperando {espera / 60:.0f} min.")
            await asyncio.sleep(espera)

    async def trocar_conta(self, motivo):
        nome = self.conta["nome"]
        print(f"  ! limite na conta {nome}: {str(motivo)[:120]}")
        try:
            await self.cli.close()
        except Exception:
            pass
        try:
            rec = await atualizar_conta(self.conta, esgotou=True, motivo=str(motivo))
            print(f"    volta {quando(rec.get('bloqueada_ate'))}" + (" (estimado)" if rec.get("estimado") else ""))
        except Exception as e:
            print(f"    (não li os limites: {e}; bloqueio estimado em {BLOQUEIO_PADRAO_H} h)")
        self.cli = self.conta = self.chat = self.chat_nome = None
        self.trocas += 1

    async def sessao_caiu(self, motivo):
        nome = self.conta["nome"]
        print(f"  ! a sessão da conta {nome} caiu ({str(motivo)[:90]}); trocando de conta. "
              f"Para voltar a usá-la: {CMD} conta login {nome}")
        marcar(nome, status="COOKIES_INVALIDOS", motivo=str(motivo)[:200])
        try:
            await self.cli.close()
        except Exception:
            pass
        self.caidas.add(nome)
        self.cli = self.conta = self.chat = self.chat_nome = None
        self.trocas += 1

    # --- conversa ---
    async def enviar(self, prompt, files=None):
        for tentativa in range(3):
            try:
                return await self.chat.send_message(prompt, files=files or None)
            except UsageLimitExceededError as e:
                raise Esgotou(str(e))
            except TemporarilyBlockedError as e:
                self.resumo()
                sys.exit(f"O Google bloqueou temporariamente este IP ({e}). Trocar de conta não resolve; "
                         "espere algumas horas ou mude de rede.")
            except (APIError, GeminiError) as e:
                if tentativa == 2:
                    raise
                print(f"    erro temporário ({str(e)[:100]}); tentando de novo em 20 s")
                await asyncio.sleep(20)

    async def novo_chat(self, chat_def):
        modelo = chat_def.get("modelo") or self.cfg.get("modelo")
        if modelo:
            try:
                modelo = self.cli.resolve_model(modelo)
            except ValueError:
                print(f"    modelo '{modelo}' não existe nesta conta; usando o padrão. "
                      f"Veja: {CMD} modelos {self.conta['nome']}")
                modelo = None
        self.chat = self.cli.start_chat(**({"model": modelo} if modelo else {}))
        self.chat_nome = chat_def["nome"]
        print(f"  [chat {chat_def['nome']}] novo chat na conta {self.conta['nome']}")
        if chat_def.get("contexto"):
            await self.enviar(chat_def["contexto"], self.resolver(chat_def.get("anexos")))
            await self.pausa()

    async def pausa(self):
        a, b = self.cfg.get("pausa_s", [15, 40])
        await asyncio.sleep(random.uniform(a, b))

    async def salvar(self, out, nome):
        imgs = [i for i in out.images if isinstance(i, GeneratedImage)]
        if not imgs:
            return None
        dest = self.saida / nome                       # o código pode ter subpasta: "serie/personagem/feliz-aberta"
        dest.parent.mkdir(parents=True, exist_ok=True)
        for velho in self.saida.glob(f"{nome}.*"):
            if velho.suffix.lower() in EXTS:
                destino = velho.parent / "_substituidas"
                destino.mkdir(exist_ok=True)
                shutil.move(str(velho), destino / f"{velho.stem}-{agora():%Y%m%d-%H%M%S}{velho.suffix}")
        salvo = Path(await imgs[0].save(path=str(dest.parent), filename=dest.name, full_size=True))
        final = salvo.with_name(dest.name + salvo.suffix)   # a 2.1.1 põe "data_hash_" na frente do nome
        if salvo != final:
            os.replace(salvo, final)
        return final

    async def gerar_uma(self, chat_def, img, nome):
        t0 = time.time()
        fmt = img.get("formato") or chat_def.get("formato") or self.cfg.get("formato", "9:16")
        files = self.resolver(img.get("anexos"))
        out = await self.enviar(img["prompt"], files)
        path = await self.salvar(out, nome)
        if not path:
            if RE_LIMITE.search(out.text or ""):
                raise Esgotou(out.text.strip()[:200])
            print(f"    sem imagem na resposta ({(out.text or '').strip()[:100]!r}); pedindo de novo")
            await self.pausa()
            out = await self.enviar("Generate the image now. " + img["prompt"], files)
            path = await self.salvar(out, nome)
            if not path:
                if RE_LIMITE.search(out.text or ""):
                    raise Esgotou(out.text.strip()[:200])
                return None, f"sem_imagem: {(out.text or '').strip()[:150]}"
        ok, w, h = confere_formato(path, fmt)
        correcoes = 0
        while not ok and correcoes < 2:
            correcoes += 1
            print(f"    saiu {w}x{h}, esperado {fmt}; correção {correcoes}/2")
            await self.pausa()
            out = await self.enviar(CORRECAO_FORMATO.format(fmt=fmt, orient=orientacao(fmt)))
            novo = await self.salvar(out, nome)
            if not novo:
                break
            path = novo
            ok, w, h = confere_formato(path, fmt)
        res = "ok" if ok else "ok_formato_errado"
        if correcoes:
            res += f" ({correcoes} correção)"
        historico([agora().isoformat(timespec="seconds"), self.conta["nome"], self.nome,
                   nome, path.name, w, h, round(time.time() - t0), res])
        return path, res

    def pedidos(self):
        so = set(self.args.so.split(",")) if self.args.so else None
        for chat_def in self.cfg["chats"]:
            for img in chat_def["imagens"]:
                if so and img["codigo"] not in so:
                    continue
                for t in range(1, self.args.takes + 1):
                    yield chat_def, img, img["codigo"] if t == 1 else f"{img['codigo']}_t{t}"

    async def rodar(self):
        fila = list(self.pedidos())
        print(f"Lote {self.path.name}: {len(fila)} imagem(ns) -> {self.saida}")
        try:
            for i, (chat_def, img, nome) in enumerate(fila, 1):
                if self.existente(nome) and not self.args.refazer:
                    print(f"[{i}/{len(fila)}] {nome}: já existe, pulando")
                    continue
                if self.cfg.get("conversa_por_imagem"):
                    self.chat = self.chat_nome = None
                while True:
                    await self.garantir_cliente()
                    try:
                        if self.chat_nome != chat_def["nome"]:
                            await self.novo_chat(chat_def)
                        print(f"[{i}/{len(fila)}] {nome} (conta {self.conta['nome']})...", flush=True)
                        path, res = await self.gerar_uma(chat_def, img, nome)
                        break
                    except Esgotou as e:
                        await self.trocar_conta(e)
                    except FileNotFoundError as e:
                        path, res = None, str(e)
                        break
                    except (APIError, GeminiError, OSError) as e:
                        if RE_SESSAO.search(str(e)):           # a sessão da conta caiu: troca de conta e tenta de novo
                            await self.sessao_caiu(e)
                            continue
                        path, res = None, f"erro: {str(e)[:150]}"
                        self.chat = self.chat_nome = None      # recomeça o chat na próxima imagem
                        break
                if path:
                    self.feitas += 1
                    print(f"    {res}: {path.name}")
                else:
                    self.falhas.append((nome, res))
                    historico([agora().isoformat(timespec="seconds"), self.conta["nome"],
                               self.nome, nome, "", "", "", "", res])
                    print(f"    FALHOU: {res}")
                await self.pausa()
        finally:
            if self.cli:
                try:
                    registrar_limites(self.conta["nome"], self.cli)
                except Exception:
                    pass
                await self.cli.close()
        self.resumo()

    def resumo(self):
        print(f"\nResumo: {self.feitas} imagem(ns) nova(s), {self.trocas} troca(s) de conta, "
              f"{len(self.falhas)} falha(s).")
        for nome, res in self.falhas:
            print(f"  - {nome}: {res}")
        print(f"Limites: {CMD} contas --rapido")


def cmd_lote(args):
    if not contas_ativas():
        sys.exit(f"Nenhuma conta ativa. Use: {CMD} conta add NOME")
    asyncio.run(Lote(args.arquivo, args).rodar())


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--verbose", action="store_true", help="mostra os logs da biblioteca")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("conta")
    a.add_argument("acao", choices=["login", "add", "on", "off", "rm"])
    a.add_argument("nome")
    a.add_argument("--psid")
    a.add_argument("--psidts")
    a = sub.add_parser("contas")
    a.add_argument("--rapido", action="store_true", help="não reconsulta o Google; mostra o último registro")
    a = sub.add_parser("modelos")
    a.add_argument("nome")
    a = sub.add_parser("lote")
    a.add_argument("arquivo")
    a.add_argument("--so", help="só estes códigos, separados por vírgula")
    a.add_argument("--refazer", action="store_true", help="gera de novo mesmo se o arquivo existe")
    a.add_argument("--takes", type=int, default=1, help="versões por imagem (C01, C01_t2, ...)")
    a.add_argument("--conta", help="começar por esta conta")
    a.add_argument("--esperar", action="store_true", help="se todas baterem o limite, espera a 1ª voltar")
    args = p.parse_args()
    set_log_level("INFO" if args.verbose else "ERROR")
    {"conta": cmd_conta, "contas": cmd_contas, "modelos": cmd_modelos, "lote": cmd_lote}[args.cmd](args)


if __name__ == "__main__":
    main()
