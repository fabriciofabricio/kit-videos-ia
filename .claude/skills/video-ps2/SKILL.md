---
name: video-ps2
description: Diálogo em cutscene de PlayStation 2 (low-poly) com lip-sync no Colab, vozes por papel e cartela da marca. Use no formato PS2, "cutscene de jogo", "estilo GTA San Andreas", "esquete com personagens 3D antigos".
---

# Diálogo PS2 com lip-sync

> **Modo e estado:** `python kit/estado.py ver <pasta>` mostra o modo do vídeo, a etapa e as linhas da receita dela.
> Economia ligada: leia só esse trecho (a lista abaixo já é o resumo da receita); desligada: a receita inteira antes.
> Fim de etapa: `python kit/estado.py feita <pasta> <N> "<resumo>"`. Guiado: explique cada etapa e espere o ok;
> pede: pare só nas decisões; automático: siga até o fim dentro do teto de gasto.

**Receita completa:** `docs/PROCESSO-VIDEO-PS2-DIALOGO.md` (cada decisão e o porquê, prompts que funcionaram, armadilhas).
Exemplo que validou: esquete de ~80 s aprovado como "perfeito" na v3 (projeto `ia5` de origem).

## Fluxo resumido
1. `python modelos/video-ia/novo_projeto.py iaN "Nome" --formato ps2` → cria `iaN/` + `dialogo/elenco/iaN/pack.json`.
   Os JSONs vêm com o exemplo de origem: troque pelo roteiro novo.
2. **Roteiro** (`roteiro.json`): falas curtas, papéis, CTA no fim com promessas permitidas.
3. **Vozes:** amostras de 2-3 vozes por papel com uma fala real; a pessoa escolhe; `voice_id` no pack.
   `python dialogo/ferramentas/vozes.py iaN [--ritmo 1.18]` (tempo de cada letra, legenda exata sem Whisper).
4. **Imagens** (`lote_imagens.py` → `chatgpt.py lote ... --so R1,R2,R3`, **parar, ok**, depois os planos).
5. **Lip-sync no Colab** (InfiniteTalk): `bocas.py` → `mascaras.py` → `empacotar.py` → `colab_rodar.sh "falas"`.
   Ouvintes em modo dois falantes (**nunca congelar a boca**: fica morto).
6. **Ações:** vão no mesmo Colab, pelo Wan 2.2 (`empacotar.py` põe os planos `acao` no `cenas.json`); ou Flow (Omni) com `--orcar` e ok.
7. **Celular com app:** tela verde + `tela_celular.py`/`tela_app.py` (reescreva para o produto).
8. `audio_extra.py` (trilha + efeitos pontuais) → `montar.py` (cartela vem do `marca.json`).
9. Trocar a voz de um personagem depois de pronto: `trocar_voz.py <papel>`.

## Erros caros (todos já aconteceram)
- Imagem parada com zoom no lugar de plano animado: o público percebe. Tudo animado.
- Direção do olhar e do movimento errada entre planos: confira na folha antes do Colab.
- Voz escolhida sem amostras: refação inteira das falas.
