---
name: lote-criativos
description: Vários criativos de estilos diferentes de uma vez (novela, PS2, UGC, podcast, entrevista de rua, 3D narrado...), com imagens em paralelo e vários projetos numa sessão do Colab. Use em "vários criativos", "lote de anúncios", "10 vídeos para testar" ou "/lote-criativos".
---

# Lote de criativos

> **Modo e estado:** `python kit/estado.py ver <pasta>` mostra o modo do vídeo, a etapa e as linhas da receita dela.
> Economia ligada: leia só esse trecho (a lista abaixo já é o resumo da receita); desligada: a receita inteira antes.
> Fim de etapa: `python kit/estado.py feita <pasta> <N> "<resumo>"`. Guiado: explique cada etapa e espere o ok;
> pede: pare só nas decisões; automático: siga até o fim dentro do teto de gasto.

Base: o kit **realista** (`modelos/video-ia/realista-dialogo`, receita `docs/PROCESSO-VIDEO-REALISTA-DIALOGO.md`) para
quase todos os estilos, e o **ps2** para cutscene de jogo. Exemplo real do lote que validou o método (10 criativos num dia,
gastos e lições): `docs/exemplos/LOTE-10-CRIATIVOS.md`.

## 1. Planejar (uma rodada de perguntas, depois autonomia)
- Quantos criativos, quais estilos (ofereça a lista da descrição), duração, motor de imagem (ChatGPT recomendado: 1.000/24 h
  no Pro), se o Flow pode ser usado (créditos limitados: só se uma cena precisar), teto de gasto.
- Produto(s) do lote: bloco em `marca.json > produtos` (releia a landing page com `referencias/ler_pagina.py` se `lido_em`
  tiver mais de 14 dias). Use `dor`, `frases_da_pagina`, `provas`, `oferta` e as `ideias_de_video` para variar os ângulos;
  só `promessas_permitidas`. Nada de preço se a página mostrar valor estranho. Cada criativo: `novo_projeto.py ... --produto <id>`.
- Escreva `lote-<data>/PLANO.md`: tabela `# | pasta | formato | motor de vídeo | estado` + registro de gastos (saldo inicial de
  cada conta).

## 2. Cada projeto
```
python modelos/video-ia/novo_projeto.py cr01 "Título" --formato realista     # (ps2 para cutscene de jogo)
copy lote\exemplo_definir.py cr01\definir.py                                   # troque roteiro, elenco, imagens e planos
python cr01/definir.py                                                         # grava roteiro.json, pack, imagens.json, planos.json
python dialogo/ferramentas/vozes.py cr01 --pausa 0.3
python cr01/ferramentas/lote_imagens.py
python chatgpt/chatgpt.py lote cr01/lote-imagens.json --so <fichas>            # fichas; a ficha "depois" numa 2ª chamada
python chatgpt/chatgpt.py lote cr01/lote-imagens.json                          # cenários de referência, depois o resto
python cr01/ferramentas/audio_extra.py
python cr01/ferramentas/bocas.py && python lote/ajustar_rostos.py cr01 && python cr01/ferramentas/conferir_imagens.py
python cr01/ferramentas/empacotar.py
```
- `lib.py` (`Projeto`, `papel`, `falas`, `ficha`, `img`, `fala`, `cob`, `acao`, `trilha`, `efeito`...) tem os blocos de estilo
  testados (`REAL_CENA`, olhar para o lado, `CLOSE`, tela `VERDE`) e a tabela `VOZ` de vozes pt-BR do ElevenLabs.
- Rode `ajustar_rostos.py` de novo depois de cada `definir.py`.
- Até 3 processos do ChatGPT em paralelo funcionam (~0,6-1 imagem/min no total). **Nunca** feche à força um Chrome de perfil.

## 3. Colab: vários projetos numa sessão
A conta só aceita 1 sessão de GPU e o setup leva ~10 min, então rode todos juntos:
```
bash lote/supervisor.sh loteA "cr01:falas --seed 5000" "cr02:falas --seed 5000" "cr03:falas --seed 5000;cenas --takes 1 --seed 4000"
```
(insiste quando o Google responde "Service Unavailable"; baixa cada clipe assim que sai e só desliga com tudo baixado).
Sem GPU no Colab e com `RUNPOD_API_KEY` no `.env`, o mesmo lote vai para o RunPod sozinho (`--motor colab` antes do NOME
impede; `--motor runpod` força). Guia: `gpu/LEIA-ME.md`.

## 4. Conferir e montar
- `python cr01/ferramentas/escolher_takes.py` → **`python lote/folha_final.py cr01 --fim`** (o LTX faz zoom forte e às vezes
  põe gente entrando no quadro no fim) → refazer só os planos com defeito (`empacotar.py --mais-takes C08`, câmera parada,
  sozinho no quadro).
- `python cr01/ferramentas/montar.py --saida final.mp4`.
- Legenda do post em `lote/posts.py` (promessas permitidas + hashtags) → `python lote/entregar.py cr01` →
  `entregas/<data>_cr01_<nome>.mp4` + `.txt`.

## 5. Variantes que já funcionaram
- Cantado realista: lip-sync no stem da voz do Suno (`audio/voz_lipsync.wav`), prompt de CANTO, montagem com a música estéreo.
- Cutscene PS2 / história 3D: planos `motor: "wan"` vão como cenas Wan 2.2.
- Fala direto para a câmera (UGC, especialista): o `empacotar.py` usa "speaks directly to the camera" quando o `quem` diz "camera".
- Versão 100% Flow de um criativo (mais dinâmica): clipes Omni 1.2 Flash das mesmas imagens + troca de voz + montagem pela
  transcrição (`flow/exemplo-dialogo-flow/`). Pausas longas do clipe viram reação ou punch-in; frases inventadas ficam fora.

## 6. Ao fim
Atualize o `PLANO.md` com o gasto real (ChatGPT imagens, ElevenLabs caracteres, Suno, unidades do Colab, Flow) e as lições.
