# Processo — vídeo de anúncio vertical com IA (receita do ia1)

> **Nota do kit:** esta receita foi escrita durante os vídeos reais que a validaram (pastas `ia1`…`ia6`, `cr01`…`cr10`,
> marcas como Faciality e Alma da Roça). Esses projetos **não vêm no kit**: os nomes mostram de onde veio cada regra.
> Onde se lê "o usuário", leia "quem pede o vídeo". Marca, site, logos e pronúncia vêm de `marcas/<marca>/marca.json`.

> **Outros formatos:** recriar um vídeo de referência só com música → `docs/PROCESSO-VIDEO-RECRIACAO.md` (ia2);
> **história cantada (Suno)** → `docs/PROCESSO-VIDEO-CANTADO.md` (ia3).
> **Antes de tudo:** `docs/ACERTAR-DE-PRIMEIRA.md` (defeitos que já deram retrabalho e as regras de prompt que os evitam).
>
> **Novidades do ia3 que valem aqui também (kit `modelos/video-ia/` já atualizado):**
> - `empacotar.py --so C03,C04`: zip só com as cenas a refazer (no zip elas viram i2v).
> - `drive_sync.py`: com a pasta `saida` do Colab pública (`cenas.json` → `drive_saida`), baixa os clipes sozinho e recusa a versão antiga.
> - `montar.py video`: normaliza o áudio antes (o loudnorm no filter_complex perdia trechos de 3 s) e confere a duração; `fade_in`; `_encaixar`.
> - Legenda TikTok pode vir de tempos de palavra prontos (`audio/palavras.json`), sem `alinhar.py`.
> - Etapa 10 (Veo pela API): **só quando o usuário pedir**, confirmando o gasto; use `--inicio/--fim` para transformações.
> - Telas de celular animadas com o app encaixado quadro a quadro: `tela.py` + `tela_app.py`.

Receita validada no **ia1 (Alma da Roça / O Aristocrata, 2min06s, aprovado em 2026-11-19)**.
Para um vídeo novo, siga as etapas na ordem. Cada etapa diz **quem faz**, **o que entra**, **o que sai** e o comando.
Exemplo completo de cada arquivo: a pasta `ia1/`.

---

## 0. Visão geral

**Resultado:** vídeo 1080x1920, 30 fps, com cenas 3D animadas por IA, um apresentador falando (lip-sync) no rodapé, legenda estilo TikTok palavra por palavra e cartelas de oferta.

**Formato do anúncio:** narração em 2ª pessoa, tom de amigo zoeiro, com um personagem-mascote vivendo a história (o "Zé" esqueleto). O apresentador (o "doutor") narra no rodapé.

| Ferramenta | Papel | Quem opera |
|---|---|---|
| Claude (Max) | Roteiro, prompts, alinhamento, scripts, análise dos takes, montagem e legenda | Claude |
| ElevenLabs (texto para fala, Eleven v3) | Narração | **Usuário, à mão no site** |
| Gemini (Nano Banana Pro) | Imagens-chave de cada cena e do apresentador | **Usuário, à mão no chat** |
| Google Colab Pro (A100) + ComfyUI | Anima as cenas (Wan 2.2 I2V) e o apresentador (InfiniteTalk) | Usuário roda as células; o script é do Claude |
| API de vídeo do ElevenLabs (Veo 3.1 Fast) | Refazer as cenas que saíram ruins no Colab | Claude, pela API (chave em `.env (raiz do kit)`) |
| FFmpeg + libass (no PC) | Montagem, chroma key, legenda, cartelas, áudio | Claude |

**Regras de trabalho combinadas com o usuário:**
- O usuário gera **imagens e voz à mão**; o Claude manda cada prompt pronto no chat e guia passo a passo.
- **Triagem: o usuário primeiro.** Antes de analisar imagens ou takes, pergunte se ele quer avaliar sozinho. O Claude só analisa se ele pedir.
- O Claude faz sozinho todo o resto: scripts, renders locais, chamadas de API e renomeação de arquivos.
- Responder em português.

**Custo e tempo medidos no ia1:**

| Etapa | Tempo | Custo |
|---|---|---|
| Narração (ElevenLabs, 126 s) | ~10 min do usuário | plano ElevenLabs |
| Alinhamento Whisper (CPU) | ~10-15 min | 0 |
| ~30 imagens no Gemini | algumas horas do usuário | plano Gemini |
| Colab A100: setup + 48 clipes + apresentador | algumas horas (aba aberta) | estimado ~15 unidades (*anotar o valor real no próximo*) |
| Refazer 1 cena no ElevenLabs (Veo 3.1 Fast) | ~70 s | ~600 créditos por segundo de vídeo (8 s = 4.848, 4 s = 2.424) |
| Render das cenas (`montar.py cenas`) | ~18 min | 0 |
| Render final, com e sem legenda (`montar.py video`) | ~8,5 min | 0 |

---

## Etapa 1 — Criar a pasta do projeto  *(Claude)*
```
python modelos/video-ia/novo_projeto.py iaN "Nome do produto" --formato narracao
```
O script cria `ia2/` com `ferramentas/`, `colab/ia1_pipeline.py`, `fontes/` (Montserrat Black), um `cenas.json` modelo, o `escolhas.json` e as pastas vazias.
O nome interno `ia1_pipeline.py` e o zip `ia1_entrada.zip` ficam iguais em todo projeto, de propósito. A pasta do Drive é deduzida do lugar onde o script for colocado.

## Etapa 2 — Analisar a referência  *(Claude)*
- Se houver um anúncio de referência, transcreva-o (faster-whisper) em `referencia/transcricao-original.txt`.
- Anote a estrutura: gancho (até 3 s), problema, virada, prova, mecanismo (ingredientes), transformação, produto, oferta, urgência.
- Liste a oferta (preço, brinde, garantia, prova social) e **peça ao usuário para confirmar os números**. No ia1 eles vieram do anúncio antigo.

## Etapa 3 — Roteiro e lista de cenas  *(Claude)*
- **`ROTEIRO-ELEVENLABS.md`:** texto falado com tags do Eleven v3 (`[excited]`, `[serious]`, `[sarcastic]`, `[laughs]`, `[confident]`, `[urgent]`), mais a configuração da voz. Tamanho: ~2.000 caracteres para ~2 min.
- **`cenas.json`:** uma cena por frase ou ideia (o ia1 tem 26):
  - `id` (C01…), `fala` (trecho exato do roteiro, **sem as tags**), `movimento` (prompt de movimento **em inglês**), `tipo`.
  - `tipo: "i2v"` = a IA anima a imagem. `tipo: "still"` = imagem parada com zoom na montagem. Use `still` em **produto com rótulo ou texto**, porque a IA embaralha letras.
  - Duração ideal: 2-7 s. O Wan gera no máximo 121 quadros (7,5 s); uma cena mais longa é desacelerada até ~1,2x sem ficar feia. Acima disso, divida a cena.
  - O `movimento` deve descrever **uma ação simples**, a câmera e **o que não pode mudar**.
- Preencha também `vocabulario` (nomes próprios para o Whisper), `legenda.destaques` e `cartelas` (veja a seção "Configuração do cenas.json").

## Etapa 4 — Narração  *(usuário, à mão)*
- ElevenLabs → Text to Speech → **Eleven v3**. Voz pt-BR masculina "parceiro contando um segredo", não de locutor de rádio. Stability = Natural.
- Gerar o texto inteiro de uma vez, fazer 2 ou 3 versões e ficar com a melhor. Se um trecho falhar, regerar só o parágrafo e mandar à parte.
- Salvar em `iaN/audio/narracao.mp3`.

## Etapa 5 — Alinhar a narração  *(Claude, ~10-15 min na CPU)*
```
cd iaN && python ferramentas/alinhar.py
```
Gera `audio/palavras.json` (tempo de cada palavra do roteiro), `audio/whisper.txt` e grava `inicio` e `fim` de cada cena no `cenas.json`.
Confira o casamento (no ia1 foi 97% exato). Diferenças só em numerais e grafia são normais. Uma palavra "engolida" pela voz pede regerar aquele trecho.
**Tem que vir antes do Colab:** o número de quadros de cada cena sai dessas durações.

## Etapa 6 — Imagens no Gemini  *(usuário, à mão; prompts do Claude)*
**Rota padrão (validada no ia2 e no ia3):** `gemini/gemini.py` (gemini-webapi, sem API key, várias contas; troca sozinho quando uma
conta bate o limite ou a sessão cai, e anota quando cada uma volta). O Claude escreve `iaN/lote-gemini.json` além do `PROMPTS-GEMINI.md`.
Como instalar, cadastrar as contas (`conta login NOME`) e ver os limites: `gemini/LEIA-ME.md`.
**Antes de gerar, pergunte o motor (Gemini ou ChatGPT)**: regras e situação de cada um em `docs/ACERTAR-DE-PRIMEIRA.md`, seção 0.
ChatGPT: `chatgpt/chatgpt.py` (guia `chatgpt/LEIA-ME.md`).

O Claude escreve `PROMPTS-GEMINI.md` e manda cada prompt no chat. Método (ver `ia1/PROMPTS-GEMINI.md`):
- **Uma imagem por mensagem, nunca em grade.** A grade só serve para a ficha de rotação do personagem.
- **Um chat por ambiente** (banheiro, fazenda, infográficos, armazém…). Na 1ª mensagem de cada chat, anexe as fichas do personagem (R1 + R2).
- Modelo **Nano Banana Pro**. No máximo 2 correções por imagem; se não resolver, repita o prompt original.
- **Sem texto nas imagens.** Textos, preços e selos entram na montagem.
- **Vertical 9:16.** As imagens chegaram a 768x1376, o que serve.
- **O sujeito principal fica fora do terço de baixo**, porque o apresentador cobre o rodapé.
- **Apresentador:** chat separado, fundo **verde chapado #00FF00**, 3:4, dos joelhos para cima, boca fechada (D1). Opcional: D2 gesticulando.
- **Produto:** peça ao usuário fotos reais (caixa, barra) e anexe no chat do produto. **Escreva a cor e a forma reais do produto em todos os prompts.** No ia1, "brown soap bar" saiu marrom-chocolate, mas a barra real é terracota.
- (Modo à mão) O usuário salva em `iaN/passos/passo N/` (ex.: `ia1/passos/`). O Claude renomeia para `iaN/imagens/C01.jpg…`, `D1.png`, `R1…`.
- **Triagem:** pergunte se o usuário quer avaliar sozinho antes de abrir as imagens.
- **Validação das fichas (obrigatória):** gere primeiro só as imagens-base dos personagens (R1, R2…), pare e peça o ok do usuário. As cenas que usam as fichas como referência só são geradas depois (`gemini.py lote ... --so R1,R2`, depois o resto). Trocar uma ficha obriga a refazer as cenas que a usaram.

## Etapa 7 — Animar no Colab  *(Claude prepara; usuário roda)*
**Antes, escolher o melhor modelo open source de cada cena** (`docs/MODELOS-POR-CENA.md`): Wan 2.2 rápido, Wan 2.2 HQ
(física fina) ou LTX-2.5 (cena longa, som nativo, câmera e realismo). O Claude roda, confere a tabela e mostra o resumo ao usuário.
```
cd iaN && python ferramentas/escolher_modelo.py && python ferramentas/empacotar.py
```
Gera `colab/ia1_entrada.zip` (cenas.json, narração, imagens) e `colab/ia1_colab.ipynb`.
Passos do usuário:
1. Subir para **`Meu Drive/iaN/`** os 3 arquivos: `ia1_entrada.zip`, `ia1_pipeline.py` e `ia1_colab.ipynb`.
2. Abrir o notebook e ir em **Runtime → Change runtime type → A100 GPU** (High-RAM se houver). Se a A100 estiver indisponível, usar L4.
3. Rodar as células na ordem: Drive (o `nvidia-smi` deve mostrar A100) → Preparar (~10-15 min) → Cenas → Doutor.
   Ou usar a célula "Atalho", que roda tudo e desliga a GPU no fim.
4. **Deixar a aba aberta** (o Colab Pro não roda em segundo plano). Se cair, rodar a célula de novo: ele continua de onde parou.
5. No fim: **Runtime → Disconnect and delete runtime**.

O que o pipeline faz:
- **Cenas:** cada uma no modelo do `cenas.json`: `wan22` (Wan 2.2 + LoRA 4 passos, 480x864, 16 fps, 2 takes), `wan22_hq`
  (20 passos, 1 take) ou `ltx25` (576x1024, 24 fps, com áudio, até 20 s). Saída em `saida/cenas/{id}_t1.mp4` e `_t2.mp4`;
  o que rodou de verdade fica em `saida/cenas/modelos_usados.txt`.
- **Apresentador:** InfiniteTalk, 480x640, 25 fps, em blocos de 81 quadros que continuam do anterior. Saída em `saida/doutor.mp4`, sem áudio e com a duração exata da narração.

Se aparecer "Erro", o usuário copia a mensagem e manda para o Claude corrigir o `ia1_pipeline.py`.

## Etapa 8 — Trazer a saída  *(usuário)*
Baixar `Meu Drive/iaN/saida/` como zip e extrair em `iaN/saida/`. A pasta `doutor_quadros/` não é necessária (só serve para retomar no Colab).

## Etapa 9 — Revisar os takes  *(Claude gera; usuário decide quem avalia)*
```
cd iaN && python ferramentas/revisao.py
```
Gera `revisao/comparar_cenas.mp4` (take 1 | take 2 lado a lado, com a fala do trecho) e `revisao/doutor_com_audio.mp4` (para conferir o lip-sync).
**Pergunte:** "Quer avaliar sozinho ou quer que eu analise?"

Como o Claude analisa (se pedido):
- Monta folhas com 4 quadros por take (25/50/75/100%) e 4 cenas por folha, em `revisao/folhas/`, e compara com a `fala` de cada cena.
- Defeitos a procurar:
  - mãos ou pessoas extras entrando no quadro;
  - olhos virando buraco preto ou ficando vermelhos;
  - o rosto ou o objeto mudando de forma (aparece nariz, aparecem olhos);
  - a ação "voltando" no fim (o cravo volta para o poro, a camisa volta para o corpo);
  - camadas que se desmancham;
  - líquido estranho;
  - a câmera virando de um jeito esquisito no final.
- Grava `escolhas.json`: `{"C01": 2, …, "_cortes": {"C03": 4.3}}`. O corte faz usar o clipe só até N segundos; o resto do tempo da cena é preenchido desacelerando.
- Para o apresentador, olhe ~12 quadros espalhados pelo vídeo: o rosto não pode mudar e o fundo verde tem que ser uniforme. O usuário confere a boca assistindo.

## Etapa 10 — Refazer cenas ruins  *(Claude, pela API do ElevenLabs)*
> **Mudou em 2026-11-20:** o usuário gera os vídeos por conta própria. O Claude NÃO chama a API de vídeo: entrega a imagem inicial, o prompt de movimento e a duração, e diz onde salvar (`saida/cenas/<ID>_t<N>.mp4`).
É mais barato e rápido do que abrir o Colab de novo, e o Veo respeita melhor a física.
```
cd iaN && python ferramentas/eleven_video.py C14 --take 3 --dur 8 --prompt "..." --neg "..."
python ferramentas/eleven_video.py --saldo
```
- Requisitos: plano **Pro ou acima** e chave com permissão Image & Video / Flows em `.env (raiz do kit)` (`ELEVENLABS_API_KEY=…`).
- Configuração: Veo 3.1 Fast, 9:16, 720p, `duration_secs` só pode ser **4, 6 ou 8**, sem áudio. A imagem da cena vai como primeiro quadro (base64).
  - O Veo **não aceita** `enhance_prompt=false`.
  - O Seedance precisa de liberação de acesso antes de usar.
- O script salva em `saida/cenas/{id}_t3.mp4` e imprime o gasto (saldo antes e depois). Depois, aponte `escolhas.json` para o take 3.
- Prompt que funcionou: descreva o estilo, **uma** ação lenta e o que fica parado ("the skin layers stay perfectly still and solid, no deformation"). Coloque no `--neg` o defeito que apareceu no Wan.
- **Confira o fim:** o Veo tende a "desfazer" a ação nos últimos segundos. Corte com `_cortes` (no ia1, a C14 foi usada só até 5,6 s).

## Etapa 11 — Montagem e legenda  *(Claude)*
```
cd iaN
python ferramentas/montar.py cenas      # render/seg/{id}.mp4 (~18 min; cache: só refaz o que faltar)
python ferramentas/montar.py legenda    # render/legenda.ass (segundos)
python ferramentas/montar.py video      # render/sem_legenda.mp4 + render/final.mp4 (~8,5 min)
python ferramentas/montar.py cenas --refazer C04,C14   # regera só esses segmentos
```
O que acontece em cada parte:
- **Cenas:** usa o take do `escolhas.json` e o corte de `_cortes`, ajusta à duração exata da cena (cortando ou desacelerando), interpola 16→30 fps (`minterpolate` mci), amplia para 1080x1920 (lanczos) e aplica um unsharp leve. Os `still` recebem um zoom lento, configurado por `zoom` na cena.
- **Apresentador:** chroma key `apresentador.chroma` + despill, altura `altura_rel` × 1920 (0,42 = 806 px), centralizado no rodapé. **Some nas cenas com `"doutor": false`** (as de produto) num corte seco, junto com a troca de cena.
- **Áudio:** narração com loudnorm a −14 LUFS, AAC 192k.
- **Legenda:** queimada só no `final.mp4`. O `sem_legenda.mp4` fica disponível caso queiram legendar em outro lugar.
- **Mudou só a legenda?** Rode `legenda` e depois `video`, sem refazer as cenas.

## Etapa 12 — Entrega e arquivamento
- Entregar `iaN/render/final.mp4`.
- Pode apagar depois: `saida/doutor_quadros/` (só serve para retomar no Colab), `render/seg/` (cache, ~150 MB) e `revisao/folhas/`.
- Guardar: `cenas.json`, `escolhas.json`, `imagens/`, `audio/`, `saida/cenas/`, `saida/doutor.mp4`, os `.md` de prompts e roteiro.
- Atualizar `PROGRESSO.md`.

---

## Configuração do `cenas.json` (tudo que é específico do vídeo)
```jsonc
{
  "apresentador": {"imagem": "D1.png", "altura_rel": 0.42, "chroma": "0x08A70B"},  // chroma = verde medido no doutor.mp4
  "vocabulario": "Alma da Roça, O Aristocrata, capim-santo, lauril, karité",          // ajuda o Whisper
  "legenda": {"y": 1085, "destaques": ["espinha", "lauril", "grátis", "30", "100", "mil"]},  // palavras sempre verdes
  "cartelas": [
    {"texto": "5 + 5 GRÁTIS", "cena": "C25", "palavra": "5", "estilo": "Card", "y": 330, "rot": -4},
    {"texto": "30 DIAS DE GARANTIA", "cena": "C25", "palavra": "30", "estilo": "Card2", "y": 500, "rot": 3}
  ],
  "cenas": [
    {"id": "C22", "tipo": "still", "doutor": false, "zoom": {"z": [1.0, 1.12], "cy": [0.5, 0.5]}, ...},
    {"id": "C25", "tipo": "still", "doutor": false, "zoom": {"z": [1.45, 1.0], "cy": [0.36, 0.5]}, ...}
  ]
}
```
- **`zoom`:** `z` é o zoom no início e no fim; `cy` é o centro vertical (0 = topo, 1 = base) no início e no fim.
  Exemplo: começar perto das caixas de cima, onde o texto é legível, e abrir até a imagem inteira.
- **Cartela:** entra quando a `palavra` é dita dentro da `cena` (compare já convertida: "cinco" → "5") e fica até o fim da cena, ou até `ate` (em segundos).
- **Para medir o verde do apresentador:** pegue um pixel do fundo no `doutor.mp4` e converta para hex.

## Estilo da legenda (o que foi aprovado)
- **Fonte e cores:** Montserrat Black (`fontes/`), maiúsculas, branca com contorno preto de 8 px e sombra 4. Tamanho 88 em 1080x1920. Centro em y=1085, logo acima da cabeça do apresentador.
- **Blocos:** de 1 a 3 palavras e até 16 caracteres. Um bloco novo começa em pontuação, em pausa maior que 0,3 s ou na troca de cena. Entra com um "pop" (72% → 110% → 100% em 170 ms).
- **Destaques:** a palavra falada no momento fica **amarela e 116%**. As palavras de `destaques` ficam **verdes** o bloco inteiro.
- **Números:** por extenso viram dígitos ("três semanas" → "3 SEMANAS", "cem mil" → "100 MIL"). "um/uma/duas" não são convertidos (artigo, "duas vezes").
- **Pontuação:** some, exceto `?` e `!`.
- **Cartelas:** `Card` = caixa vermelha com texto branco 104; `Card2` = caixa amarela com texto escuro 72. Entram crescendo de 0 com uma leve inclinação.
- **Onde ajustar:** cores e tamanhos em `montar.py` (`BRANCO/AMARELO/VERDE` e os `Style:` do ASS); posição e destaques no `cenas.json`.

---

## Aprendizados (o que deu errado ou certo no ia1)
1. **Cor e forma reais do produto em todos os prompts**, com fotos reais anexadas. Um "brown bar" genérico gerou a cor errada em 3 imagens.
2. **Produto com texto = `still`.** O texto das caixas na C25 saiu embaralhado nas de baixo. Solução: um zoom que começa nas caixas legíveis, mais as cartelas por cima. Plano B: compor a foto real da caixa recortada (rembg).
3. **Produto no terço de baixo some atrás do apresentador.** Nas cenas de produto, use `"doutor": false`.
4. **O Wan 2.2 rápido (4 passos) erra física fina:** camadas, líquidos, objetos que entram e saem. Gere 2 takes; o que falhar nos dois vai para o Veo (Etapa 10).
5. **Defeitos típicos do Wan:** mãos extras, olhos que viram buraco, ação que se desfaz no final, câmera que vira no fim. Quase sempre há um take aproveitável, às vezes com corte.
6. **O Veo desfaz a ação no fim:** confira os últimos 2 s e use `_cortes`.
7. **Interpolar 16→30 fps** (`minterpolate`) deixa o Wan bem mais fluido; vale os ~18 min de render.
8. **Desacelerar até 1,2x não aparece.** Cenas acima de 7,5 s ficam em 1,1-1,2x.
9. **Alinhar a narração antes de gerar as cenas:** o número de quadros vem dela.
10. **O InfiniteTalk em blocos com retomada no Drive** aguenta 2 min de fala sem o rosto mudar. O fundo verde #00FF00 sai uniforme e o chroma fica limpo.
11. **Colab Pro:** escolher a A100 *antes* de rodar (Runtime → Change runtime type), manter a aba aberta e desligar no fim.
12. **Remotion só é grátis até 3 pessoas.** Por isso tudo é FFmpeg + ASS: as cartelas também saíram em ASS, sem precisar do HyperFrames.

## Próximas melhorias (ainda não testadas)
- **Trilha e efeitos sonoros** pela API do ElevenLabs (Music e Sound Effects): trilha baixa com ducking sob a voz, whoosh nos cortes, "pop" nas cartelas.
- Anotar as unidades do Colab gastas por vídeo.
- Gerar as cenas difíceis (infográficos, líquidos) direto no Veo e deixar no Wan só as de personagem.

## Checklist rápido para um vídeo novo
- [ ] 1. `novo_projeto.py iaN` (Claude)
- [ ] 2. Referência analisada, oferta confirmada pelo usuário (Claude)
- [ ] 3. `ROTEIRO-ELEVENLABS.md` + `cenas.json` (Claude)
- [ ] 4. `audio/narracao.mp3` (usuário)
- [ ] 5. `alinhar.py` → tempos no `cenas.json` (Claude)
- [ ] 6. `PROMPTS-GEMINI.md` → imagens em `imagens/` (usuário gera, Claude renomeia; triagem: usuário primeiro)
- [ ] 7. `empacotar.py` → Drive → Colab A100 (usuário roda)
- [ ] 8. `saida/` baixada (usuário)
- [ ] 9. `revisao.py` → perguntar quem avalia → `escolhas.json`
- [ ] 10. Cenas ruins → `eleven_video.py` (Claude)
- [ ] 11. `montar.py` → `render/final.mp4` (Claude)
- [ ] 12. Notas do usuário (máx. 2 rodadas) → entrega → limpeza → `PROGRESSO.md`
