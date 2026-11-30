# -*- coding: utf-8 -*-
"""Métricas + roteiro de TODOS os vídeos de um canal do YouTube (Shorts, vídeos e lives).

Uso:
    python referencias/canal.py https://www.youtube.com/@QOVESStudio --saida referencias/qoves
Opções:
    --atualizar        busca de novo as métricas de todos (os roteiros já baixados são mantidos)
    --abas X           quais abas coletar: shorts (padrão), videos, streams ou várias (ex.: shorts,videos)
    --limite N         só os N mais recentes de cada aba (para testar)
    --pausa S          segundos entre vídeos (padrão 3; aumente se o YouTube bloquear)
    --cookies chrome   usa os cookies do navegador (se o YouTube pedir "confirme que não é um robô")
    --so-relatorio     não baixa nada; só refaz CSV, RESUMO.md e roteiros a partir do cache

Pode parar e rodar de novo quando quiser: o que já foi baixado fica em <saida>/dados/<id>.json e é pulado.

Saída (<saida>/):
    RESUMO.md                 visão geral: médias, rankings (views, comentários, momento atual), duração x views
    metricas.csv              1 linha por vídeo (abre no Excel: separador ; e vírgula decimal)
    roteiros/shorts/*.md      título + métricas + roteiro com tempo frase a frase + texto corrido + descrição
    roteiros/videos/*.md      idem para vídeos longos (e lives)
    dados/<id>.json           cache bruto (métricas + frases com tempo)
"""
import argparse
import csv
import json
import re
import statistics as st
import sys
import time
import unicodedata
from datetime import date, datetime
from pathlib import Path

import yt_dlp

LIMITE = ("not a bot", "429", "rate-limited", "try again later")  # sinais de bloqueio temporário do YouTube
ABAS = {"shorts": "short", "videos": "video", "streams": "live"}
NOME_TIPO = {"short": "Short", "video": "Vídeo", "live": "Live"}


# ---------------------------------------------------------------- utilidades
def slug(t, n=60):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t[:n].strip("-") or "sem-titulo"


def n_br(x, casas=0):
    if x is None:
        return "–"
    s = f"{x:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def tempo(s):
    s = int(round(s or 0))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def data_br(d):
    return f"{d[6:8]}/{d[4:6]}/{d[:4]}" if d else "–"


# ---------------------------------------------------------------- coleta
def ydl(cookies=None):
    op = {"quiet": True, "no_warnings": True, "skip_download": True, "ignoreerrors": False}
    if cookies:
        op["cookiesfrombrowser"] = (cookies,)
    return yt_dlp.YoutubeDL(op)


def listar(y, canal, limite, abas):
    canal = canal.rstrip("/")
    canal = re.sub(r"/(videos|shorts|streams|featured)$", "", canal)
    todos = []
    for aba, tipo in ABAS.items():
        if aba not in abas:
            continue
        try:
            info = y.extract_info(f"{canal}/{aba}", download=False, process=False)
            ents = list(info.get("entries") or [])
        except yt_dlp.utils.DownloadError:
            ents = []  # canal sem essa aba
        if limite:
            ents = ents[:limite]
        for e in ents:
            if e and e.get("id"):
                todos.append({"id": e["id"], "tipo": tipo, "titulo": e.get("title") or ""})
        print(f"  {aba}: {len(ents)}", flush=True)
    return todos


def escolher_legenda(info):
    """Prefere legenda manual em inglês; senão a automática original."""
    subs, auto = info.get("subtitles") or {}, info.get("automatic_captions") or {}
    for k in ("en", "en-US", "en-GB", "en-CA"):
        if subs.get(k):
            return "manual", subs[k]
    for k in subs:
        if k.startswith("en"):
            return "manual", subs[k]
    for k in ("en-orig", "en"):
        if auto.get(k):
            return "automática", auto[k]
    lang = info.get("language")
    if lang:  # canal em outro idioma: legenda no idioma original
        for k in (f"{lang}-orig", lang):
            if subs.get(k):
                return "manual", subs[k]
            if auto.get(k):
                return "automática", auto[k]
    return None, None


def frases(json3):
    """json3 do YouTube -> lista de frases [{ini, fim, txt}] cortadas na pontuação."""
    toks = []
    for e in json3.get("events", []):
        t0 = e.get("tStartMs", 0)
        fim_ev = t0 + (e.get("dDurationMs") or 0)
        for s in e.get("segs") or []:
            txt = (s.get("utf8") or "").replace("\n", " ")
            if not txt.strip():
                continue
            if s.get("tOffsetMs") is None and len(txt.split()) > 1:  # legenda manual: linha inteira
                for w in txt.split():
                    toks.append([w, t0 / 1000, fim_ev / 1000])
            else:
                toks.append([txt.strip(), (t0 + (s.get("tOffsetMs") or 0)) / 1000, fim_ev / 1000])
    toks = [t for t in toks if not re.fullmatch(r"\[.*?\]", t[0])]  # [Music], [Applause]
    out, cur = [], []
    for i, (w, t, fe) in enumerate(toks):
        if cur and t - cur[-1][2] > 1.5:  # pausa longa fecha a frase
            out.append(cur); cur = []
        prox = toks[i + 1][1] if i + 1 < len(toks) else fe
        cur.append([w, t, min(prox, fe) if prox > t else fe])
        if re.search(r"[.?!…]\"?$", w) or len(cur) >= 28:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return [{"ini": round(c[0][1], 2), "fim": round(c[-1][2], 2),
             "txt": re.sub(r"\s+", " ", " ".join(x[0] for x in c)).strip()} for c in out]


def baixar(y, item, inscritos_ref):
    info = y.extract_info(f"https://www.youtube.com/watch?v={item['id']}", download=False)
    tipo_leg, fmts = escolher_legenda(info)
    fr = []
    if fmts:
        url = next((f["url"] for f in fmts if f.get("ext") == "json3"), None)
        if url:
            for tent in range(3):
                try:
                    fr = frases(json.loads(y.urlopen(url).read()))
                    break
                except Exception as ex:  # 429 na legenda: espera e tenta de novo
                    if tent == 2:
                        print(f"    legenda falhou: {ex}", flush=True)
                        tipo_leg = None
                    time.sleep(20 * (tent + 1))
    return {
        "id": item["id"], "tipo": item["tipo"],
        "titulo": info.get("title") or item["titulo"],
        "data": info.get("upload_date"), "duracao": info.get("duration"),
        "views": info.get("view_count"), "likes": info.get("like_count"), "comentarios": info.get("comment_count"),
        "inscritos": info.get("channel_follower_count") or inscritos_ref,
        "canal": info.get("channel"), "canal_url": info.get("channel_url"),
        "descricao": info.get("description") or "", "tags": info.get("tags") or [],
        "legenda": tipo_leg, "frases": fr,
        "coletado": date.today().isoformat(),
    }


def coletar(a, pasta):
    dados = pasta / "dados"
    dados.mkdir(parents=True, exist_ok=True)
    y = ydl(a.cookies)
    print("Listando o canal...", flush=True)
    itens = listar(y, a.canal, a.limite, a.abas)
    (pasta / "lista.json").write_text(json.dumps(itens, ensure_ascii=False, indent=1), encoding="utf-8")
    vistos, fazer = set(), []
    for it in itens:
        if it["id"] in vistos:
            continue
        vistos.add(it["id"])
        f = dados / f"{it['id']}.json"
        if f.exists() and not a.atualizar and "erro" not in json.loads(f.read_text(encoding="utf-8")):
            continue  # já baixado (os que deram erro são tentados de novo)
        fazer.append(it)
    print(f"{len(vistos)} vídeos no canal, {len(fazer)} para baixar agora.", flush=True)
    inscritos, falhas_seg, n = None, 0, 0
    while n < len(fazer):
        it = fazer[n]
        n += 1
        f = dados / f"{it['id']}.json"
        antigo = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
        if antigo and antigo.get("erro"):
            antigo = None
        try:
            if antigo and antigo.get("frases"):  # --atualizar: só métricas, mantém o roteiro
                info = y.extract_info(f"https://www.youtube.com/watch?v={it['id']}", download=False)
                for k, ki in (("views", "view_count"), ("likes", "like_count"), ("comentarios", "comment_count"),
                              ("inscritos", "channel_follower_count"), ("titulo", "title")):
                    antigo[k] = info.get(ki) or antigo.get(k)
                antigo["coletado"] = date.today().isoformat()
                reg = antigo
            else:
                reg = baixar(y, it, inscritos)
            inscritos = reg.get("inscritos") or inscritos
            f.write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")
            falhas_seg = 0
            print(f"[{n}/{len(fazer)}] {it['tipo']:5} {n_br(reg.get('views')):>12} views  "
                  f"{len(reg['frases']):3} frases  {reg['titulo'][:60]}", flush=True)
        except yt_dlp.utils.DownloadError as ex:
            msg = str(ex)
            if any(k in msg for k in LIMITE):
                falhas_seg += 1
                if falhas_seg > 7:
                    print("Bloqueado por mais de 1 h. Rode de novo mais tarde (continua de onde parou) ou use --cookies chrome.")
                    return
                print(f"[{n}/{len(fazer)}] YouTube limitou ({falhas_seg}x). Esperando 10 min e tentando o mesmo vídeo...",
                      flush=True)
                time.sleep(600)
                n -= 1  # tenta o mesmo vídeo de novo
                continue
            # vídeo privado, só para membros, removido...
            f.write_text(json.dumps({"id": it["id"], "tipo": it["tipo"], "titulo": it["titulo"], "erro": msg[:300]},
                                    ensure_ascii=False), encoding="utf-8")
            print(f"[{n}/{len(fazer)}] indisponível: {it['titulo'][:60]}", flush=True)
        time.sleep(a.pausa)


# ---------------------------------------------------------------- relatório
def calc(r, hoje):
    v, l, c = r.get("views") or 0, r.get("likes"), r.get("comentarios")
    dias = max(1, (hoje - datetime.strptime(r["data"], "%Y%m%d").date()).days) if r.get("data") else None
    pal = sum(len(f["txt"].split()) for f in r["frases"])
    fala = sum(f["fim"] - f["ini"] for f in r["frases"])
    r["_like"] = 100 * l / v if v and l is not None else None
    r["_com"] = 100 * c / v if v and c is not None else None
    r["_eng"] = 100 * ((l or 0) + (c or 0)) / v if v else None
    r["_vdia"] = v / dias if dias else None
    r["_vxi"] = v / r["inscritos"] if r.get("inscritos") else None
    r["_pal"] = pal
    r["_ppm"] = 60 * pal / fala if fala > 5 else None
    r["_1fala"] = r["frases"][0]["ini"] if r["frases"] else None
    return r


def arquivo_roteiro(r):
    sub = "shorts" if r["tipo"] == "short" else "videos"
    return f"roteiros/{sub}/{r.get('data') or '00000000'}_{r['id']}_{slug(r['titulo'])}.md"


def escrever_roteiro(pasta, r, rank):
    p = pasta / r["_arq"]
    p.parent.mkdir(parents=True, exist_ok=True)
    L = [f"# {r['titulo']}", "",
         f"**{NOME_TIPO[r['tipo']]}** · {data_br(r.get('data'))} · {tempo(r.get('duracao'))} · "
         f"[ver no YouTube](https://www.youtube.com/watch?v={r['id']}) · #{rank} em views no canal", "",
         "| Views | Likes | Comentários | Engajamento | Views/dia | Views ÷ inscritos |",
         "|---:|---:|---:|---:|---:|---:|",
         f"| {n_br(r.get('views'))} | {n_br(r.get('likes'))} | {n_br(r.get('comentarios'))} | "
         f"{n_br(r['_eng'], 2)}% | {n_br(r['_vdia'])} | {n_br(r['_vxi'], 2)}× |", "",
         f"**Ritmo:** {r['_pal']} palavras · {n_br(r['_ppm'])} palavras/min · 1ª fala em "
         f"{n_br(r['_1fala'], 1) if r['_1fala'] is not None else '–'} s · legenda {r.get('legenda') or 'indisponível'}"
         f" · coletado em {r.get('coletado', '–')}", ""]
    fr = r["frases"]
    if fr:
        L += ["## Roteiro", "", "| # | Tempo | Fala |", "|---|---|---|"]
        for i, f in enumerate(fr):
            rot = "GANCHO" if i == 0 else ("FECHAMENTO" if i == len(fr) - 1 and len(fr) > 2 else "")
            L.append(f"| {i + 1}{' ' + rot if rot else ''} | {tempo(f['ini'])}–{tempo(f['fim'])} | "
                     f"{f['txt'].replace('|', '/')} |")
        L += ["", "## Texto corrido", "", " ".join(f["txt"] for f in fr), ""]
    else:
        L += ["## Roteiro", "", "_Sem legenda disponível (vídeo sem fala ou legenda bloqueada)._", ""]
    if r.get("descricao", "").strip():
        L += ["## Descrição do vídeo", "", "```", r["descricao"].strip(), "```", ""]
    if r.get("tags"):
        L += ["**Tags:** " + ", ".join(r["tags"]), ""]
    p.write_text("\n".join(L), encoding="utf-8")


def linha_top(r, i, extra=""):
    return (f"| {i} | [{r['titulo'].replace('|', '/')[:80]}]({r['_arq']}) | {data_br(r.get('data'))} | "
            f"{tempo(r.get('duracao'))} | {n_br(r.get('views'))} | {n_br(r.get('likes'))} | "
            f"{n_br(r.get('comentarios'))} | {n_br(r['_eng'], 2)}% |{extra}")


def tabela(titulo, regs, extra_cab="", extra_fn=None, nota=""):
    cab = "| # | Título (abre o roteiro) | Data | Duração | Views | Likes | Coment. | Engaj. |" + extra_cab
    sep = "|---|---|---|---:|---:|---:|---:|---:|" + ("---:|" * extra_cab.count("|"))
    L = [f"## {titulo}", ""] + ([nota, ""] if nota else []) + [cab, sep]
    L += [linha_top(r, i + 1, (f" {extra_fn(r)} |" if extra_fn else "")) for i, r in enumerate(regs)]
    return L + [""]


def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None


def relatorio(pasta, abas):
    tipos = {ABAS[x] for x in abas}
    hoje = date.today()
    regs, erros = [], 0
    for f in sorted((pasta / "dados").glob("*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        if r.get("erro"):
            erros += r.get("tipo") in tipos
            continue
        if r.get("tipo") in tipos:
            regs.append(calc(r, hoje))
    if not regs:
        print("Nada coletado ainda."); return
    regs.sort(key=lambda r: r.get("views") or 0, reverse=True)
    for i, r in enumerate(regs):
        r["_rank"] = i + 1
        r["_arq"] = arquivo_roteiro(r)
    # limpa roteiros antigos com nome diferente (título mudou) e escreve os atuais
    validos = {(pasta / r["_arq"]).resolve() for r in regs}
    for p in (pasta / "roteiros").glob("*/*.md"):
        if p.resolve() not in validos:
            p.unlink()
    for r in regs:
        escrever_roteiro(pasta, r, r["_rank"])

    # CSV (Excel BR)
    cols = ["rank_views", "tipo", "data", "titulo", "views", "likes", "comentarios", "like_%", "coment_%", "engaj_%",
            "views_por_dia", "views_x_inscritos", "duracao_s", "palavras", "palavras_min", "legenda", "link", "roteiro"]
    num = lambda x, c=2: "" if x is None else (f"{x:.{c}f}".replace(".", ",") if isinstance(x, float) else str(x))
    with open(pasta / "metricas.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(cols)
        for r in regs:
            w.writerow([r["_rank"], NOME_TIPO[r["tipo"]], data_br(r.get("data")), r["titulo"], r.get("views"),
                        r.get("likes"), r.get("comentarios"), num(r["_like"], 3), num(r["_com"], 3), num(r["_eng"], 3),
                        num(r["_vdia"], 0), num(r["_vxi"], 3), r.get("duracao"), r["_pal"], num(r["_ppm"], 0),
                        r.get("legenda") or "", f"https://www.youtube.com/watch?v={r['id']}", r["_arq"]])

    # RESUMO.md
    canal = regs[0].get("canal") or "Canal"
    insc = max((r.get("inscritos") or 0) for r in regs)
    sh = [r for r in regs if r["tipo"] == "short"]
    lg = [r for r in regs if r["tipo"] != "short"]
    L = [f"# {canal} — métricas e roteiros", "",
         f"Coletado em {data_br(hoje.strftime('%Y%m%d'))} · {n_br(insc)} inscritos · {len(regs)} vídeos "
         + (f"({len(sh)} Shorts, {len(lg)} vídeos/lives) · " if lg else "(só Shorts) · ") + f"{n_br(sum(r.get('views') or 0 for r in regs))} views somadas"
         + (f" · {erros} indisponíveis" if erros else ""), "",
         "Tabela completa (filtre e ordene no Excel): [metricas.csv](metricas.csv). Cada título abaixo abre o roteiro.", "",
         "**Como ler:** *Engaj.* = (likes + comentários) ÷ views. *Views/dia* = views ÷ dias desde a postagem "
         "(mostra o que ainda está crescendo). *Views ÷ inscritos* acima de 1 = o vídeo saiu da bolha do canal.", "",
         "## Visão geral (medianas)", "",
         "| Tipo | Vídeos | Views (mediana) | Views (média) | Engaj. | Coment./view | Duração | Palavras/min | 1ª fala |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for nome, g in (("Shorts", sh), ("Vídeos/lives", lg)):
        if g:
            L.append(f"| {nome} | {len(g)} | {n_br(med(r.get('views') for r in g))} | "
                     f"{n_br(st.mean(r.get('views') or 0 for r in g))} | {n_br(med(r['_eng'] for r in g), 2)}% | "
                     f"{n_br(med(r['_com'] for r in g), 3)}% | {tempo(med(r.get('duracao') for r in g))} | "
                     f"{n_br(med(r['_ppm'] for r in g))} | {n_br(med(r['_1fala'] for r in g), 1)} s |")
    L.append("")
    if sh:
        L += tabela("Top 30 Shorts por views", sh[:30])
        corte = med(r.get("views") for r in sh) or 0
        conv = sorted([r for r in sh if (r.get("views") or 0) >= corte and r["_com"] is not None],
                      key=lambda r: r["_com"], reverse=True)[:20]
        L += tabela("Top 20 Shorts que mais geram comentários", conv, " Coment./view |",
                    lambda r: f"{n_br(r['_com'], 3)}%", f"Só Shorts acima da mediana de views ({n_br(corte)}).")
        rec = [r for r in sh if r.get("data") and (hoje - datetime.strptime(r["data"], "%Y%m%d").date()).days <= 365]
        rec.sort(key=lambda r: r["_vdia"] or 0, reverse=True)
        L += tabela("Top 20 Shorts do último ano por views/dia (o que funciona agora)", rec[:20], " Views/dia |",
                    lambda r: n_br(r["_vdia"]))
        # duração x views
        faixas = [(0, 30), (30, 45), (45, 60), (60, 90), (90, 10 ** 6)]
        L += ["## Shorts: duração x views", "", "| Duração | Vídeos | Views (mediana) | Engaj. (mediana) |",
              "|---|---:|---:|---:|"]
        for a, b in faixas:
            g = [r for r in sh if r.get("duracao") is not None and a <= r["duracao"] < b]
            if g:
                rot = f"{a}–{b} s" if b < 10 ** 6 else f"{a}+ s"
                L.append(f"| {rot} | {len(g)} | {n_br(med(r.get('views') for r in g))} | "
                         f"{n_br(med(r['_eng'] for r in g), 2)}% |")
        L.append("")
    if lg:
        L += tabela("Top 20 vídeos longos por views", lg[:20])
    # por ano
    anos = sorted({r["data"][:4] for r in regs if r.get("data")}, reverse=True)
    L += ["## Por ano", "", "| Ano | Shorts | Views Shorts (mediana) |" + (" Vídeos | Views vídeos (mediana) |" if lg else ""),
          "|---|---:|---:|" + ("---:|---:|" if lg else "")]
    for an in anos:
        s_ = [r for r in sh if (r.get("data") or "").startswith(an)]
        l_ = [r for r in lg if (r.get("data") or "").startswith(an)]
        L.append(f"| {an} | {len(s_)} | {n_br(med(r.get('views') for r in s_))} |"
                 + (f" {len(l_)} | {n_br(med(r.get('views') for r in l_))} |" if lg else ""))
    L.append("")
    (pasta / "RESUMO.md").write_text("\n".join(L), encoding="utf-8")
    sem = sum(1 for r in regs if not r["frases"])
    print(f"Relatório: {len(regs)} vídeos ({len(sh)} Shorts, {len(lg)} longos), {sem} sem roteiro, {erros} indisponíveis.")
    print(f"  {pasta / 'RESUMO.md'}\n  {pasta / 'metricas.csv'}\n  {pasta / 'roteiros'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("canal", nargs="?", help="link do canal (ex.: https://www.youtube.com/@QOVESStudio)")
    ap.add_argument("--saida", required=True)
    ap.add_argument("--atualizar", action="store_true")
    ap.add_argument("--limite", type=int)
    ap.add_argument("--pausa", type=float, default=3.0)
    ap.add_argument("--cookies")
    ap.add_argument("--abas", default="shorts")
    ap.add_argument("--so-relatorio", action="store_true")
    a = ap.parse_args()
    a.abas = [x.strip() for x in a.abas.split(",") if x.strip() in ABAS] or ["shorts"]
    pasta = Path(a.saida)
    if not a.so_relatorio:
        if not a.canal:
            sys.exit("Informe o link do canal.")
        coletar(a, pasta)
    relatorio(pasta, a.abas)


if __name__ == "__main__":
    main()
