"""cr06 v2 — corte de podcast 100% no Google Flow, mais real: planos ABERTOS com os dois na mesa + closes.
Veo 3.1 - Fast (20 créditos/8 s) nos 5 planos abertos com duas pessoas (cena mais complexa); Veo 3.1 - Lite (10/8 s) nos closes
e inserts. A voz do Veo é trocada pela voz do personagem (voz_flow.py); montagem em montar_flow.py.
python cr06/flow-v2/definir_flow.py  ->  lote-flow-fast.json + lote-flow-lite.json
"""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
FIM = " Realistic podcast recording, natural acting. Quiet studio ambience, no music."
CALADOS = " The other man keeps his mouth closed and does not speak."
DI, CA = "the bearded host in the backwards cap and black hoodie", "the young man in the olive overshirt"

# código, motor, imagem, papel, fala, prompt
CLIPES = [
    # v1 do E01 (P01 aberto, Fast): o Veo fez OS DOIS falarem ao mesmo tempo -> vozes sobrepostas (reprovado pelo usuário).
    # Regra: plano com 2 rostos de frente só SEM fala; a fala vai para um plano de uma pessoa só.
    # "Nobody speaks" -> falha de áudio; versão simplificada (cortada) -> o Veo inventou uma conversa. Agora: risada sem palavras
    ("F01", "lite", "P01", None, "",
     "Wide podcast shot. Both men laugh together at the podcast table, a short natural laugh with no words, then smile. The "
     "host on the right shakes his head in amazement. Slow push-in. Audio: only their laughter."),
    ("E01", "lite", "Q10", "diogo", "Mano, eu vou falar na frente de todo mundo: você tá irreconhecível.",
     "The bearded host leans forward on the table, amazed, gesturing with an open hand, and says in Brazilian Portuguese, "
     "excited: \"Mano, eu vou falar na frente de todo mundo: você tá irreconhecível.\" He stays alone in the frame. Static "
     "podcast camera."),
    ("E02", "lite", "Q02", "caio", "Cara, um ano atrás eu era o feio do grupo. Literalmente.",
     "The young man laughs a little, embarrassed, and says in Brazilian Portuguese, relaxed: \"Cara, um ano atrás eu era o feio do "
     "grupo. Literalmente.\" Then he shrugs and smiles. Static podcast camera."),
    # P02 (aberto, Fast): "Algo deu errado" e "Falha ao gerar áudio" em TODAS as 10 tentativas, mesmo simplificado (reembolsado)
    # -> Q03 (a imagem original do cr06 para esta fala), no Lite
    # o problema era a FRASE (o áudio do Veo recusa "Para, mentira! Coloca a foto dele aí na tela."): reescrita
    ("E03", "lite", "Q03", "diogo", "Não, é sério? Bota a foto dele aí na tela!",
     "The bearded host laughs, points to the side and says in Brazilian Portuguese: \"Não, é sério? Bota a foto dele aí na "
     "tela!\" Static podcast camera."),
    ("E04", "lite", "Q04", None, "",
     "The old photo on the TV monitor stays still; the camera slowly pushes in toward the screen. Nobody speaks."),
    # v1 do E05 (P04 aberto com a TV, Fast): a FOTO da TV falava no lugar do Diogo e os dois falavam (reprovado) -> close Q05
    ("E05", "lite", "Q05", "diogo", "Não acredito! O que você fez? Harmonização?",
     "The bearded host holds his head with both hands, laughing in disbelief, and says in Brazilian Portuguese: \"Não "
     "acredito! O que você fez? Harmonização?\" He stays alone in the frame. Static podcast camera."),
    ("E06", "lite", "Q11", "caio", "Nada disso. Eu fiz uma análise facial na Faciáliti.",
     "The young man smiles, confident, and says in Brazilian Portuguese, calm and sincere: \"Nada disso. Eu fiz uma análise facial "
     "na Faciáliti.\" Very slow push-in."),
    ("E07", "fast", "P03", "caio", "Aí chega um plano feito pra mim: que corte usar, como cuidar da pele, da barba, da sobrancelha.",
     f"Wide podcast shot. {CA} explains calmly, gesturing with one hand, and says in Brazilian Portuguese: \"Aí chega um plano "
     "feito pra mim: que corte usar, como cuidar da pele, da barba, da sobrancelha.\" The host in the blurred foreground listens "
     "silently." + " Static camera."),
    # Q10: "Falha ao gerar áudio" em todas as 9 tentativas (reembolsado) -> Q01 (Diogo curioso, inclinado para a frente)
    # o problema era a FRASE ("E funcionou rápido assim?" falhou no áudio com Q10 E com Q01): reescrita
    ("E08", "lite", "Q01", "diogo", "E deu resultado rápido?",
     "The bearded host, curious, leans forward and asks in Brazilian Portuguese: \"E deu resultado rápido?\" Static podcast "
     "camera."),
    ("E09", "fast", "Q06", "caio", "Em poucas semanas eu já via diferença no espelho. Em alguns meses, todo mundo começou a perguntar.",
     f"Wide podcast shot. {CA} on the left talks calmly into his microphone, in Brazilian Portuguese: \"Em poucas semanas eu já "
     "via diferença no espelho. Em alguns meses, todo mundo começou a perguntar.\" " + f"{DI} on the right listens with arms "
     "crossed, nodding, impressed." + CALADOS + " Very slow push-in."),
    ("E10", "lite", "Q07", "caio", "Mandei seis fotos do rosto, e eles mediram mais de cento e sessenta marcadores.",
     "The young man holds his phone steady with the screen facing the camera and says to the camera in Brazilian Portuguese: "
     "\"Mandei seis fotos do rosto, e eles mediram mais de cento e sessenta marcadores.\" The phone screen stays a flat solid "
     "green rectangle the whole time, the phone barely moves. Static camera."),
    ("E11", "lite", "Q08", None, "",
     "The barber's clippers finish the fade with smooth strokes; the young man stays still and calm. Nobody speaks. Slow push-in."),
    ("E12", "lite", "Q09", None, "",
     "He gently spreads the moisturizer on his cheek with his fingertips. Nobody speaks. Slow push-in."),
    ("E13", "lite", "Q12", "diogo", "Galera, o link tá aqui embaixo. Porque eu vou fazer a minha hoje.",
     "The bearded host turns to the camera with a big smile, points down to the bottom of the frame and says to the viewer in "
     "Brazilian Portuguese: \"Galera, o link tá aqui embaixo. Porque eu vou fazer a minha hoje.\" Static podcast camera."),
]

# 2ª variação da fala (o flow.py usa "prompt_simples" sozinho depois de uma falha de áudio)
SIMPLES = {
    "F01": "Wide shot. The two men laugh together without words, then smile. Slow push-in.",
    "E03": "The man in the image laughs and says in Brazilian Portuguese: \"Sério mesmo? Mostra a foto dele aí!\" Static camera.",
    "E08": "The man in the image asks in Brazilian Portuguese: \"E foi rápido?\" Static camera.",
}
MOTOR = {"fast": ("Veo 3.1 - Fast", 22, 140), "lite": ("Veo 3.1 - Lite", 12, 120)}
for chave, (modelo, teto, total) in MOTOR.items():
    vids = [{"codigo": c, "imagem": img, "duracao": 8, "papel": papel, "fala": fala, "prompt": p + FIM,
             **({"prompt_simples": SIMPLES[c]} if c in SIMPLES else {})}
            for c, m, img, papel, fala, p in CLIPES if m == chave]
    lote = {"nome": "cr06-v2", "modelo": modelo, "formato": "9:16", "imagens": "../imagens", "saida": "videos",
            "teto_creditos": teto, "teto_total": total, "videos": vids}
    (AQUI / f"lote-flow-{chave}.json").write_text(json.dumps(lote, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{chave}: {len(vids)} clipes ({modelo}) -> lote-flow-{chave}.json, ~{len(vids) * (teto - 2)} créditos")
