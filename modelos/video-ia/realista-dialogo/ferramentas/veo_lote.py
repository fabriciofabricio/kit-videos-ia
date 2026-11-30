"""Gera os clipes de vídeo (Veo) em lote pelo chat do Gemini web, com as contas do gemini/gemini.py.
Uso (dentro de iaN/):
  python ferramentas/veo_lote.py                    # gera todos os clipes de veo.json que ainda não existem
  python ferramentas/veo_lote.py --so V01,V02       # só esses
  python ferramentas/veo_lote.py --refazer --so V06 # gera de novo (o antigo vai para saida/cenas/_substituidas/)
  python ferramentas/veo_lote.py --esperar          # quando a janela de 5 h acaba, espera voltar e continua sozinho
  python ferramentas/veo_lote.py --cota             # mostra o uso das contas
  python ferramentas/veo_lote.py --contas principal --esperar   # só essas contas
veo.json: {"prefixo": "...", "sufixo": "...", "clipes": [{"id": "V01", "imagem": "imagens/V01.jpg", "prompt": "..."}]}
Saída: saida/cenas/<ID>_t1.mp4 (10 s, 720x1280, 24 fps, COM o som do Veo: as falas).
Cada clipe custa ~470 créditos (~20% da janela de 5 h de uma conta Pro). Achados: docs/VEO-PELO-GEMINI.md.
"""
import argparse, asyncio, importlib.util, json, random, shutil, sys, time
from datetime import timedelta
from pathlib import Path

PROJ = Path.cwd()
RAIZ = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("g", RAIZ / "gemini" / "gemini.py")
g = importlib.util.module_from_spec(spec); _argv = sys.argv; sys.argv = ["x"]; spec.loader.exec_module(g); sys.argv = _argv

CUSTO = 600          # créditos que precisam sobrar na janela (com 538 a Pro recusou; o clipe gasta ~470)
SAIDA = PROJ / "saida" / "cenas"


def restante(cli):
    j = (cli.usage_info or {}).get("current_5h") or {}
    return j.get("remaining_credits"), j.get("reset_at")


async def cota():
    for c in g.contas_ativas():
        try:
            cli = await g.abrir(c)
        except Exception as e:
            print(f"{c['nome']}: não abriu ({str(e)[:80]})"); continue
        try:
            ui = cli.usage_info or {}
            for k in ("current_5h", "weekly"):
                j = ui.get(k) or {}
                print(f"{c['nome']} {k}: {j.get('usage_percentage')}% usado, restam {j.get('remaining_credits')}, volta {g.quando(j.get('reset_at'))}")
        finally:
            await cli.close()


SO_CONTAS = None     # --contas A,B: só essas contas (as grátis não têm Veo testado)


SEM_VEO = set()      # contas que não entregaram vídeo nesta rodada (ex.: plano grátis sem Veo): saem do rodízio


def plano(nome):
    return (g.ler(g.ARQ_LIMITES, {}).get(nome, {}).get("plano") or "").upper()


def contas():
    """Pro primeiro; as grátis só entram quando a Pro está sem créditos na janela."""
    cs = [c for c in g.contas_ativas() if (not SO_CONTAS or c["nome"] in SO_CONTAS) and c["nome"] not in SEM_VEO]
    return sorted(cs, key=lambda c: 0 if "PRO" in plano(c["nome"]) or "ULTRA" in plano(c["nome"]) else 1)


async def pegar_conta(esperar):
    while True:
        for c in contas():
            if g.bloqueada_ate(c["nome"]):
                continue
            try:
                cli = await g.abrir(c)
            except Exception as e:
                print(f"  {c['nome']}: não abriu ({str(e)[:80]})"); continue
            rest, volta = restante(cli)
            if rest is not None and rest < CUSTO:
                print(f"  {c['nome']}: restam {rest} créditos na janela (precisa ~{CUSTO}); volta {g.quando(volta)}")
                g.marcar(c["nome"], bloqueada_ate=volta, motivo="veo: janela de 5 h sem créditos para vídeo")
                await cli.close(); continue
            sem = ((cli.usage_info or {}).get("weekly") or {})
            print(f"  limite {c['nome']}: janela 5 h restam {rest} créditos (volta {g.quando(volta)}); "
                  f"semana {sem.get('usage_percentage')}% usado, restam {sem.get('remaining_credits')}", flush=True)
            return c, cli
        prox = sorted(b for c in contas() if (b := g.bloqueada_ate(c["nome"])))
        if not contas():
            sys.exit("Nenhuma conta disponível para vídeo (todas fora do rodízio).")
        if not esperar or not prox:
            sys.exit("Nenhuma conta com créditos para vídeo agora." + (f" A primeira volta {prox[0]:%d/%m %H:%M}." if prox else "")
                     + " Rode de novo depois (ou use --esperar).")
        espera = max(60, (prox[0] - g.agora()).total_seconds() + 90)
        print(f"  todas sem créditos; esperando até {(g.agora() + timedelta(seconds=espera)):%d/%m %H:%M} ...", flush=True)
        await asyncio.sleep(espera)


async def gerar(cfg, clipe, cli, nome_conta, take):
    img = PROJ / clipe["imagem"]
    prompt = f"{cfg.get('prefixo', '')}{clipe['prompt']}{cfg.get('sufixo', '')}"
    cli.timeout = 600
    t0 = time.time()
    out = await cli.start_chat().send_message(prompt, files=[str(img)])
    seg = time.time() - t0
    texto = (out.text or "").strip()
    if not out.videos:
        lim = bool(g.RE_LIMITE.search(texto))
        g.historico([g.agora().isoformat(timespec="seconds"), nome_conta, "veo-" + PROJ.name, clipe["id"], "", "", "",
                     f"{seg:.0f}", "limite" if lim else "falha: " + texto[:80]])
        return "limite" if lim else "falha: " + texto[:160]
    tmp = SAIDA / f"_tmp_{clipe['id']}"
    tmp.mkdir(parents=True, exist_ok=True)
    await out.videos[0].save(path=str(tmp), filename=f"{clipe['id']}_t{take}")
    mp4 = next(iter(sorted(tmp.glob("*.mp4"))), None)
    if not mp4:
        return "falha: o vídeo não baixou"
    destino = SAIDA / f"{clipe['id']}_t{take}.mp4"
    shutil.move(str(mp4), destino)
    shutil.rmtree(tmp, ignore_errors=True)
    g.historico([g.agora().isoformat(timespec="seconds"), nome_conta, "veo-" + PROJ.name, clipe["id"], destino.name,
                 720, 1280, f"{seg:.0f}", "ok-video"])
    return f"ok {destino.relative_to(PROJ)} ({seg:.0f}s)"


async def main(a):
    global SO_CONTAS
    SO_CONTAS = set(a.contas.split(",")) if a.contas else None
    if a.cota:
        return await cota()
    cfg = json.loads((PROJ / a.arquivo).read_text(encoding="utf-8"))
    so = set(a.so.split(",")) if a.so else None
    fila = [c for c in cfg["clipes"] if not so or c["id"] in so]
    SAIDA.mkdir(parents=True, exist_ok=True)
    pend = []
    for c in fila:
        dest = SAIDA / f"{c['id']}_t1.mp4"
        if dest.exists():
            if not a.refazer:
                continue
            sub = SAIDA / "_substituidas"; sub.mkdir(exist_ok=True)
            shutil.move(str(dest), sub / f"{c['id']}_t1_{int(time.time())}.mp4")
        if not (PROJ / c["imagem"]).exists():
            print(f"{c['id']}: falta a imagem {c['imagem']}"); continue
        pend.append(c)
    print(f"{len(pend)} clipe(s) para gerar: {', '.join(c['id'] for c in pend)}")
    falhas = {}
    i = 0
    while i < len(pend):
        c = pend[i]
        conta, cli = await pegar_conta(a.esperar)
        try:
            print(f"{c['id']} na conta {conta['nome']} ...", flush=True)
            try:
                r = await gerar(cfg, c, cli, conta["nome"], 1)
            except Exception as e:
                r = ("limite" if g.RE_LIMITE.search(str(e)) or "UsageLimit" in type(e).__name__ else "falha: " + str(e)[:160])
            print(f"  {r}", flush=True)
            try:
                g.registrar_limites(conta["nome"], cli, esgotou=(r == "limite"), motivo="veo")
            except Exception:
                pass
        finally:
            await cli.close()
        if r == "limite":
            continue                       # mesma cena, próxima conta (ou espera)
        if r.startswith("falha") and "PRO" not in plano(conta["nome"]) and "ULTRA" not in plano(conta["nome"]):
            SEM_VEO.add(conta["nome"])         # conta grátis que não fez vídeo: sai do rodízio; o clipe volta para a fila
            print(f"  {conta['nome']} (grátis) não gerou vídeo; tirei do rodízio desta rodada.", flush=True)
            continue
        if r.startswith("falha"):
            falhas[c["id"]] = falhas.get(c["id"], 0) + 1
            if falhas[c["id"]] < 2:
                print("  tentando de novo uma vez ...")
                await asyncio.sleep(random.uniform(20, 40)); continue
        i += 1
        if i < len(pend):
            await asyncio.sleep(random.uniform(20, 50))
    print("fim.", "Falharam: " + ", ".join(k for k, v in falhas.items() if v >= 2) if any(v >= 2 for v in falhas.values()) else "")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--so"); ap.add_argument("--refazer", action="store_true"); ap.add_argument("--arquivo", default="veo.json")
    ap.add_argument("--esperar", action="store_true"); ap.add_argument("--contas"); ap.add_argument("--cota", action="store_true")
    asyncio.run(main(ap.parse_args()))
