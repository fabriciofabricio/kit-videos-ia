---
name: video-realista
description: Anúncio-diálogo FOTORREALISTA (pessoas que parecem reais) com lip-sync open source no Colab (LTX-2.5) e coberturas em movimento. Use no formato realista, "novela", "esquete com gente real", "podcast", "entrevista de rua", "UGC".
---

# Diálogo fotorrealista (LTX-2.5)

> **Modo e estado:** `python kit/estado.py ver <pasta>` mostra o modo do vídeo, a etapa e as linhas da receita dela.
> Economia ligada: leia só esse trecho (a lista abaixo já é o resumo da receita); desligada: a receita inteira antes.
> Fim de etapa: `python kit/estado.py feita <pasta> <N> "<resumo>"`. Guiado: explique cada etapa e espere o ok;
> pede: pare só nas decisões; automático: siga até o fim dentro do teto de gasto.

**Receita completa:** `docs/PROCESSO-VIDEO-REALISTA-DIALOGO.md` (com checklist §8 e armadilhas §9).
Exemplo que validou: esquete com diálogo em movimento + coberturas, aprovado (projeto `ia6e3` de origem). Meta da receita:
1ª versão em ~2 h e ~7-9 unidades do Colab.

**Pré-requisitos:** `HF_TOKEN` no `.env` com a licença do LTX-2.5 aceita; Colab Pro (A100 ou L4); `CONTA_GOOGLE` no `.env`.

## Fluxo resumido
1. `python modelos/video-ia/novo_projeto.py iaN "Nome" --formato realista`. O padrão é o exemplo **em movimento**; o
   `*_dialogo_parado_ia6.py` é o que **evitar**.
2. Roteiro + vozes (`dialogo/ferramentas/vozes.py iaN`), contando palavras para bater a duração. Promessas e cartela
   conferidas no site do dia.
3. `ferramentas/definir_imagens.py` → `lote_imagens.py` → `chatgpt.py lote iaN/lote-imagens.json --so R1,R2...` (**fichas do
   peito para cima, parar, ok**) → 1 referência por cenário → planos.
4. Regras de imagem que poupam rodada de Colab: quem fala olha **claramente para o lado** (nunca para a lente), ouvintes de
   **boca fechada**, poucos rostos de frente, close pedido como **TIGHT CLOSE-UP**.
5. `bocas.py` → `conferir_imagens.py` (sem avisos) → `definir_planos.py` (corte a cada ~3 s, coberturas `tipo: "acao"` +
   `motor: "ltx"` que mostram o que a fala diz, `calados` nos planos com vários rostos).
6. `empacotar.py` → `bash ferramentas/colab_rodar.sh "falas --seed 5000"` (2 takes por close, 4 com vários rostos já na 1ª rodada).
7. `escolher_takes.py` → folha de 4 quadros dos planos em movimento/interação (estranhos entram no quadro, nenhuma nota pega)
   → `--mais-takes` só nos reprovados. Confira o **fim** de cada plano (`lote/folha_final.py --fim`).
8. `audio_extra.py` → `montar.py` (24 fps, legenda caixa, −14 LUFS, cartela do `marca.json`) → entrega.

## Alternativa: Flow (Omni 1.2 Flash, 3 créditos/s)
Para quem tem Google AI Pro: imagens iguais, clipes pelo `flow/flow.py` (sempre `--orcar` antes e ok de gasto),
voz gerada no clipe trocada pela do personagem (`flow/exemplo-dialogo-flow/voz_flow.py`) e montagem que acha cada fala na transcrição
(`montar_flow.py`, conferindo a sincronia no fim). Regras: nada de 2 rostos de frente + fala (os dois falam); foto em
TV vira imagem parada. Guia: `flow/LEIA-ME.md`.
