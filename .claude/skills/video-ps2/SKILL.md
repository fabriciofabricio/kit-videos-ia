---
name: video-ps2
description: Vídeo-diálogo de personagens em estilo cutscene de PlayStation 2 (low-poly), com lip-sync no Colab (InfiniteTalk), ações no Wan 2.2 (Colab), vozes por papel no ElevenLabs, celular com o app por código e cartela da marca. Use quando a pessoa escolher o formato PS2, pedir "cutscene de jogo", "estilo GTA San Andreas/PS2", "esquete de comédia com personagens 3D antigos" ou diálogo cômico entre personagens.
---

# Diálogo PS2 com lip-sync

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
