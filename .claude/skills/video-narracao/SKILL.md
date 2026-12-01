---
name: video-narracao
description: Anúncio vertical narrado com IA — roteiro com tags do Eleven v3, narração, alinhamento Whisper, cenas 3D animadas no Colab (Wan 2.2/LTX-2.5), apresentador com lip-sync (InfiniteTalk) em tela verde no rodapé, legenda TikTok palavra por palavra e cartelas de oferta. Use quando a pessoa escolher o formato narração, pedir "anúncio com narrador", "apresentador falando", "mascote contando a história", ou recriar um anúncio narrado.
---

# Vídeo narrado + apresentador

**Receita completa:** `docs/PROCESSO-VIDEO-IA.md` (12 etapas, custos medidos, estilo de legenda aprovado). Leia antes.
Exemplo que validou: anúncio de sabonete de 2min06s. Os JSONs de modelo vêm do projeto `ia1` de origem.

## Fluxo resumido (quem faz)
1. `python modelos/video-ia/novo_projeto.py iaN "Nome" --formato narracao` *(Claude)*
2. Referência: transcrever (faster-whisper), anotar a estrutura (gancho ≤3 s, problema, virada, prova, mecanismo,
   transformação, produto, oferta, urgência) e **confirmar os números da oferta** com a pessoa *(Claude)*
3. `ROTEIRO-ELEVENLABS.md` (tags `[excited]`, `[serious]`...; ~2.000 caracteres ≈ 2 min) + `cenas.json` (uma cena por frase,
   `movimento` em inglês com **uma** ação + o que não muda; produto com rótulo = `still`) *(Claude)*
4. Narração no ElevenLabs (Eleven v3, voz "parceiro contando um segredo", 2-3 versões) → `iaN/audio/narracao.mp3`.
   Pode ser à mão pela pessoa ou pela API, se ela preferir. A pronúncia da marca: `marca.json > pronuncia`.
5. `python ferramentas/alinhar.py` (antes do Colab: os quadros de cada cena saem daqui) *(Claude)*
6. Imagens: perguntar o motor → `lote-gemini.json` → **fichas R1/R2 e apresentador D1 (fundo #00FF00) primeiro, parar,
   ok** → cenas. Sujeito fora do terço de baixo (o apresentador cobre). Cor e forma reais do produto em todo prompt, com
   fotos reais anexadas *(Claude gera)*
7. `python ferramentas/escolher_modelo.py` → revisar → mostrar resumo → `python ferramentas/empacotar.py` → Colab
   (pessoa roda, ou Claude pela Colab CLI se autorizado) *(Colab)*
8. `drive_sync.py` (pasta `saida` pública) ou a pessoa baixa `saida/` *(automático)*
9. `python ferramentas/revisao.py` → "quer avaliar ou eu analiso?" → `escolhas.json` (`_cortes` quando a ação se desfaz)
10. Cenas ruins: refazer no Colab (`empacotar.py --so C05`), com outro modelo (`cenas --so C05 --modelo wan22_hq --refazer`) ou no Flow (Omni) com ok de gasto
11. `python ferramentas/montar.py cenas` → `legenda` → `video` *(Claude)*
12. Entrega + lições na receita

## Pontos que mais dão retrabalho
- Produto com texto vira `still` com zoom + cartela por cima (a IA embaralha letras).
- Produto no terço de baixo some atrás do apresentador: `"doutor": false` nessas cenas.
- Wan 4 passos erra física fina (líquido, camadas): `wan22_hq` ou LTX nessas cenas (`docs/MODELOS-POR-CENA.md`).
- Confira o fim de cada clipe: a ação "volta" (cravo volta ao poro). Use `_cortes`.
- Interpolar 16→30 fps vale os minutos de render; desacelerar até 1,2× não aparece.
