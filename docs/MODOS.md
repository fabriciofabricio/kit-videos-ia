# Modos de trabalho: quanto o Claude pergunta e quanto limite ele gasta

O kit tem **duas escolhas** independentes. Você define uma vez (no `/configurar` ou a qualquer hora com `/modo`) e pode
trocar só para um vídeo.

| Escolha | Opções | Para quem |
|---|---|---|
| **Como o Claude trabalha** | **guiado** · **pede** (padrão) · **automático** | primeira vez · dia a dia · "me entrega pronto" |
| **Economia de limite** | **ligada** · desligada | plano **Pro** (ou Max no fim da semana) · plano Max com folga |

- **Guiado:** o Claude explica cada etapa antes de fazer (o que vai acontecer, por quê, o que você faz, quanto tempo e
  quanto gasta) e espera o seu "ok". Mostra "etapa 3 de 12". Bom para aprender o kit.
- **Pede:** trabalha sozinho entre os pontos de decisão e para só neles: perguntas iniciais, motor de cada rodada de
  geração, fichas dos personagens, folhas de imagens/takes, qualquer gasto pago e a entrega.
- **Automático:** uma rodada de perguntas no começo (incluindo o teto de gasto) e depois vai até o vídeo pronto. Aprova as
  próprias fichas, confere as folhas e refaz o que sair ruim. Só para se algo travar (sessão caída, sem crédito) ou se for
  passar do teto. No fim, conta tudo o que decidiu.
- **Economia ligada:** o mesmo resultado, com menos leitura, menos imagens abertas pelo Claude e conversas mais curtas.
  Você ajuda em três coisas: trocar o modelo quando o Claude avisar (**Sonnet** na maioria das etapas, **Opus** no roteiro),
  dar **`/clear`** quando ele sugerir (fim de etapa) e voltar com **`/continuar`**. O vídeo fica salvo; o Claude retoma do ponto exato pelo `ESTADO.md` do projeto.

Comandos: `python kit/modo.py` mostra o modo ativo · `python kit/modo.py pede --economia sim` troca o padrão ·
`python kit/estado.py modo ia3 automatico` troca só para o vídeo `ia3` · `python proximo.py` diz o que fazer agora.

## Dicas para quem tem limite menor (plano Pro)
1. **Modelo por etapa:** o Claude avisa qual modelo cada etapa pede. **Sonnet** na maioria (rodar a receita, gerar,
   montar: sem perda de qualidade e gastando bem menos); **Opus** só onde a qualidade aparece no vídeo: roteiro, falas e
   letra, escolha do molde e, no modo automático, quando o próprio Claude julga as imagens. Troque com `/model opus` ou
   `/model sonnet` logo depois do `/clear`.
2. **Uma etapa por conversa:** no fim de cada etapa o Claude atualiza o `ESTADO.md` e sugere `/clear`; depois `/continuar`.
   Conversa longa é o que mais gasta: cada mensagem nova "relê" tudo o que veio antes.
3. **Você olha as imagens.** O Claude abre a folha de contato no seu navegador e você diz o que mudar. Cada imagem que o
   Claude olha custa como uma página de texto, e ela continua pesando em toda mensagem seguinte.
4. **Junte as correções** numa mensagem só ("C03 mais escura, C07 sem o copo, legenda maior") em vez de uma por vez.
5. Comece pelos formatos mais baratos em conversa: **Conspira** e **Automático** (poucas paradas) e **Recriação** (curta).
   Narração e Realista são os mais longos.
6. Se o limite acabar no meio, nada se perde: quando ele voltar, `/continuar`.

---
Abaixo, as regras que o Claude segue em cada modo. O `kit/modo.py` imprime só as do modo ativo (o Claude não precisa ler
este arquivo inteiro).

## Regras: guiado
- Antes de cada etapa: 2-4 linhas simples com **o que vou fazer, por quê, o que você faz, tempo e gasto**, e espere o ok.
- Mostre "Etapa N de M: <nome>" (do `ESTADO.md`). Explique termos novos na primeira vez (ficha, take, Colab, lip-sync).
- Depois de cada etapa: o que ficou pronto, **onde ver** (abra a folha/vídeo para a pessoa) e qual é a próxima.
- Pare em todo ponto de decisão. Na dúvida, pergunte com opções (AskUserQuestion), nunca com pergunta aberta longa.
- Se a pessoa travar ("não sei", "o que eu faço?"), rode `python proximo.py` e dê um passo só.

## Regras: pede
- Uma rodada de perguntas no começo; depois trabalhe sozinho entre os pontos de decisão.
- Pare só em: motor de cada rodada de geração (com o limite de cada conta), fichas antes das cenas, triagem das folhas
  ("quer avaliar você ou eu analiso?"), qualquer gasto pago, e entrega.
- Avise em 1 linha ao começar cada etapa ("Etapa 7 de 12: animando no Colab, ~25 min").

## Regras: automatico
- Uma rodada de perguntas no começo, **incluindo o teto de gasto** (créditos do Flow, ElevenLabs, unidades do Colab) e os
  motores (padrão: o último usado). Grave tudo em "Decisões" do `ESTADO.md` e não pergunte de novo.
- Siga até o `final.mp4` sem parar: aprove as próprias fichas comparando com o pedido, analise as folhas **reduzidas**
  (uma imagem por lote, nunca imagem por imagem) e refaça o que sair ruim (no máximo 2 vezes por item).
- Pare só se algo bloquear (sessão caída, sem crédito, erro que não se resolve em 2 tentativas) ou se for passar do teto:
  diga o que falta e o comando para resolver.
- Registre cada decisão com `python kit/estado.py nota <pasta> "<decisão>"`. Na entrega, resuma o que decidiu e o que ficou fraco.

## Regras: economia
- **Modelo por etapa:** `kit/estado.py ver` (e `feita`) mostra o modelo da etapa: **Opus** no texto criativo (roteiro,
  falas, letra), na escolha do molde e, no modo automático, nas etapas em que você julga imagens/takes; **Sonnet** no resto.
  Se a sessão estiver no outro modelo, peça a troca em 1 linha antes de começar a etapa (`/model opus` ou `/model sonnet`).
  No fim de uma etapa, diga qual modelo a próxima pede junto com o `/clear` + `/continuar`.
- **Leitura mínima:** a skill do formato já é o resumo da receita. Não leia `docs/` inteiros: `python kit/estado.py ver <pasta>`
  diz as linhas da receita da etapa atual; leia só esse trecho. Do `ACERTAR-DE-PRIMEIRA.md`, só o §0 (motor) e o
  "Checklist antes de mandar para o Colab" quando chegar a hora. Arquivo grande: Grep + leitura por trecho.
- **Imagens e vídeos:** não abra. Abra a folha de contato no navegador da pessoa (`cmd //c start "" <arquivo>`) e peça que
  ela descreva. No modo automático: só a folha reduzida, uma por lote.
- **Comandos longos** (lotes, Colab, render) em segundo plano, **sem acompanhar o log**: espere o aviso de fim. Das saídas,
  leia só o fim (`| tail -n 15`). Junte comandos independentes numa chamada; não releia arquivo que acabou de editar.
- **Sem subagentes.** Respostas curtas (até ~6 linhas fora de perguntas e entregas).
- **Fim de etapa:** `python kit/estado.py feita <pasta> <N> "<resumo de 1 linha>"`, e então diga: "Etapa salva. Se quiser
  poupar limite: `/clear` e depois `/continuar`." (No automático, não pare para isso.)
- Correções: no máximo 2 rodadas por item; junte todas as notas antes de gerar de novo.

## Regras: completo
- Sem restrição extra de leitura: leia a receita do formato e o `ACERTAR-DE-PRIMEIRA.md` antes do primeiro prompt.
- Mesmo assim: comandos longos em segundo plano e `python kit/estado.py feita ...` no fim de cada etapa.
