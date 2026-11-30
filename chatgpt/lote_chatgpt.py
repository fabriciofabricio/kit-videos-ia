"""Modo lote do chatgpt.py: gera imagens pelo chat do ChatGPT num Chrome de verdade (perfil da conta), uma conversa por imagem.
Uso (na raiz do kit):  python chatgpt/chatgpt.py lote iaN/lote-gemini.json [--so C01,C02] [--refazer] [--conta NOME]
Lê o MESMO formato de lote do gemini/gemini.py (chats > imagens: codigo, prompt, anexos). Anexos: códigos já gerados na pasta de
saída (R1, C05) ou caminhos relativos ao lote. O ChatGPT entrega 1024x1536 (2:3); com "formato": "9:16" a imagem é recortada no
centro para 9:16 (a original fica em <saida>/_bruto/). A janela do Chrome precisa ficar aberta (pode minimizar) durante o lote.
"""
import asyncio, base64, io, json, random, re, shutil, sys, time
from pathlib import Path

import chatgpt as C

EXTS = (".jpg", ".png", ".jpeg", ".webp")
PREFIXO = "Generate one image now (do not ask questions, do not describe it, just create it).\n\n"
SUFIXO = ("\n\nOutput a tall vertical portrait image (1024x1536). Compose it so it still works when cropped to 9:16: keep the "
          "people and the key action inside the central 85% of the width.")
FLAGS = ["--disable-background-timer-throttling", "--disable-renderer-backgrounding",
         "--disable-backgrounding-occluded-windows", "--window-size=1200,900"]

# Tudo pela API interna do site (a página muda muito; a API da conversa é estável).
JS_CONV = """async (cid) => {
  const s = await (await fetch('/api/auth/session')).json();
  const r = await fetch('/backend-api/conversation/' + cid, {headers: {'Authorization': 'Bearer ' + s.accessToken}});
  if (!r.ok) return {erro: r.status};
  const cv = await r.json();
  const ms = Object.values(cv.mapping || {}).map(n => n.message).filter(Boolean)
    .sort((a, b) => (a.create_time || 0) - (b.create_time || 0));
  const imgs = [], textos = [];
  for (const m of ms) {
    if (m.author.role === 'user') continue;
    for (const p of (m.content.parts || [])) {
      if (p && typeof p === 'object' && p.content_type === 'image_asset_pointer' && m.status === 'finished_successfully')
        imgs.push({ap: p.asset_pointer, w: p.width, h: p.height});
      else if (typeof p === 'string' && p.trim() && m.author.role === 'assistant') textos.push(p.slice(0, 300));
    }
  }
  const ult = ms[ms.length - 1];
  return {imgs, texto: textos.join(' | '), fim: !!(ult && ult.author.role === 'assistant' && ult.status === 'finished_successfully'
          && ult.end_turn !== false)};
}"""
JS_BAIXAR = """async ([fid, cid]) => {
  const s = await (await fetch('/api/auth/session')).json();
  const H = {'Authorization': 'Bearer ' + s.accessToken};
  const j = await (await fetch('/backend-api/files/download/' + fid + '?conversation_id=' + cid + '&inline=false', {headers: H})).json();
  if (!j.download_url) return null;
  const r = await fetch(j.download_url, {credentials: 'include'});
  if (!r.ok) return null;
  const a = new Uint8Array(await r.arrayBuffer());
  let t = ''; for (let i = 0; i < a.length; i += 32768) t += String.fromCharCode.apply(null, a.subarray(i, i + 32768));
  return btoa(t);
}"""
JS_APAGAR = """async (cid) => {
  const s = await (await fetch('/api/auth/session')).json();
  const r = await fetch('/backend-api/conversation/' + cid, {method: 'PATCH',
    headers: {'Authorization': 'Bearer ' + s.accessToken, 'Content-Type': 'application/json'},
    body: JSON.stringify({is_visible: false})});
  return r.status;
}"""


async def apagar(pg, cids):
    """Apaga do ChatGPT as conversas usadas por uma imagem (só depois de a imagem estar salva na pasta)."""
    for cid in dict.fromkeys(c for c in cids if c):
        try:
            st = await W(pg.evaluate(JS_APAGAR, cid))
            print(f"    chat apagado no ChatGPT ({cid[:8]}…)" if st == 200 else f"    não apaguei o chat {cid} (HTTP {st})", flush=True)
        except Exception as e:
            print(f"    não apaguei o chat {cid}: {str(e)[:80]}", flush=True)


JS_PARADO = """() => !document.querySelector('[data-testid="stop-button"], button[aria-label^="Stop"]')"""


async def baixar(pg, ap, cid):
    fid = ap.split("://", 1)[-1]
    b64 = await pg.evaluate(JS_BAIXAR, [fid, cid])
    return base64.b64decode(b64) if b64 else None


def achar(codigo_ou_caminho, saida, base):
    p = (base / codigo_ou_caminho)
    if p.suffix and p.exists():
        return p
    for e in EXTS:
        q = saida / f"{codigo_ou_caminho}{e}"
        if q.exists():
            return q
    raise FileNotFoundError(f"anexo não encontrado: {codigo_ou_caminho}")


def gravar_imagem(dados, destino, formato):
    from PIL import Image
    bruto = destino.parent / "_bruto"
    bruto.mkdir(exist_ok=True)
    im = Image.open(io.BytesIO(dados)).convert("RGB")
    im.save(bruto / (destino.stem + ".png"))
    if formato == "9:16":
        w, h = im.size
        if w / h > 9 / 16 + 0.01:
            nw = round(h * 9 / 16)
            x = (w - nw) // 2
            im = im.crop((x, 0, x + nw, h))
    im.save(destino, quality=95)
    return im.size


class TravaDigitar:
    """Só UMA aba digita por vez, em TODOS os processos que usam o mesmo perfil (o Chrome é compartilhado: chatgpt.com_chrome).
    asyncio.Lock = abas deste processo; trava de arquivo = abas de outros processos."""
    def __init__(self, perfil):
        self.local = asyncio.Lock()
        self.arq = C.TravaArquivo(C.USO / f"{Path(perfil).name}.digitar.lock")

    async def __aenter__(self):
        await self.local.acquire()
        try:
            await self.arq.__aenter__()
        except BaseException:
            self.local.release()
            raise
        return self

    async def __aexit__(self, *e):
        self.arq.soltar()
        self.local.release()


def W(coro, s=30):
    """Toda chamada ao navegador com limite de tempo: nada pode travar o lote."""
    return asyncio.wait_for(coro, s)


async def conferir(pg, cid):
    """Estado da conversa pela API; baixa a imagem se ela já estiver pronta."""
    st = await W(pg.evaluate(JS_CONV, cid))
    if st.get("erro"):
        return None, st
    if st["imgs"]:
        dados = await W(baixar(pg, st["imgs"][-1]["ap"], cid), 120)
        return dados, st
    return None, st


async def gerar(pg, prompt, anexos, estado, trava, timeout_s=480):
    async with trava:
        r = await _enviar(pg, prompt, anexos, estado)
    if r is not None:
        return r
    return await _esperar(pg, estado, timeout_s)


async def _enviar(pg, prompt, anexos, estado):
    await W(pg.bring_to_front())
    await W(pg.goto("https://chatgpt.com/", wait_until="domcontentloaded", timeout=90000), 100)
    caixa = pg.locator("#prompt-textarea, div.ProseMirror[contenteditable=true]").first
    await W(caixa.wait_for(state="visible", timeout=120000), 130)   # Cloudflare passa sozinho com a janela aberta
    await W(caixa.click(timeout=15000))
    await W(pg.keyboard.press("Control+A")); await W(pg.keyboard.press("Delete"))   # rascunho que tenha sobrado
    if anexos:
        await W(pg.locator('input[type="file"][accept="image/*"][multiple]').first.set_input_files(
            [str(a) for a in anexos], timeout=60000), 70)
        await asyncio.sleep(3)
    await W(caixa.click(timeout=15000))
    await W(pg.keyboard.insert_text(PREFIXO + prompt + SUFIXO), 60)
    # nov/2026: o botão (button[aria-label="Send"], type=submit) fica habilitado mesmo com os anexos ainda subindo, e o
    # clique nessa hora é ignorado em silêncio. Por isso: clica e confere se o campo esvaziou; se não, espera e tenta de novo.
    envio = pg.locator('[data-testid="send-button"]:visible, button[aria-label="Send"]:visible, '
                       '#composer-submit-button:visible, form button[type="submit"]:visible').first
    enviado = False
    for tent in range(40):
        await asyncio.sleep(3)
        try:
            if await W(envio.count()) and await W(envio.is_enabled(timeout=5000)):
                await W(envio.click(timeout=15000, no_wait_after=True))
            elif tent % 2:
                await W(caixa.click(timeout=15000)); await W(pg.keyboard.press("End")); await W(pg.keyboard.press("Enter"))
        except Exception:
            pass
        await asyncio.sleep(2)
        try:
            resto = (await W(caixa.inner_text())).strip()
        except Exception:
            resto = ""
        if "/c/" in pg.url or len(resto) < 20:
            enviado = True
            break
    if not enviado:
        return None, "o prompt não foi enviado em 2 min (anexos não subiram?)"
    print(f"    [{estado.get('cod')}] enviado", flush=True)
    await asyncio.sleep(random.uniform(6, 15))          # intervalo humano antes da próxima aba digitar
    return None


# a página avisa quando a resposta termina (texto de acessibilidade "Response complete"); olhar a página não gasta nada
JS_PRONTO = """() => document.body.innerText.includes('Response complete')"""
# a imagem gerada já fica carregada na página (blob, tamanho cheio 1024x1536): ler daqui não faz pedido nenhum ao servidor
JS_IMG_PAGINA = """async () => {
  const i = [...document.querySelectorAll('img[alt^="Generated image"]')].filter(i => i.complete && i.naturalWidth >= 1000).pop();
  if (!i) return null;
  const a = new Uint8Array(await (await fetch(i.src)).arrayBuffer());
  let t = ''; for (let k = 0; k < a.length; k += 32768) t += String.fromCharCode.apply(null, a.subarray(k, k + 32768));
  return btoa(t);
}"""


async def _esperar(pg, estado, timeout_s):
    """Olha a página a cada 4 s e só consulta a API quando ela diz que terminou (ou a cada 45 s, por garantia).
    Consultar a API a cada poucos segundos em várias abas dá HTTP 429 (pedidos demais) e cara de robô."""
    t0, aviso, ult_api, espera_api, pronto_em = time.time() - 10, 0, time.time(), 120, None
    while time.time() - t0 < timeout_s:
        await asyncio.sleep(4)
        # a URL passa por um id provisório ("/c/local-chatgpt%3A...") antes do definitivo: só vale um UUID de verdade
        m = re.search(r"/c/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})", pg.url)
        if m and m.group(1) != estado.get("cid"):
            estado["cid"] = m.group(1)
            print(f"    [{estado.get('cod')}] conversa {estado['cid']}", flush=True)
        if not estado.get("cid"):
            continue
        try:
            pronto = await W(pg.evaluate(JS_PRONTO))
        except Exception:
            pronto = False
        agora = time.time()
        if pronto:
            pronto_em = pronto_em or agora
            try:
                b64 = await W(pg.evaluate(JS_IMG_PAGINA), 60)
            except Exception:
                b64 = None
            if b64:
                return base64.b64decode(b64), "ok"
        # API só como último recurso: a página disse "pronto" há 40 s e não há imagem, ou passou muito tempo
        if not ((pronto_em and agora - pronto_em > 40 and agora - ult_api > 40) or agora - ult_api > espera_api):
            continue
        ult_api = agora
        try:
            dados, st = await conferir(pg, estado["cid"])
        except asyncio.TimeoutError:
            print(f"    [{estado.get('cod')}] (consulta demorou; tentando de novo)", flush=True); continue
        if st.get("erro") == 429:
            espera_api = min(espera_api * 2, 240)
            ult_api = agora + random.uniform(20, 40)          # recua antes da próxima consulta
            print(f"    [{estado.get('cod')}] ChatGPT pediu calma (429); próxima consulta em ~{espera_api:.0f}s", flush=True)
            continue
        if dados:
            return dados, "ok"
        if agora - t0 > aviso + 60:
            aviso = agora - t0
            print(f"    [{estado.get('cod')}] {aviso:.0f}s: imagens={len(st.get('imgs') or [])} fim={st.get('fim')}", flush=True)
        if st.get("fim") and not st.get("imgs") and pronto and agora - t0 > 60:
            return None, "sem imagem: " + st.get("texto", "")[:300]
    return None, "tempo esgotado"


async def rodar(a, lote, base, conta):
    saida = base / lote.get("saida", "imagens")
    saida.mkdir(parents=True, exist_ok=True)
    so = set(a.so.split(",")) if a.so else None
    fila = []
    for chat in lote["chats"]:
        for img in chat["imagens"]:
            if so and img["codigo"] not in so:
                continue
            dest = saida / f"{img['codigo']}.jpg"
            existentes = [saida / f"{img['codigo']}{e}" for e in EXTS if (saida / f"{img['codigo']}{e}").exists()]
            if existentes and not a.refazer:
                continue
            fila.append((chat, img, dest, existentes))
    print(f"{len(fila)} imagem(ns) para gerar na conta {conta['nome']}: {', '.join(i['codigo'] for _, i, _, _ in fila)}")
    if not fila:
        return

    abas = max(1, min(getattr(a, "abas", 3) or 3, len(fila)))
    print(f"{abas} aba(s) em paralelo.", flush=True)

    numero = {id(item): n for n, item in enumerate(fila, 1)}
    cont = {"ok": 0, "falha": 0}
    pendentes = list(fila)          # o que falta; volta a encher se o Chrome for fechado por outro programa no meio

    async def acao(br, ctx, proc):
        fila_q = asyncio.Queue()
        for item in pendentes:
            fila_q.put_nowait((numero[id(item)], item))
        pendentes.clear()
        trava = TravaDigitar(conta["perfil"])

        async def trabalhador(pg):
            while not fila_q.empty():
                if proc.poll() is not None:
                    return
                n, item = fila_q.get_nowait()
                chat, img, dest, existentes = item
                for e in [e for e in existentes if e.exists()]:
                    sub = saida / "_substituidas"; sub.mkdir(exist_ok=True)
                    shutil.move(str(e), sub / f"{e.stem}-{time.strftime('%Y%m%d-%H%M%S')}{e.suffix}")
                anexos = [achar(x, saida, base) for x in (chat.get("anexos") or []) + (img.get("anexos") or [])]
                prompt = img["prompt"] if not chat.get("contexto") else chat["contexto"].replace("Reply only ok.", "") + "\n\n" + img["prompt"]
                print(f"[{n}/{len(fila)}] {img['codigo']} ({len(anexos)} anexo(s))...", flush=True)
                t0, res, msg, cids = time.time(), None, "", []
                for tentativa in range(2):
                    if proc.poll() is not None:
                        break
                    estado = {"cod": img["codigo"]}
                    try:
                        dados, msg = await asyncio.wait_for(gerar(pg, prompt, anexos, estado, trava), 900)
                    except Exception as e:
                        dados, msg = None, f"erro: {type(e).__name__} {str(e)[:200]}"
                    if not dados and estado.get("cid"):        # a imagem pode ter saído mesmo assim: recupera antes de refazer
                        try:
                            dados, _ = await conferir(pg, estado["cid"])
                            if dados:
                                print(f"    [{img['codigo']}] recuperada da conversa", flush=True)
                        except Exception:
                            pass
                    cids.append(estado.get("cid"))
                    if dados:
                        tam = gravar_imagem(dados, dest, img.get("formato") or lote.get("formato", "9:16"))
                        res = f"ok: {dest.name} {tam[0]}x{tam[1]} ({time.time() - t0:.0f}s)"
                        if not getattr(a, "manter_chats", False):
                            await apagar(pg, cids)
                        break
                    print(f"    [{img['codigo']}] falhou: {msg}", flush=True)
                    if "limit" in msg.lower() or "limite" in msg.lower():
                        break
                    await asyncio.sleep(random.uniform(15, 30))
                if not res and proc.poll() is not None:      # o Chrome caiu (fechado por outro programa): não é falha
                    print(f"    [{img['codigo']}] o Chrome foi fechado no meio: volta para a fila", flush=True)
                    pendentes.append(item)
                    return
                print(f"    {res or 'FALHA ' + img['codigo']}", flush=True)
                C.historico(conta["nome"], "imagem", lote.get("nome", ""), img["codigo"], "ok" if res else "falha",
                            obs=(res or msg)[:120])
                cont["ok" if res else "falha"] += 1
                await asyncio.sleep(random.uniform(*lote.get("pausa_ab_s", [3, 10])))

        # abas SEMPRE próprias: o Chrome pode ter sido aberto por outro lote (as abas dele não são nossas)
        pgs = [await ctx.new_page() for _ in range(abas)]
        try:
            await asyncio.gather(*(trabalhador(pg) for pg in pgs))
            while not fila_q.empty():                      # sobrou na fila porque o Chrome caiu
                pendentes.append(fila_q.get_nowait()[1])
            if not pendentes:
                await _fim(pgs[0])
        finally:
            for q in pgs:
                try:
                    await q.close()
                except Exception:
                    pass

    async def _fim(pg):
        try:
            r = await pg.evaluate(C.JS_LIMITES)
            if r.get("logado"):
                lei = C.registrar_limites(conta["nome"], r)
                im = lei["limites"].get("image_gen") or {}
                print(f"Imagens restantes na conta: {im.get('restam')} (volta {C.local(im.get('volta'))})")
        except Exception:
            pass

    for rodada in range(1, 7):
        try:
            await C.com_chrome(Path(conta["perfil"]), ["about:blank"], True, acao, extra=FLAGS)
        except Exception as e:                             # Chrome fechado por fora no meio da conexão etc.
            if not pendentes and rodada > 1:
                raise
            print(f"(Chrome indisponível: {str(e)[:150]})", flush=True)
            if not pendentes:
                pendentes.extend(i for i in fila if not i[2].exists())
        if not pendentes:
            break
        print(f"(retomando {len(pendentes)} imagem(ns) em outro Chrome: {', '.join(i[1]['codigo'] for i in pendentes)})", flush=True)
        await asyncio.sleep(8)
    print(f"Resumo: {cont['ok']} ok, {cont['falha']} falha(s)" + (f", {len(pendentes)} não feitas" if pendentes else "") + ".")


def cmd_lote(a):
    arq = Path(a.arquivo).resolve()
    lote = json.loads(arq.read_text(encoding="utf-8"))
    contas = [c for c in C.contas_cfg()["contas"] if c.get("ativa", True) and (not a.conta or c["nome"] == a.conta)]
    if not contas:
        sys.exit("Nenhuma conta ativa (python chatgpt/chatgpt.py contas).")
    asyncio.run(rodar(a, lote, arq.parent, contas[0]))
