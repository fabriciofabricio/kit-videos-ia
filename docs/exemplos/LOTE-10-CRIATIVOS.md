# 10 criativos Faciality — modo autônomo (pedido de 27/11/2026)

> **Nota do kit:** esta receita foi escrita durante os vídeos reais que a validaram (pastas `ia1`…`ia6`, `cr01`…`cr10`,
> marcas como Faciality e Alma da Roça). Esses projetos **não vêm no kit**: os nomes mostram de onde veio cada regra.
> Onde se lê "o usuário", leia "quem pede o vídeo". Marca, site, logos e pronúncia vêm de `marcas/<marca>/marca.json`.

Pedido: 10 criativos em estilos diferentes, um depois do outro, sem perguntas: novela ultra-realista (propaganda só no fim),
low-poly PS2 (como o ia5), cantado e animado ultra-realista (Suno só nos cantados), e outros formatos que funcionam no mercado.
Imagens no **ChatGPT**, narração/vozes no **ElevenLabs**, música cantada no **Suno**, vídeo **open source no Colab** (Claude roda
pela Colab CLI). **Flow** (créditos limitados) só se uma cena realmente precisar. Só voltar ao usuário com os 10 prontos.

## Base técnica
- Todos os projetos no kit realista (`modelos/video-ia/realista-dialogo`, receita `docs/PROCESSO-VIDEO-REALISTA-DIALOGO.md`, exemplo `ia6e3/`).
- `lote/lib.py` + `crNN/definir.py` gravam roteiro.json, pack de vozes, imagens.json e planos.json.
- Fluxo por projeto: `python crNN/definir.py` → `python dialogo/ferramentas/vozes.py crNN --pausa X` → `python crNN/ferramentas/lote_imagens.py`
  → `chatgpt.py lote crNN/lote-imagens.json --so <fichas>` (ficha "depois" numa 2ª chamada) → refs de cenário → resto
  → `python crNN/ferramentas/audio_extra.py` → `bocas.py` + `conferir_imagens.py` → `empacotar.py` → `cd crNN && bash ferramentas/colab_rodar.sh "falas --seed 5000"`
  → `escolher_takes.py` → `montar.py --saida final.mp4` → `entregas/2026-11-27_crNN_<nome>.mp4` + `.txt`.

## Promessas permitidas (site faciality.com.br lido em 27/11/2026)
6 fotos do rosto · mais de **160 marcadores faciais** (o site mudou: não usar "500 pontos") · análise facial completa · plano/protocolo
personalizado para os seus traços · melhore sua aparência **sem cirurgia** · "Antes de harmonizar, entenda seu rosto" · simulações de
antes e depois · pontuações de biometria e acompanhamento · tira-dúvidas com a equipe · **mais de 80 mil pessoas** · garantia de 7 dias.
NÃO citar preço (o site mostra um valor estranho).

## Os 10 criativos
| # | Pasta | Formato | Motor de vídeo | Estado |
|---|---|---|---|---|
| 1 | cr01 | Novela "O Noivado" (realista, CTA só no fim) | LTX A2V + coberturas LTX | imagens ok (25); Colab rodando |
| 2 | cr02 | Novela "A Promoção" (realista, escritório) | LTX | — |
| 3 | cr03 | PS2 "Missão" cutscene low-poly + HUD de jogo | InfiniteTalk + Wan | — |
| 4 | cr04 | Cantado realista (clipe piseiro, lip-sync na voz do Suno) | LTX A2V (stem da voz) | — |
| 5 | cr05 | UGC storytime selfie no carro | LTX | — |
| 6 | cr06 | Corte de podcast | LTX | — |
| 7 | cr07 | Entrevista de rua "sabe o formato do seu rosto?" | LTX | — |
| 8 | cr08 | História narrada 3D estilo Pixar | Wan 2.2 | — |
| 9 | cr09 | Lista educativa narrada "3 coisas que te envelhecem" | LTX coberturas | — |
| 10 | cr10 | Barbeiro visagista fala para a câmera (autoridade) | LTX | — |

## Registro de gastos
**Gasto real:** ChatGPT ~187 imagens (2 fichas refeitas) · ElevenLabs ~15,3 mil caracteres (vozes + 9 trilhas + efeitos) · Suno 1 geração (2 versões) + stems (10 créditos) + 2 downloads · Colab ~25,9 unidades (cr01 sozinho em L4; loteA com 9 projetos em A100; correção em L4) · Flow 0.
Saldo no início: Colab 128,31 un. · ChatGPT 1000 img · ElevenLabs 1.099.241 caracteres restantes · Suno 2390 créditos/11 downloads.

## Notas de execução (27/11)
- Todos os 10 com roteiro (definir.py), vozes/música e trilha+efeitos prontos. Imagens: 3 processos do ChatGPT em paralelo (~0,6-1 img/min).
- Ajustes no kit dos crNN: empacotar.py fala DIRETO PARA A CÂMERA quando o "quem" diz "camera" (sem "facing the camera");
  cr03/cr08: planos `motor: "wan"` vão como cenas Wan 2.2 (imagem gravada no zip com o id da cena); cr03 tem HUD de jogo no montar.py;
  cr04: lip-sync com `audio/voz_lipsync.wav` (stem da voz do Suno), prompt de CANTO, montagem com a música estéreo (`audio/voz.wav`),
  tempos de `ferramentas/tempos_suno.py --total <s>` (vem em todo projeto) (palavras_suno.txt; download Suno gasto: 1 crédito + stems 10 créditos).
- Depois do bocas.py: `python lote/ajustar_rostos.py crNN` (falantes/ouvintes pela posição do "quem"). Rodar de novo após cada definir.py.
- Entrega: `python lote/entregar.py crNN` (legenda do post em lote/posts.py).

## Rodada de correção (planos com defeito visto nas folhas)
- cr01 C08: estranho entra no fim (2 takes) -> novos takes.
- cr02 D03: zoom exagerado no fim -> câmera parada, novos takes. (D11: take 1 fixo.)
- cr06 K01: alguém entra pela esquerda no fim (2 takes) -> câmera parada, sozinho no quadro, novos takes.

## cr01 v2 — 100% Google Flow, mais dinâmico (27/11/2026 tarde)
`cr01/flow-v2/`: 18 clipes **Veo 3.1 - Lite** (10 créditos/8 s; fala com lip-sync em pt-BR) das MESMAS imagens N02-N20 (0 ChatGPT).
Voz do Veo trocada pela do personagem (`voz_flow.py`: ElevenLabs audio-isolation + speech-to-speech, mesmo tempo).
`montar_flow.py` acha cada fala na transcrição e corta; pausas longas do Veo viram reação de outro personagem ou punch-in;
frases sem sentido que o Veo inventa (D05, D13) ficam fora do corte; flashback por cima da fala; tudo 8% mais rápido.
Entrega `entregas/2026-11-27_cr01_novela-o-noivado_v2-flow.mp4`: 55,7 s, 29 planos + cartela (v1: 59 s, 20 planos).
Gasto Flow: 200 créditos (18 clipes + D02/D07/D11 refeitos por anexo errado; falhas de áudio reembolsadas). Saldo 822.
Lições: ver `flow/LEIA-ME.md` (anexo ativo, cartões de falha, Veo Lite para diálogo).

## cr06 v2 — podcast 100% Google Flow, mais real (27/11/2026 noite)
`cr06/flow-v2/`: 4 imagens NOVAS de planos abertos no ChatGPT (P01 mesa de frente, P02/P03 3/4 por cima do ombro, P04 os dois
olhando a foto na TV) + closes do cr06. **Veo 3.1 - Fast** nos abertos com os dois (E01, E05, E07, E09), **Lite** nos closes e
inserts, **Omni 1.2 Flash** no E03/E08: o áudio do Veo recusou essas falas do Diogo em >15 tentativas (reembolsadas), mesmo
reescritas. Montagem: pausas cortadas pela energia da voz isolada com punch-in alternado; barbearia/banheiro por cima da
explicação do plano; 10% mais rápido. Entrega `entregas/2026-11-27_cr06_podcast-irreconhecivel_v2-flow.mp4`: 49,7 s, 19 planos
+ cartela, -14,6 LUFS. Falas trocadas pelo Veo (legenda segue o que é dito): "Não, é sério? Bota a foto dele aí na tela!",
"E deu resultado rápido?", "160 marcadores". Gasto Flow: 203 créditos (822 → 619; 22 deles em 2 gerações presas que podem
voltar como reembolso). ChatGPT: 4 imagens.
**Correção do começo (reprovado pelo usuário até o "Nada disso"):** E01/E05 abertos com 2 rostos = os dois falavam juntos
(vozes sobrepostas) e no E05 a foto da TV falava. Agora: F01 aberto só com risada (sem fala) → E01 Diogo sozinho (Q10) →
E02 → E03 → foto da TV como imagem parada → E05 Diogo sozinho (Q05). Entrega refeita: 52,8 s, -13,9 LUFS. +60 créditos
(saldo 559; 20 deles em gerações presas do F01 que podem voltar).

## CONCLUÍDO (27/11/2026 ~08:20 local) — 10 entregas em `entregas/2026-11-27_crNN_*.mp4` (+ .txt do post)
cr01 59 s · cr02 53 s · cr03 40 s · cr04 69 s · cr05 44 s · cr06 38 s · cr07 44 s · cr08 50 s · cr09 41 s · cr10 48 s; todos 1080x1920, ~-14 LUFS.
Correções aplicadas: cr01 C08 (take x4), cr02 D03 (x4) e D11 (t1), cr06 K01 (x3: o convidado aparece na borda, natural no podcast).
Lições: (1) a conta do Colab só aceita 1 sessão de GPU; rodar vários projetos numa sessão (colab_multi.sh) economiza o setup;
(2) madrugada sem GPU ("Service Unavailable") -> supervisor.sh; (3) LTX: "push-in" vira zoom forte no fim do clipe e às vezes
alguém ENTRA no quadro nos últimos ~0,5 s, mesmo com o prompt proibindo -> conferir a folha do FIM de cada plano (folha_final.py --fim);
(4) a nota do escolher_takes ("vira") reprova muita coisa aceitável: decidir pela folha.
