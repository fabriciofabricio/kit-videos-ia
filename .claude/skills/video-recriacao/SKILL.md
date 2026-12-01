---
name: video-recriacao
description: Recria um vídeo de referência curto só com imagem + música, trocando personagem, cenário e marca, com cortes nas batidas. Use quando mandarem uma referência sem narração e pedirem "recriar", "fazer igual com outro personagem" ou "trocar a marca deste vídeo".
---

# Recriação (só imagem + música)

> **Modo e estado:** `python kit/estado.py ver <pasta>` mostra o modo do vídeo, a etapa e as linhas da receita dela.
> Economia ligada: leia só esse trecho (a lista abaixo já é o resumo da receita); desligada: a receita inteira antes.
> Fim de etapa: `python kit/estado.py feita <pasta> <N> "<resumo>"`. Guiado: explique cada etapa e espere o ok;
> pede: pare só nas decisões; automático: siga até o fim dentro do teto de gasto.

**Receita completa:** `docs/PROCESSO-VIDEO-RECRIACAO.md`. Exemplo que validou: glow-up de 22 s aprovado
"perfeito" (projeto `ia2` de origem).

> **Direitos:** recrie a **estrutura** (ritmo, tipo de cena, viradas). Não reaproveite imagem, áudio ou texto do vídeo de
> outra empresa. A trilha é gerada no ElevenLabs Music. O vídeo final usa o personagem, o cenário e a marca novos.

## Fluxo resumido
1. **Analisar a referência:** `ffprobe`; folhas de quadros de 0,5 em 0,5 s; cortes com `select='gt(scene,0.15)'` (fusões não
   aparecem: confira na folha); Whisper para ver se há fala (uma frase só cobrindo tudo = não há); lista de cenas com tempos.
2. **Perguntas:** cenário (paisagem brasileira?), motor de vídeo, trilha, **tipo exato do personagem** e **como deve ser o
   "depois"** (simpático e bonito). Faltar isso custou retrabalho.
3. `python modelos/video-ia/novo_projeto.py iaN "Nome" --formato recriacao` (a marca ativa entra em `cenas.json > marca` e
   os logos em `iaN/marca/`).
4. **Tela da marca:** nunca peça à IA. Tela verde #00FF00 de frente na imagem + conteúdo por código (`tela_c03.py` como
   modelo, chroma com despill e máscara dilatada; trocas de tela nas batidas da trilha).
5. **Fichas R1/R2:** `--takes 3`, folha comparativa, **parar** e esperar a escolha. Arquivo que vale = nome do código.
   "Depois" gerado como edição do "antes" herda os defeitos: gere de novo anexando só o recorte do rosto.
6. **Cenas:** anexe só fichas validadas (anexar cena antiga contamina o personagem). Estética fotográfica: "full-frame
   camera, 50mm f/2, natural colors, subtle film grain, NOT HDR". Texto por cima: "keep the top quarter calm".
7. **Trilha:** `python ferramentas/trilha.py --versoes 2` → pessoa escolhe → `python ferramentas/batidas.py` → cada corte num
   ataque forte, `trilha_inicio` (a trilha começa com ~0,7 s de silêncio), `fim_video` no acorde final.
8. **Colab:** `empacotar.py` → célula única (receita §8) → `drive_sync.py`.
9. `revisao.py` → takes → `escolhas.json` (`_cortes`, `_vel_max`). Antes de refazer, pergunte o que incomodou
   (personagem, cenário ou movimento).
10. `montar.py cenas/legenda/video` → `batidas.py --conferir` (todos os cortes a ≤ 1 quadro de um ataque) → abrir o vídeo.
