# Regras de trabalho (o que o dono dos vídeos pediu, e por quê)

Estas regras vieram de correções reais feitas ao longo de ~20 vídeos. Cada uma evitou retrabalho depois. Valem para todo
formato no modo **pede** (o padrão). No **guiado**, some a elas "explicar e esperar o ok em cada etapa"; no **automático**
("autonomia total", "vídeo automático"), as paradas viram decisões registradas no `ESTADO.md`. Ver `docs/MODOS.md`.

## Antes de gerar qualquer coisa
1. **Perguntar o motor antes de cada rodada** (imagens: ChatGPT ou Gemini; vídeo: Colab ou Flow), mostrando
   quanto limite sobra em cada conta (`gemini.py contas`, `chatgpt.py contas`, `flow.py contas --rapido`) e se a rodada
   cabe. A última escolha vem como 1ª opção. Fichas e cenas do **mesmo motor**: os dois desenham rostos de jeitos diferentes.
   *Por quê:* o dono tem limites diferentes em cada conta e quer decidir onde gastar.
2. **Ler o site da marca no dia** e usar só as promessas que estão lá (`marca.json > promessas_permitidas`).
   *Por quê:* um número antigo já passou de um vídeo para outro depois que o site mudou.
3. **Juntar todas as perguntas numa rodada só no começo** (protagonista, como deve ser o "depois", duração, estilo, voz,
   o que o produto faz de verdade, logo PNG transparente, link público da pasta `saida` do Colab).

## Imagens
4. **Fichas primeiro, e parar.** Gere só as imagens-base dos personagens (R1 "antes", R2 "depois"...), mostre uma folha
   comparativa e espere o ok. Só então gere as cenas (`--so R1,R2` e depois o resto). Trocar uma ficha obriga a refazer as
   cenas que a usaram. *Por quê:* já aconteceu de as cenas saírem todas em cima da ficha errada.
5. **Arquivo que vale = nome exato do código** (`imagens/R1.png`). O que está em `_substituidas/` nunca é usado. Ao mostrar
   opções, diga qual arquivo está valendo.
6. **Triagem: o dono primeiro.** Depois de cada lote, pergunte "quer avaliar você mesmo ou quer que eu analise?" e entregue
   a folha de contato. Só abra as imagens se ele pedir (ou se o modo for autônomo).
7. 1 versão por imagem e 1 take por cena é o padrão. Refaça só o que ele apontar. No máximo 2 correções por imagem; se não
   resolver, repita o prompt original.
8. Toda correção vem com uma **folha "antes | depois"** (imagem com rótulos), aberta na tela.

## Vídeo
9. **Vídeo só open source no Colab ou Omni no Flow**: o kit não usa API paga de vídeo.
10. **Colab: escolher o melhor modelo por cena antes** (`escolher_modelo.py` + revisão; `docs/MODELOS-POR-CENA.md`).
11. **Flow:** `--orcar` antes (não gasta), mostrar o custo total, gerar só com ok, relatar o gasto de cada vídeo. Duração
    consciente por cena, nunca "sempre o máximo". **Detectar falhas sozinho e refazer** (cartão de reembolso, 1º quadro ≠
    imagem, agente sem confirmação), sem esperar o dono mandar print.
12. **Conferir o FIM de cada plano** (`lote/folha_final.py --fim`): o LTX faz zoom forte e às vezes põe gente entrando no
    quadro no fim; a ação tende a se "desfazer" nos últimos 2 s.
13. **Diálogo precisa de movimento:** corte a cada ~3 s, ninguém parado conversando na cadeira, coberturas que mostram o
    que a fala diz, payoff visual no fim. *Por quê:* um esquete parado foi reprovado.

## Áudio e marca
14. **Pronúncia da marca** é regra automática (`marca.json > pronuncia`): escreva o nome normal no roteiro; a voz recebe a
    grafia falada e a legenda mantém a oficial. Teste de ouvido com o dono antes do primeiro vídeo.
15. Efeitos sonoros **poucos e pontuais**, nas viradas; áudio nada poluído. Comece já na voz (sem introdução instrumental).
16. Voz escolhida por **amostras** (2-3 candidatas com uma fala real). Personagem recorrente = voz fixa no `marca.json`.
17. Downloads do Suno gastam crédito: peça ok.

## Jeito de trabalhar
18. Junte todas as notas antes de gerar de novo; uma rodada de Colab por vez ("mais alguma coisa antes do Colab?").
19. Se o dono interromper, pare e pergunte. Não refaça o que ele não pediu.
20. Pedido ambíguo: confirme antes. Explique em linguagem simples (nada de "prompt de movimento" para quem não é técnico).
21. Enquanto as imagens saem: vozes, sons, planos. Enquanto o Colab roda: prévia da montagem com imagens paradas.
22. Toda lição nova vai para a receita do formato (`docs/PROCESSO-*.md`) ou para `docs/ACERTAR-DE-PRIMEIRA.md`, para o
    próximo vídeo sair melhor de primeira.

## O que já foi reprovado (não repetir)
- Formato inventado com foto parada + zoom + "análises" genéricas e render próprio em Python: **horrível**. Copie a
  estrutura de um vídeo que já performou.
- "Depois" imponente/sério/magro: o público quer "depois" **simpático e bonito**.
- Ouvinte de boca aberta em plano de fala; pessoa falando olhando para a câmera em diálogo; foto em TV num plano gerado com fala (a foto
  "fala"); dois rostos de frente + fala gerada no clipe (os dois falam).
- Cartela de resultado mostrando o "antes" feio: mostre só o depois bonito.
- Promessa que o produto não faz.
