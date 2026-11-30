"""Escolhe o MELHOR MODELO OPEN SOURCE para cada cena i2v do cenas.json, ANTES de gerar o Colab.
Grava em cada cena "modelo" e "modelo_motivo" e mostra a tabela + o tempo/unidades estimados no Colab.
Regras e critérios: docs/MODELOS-POR-CENA.md. O Claude confere a tabela e corrige à mão o que a regra não enxerga
(escreva "modelo_fixo": true na cena para o script não mexer mais nela).

Uso (dentro de iaN/):  python ferramentas/escolher_modelo.py            # sugere e grava (mantém as cenas com modelo_fixo)
                       python ferramentas/escolher_modelo.py --ver      # só mostra, não grava
                       python ferramentas/escolher_modelo.py --takes 2  # para a estimativa (padrão 2)
Modelos: wan22 (Wan 2.2 rápido 4 passos) | wan22_hq (Wan 2.2 completo 20 passos) | ltx25 (LTX-2.5, até 20 s, áudio nativo)
"""
import argparse, json, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")       # acentos no terminal do Windows

BASE = Path(__file__).resolve().parent.parent

NOME = {"wan22": "Wan 2.2 rápido", "wan22_hq": "Wan 2.2 HQ", "ltx25": "LTX-2.5"}
# minutos de A100 por clipe, pela duração d (wan22 medido no ia1: ~1-2 min; wan22_hq = 10x mais passes de modelo;
# ltx25 = ESTIMATIVA até a 1ª medição; o Colab registra o tempo real em saida/cenas/modelos_usados.txt)
MIN_CLIPE = {"wan22": lambda d: 0.6 + 0.2 * d, "wan22_hq": lambda d: 2.0 + 2.2 * d, "ltx25": lambda d: 1.0 + 0.5 * d}
UNID_HORA_A100 = 5.3          # docs/PLANO-IA.md
WAN_MAX_S = 7.0               # o Wan 2.2 vai a 121 quadros (7,5 s a 16 fps); acima disso o clipe teria de ser esticado

# palavras do "movimento" (inglês, como vai ao modelo; algumas em português) que pedem cada ponto forte.
# Só física DE VERDADE: "shoulders drop" ou "soap bar" (produto) não contam.
FISICA = (r"\b(liquid|pours?|pouring|splash\w*|drips?|dripping|droplets?|drops? of|sprays?|foam\w*|lather|suds|bubbles|"
          r"steam|smoke|fire|flames?|melts?|melting|flows? (down|into|over|out)|water (falls|runs|pours|splashes|streams)|"
          r"cloth|fabric|cape|hair (blows|flows|waves|whips)|fingers|hands? (applies|apply|rubs?|squeez\w*|knead\w*)|"
          r"juggl\w*|shatter\w*|crumbl\w*|explod\w*|peels?|slices?|morph\w*|transforms?|"
          r"(falls?|tumbles?|rains?) (in slow motion|down|from|onto|into)|slides? off|knocks? over|tips? over|"
          r"cracks spread|rain|snow|ocean waves?|"
          r"líquido|despeja|espuma|fumaça|fogo|derrete|escorre|tecido|cabelo ao vento|quebra|transforma)\b")
CAMERA = (r"orbit|dolly|crane|tracking shot|track(s|ing) (the|alongside)|fpv|drone|aerial|handheld|whip pan|"
          r"camera (moves|flies|follows|circles|travels|rises|pulls back)|fly-?through|360")
REALISMO = (r"photoreal|realistic|live[- ]action|ugc|documentary|cinematic film|35 ?mm|film grain|iphone|smartphone footage|"
            r"real person|real people|hyperreal")
CORTE = r"cut to|then cuts|multi-?shot|shot 1|shot 2"


def tem(rx, txt):
    return re.search(rx, txt, re.I) is not None


def sugerir(c, estilo):
    """(modelo, motivo) para uma cena i2v. Ordem = prioridade."""
    mov = c.get("movimento", "")
    dur = round(c.get("fim", 5) - c.get("inicio", 0), 2)
    if c.get("ultimo"):
        return "wan22", "1º + último quadro (WanFirstLastFrame, validado no ia5)"
    if c.get("som"):
        return "ltx25", "pede som nativo da cena (LTX-2.5 gera áudio junto)"
    if tem(CORTE, mov):
        return "ltx25", "mais de uma tomada no mesmo clipe (multi-shot do LTX-2.5)"
    if dur > WAN_MAX_S:
        return "ltx25", f"cena longa ({dur:.1f} s): passa do limite do Wan 2.2 (~7 s); o LTX-2.5 vai a 20 s num clipe só"
    if tem(FISICA, mov):
        achou = re.search(FISICA, mov, re.I).group(0).strip()
        return "wan22_hq", f"física fina ('{achou}'): o Wan 4 passos erra; o completo de 20 passos acerta mais"
    if tem(CAMERA, mov) and (tem(REALISMO, estilo + " " + mov)):
        return "ltx25", "movimento de câmera em estilo realista (ponto forte do LTX-2.5)"
    if tem(REALISMO, estilo + " " + mov) and dur > 5:
        return "ltx25", "realismo fotográfico com duração média (LTX-2.5 a 24 fps e resolução maior)"
    return "wan22", "movimento simples de personagem/objeto, até 5 s (Wan 2.2 rápido: validado e barato)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ver", action="store_true", help="só mostra, não grava")
    ap.add_argument("--takes", type=int, default=2)
    a = ap.parse_args()
    arq = BASE / "cenas.json"
    dados = json.loads(arq.read_text(encoding="utf-8"))
    estilo = dados.get("estilo", "")
    linhas, total_min, conta = [], 0.0, {}
    for c in dados["cenas"]:
        if c.get("tipo") != "i2v":
            continue
        dur = round(c.get("fim", 5) - c.get("inicio", 0), 2)
        if c.get("modelo_fixo") and c.get("modelo"):
            m, motivo = c["modelo"], c.get("modelo_motivo", "") + " [fixo]"
        else:
            m, motivo = sugerir(c, estilo)
            c["modelo"], c["modelo_motivo"] = m, motivo
        minutos = MIN_CLIPE[m](dur) * (1 if m == "wan22_hq" else a.takes)   # HQ: 1 take (ia1_pipeline --takes-hq)
        total_min += minutos
        conta[m] = conta.get(m, 0) + 1
        linhas.append((c["id"], dur, m, motivo, c.get("movimento", "")[:60]))
    if not linhas:
        print("nenhuma cena i2v no cenas.json"); return
    print(f"{'cena':6} {'dur':>5}  {'modelo':15} motivo")
    for i, d, m, mot, mov in linhas:
        print(f"{i:6} {d:5.1f}  {NOME[m]:15} {mot}\n{'':29}movimento: {mov}")
    print("\nResumo: " + ", ".join(f"{NOME[m]} {q}" for m, q in sorted(conta.items())))
    print(f"Estimativa no Colab ({a.takes} takes; HQ 1 take): ~{total_min:.0f} min de A100 + ~10-20 min de preparo  "
          f"≈ {(total_min + 15) / 60 * UNID_HORA_A100:.1f} unidades")
    if total_min > 90:
        print("ATENÇÃO: lote caro. Veja se toda cena HQ/LTX precisa mesmo (a regra é conservadora; corte com modelo_fixo).")
    if "ltx25" in conta:
        print("LTX-2.5 precisa do HF_TOKEN (licença aceita em huggingface.co/Lightricks/LTX-2.5). Sem ele, essas cenas caem para o Wan 2.2.")
    if not a.ver:
        arq.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"gravado em {arq.name} (campo 'modelo' de cada cena; 'modelo_fixo': true trava uma escolha manual)")


if __name__ == "__main__":
    main()
