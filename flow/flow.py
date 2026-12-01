"""Vídeo pelo Google Flow (flow.google.com) num Chrome de verdade, com os perfis Google das contas do gemini.py.
Tudo acontece no navegador: sobe a imagem da cena, pede o vídeo ao AGENTE do Flow, lê o custo na confirmação, aprova só se
couber no teto, espera, baixa o MP4 (720p original) e confere o saldo de créditos antes e depois de cada vídeo.

Uso (na raiz do kit):
  python flow/flow.py contas [--rapido]          saldo de créditos do Flow de cada conta (abre o Chrome de cada perfil)
  python flow/flow.py lote iaN/lote-flow.json    gera os vídeos do lote
        --so C01,C02   só esses   --refazer  gera de novo (o antigo vai para <saida>/_substituidos/)
        --conta NOME   começa por essa conta
        --orcar        vai até a confirmação do agente, anota o custo e REJEITA (não gasta nada)

Contas: as mesmas do gemini.py (perfis do Chrome em %USERPROFILE%\\.gemini-lote\\perfis\\NOME, já logados no Google).
Dados do Flow (projeto por lote/conta, saldos, histórico): %USERPROFILE%\\.flow-lote\\ (ou FLOW_LOTE_DADOS).
Guia: flow/LEIA-ME.md.
"""
import argparse
import asyncio
import csv
import datetime as dt
import json
import math
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

DADOS = Path(os.environ.get("FLOW_LOTE_DADOS") or Path.home() / ".flow-lote")
GEMINI = Path(os.environ.get("GEMINI_LOTE_DADOS") or Path.home() / ".gemini-lote")
PERFIS = GEMINI / "perfis"
HOME = "https://flow.google.com/"
EXTS = (".jpg", ".jpeg", ".png", ".webp")
# créditos por segundo medidos (26/11/2026, conta Pro: Omni 1.2 Flash 3 s = 9 créditos). Modelo sem número aqui: o lote
# precisa de "teto_creditos" (rode antes com --orcar para descobrir o custo).
CUSTO_S = {"Omni 1.2 Flash": 3}
DURACAO_MIN = 3                        # o agente informou: 3 s é o mínimo do Omni 1.2 Flash para imagem -> vídeo
TENTATIVAS = 4                         # por vídeo, nas falhas sem gasto/reembolsadas (anexo errado, sem confirmação, cartão de falha)


def prompt_simples(f):
    """Depois de 'Falha ao gerar áudio' (o gerador recusa o som de prompts com emoção forte, choro, gritos, várias instruções):
    o pedido vira só a pessoa + a fala. Usa "prompt_simples" do lote, se houver; senão monta a partir de "fala"."""
    if f.get("prompt_simples"):
        return f["prompt_simples"]
    if f.get("fala"):
        return (f'The person in the image talks naturally and says in Brazilian Portuguese: "{f["fala"]}" '
                "Natural lip-sync, static camera.")
    # clipe SEM fala: não corta o prompt (cr06 F01: cortado, perdeu "nobody speaks" e o modelo inventou uma conversa)
    return f["prompt"]
FALHAS = ("não foi possível", "nao foi possivel", "falhou", "failed", "couldn't", "could not", "unable to", "violat",
          "política", "policy", "não posso", "can't generate", "cannot generate")


# ----------------------------------------------------------------------------------------------------------- arquivos
def ler(path, padrao):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return padrao


def gravar(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def contas():
    """Contas ativas do gemini.py que têm perfil do Chrome."""
    cfg = ler(GEMINI / "contas.json", {"contas": []})
    return [c["nome"] for c in cfg.get("contas", []) if c.get("ativa", True) and (PERFIS / c["nome"]).is_dir()]


def historico(**campos):
    arq = DADOS / "historico.csv"
    novo = not arq.exists()
    arq.parent.mkdir(parents=True, exist_ok=True)
    cols = ["quando", "conta", "lote", "codigo", "modelo", "duracao_pedida", "duracao_real", "custo_aviso",
            "saldo_antes", "saldo_depois", "gasto_real", "resultado", "obs"]
    with open(arq, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        if novo:
            w.writeheader()
        w.writerow({"quando": dt.datetime.now().isoformat(timespec="seconds"), **{k: campos.get(k, "") for k in cols[1:]}})


def sondar_video(arq):
    """(duração s, largura, altura) pelo ffprobe."""
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height:format=duration", "-of", "json", str(arq)],
                             capture_output=True, text=True, timeout=60).stdout
        j = json.loads(out)
        s = j["streams"][0]
        return round(float(j["format"]["duration"]), 2), s["width"], s["height"]
    except Exception:
        return None, None, None


# ------------------------------------------------------------------------------------------------------------- Chrome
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


def porta_viva(porta):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{porta}/json/version", timeout=3).read()
        return True
    except Exception:
        return False


def porta_do_perfil(perfil):
    """Porta de depuração de um Chrome já aberto com este perfil: DevToolsActivePort ou a linha de comando do processo."""
    try:
        p = int((Path(perfil) / "DevToolsActivePort").read_text().splitlines()[0])
        if porta_viva(p):
            return p
    except Exception:
        pass
    if os.name != "nt":
        return None
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='chrome.exe'\" | Where-Object { $_.CommandLine -match "
          "'--remote-debugging-port=' -and $_.CommandLine -notmatch '--type=' } | ForEach-Object { $_.CommandLine }")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=60).stdout
    except Exception:
        return None
    alvo = str(Path(perfil)).lower().rstrip("\\")
    for linha in out.splitlines():
        m = re.search(r"--user-data-dir=\"?([^\"]+?)\"?\s+--", linha)
        n = re.search(r"--remote-debugging-port=(\d+)", linha)
        if m and n and m.group(1).lower().rstrip("\\") == alvo and porta_viva(int(n.group(1))):
            return int(n.group(1))
    return None


class Navegador:
    """Conecta ao Chrome do perfil se ele já estiver aberto com porta de depuração; senão abre um (visível: o Flow usa
    reCAPTCHA). Só fecha no fim o Chrome que ele mesmo abriu."""

    def __init__(self, pw, conta):
        self.pw, self.conta, self.perfil = pw, conta, PERFIS / conta
        self.proc = self.br = self.pg = None

    async def __aenter__(self):
        porta = porta_do_perfil(self.perfil)
        if not porta:
            porta = porta_livre()
            self.proc = subprocess.Popen(
                [chrome_exe(), f"--user-data-dir={self.perfil}", f"--remote-debugging-port={porta}", "--no-first-run",
                 "--no-default-browser-check", "--window-size=1300,950", "--disable-background-timer-throttling",
                 "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows", HOME],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            print(f"(Chrome do perfil {self.conta} já aberto: conectando na porta {porta})", flush=True)
        for _ in range(80):
            try:
                self.br = await self.pw.chromium.connect_over_cdp(f"http://127.0.0.1:{porta}")
                break
            except Exception:
                if self.proc is not None and self.proc.poll() is not None:
                    raise RuntimeError(f"o Chrome do perfil {self.conta} fechou na hora: há uma janela desse perfil aberta "
                                       "sem porta de depuração (ex.: login do gemini.py). Feche-a e rode de novo.")
                await asyncio.sleep(0.5)
        if self.br is None:
            raise RuntimeError("não consegui falar com o Chrome")
        self.pg = await self.br.contexts[0].new_page()
        self.pg.set_default_timeout(30000)
        return self

    async def __aexit__(self, *a):
        try:
            if self.pg and not self.pg.is_closed():
                await self.pg.close()
        except Exception:
            pass
        if self.proc is not None:
            try:
                cdp = await self.br.new_browser_cdp_session()
                await cdp.send("Browser.close")
            except Exception:
                pass
            try:
                self.proc.wait(15)
            except subprocess.TimeoutExpired:
                self.proc.kill()


# ------------------------------------------------------------------------------------------------------- página Flow
async def fechar_camadas(pg):
    """Fecha menus abertos e o aviso 'O que há de novo' (só some recarregando)."""
    if await pg.get_by_role("dialog", name="O que há de novo").count():
        await pg.reload()
        await asyncio.sleep(5)
    await pg.evaluate("(() => { const b = document.querySelector('.cdk-overlay-backdrop'); if (b) b.click(); })()")
    await asyncio.sleep(0.5)


async def saldo(pg):
    """Créditos do Flow no menu da conta (página inicial ou de projeto)."""
    await fechar_camadas(pg)
    await pg.get_by_role("button", name="Detalhes da conta").first.click()
    await asyncio.sleep(2)
    txt = await pg.locator(".cdk-overlay-container").inner_text()
    await fechar_camadas(pg)
    m = re.search(r"([\d.]+)\s+créditos", txt)
    volta = re.search(r"Redefinição do limite de uso:\s*([^\n]+)", txt)
    return (int(m.group(1).replace(".", "")) if m else None), (volta.group(1).strip() if volta else "")


async def esperar_projeto(pg):
    await pg.get_by_role("button", name="Configurações do agente").first.wait_for(timeout=90000)
    await asyncio.sleep(2)
    await fechar_camadas(pg)


async def abrir_projeto(pg, conta, nome_lote):
    reg = ler(DADOS / "projetos.json", {})
    chave = f"{conta}|{nome_lote}"
    if reg.get(chave):
        await pg.goto(reg[chave])
        try:
            await esperar_projeto(pg)
            return reg[chave]
        except Exception:
            print("(projeto salvo não abriu: crio outro)", flush=True)
    await pg.goto(HOME)
    novo = pg.get_by_role("button", name="Novo projeto")
    await novo.wait_for(timeout=90000)
    await fechar_camadas(pg)
    await novo.click()
    await pg.wait_for_url(re.compile(r"/project/[0-9a-f-]+"), timeout=60000)
    url = re.match(r"(https://[^?#]+/project/[0-9a-f-]+)", pg.url).group(1)
    await asyncio.sleep(3)
    await pg.reload()                                       # tira o "O que há de novo" do 1º projeto
    await esperar_projeto(pg)
    try:                                                    # título do projeto = nome do lote (só para achar no site)
        await pg.get_by_role("textbox", name="Texto editável").first.click()
        await pg.keyboard.press("Control+a")
        await pg.keyboard.type(f"lote {nome_lote}")
        await pg.keyboard.press("Enter")
    except Exception:
        pass
    reg[chave] = url
    gravar(DADOS / "projetos.json", reg)
    return url


async def configurar_agente(pg, modelo, formato):
    """Confirmação SEMPRE (é ela que deixa ler o custo antes de gastar) + padrão de vídeo modelo/formato/1 saída."""
    await fechar_camadas(pg)
    await pg.get_by_role("button", name="Configurações do agente").first.click()
    sempre = pg.get_by_role("radio", name=re.compile(r"^Sempre"))
    await sempre.wait_for(state="attached")
    if not await sempre.is_checked():
        await pg.get_by_text("Sempre", exact=True).first.click()
    alvo = f"{modelo}, {formato}, 1 saída"
    botao = pg.get_by_role("button", name=re.compile(r"^Padrões de vídeo"))
    if alvo not in " ".join((await botao.inner_text()).split()):
        await botao.click()
        await asyncio.sleep(1)
        for t in (modelo, formato, "x1"):
            await pg.get_by_text(t, exact=True).first.click()
            await asyncio.sleep(0.4)
        await pg.get_by_role("button", name="Voltar").first.click()
        await asyncio.sleep(1)
        rotulo = await pg.get_by_role("button", name=re.compile(r"^Padrões de vídeo")).inner_text()
        if modelo not in rotulo or formato not in rotulo:
            raise RuntimeError(f"não consegui pôr o padrão de vídeo em '{alvo}' (está: {rotulo!r}). "
                               "O nome do modelo mudou no site? Veja 'Configurações do agente > Padrões de vídeo'.")
    if not await sempre.is_checked():
        raise RuntimeError("a confirmação antes de gerar não ficou em 'Sempre': paro para não gastar sem conferir o custo")
    await pg.get_by_role("button", name="Voltar").first.click()
    await asyncio.sleep(1)


async def nova_sessao(pg):
    await fechar_camadas(pg)
    await pg.get_by_role("button", name="Abrir histórico de sessões").first.click()
    await pg.get_by_role("button", name="Criar nova sessão").first.click()
    await pg.get_by_role("textbox", name="O que você quer criar?").wait_for()
    await asyncio.sleep(1)


async def anexar(pg, img, codigo):
    """Sobe a imagem com nome único e a põe na caixa de comando como elemento."""
    tmpdir = Path(tempfile.gettempdir()) / "flow-lote"
    tmpdir.mkdir(exist_ok=True)
    tmp = tmpdir / f"{codigo}_{int(time.time())}{img.suffix.lower()}"
    shutil.copyfile(img, tmp)
    await pg.get_by_role("button", name="Adicionar elementos à caixa de comando").first.click()
    async with pg.expect_file_chooser(timeout=20000) as fc:
        await pg.get_by_role("button", name="Fazer upload de mídia").first.click()
    await (await fc.value).set_files(str(tmp))
    try:                                                    # "Direitos de uso desta imagem": autorizado pelo usuário
        await pg.get_by_role("button", name="Concordo").first.click(timeout=8000)
    except Exception:
        pass
    opcao = pg.get_by_role("option", name=re.compile("^" + re.escape(tmp.stem)))
    await opcao.first.wait_for(timeout=180000)
    # 27/11/2026: "Incluir no comando" (botão do painel de detalhe) inclui o item ATIVO da lista (classe asset-item-active),
    # e o envio novo NÃO fica ativo: o ativo continuava sendo o item anterior (último vídeo gerado ou a imagem da cena
    # anterior) e o agente gerava do quadro errado. Clica na nossa imagem e confere que ELA é a ativa antes de incluir.
    ativa = pg.locator("[role=option].asset-item-active")
    for _ in range(20):
        await opcao.first.click()
        await asyncio.sleep(1.5)
        if await ativa.count() == 1 and tmp.stem in (await ativa.first.inner_text()):
            break
    else:
        nome = (await ativa.first.inner_text()).split("\n") if await ativa.count() else []
        raise RuntimeError(f"a imagem enviada não ficou ativa na lista de recursos (ativa: {nome})")
    incluir = pg.get_by_role("button", name="Incluir no comando").first
    await incluir.click(timeout=120000)
    await asyncio.sleep(1.5)
    if await pg.locator("flow-ingredient-chip").count() != 1:
        raise RuntimeError(f"a caixa de comando ficou com {await pg.locator('flow-ingredient-chip').count()} anexos (esperava 1)")
    try:
        tmp.unlink()
    except OSError:
        pass


def texto_pedido(modelo, formato, dur, prompt):
    return (f"Generate exactly one video now with {modelo}, aspect ratio {formato}, 1 output, duration {dur} seconds. "
            f"Use the attached image as the exact first frame (image-to-video). {prompt.strip()} "
            "Do not rewrite or expand my description, do not generate images, do not ask questions.")


async def texto_apos(pg, marca):
    t = await pg.evaluate("document.body.innerText")
    i = t.rfind(marca)
    return t[i:] if i >= 0 else t[-3000:]


async def pedir(pg, texto, timeout_s=240):
    """Envia ao agente e espera a confirmação. Devolve (custo, duracao_dita, trecho)."""
    rg = pg.get_by_role("radiogroup", name="Opções de permissão")
    n0 = await rg.count()
    caixa = pg.get_by_role("textbox", name="O que você quer criar?")
    await caixa.click()
    await pg.keyboard.type(texto, delay=6)
    await pg.get_by_role("button", name="Iniciar geração").first.click()
    marca = texto[:60]
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        await asyncio.sleep(3)
        if await rg.count() > n0:
            break
    trecho = await texto_apos(pg, marca)
    if await rg.count() <= n0:
        return None, None, trecho
    custo = dur = None
    for _ in range(6):                                      # a explicação ("... for 3 seconds") chega logo depois
        await asyncio.sleep(2)
        trecho = await texto_apos(pg, marca)
        m = re.search(r"(\d[\d.]*)\s*(?:créditos|credits)", trecho)
        custo = int(m.group(1).replace(".", "")) if m else None
        depois = trecho[m.end():] if m else trecho
        d = re.search(r"(\d+(?:[.,]\d+)?)\s*-?\s*(?:seconds?|segundos?|s)\b", depois)
        dur = float(d.group(1).replace(",", ".")) if d else None
        if custo is not None and dur is not None:
            break
    return custo, dur, trecho


async def escolher(pg, opcao):
    await pg.get_by_role("radiogroup", name="Opções de permissão").last.get_by_text(opcao, exact=True).click()


async def esperar_e_baixar(pg, url_projeto, destino, n_galeria0, n_mini0, marca, timeout_s=360):   # normal: 70-120 s
    """Espera o vídeo aparecer pronto (miniatura nova na grade), abre no editor e baixa o 720p original."""
    gal = pg.get_by_role("button", name="Abrir vídeo no editor")
    mini = pg.get_by_role("img", name="Miniatura do vídeo gerada")
    # cartões de falha na grade (não aparecem no chat), 27/11/2026: "Falha ao gerar áudio..." e "Não foi possível gerar o
    # vídeo..."; todos dizem "Você vai receber um reembolso". Conta os cartões: um a mais = esta geração falhou.
    def n_falhas(corpo):
        return corpo.count("reembolso")
    n_falha0 = n_falhas((await pg.evaluate("document.body.innerText")).lower())
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        await asyncio.sleep(8)
        if await gal.count() > n_galeria0 and await mini.count() > n_mini0:
            break
        corpo = (await pg.evaluate("document.body.innerText")).lower()
        if n_falhas(corpo) > n_falha0:
            i = corpo.rfind("reembolso")
            raise RuntimeError("REEMBOLSO: o Flow mostrou falha: " + corpo[max(0, i - 160):i + 40].replace("\n", " "))
        trecho = (await texto_apos(pg, marca)).lower()
        # 27/11: a grade só mostra os cartões mais recentes (um novo entra, um velho sai): a contagem acima pode não
        # mudar. O cartão da PRÓPRIA geração no chat (depois do nosso pedido) vira "Falha": isso também é falha.
        depois = trecho.split("rejeitar", 1)[-1]
        if re.search(r"(^|\n)\s*(warning\s*)?falha\s*(\n|$)", depois) or "geração expirou" in depois:
            raise RuntimeError("REEMBOLSO: cartão de falha da geração no chat: " + depois.strip()[:160].replace("\n", " "))
        fim = trecho.split("rejeitar", 1)[-1]
        if any(f in fim for f in FALHAS) and await gal.count() <= n_galeria0:
            raise RuntimeError("o agente informou falha: " + fim.strip()[:300].replace("\n", " "))
    else:   # sem vídeo e sem cartão reconhecível: quase sempre é falha não detectada (o Flow reembolsa)
        raise RuntimeError(f"REEMBOLSO? o vídeo não ficou pronto em {timeout_s // 60} min")
    await asyncio.sleep(3)
    ultimo_erro = ""
    for tentativa in range(6):
        try:
            await gal.last.click()
            await pg.wait_for_url(re.compile(r"/edit/"), timeout=60000)
            await pg.get_by_role("button", name="Baixar mídia").first.click(timeout=60000)
            item = pg.get_by_role("menuitem", name=re.compile(r"^720p"))
            async with pg.expect_download(timeout=180000) as dl:
                await item.first.click()
            d = await dl.value
            destino.parent.mkdir(parents=True, exist_ok=True)
            await d.save_as(str(destino))
            dur, w, h = sondar_video(destino)
            if dur:
                return dur, w, h
            ultimo_erro = "arquivo baixado sem vídeo"
        except Exception as e:
            ultimo_erro = str(e).splitlines()[0][:200]
        await pg.keyboard.press("Escape")
        await pg.goto(url_projeto)
        await esperar_projeto(pg)
        await asyncio.sleep(20)
    raise RuntimeError(f"não consegui baixar o vídeo: {ultimo_erro}")


# --------------------------------------------------------------------------------------------------------------- lote
def parecido_com(video, img):
    """Correlação (−1..1) entre o 1º quadro do vídeo e a imagem anexada. Mesma imagem ≈ 1,0; outra cena ≈ 0,0-0,4."""
    try:
        import numpy as np
        from PIL import Image
        tmp = Path(tempfile.gettempdir()) / "flow-lote" / "_q0.png"
        tmp.parent.mkdir(exist_ok=True)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-frames:v", "1", str(tmp)],
                       check=True)
        def vet(p):
            a = np.asarray(Image.open(p).convert("L").resize((36, 64), Image.BILINEAR), np.float32)
            return (a - a.mean()) / (a.std() + 1e-6)
        return float((vet(tmp) * vet(img)).mean())
    except Exception as e:
        print(f"  (não consegui comparar o 1º quadro com a imagem: {e})")
        return None


def achar_imagem(ref, pasta_img, base):
    for cand in (base / ref, Path(ref)):
        if cand.is_file():
            return cand
    for ext in EXTS:
        p = pasta_img / f"{ref}{ext}"
        if p.is_file():
            return p
    return None


def teto_do(v, lote, modelo, dur):
    t = v.get("teto_creditos", lote.get("teto_creditos"))
    if t is not None:
        return int(t)
    if modelo in CUSTO_S:
        return math.ceil(CUSTO_S[modelo] * dur) + 2
    return None


async def rodar(a, lote, base):
    from playwright.async_api import async_playwright
    nome = lote.get("nome") or base.name
    modelo = lote.get("modelo", "Omni 1.2 Flash")
    if not modelo.startswith("Omni"):
        sys.exit(f"modelo '{modelo}' não é usado neste kit: no Flow, só os modelos Omni (padrão: Omni 1.2 Flash).")
    formato = lote.get("formato", "9:16")
    saida = base / lote.get("saida", "videos")
    pasta_img = base / lote.get("imagens", "imagens")
    so = set(a.so.split(",")) if a.so else None
    teto_total = lote.get("teto_total")

    fila = []
    for v in lote["videos"]:
        cod = v["codigo"]
        if so and cod not in so:
            continue
        dest = saida / f"{cod}.mp4"
        if dest.exists() and not a.refazer and not a.orcar:
            print(f"{cod}: já existe, pulo")
            continue
        dur = v.get("duracao", lote.get("duracao"))
        if dur is None:
            sys.exit(f"{cod}: falta 'duracao' (segundos). Escolha por cena o tempo que a ação precisa; mínimo {DURACAO_MIN} s.")
        dur = max(DURACAO_MIN, int(math.ceil(float(dur))))
        img = achar_imagem(v.get("imagem", cod), pasta_img, base)
        if img is None:
            sys.exit(f"{cod}: imagem '{v.get('imagem', cod)}' não encontrada (em {pasta_img} ou relativa ao lote)")
        teto = teto_do(v, lote, modelo, dur)
        if teto is None and not a.orcar:
            sys.exit(f"{cod}: não sei o custo de '{modelo}'. Rode com --orcar e ponha 'teto_creditos' no lote.")
        img_alt = achar_imagem(v["imagem_alternativa"], pasta_img, base) if v.get("imagem_alternativa") else None
        fila.append(dict(cod=cod, dest=dest, dur=dur, img=img, teto=teto, prompt=v["prompt"], fala=v.get("fala"),
                         prompt_simples=v.get("prompt_simples"), img_alt=img_alt))
    if not fila:
        print("nada a gerar")
        return
    estimado = sum(f["teto"] or 0 for f in fila)
    print(f"{len(fila)} vídeo(s), {modelo} {formato}, {sum(f['dur'] for f in fila)} s no total; teto somado: {estimado} créditos"
          + (" (modo --orcar: não gasta)" if a.orcar else ""), flush=True)
    if teto_total and not a.orcar and estimado > teto_total:
        sys.exit(f"o teto somado ({estimado}) passa do teto_total do lote ({teto_total}). Reduza durações ou o lote.")

    ordem = contas()
    if a.conta:
        if a.conta not in ordem:
            sys.exit(f"conta {a.conta} não existe/está off. Contas: {', '.join(ordem)}")
        ordem = [a.conta] + [c for c in ordem if c != a.conta]
    gasto_total, feitos, orcamento, desistidos = 0, [], [], []
    async with async_playwright() as pw:
        for conta in ordem:
            if not fila:
                break
            print(f"\n== conta {conta}", flush=True)
            async with Navegador(pw, conta) as nav:
                pg = nav.pg
                url = await abrir_projeto(pg, conta, nome)
                sal, volta = await saldo(pg)
                print(f"saldo: {sal} créditos (renova {volta}); projeto: {url}", flush=True)
                await configurar_agente(pg, modelo, formato)
                while fila:
                    f = fila[0]
                    if sal is not None and f["teto"] and sal < f["teto"]:
                        print(f"{f['cod']}: saldo {sal} < teto {f['teto']}: troco de conta", flush=True)
                        break
                    def de_novo(motivo):
                        """Falha sem gasto (ou reembolsada): tenta o mesmo vídeo de novo, até TENTATIVAS vezes."""
                        f["tent"] = f.get("tent", 1) + 1
                        if "áudio" in motivo.lower() or "audio" in motivo.lower():
                            f["simples"] = True              # próxima tentativa: só a pessoa + a fala
                        if f["tent"] > TENTATIVAS and not f.get("repescado"):
                            # repescagem automática: volta ao FIM da fila, com prompt simplificado e tentativas zeradas
                            fila.append(fila.pop(0))
                            f.update(tent=1, simples=True, repescado=True)
                            if f.get("img_alt"):                 # imagem que insiste em falhar: troca pela alternativa
                                f["img"] = f["img_alt"]
                                print(f"{f['cod']}: repescagem com a imagem alternativa {f['img'].name}", flush=True)
                            print(f"{f['cod']}: {TENTATIVAS} falhas ({motivo[:80]}) -> repescagem no fim do lote, prompt "
                                  "simplificado", flush=True)
                        elif f["tent"] > TENTATIVAS:
                            fila.pop(0)
                            print(f"{f['cod']}: desisto depois de {TENTATIVAS} tentativas ({motivo})", flush=True)
                            desistidos.append(f["cod"])
                        else:
                            print(f"{f['cod']}: {motivo} -> tento de novo ({f['tent']}/{TENTATIVAS})", flush=True)
                    try:
                        await nova_sessao(pg)
                        await anexar(pg, f["img"], f["cod"])
                    except Exception as e:
                        de_novo(f"anexo falhou: {str(e).splitlines()[0][:150]}")
                        await pg.keyboard.press("Escape")
                        await pg.goto(url)
                        await esperar_projeto(pg)
                        continue
                    if f.get("simples"):
                        print(f"{f['cod']}: tentativa com prompt SIMPLIFICADO (o áudio falhou antes)", flush=True)
                    texto = texto_pedido(modelo, formato, f["dur"], prompt_simples(f) if f.get("simples") else f["prompt"])
                    custo, dur_dita, trecho = await pedir(pg, texto)
                    if custo is None:
                        msg = trecho[-400:].replace("\n", " ")
                        historico(conta=conta, lote=nome, codigo=f["cod"], modelo=modelo, duracao_pedida=f["dur"],
                                  resultado="sem_confirmacao", obs=msg[:200])
                        de_novo(f"o agente não pediu confirmação (sem custo). Resposta: {msg[-250:]}")
                        continue
                    # o agente entendeu que o anexo é um VÍDEO (pegou o clipe errado): não gasta, refaz o anexo
                    if re.search(r"video'?s frame|attached video|existing video|vídeo anexado|do vídeo como", trecho, re.I):
                        await escolher(pg, "Rejeitar")
                        historico(conta=conta, lote=nome, codigo=f["cod"], modelo=modelo, duracao_pedida=f["dur"],
                                  custo_aviso=custo, resultado="rejeitado_anexo_video")
                        de_novo("o agente ia usar um VÍDEO como anexo (anexo errado): rejeitado")
                        continue
                    if dur_dita is None and modelo in CUSTO_S:          # o agente nem sempre diz: estima pelo custo
                        dur_txt = f"~{custo / CUSTO_S[modelo]:.0f} s pelo custo"
                    else:
                        dur_txt = f"{dur_dita or '?'} s"
                    info = f"custo {custo} créditos, duração {dur_txt} (pedi {f['dur']} s), teto {f['teto']}"
                    if a.orcar:
                        await escolher(pg, "Rejeitar")
                        fila.pop(0)
                        orcamento.append((f["cod"], custo, dur_dita))
                        print(f"{f['cod']}: {info} -> REJEITADO (orçamento)", flush=True)
                        historico(conta=conta, lote=nome, codigo=f["cod"], modelo=modelo, duracao_pedida=f["dur"],
                                  custo_aviso=custo, resultado="orcado")
                        continue
                    if custo > f["teto"] or (dur_dita and dur_dita > f["dur"] + 0.5):
                        await escolher(pg, "Rejeitar")
                        fila.pop(0)
                        print(f"{f['cod']}: {info} -> REJEITADO (acima do teto ou mais longo que o pedido)", flush=True)
                        historico(conta=conta, lote=nome, codigo=f["cod"], modelo=modelo, duracao_pedida=f["dur"],
                                  custo_aviso=custo, resultado="rejeitado_teto", obs=info)
                        continue
                    if teto_total and gasto_total + custo > teto_total:
                        await escolher(pg, "Rejeitar")
                        print(f"{f['cod']}: {info} -> REJEITADO: passaria do teto_total {teto_total}. Paro.", flush=True)
                        fila.clear()
                        break
                    n_gal = await pg.get_by_role("button", name="Abrir vídeo no editor").count()
                    n_mini = await pg.get_by_role("img", name="Miniatura do vídeo gerada").count()
                    await escolher(pg, "Aprovar")
                    print(f"{f['cod']}: {info} -> aprovado, gerando...", flush=True)
                    t0 = time.time()
                    if f["dest"].exists():
                        velho = saida / "_substituidos" / f"{f['cod']}_{int(time.time())}.mp4"
                        velho.parent.mkdir(parents=True, exist_ok=True)
                        f["dest"].replace(velho)
                    try:
                        dur_real, w, h = await esperar_e_baixar(pg, url, f["dest"], n_gal, n_mini, texto[:60])
                        resultado, obs = "ok", ""
                        c = parecido_com(f["dest"], f["img"])     # 27/11: 3 vídeos saíram do anexo da cena anterior
                        if c is not None and c < 0.7:
                            ruim = saida / "_anexo_errado" / f"{f['cod']}_{int(time.time())}.mp4"
                            ruim.parent.mkdir(parents=True, exist_ok=True)
                            f["dest"].replace(ruim)
                            resultado, obs = "anexo_errado", f"ANEXO: 1º quadro não é a imagem pedida (correlação {c:.2f})"
                    except Exception as e:
                        dur_real = w = h = None
                        resultado, obs = "falha", str(e)[:200]
                    if resultado == "ok":
                        fila.pop(0)
                    elif "REEMBOLSO" in obs or "ANEXO" in obs:      # reembolsado, ou gerado do anexo errado: de novo
                        de_novo(obs[:160])
                    else:
                        fila.pop(0)
                    await pg.goto(url)
                    await esperar_projeto(pg)
                    novo_sal, _ = await saldo(pg)
                    gasto = (sal - novo_sal) if (sal is not None and novo_sal is not None) else None
                    gasto_total += gasto if gasto is not None else custo
                    historico(conta=conta, lote=nome, codigo=f["cod"], modelo=modelo, duracao_pedida=f["dur"],
                              duracao_real=dur_real or "", custo_aviso=custo, saldo_antes=sal, saldo_depois=novo_sal,
                              gasto_real=gasto if gasto is not None else "", resultado=resultado, obs=obs)
                    if resultado == "ok":
                        feitos.append((f["cod"], dur_real, gasto))
                        print(f"{f['cod']}: OK em {time.time() - t0:.0f}s -> {f['dest'].relative_to(base)} "
                              f"({dur_real} s, {w}x{h}); gasto real {gasto} créditos (aviso {custo}); saldo {novo_sal}",
                              flush=True)
                        if dur_real and dur_real > f["dur"] + 1:
                            print(f"  ATENÇÃO: veio {dur_real} s, mais longo que os {f['dur']} s pedidos", flush=True)
                        if gasto is not None and gasto > custo:
                            print(f"  ATENÇÃO: gastou {gasto}, mais que o aviso ({custo})", flush=True)
                    else:
                        print(f"{f['cod']}: FALHA ({obs}); gasto real {gasto}; saldo {novo_sal}", flush=True)
                    sal = novo_sal
    print("\n== resumo")
    if a.orcar:
        for cod, c, d in orcamento:
            print(f"  {cod}: {c} créditos ({d or '?'} s)")
        print(f"  total orçado: {sum(c for _, c, _ in orcamento)} créditos (nada foi gasto)")
    else:
        for cod, d, g in feitos:
            print(f"  {cod}: {d} s, {g} créditos" + (f" ({g / d:.1f}/s)" if g and d else ""))
        print(f"  {len(feitos)} vídeo(s), {sum(d or 0 for _, d, _ in feitos):.1f} s, {gasto_total} créditos gastos")
    if fila:
        print(f"  faltaram {len(fila)}: {', '.join(f['cod'] for f in fila)} (sem saldo nas contas ou parada pelo teto)")
    if desistidos:
        print(f"  FALHARAM {TENTATIVAS}x (rode de novo ou mude o prompt): {', '.join(desistidos)}")


async def ver_contas():
    from playwright.async_api import async_playwright
    reg = ler(DADOS / "saldos.json", {})
    async with async_playwright() as pw:
        for conta in contas():
            try:
                async with Navegador(pw, conta) as nav:
                    await nav.pg.goto(HOME)
                    try:
                        await nav.pg.get_by_role("button", name="Detalhes da conta").first.wait_for(timeout=60000)
                    except Exception:
                        print(f"{conta}: sem acesso ao Flow (não logado ou sem o aviso inicial aceito: abra o Flow "
                              "nesse perfil uma vez)")
                        continue
                    await asyncio.sleep(3)
                    sal, volta = await saldo(nav.pg)
                    plano = "PRO" if "PRO" in await nav.pg.get_by_role("button", name="Detalhes da conta").first.inner_text() else "?"
            except Exception as e:
                print(f"{conta}: erro {str(e).splitlines()[0][:150]}")
                continue
            reg[conta] = {"saldo": sal, "renova": volta, "plano": plano, "lido": dt.datetime.now().isoformat(timespec="seconds")}
            print(f"{conta}: {sal} créditos ({plano}), renova {volta}")
    gravar(DADOS / "saldos.json", reg)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("contas")
    c.add_argument("--rapido", action="store_true")
    l = sub.add_parser("lote")
    l.add_argument("arquivo")
    l.add_argument("--so")
    l.add_argument("--refazer", action="store_true")
    l.add_argument("--conta")
    l.add_argument("--orcar", action="store_true")
    a = ap.parse_args()
    if a.cmd == "contas":
        if a.rapido:
            for k, v in ler(DADOS / "saldos.json", {}).items():
                print(f"{k}: {v['saldo']} créditos ({v['plano']}), renova {v['renova']} [lido {v['lido']}]")
        else:
            asyncio.run(ver_contas())
    else:
        arq = Path(a.arquivo).resolve()
        asyncio.run(rodar(a, ler(arq, None) or sys.exit(f"lote inválido: {arq}"), arq.parent))


if __name__ == "__main__":
    main()
