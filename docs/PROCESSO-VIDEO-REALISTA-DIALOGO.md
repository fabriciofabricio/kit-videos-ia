# Processo: anúncio-diálogo FOTORREALISTA com lip-sync open source (receita do ia6)

> **Nota do kit:** esta receita foi escrita durante os vídeos reais que a validaram (pastas `ia1`…`ia6`, `cr01`…`cr10`,
> marcas como Faciality e Alma da Roça). Esses projetos **não vêm no kit**: os nomes mostram de onde veio cada regra.
> Onde se lê "o usuário", leia "quem pede o vídeo". Marca, site, logos e pronúncia vêm de `marcas/<marca>/marca.json`.

Receita do **ia6** ("Mesma idade", Faciality, 26/11/2026): recriação de um anúncio feito com IA de vídeo comercial
(`m1883748532985562_twfjTIhtHfU.mp4`, 3 esquetes, 2:24) com **imagens no ChatGPT, vozes no ElevenLabs e vídeo 100% open source
no Colab** (LTX-2.5 A2V). **Exemplo padrão (aprovado): `ia6e3/`** — esquete com diálogo em movimento + coberturas,
`entregas/2026-11-26_faciality-mesma-idade-esquete3_v2.mp4`. O `ia6/` (diálogo parado, v1) fica como referência do que evitar.

> **Projeto novo:** `python modelos/video-ia/novo_projeto.py iaN "Nome" --formato realista` (kit `modelos/video-ia/realista-dialogo/`
> com todas as ferramentas do ia6 e os JSONs do ia6 como exemplo). Antes de tudo: `docs/ACERTAR-DE-PRIMEIRA.md`.
> Cada lição abaixo custou uma rodada de Colab ou de imagens no ia6: seguindo a ordem, a **1ª versão sai sem rodadas extras**.

---

## 0. Dá para chegar no nível da referência só com open source? (resposta do ia6)
- **Imagem: sim.** ChatGPT com o bloco de estilo da seção 3 sai com cara de foto real (pele, poros, idade) de primeira.
- **Movimento/fala: perto, com processo.** O LTX-2.5 A2V é expressivo e rápido, mas tem 2 vícios: (1) com vários rostos ele às
  vezes faz o rosto ERRADO falar; (2) tende a VIRAR o rosto/olhos para a câmera no meio da fala. Os dois são tratados com
  imagem certa (seção 3), prompt certo (seção 5), vários takes e escolha automática (seção 6). Os pontos mais difíceis continuam sendo
  atuação "de ator" e mãos/objetos interagindo.

## 1. Tempos e custos de referência (ia6, 41 planos, ~2:26)
| Etapa | Tempo | Custo |
|---|---|---|
| Vozes (37 falas) + sons | ~5 min | ElevenLabs, pouco |
| Imagens (8 fichas + 17 cenas) | ~25 min (2 lotes em paralelo) | ChatGPT ~28 imagens |
| Colab, 1 rodada completa LTX (63 clipes) | setup 7 min + ~30 min A100 (L4: ~2 min/clipe) | ~5,3 unidades (A100) |
| Montagem | ~5 min | — |
| **ia6 real (com 3 rodadas de correção)** | ~5 h | ~14 unidades |
| **Meta com esta receita** (1 rodada com takes certos + 1 curta de sobra) | ~2 h | ~7-9 unidades |

## 2. Roteiro, produto e vozes
1. **Referência:** `ffprobe`; folha de quadros a cada 2 s; cortes `select='gt(scene,0.25)'`; transcrição com tempo
   (faster-whisper `small`, `language="en"`). Identifique os esquetes e as viradas (quem pergunta, quem tem o segredo, o CTA).
2. **Produto:** ler o site no dia e **só prometer o que está lá** (ia6: 6 fotos, 500+ pontos, protocolo sem cirurgia, "Antes de
   harmonizar, entenda seu rosto", 80 mil pessoas). A cartela também: o kit herdou "+500 estudos científicos", que o site não diz.
3. **Duração:** palavras do roteiro ÷ ~180 palavras/min (ElevenLabs `eleven_multilingual_v2`, `ritmo 1.1`, `--pausa 0.25`) ≈ duração.
   431 palavras → 143 s (referência 144 s). `pausa_depois: 0.9` na última fala de cada esquete (respiro na troca de cenário).
4. **Vozes:** biblioteca `shared-voices` (`language=pt, accent=brazilian`), preferir vozes de **conversa** (conversational,
   social_media) a vozes de locutor/narração. Uma voz por papel em `dialogo/elenco/iaN/pack.json` (stability 0.30-0.40,
   style 0.35-0.55). `python dialogo/ferramentas/vozes.py iaN --pausa 0.25` e **transcrever de volta** (faster-whisper `pt`) para
   pegar palavra comida (a marca sai "Faciality" sozinha pela regra de pronúncia).

## 3. Imagens (ChatGPT) — onde se ganha ou se perde a rodada de Colab
**Bloco de estilo** (já no `definir_imagens.py` do kit): "ULTRA-PHOTOREALISTIC still frame from a high-end live-action TV
commercial, ARRI Alexa 35-50mm, visible pores, fine lines, peach fuzz… NOT CGI, NOT airbrushed… exactly five fingers… faces in
the upper two thirds… no logos/crests". Fichas: "studio portrait, 85mm, real marks of age".

Regras (cada uma veio de um erro do ia6):
| Regra | Por quê |
|---|---|
| **Ficha do peito para cima, rosto GRANDE.** Para refazer mantendo a pessoa: anexar a ficha antiga ("the SAME man as the attached photo") | Ficha de corpo inteiro (Leo) = rosto pequeno = cópia pior nas cenas. |
| **Quem fala olha CLARAMENTE para o lado**, para quem ouve: "head and eyes clearly turned toward <X> on the <left/right>, three-quarter profile, NOT looking at the camera" | Imagem com o olhar quase na lente (N04b, desvio 0,13) = vídeo falando com o espectador, e NENHUM take corrige. |
| **Quem ouve de boca FECHADA**: "<Y> listens with the mouth closed" (nada de sorrisão/boca aberta) | Ouvinte de boca aberta (Fernando no N10, Rafael rindo no N01) = o LTX o faz "falar"; o S14 precisou de 12 takes. |
| **Preferir 1 rosto de frente por plano**: close de quem fala, ou por cima do ombro com quem ouve **de costas** | Plano com 2-3 rostos de frente é onde o LTX erra o falante. Use 2 rostos de frente só onde a cena pede (reação, piada visual). |
| **Close de verdade:** "TIGHT CLOSE-UP… only head, neck and top of shoulders, face LARGE, NO hands, nobody else, long lens" | "Close-up" sozinho saiu igual ao plano médio (N20 = N20b) e a alternância parecia corte pulando. |
| Dois ângulos por personagem nos monólogos (close + por cima do ombro), alternando a cada fala | Ritmo da referência sem repetir o mesmo enquadramento seguido. |
| Interação física (mão nos olhos): deixar na imagem e usar LTX | No LTX a mão ficou em 100% dos takes; no InfiniteTalk saiu no meio da fala. |

Ordem: fichas (`--so R1..R8`) → **uma referência por cenário** (N01, N10, N21; anexada nas outras cenas) → resto, em **2 lotes em
paralelo** (`chatgpt.py` aceita vários processos; ver `chatgpt/LEIA-ME.md` §4). Folha de revisão; refazer só o que falhar.

**Antes do Colab (obrigatório):** `python iaN/ferramentas/bocas.py` → conferir `revisao_bocas_ids.jpg` (ordem dos rostos) →
`python iaN/ferramentas/conferir_imagens.py`. Ele avisa **OLHAR** (quem fala olhando para a câmera; ignora planos por cima do
ombro) e **BOCA** (ouvinte de boca aberta). Refazer essas imagens AGORA custa ~2 min cada; depois custaria rodadas de Colab.

## 4. Planos (`definir_planos.py`)
- Cada fala = 1 plano (`fala`); fala longa (> ~5 s) = 2 planos em ângulos diferentes (`palavras: [0, k]` e `[k, null]`).
- Planos com mais de um rosto: `ouvintes` e `falantes` (índices do bocas.json, esquerda → direita; cuidado com detecção falsa
  no peito/mão: no S16 o índice 1 era o peito) e **`calados`** = descrição de quem fica calado ("the woman in the white t-shirt on
  the right") — vai para o prompt do LTX.
- `quem` = descrição visual + posição ("the tired man in the charcoal t-shirt on the left").
- `motor_falas: "ltx"`, **`takes_um_rosto: 2`**, **`takes_varios_rostos: 4`** (já no kit). `montagem`: `legenda: "caixa"`, `fps: 24`,
  `ambiente` por esquete, cartela com texto do site. `audio_extra`: `trilha: null` + ambientes + sting.

## 5. Colab (LTX-2.5 A2V)
- Grafo oficial `LTX-2.5_A2V_Two_Stage_Distilled` (Lightricks/ComfyUI-LTXVideo) achatado em `wf_ltx_a2v`: a voz pronta entra pelo
  `LTXVAudioVAEEncode` e fica **congelada** (`SetLatentNoiseMask` + `SolidMask 0`) nas 2 etapas; etapa 1 em meia resolução 8 passos
  `euler_ancestral`, upscaler latente 2×, etapa 2 com 3 passos `euler`, CFG 1. Saída **704×1280, 24 fps**, com a voz original.
- Modelos (repo gated `Lightricks/LTX-2.5`, `HF_TOKEN=` no `.env (raiz do kit)`): transformer e Gemma **int8 convrot**, VAEs, upscaler.
  Roda na A100 (~30-60 s/clipe) e na **L4** (~60-120 s/clipe, o `colab_rodar.sh` cai para ela quando falta A100).
- **Prompt** (montado pelo `empacotar.py`): começa por QUEM FALA ("<quem> is the ONLY person speaking… Brazilian Portuguese… lips in
  perfect sync"), depois QUEM FICA CALADO (`calados`), depois **"keeps looking at the person he or she is talking to… NEVER turns to
  look into the camera"**, depois a descrição da cena. Com a cena primeiro, o LTX escolhia o falante errado; sem a frase do olhar,
  ~1/3 dos planos virava para a câmera (a frase corrigiu 10 de 15 e ainda melhorou a sincronia: +0,52 → +0,70 no S07b).
- `forca_img` (força da imagem inicial): **fica 0,7** (oficial). 0,9 foi testado e não foi melhor.
- InfiniteTalk só como **take reserva** em closes difíceis (barba cheia: S15) — `--mais-takes … ` inclui 1 take dele.
- Rodar: `python iaN/ferramentas/empacotar.py` → `cd iaN && bash ferramentas/colab_rodar.sh "falas --seed 5000"` (sobe tudo,
  baixa cada clipe na hora, desliga a máquina no fim).

## 6. Escolha dos takes (`escolher_takes.py`) e conferência
- Mede, por take, no recorte ampliado de cada rosto (MediaPipe; no quadro inteiro ele não acha rosto pequeno): **corr** (abertura
  da boca × volume da voz, com folga de ±3 quadros), **fala** (quanto a boca de quem fala mexe), **ouve** (quanto a boca de quem
  ouve mexe) e **vira** (quanto cabeça + íris de quem fala viraram para a câmera desde o 1º quadro). Passa: corr ≥ 0,2,
  fala ≥ 0,012, ouve ≤ 0,02, vira ≤ 0,065. Fica com o melhor; relatório `revisao_takes.txt`; takes em `saida/falas/_takes/`.
- **Olhe a folha dos planos com interação/continuidade** (mão, objeto, roupa): a nota não vê isso. Escolha a olho com
  `take` + `take_motivo` no planos.json (ia6: S01 t4, S02 t2 — a mão ficava nos olhos; o InfiniteTalk tirava).
- Reprovados: `python iaN/ferramentas/empacotar.py --mais-takes S08,S10 --n 4 [--sem-it]` → Colab → `escolher_takes.py` de novo.
  Se reprovar por **vira** em todos os takes, o problema é a imagem (seção 3), não a seed.
- Gráfico boca × voz para tirar dúvida (ia6 `revisao_sync.png`): mostra atraso, boca mexendo na pausa, ouvinte falando.

## 7. Montagem e entrega
`python iaN/ferramentas/montar.py --saida v1.mp4` (24 fps, 1080×1920, −14 LUFS). Legenda **"caixa"** = texto preto em caixa branca
a ~1/4 do rodapé, blocos de até ~30 caracteres, nunca termina em palavrinha solta ("no", "a", "de") nem deixa 1 palavra sozinha
(exceto fala de 1 palavra). Ambiente por esquete em loop (volume 0,2-0,25). O cache refaz o segmento quando o clipe muda.
Cortes pedidos depois (ex.: "do 1:17 até o fim") = cortar no **início exato do plano** mais perto (`linha.py`), não no segundo cego.

## 7b. MOVIMENTO e retenção (ia6e3: o usuário achou o esquete "muito parado, só os dois conversando na cadeira")
Versão aprovada para seguir: `ia6e3/` → `entregas/2026-11-26_faciality-mesma-idade-esquete3_v2.mp4` (68,7 s, 22 planos).
No kit, esse é o modelo padrão de todo projeto realista: `ferramentas/definir_imagens.py` e `ferramentas/definir_planos.py` (o diálogo parado antigo fica em `*_dialogo_parado_ia6.py`).
| Regra | Como |
|---|---|
| **Corte a cada ~3 s** (v1 tinha planos de 4-7 s no mesmo enquadramento) | Fala longa = 2 planos; alterne diálogo e cobertura. |
| **Diálogo em movimento**, nunca sentado parado | Imagem já no meio da ação (andando lado a lado, mão no ombro, mão estendida, aperto de mão, dedo na têmpora) + no plano `acao` (o corpo continua a ação) e `camera` (travelling para trás, aproximação lenta, lateral). Fundo vivo: alunos treinando. |
| **Mostrar o que a fala descreve** (cobertura com a voz por cima) | Plano `tipo: "acao"`, `motor: "ltx"`, `fala` + `palavras` (cobre o trecho da voz), `movimento`, `camera`. O LTX recebe SILÊNCIO (ninguém mexe a boca). Ex.: "manda seis fotos" → selfies de vários ângulos; "relatório" → app no celular; "espelho" → gua sha; "quem não te vê" → reencontro no churrasco; "casamento" → entrada no casamento; "laser/botox" → cortes rápidos de clínica; "começando do zero" → faixa branca. |
| **Payoff visual**: ficha "depois" do personagem | Ficha nova anexando a "antes" ("the SAME man… months later"); transformação natural (bate com a promessa da marca). |
| **Produto na tela** | Celular com tela verde (de frente, ou por cima do ombro mostrando a frente) + `tela: "analise"` no plano; `tela_app.py` usa a ficha do personagem (`FOTO`) e acha os pontos do rosto sozinho. |
| Som | Trilha leve e animada bem baixa (0,09), ambiente só nos planos da academia, whoosh na entrada das coberturas. `audio_extra.py` com `trilha_ms` ≥ duração. |
| Takes | `takes_cobertura: 2` (o escolhedor fica com o que mais se mexe, sem salto de corte); diálogo 2/4. |
| **Conferir a olho TODO plano de diálogo em movimento** | A nota de lip-sync segue o rosto, mas em perfil e com câmera girando o "vira" não vale; e nenhuma nota vê **estranho entrando no quadro** (ia6e3: um rapaz desconhecido apertou a mão do Cláudio no E20 t2, outro apareceu na borda no E11 t2). Folha de 4 quadros por take → `take` + `take_motivo`. |
Custo do ia6e3: ~25 imagens ChatGPT; Colab 50 clipes em A100 ≈ 3,4 unidades (~25 min) — mais uma rodada perdida por defeito do `colab_rodar.sh` (corrigido).

## 8. Checklist da 1ª versão (siga e marque)
- [ ] Ritmo: nenhum plano > ~5 s; nenhum trecho > ~8 s sem cobertura ou mudança de ângulo/ação.
- [ ] Roteiro com contagem de palavras ≈ duração-alvo; promessas e cartela conferidas no site do dia.
- [ ] Vozes de conversa, transcritas de volta sem erro.
- [ ] Fichas do peito para cima; 1 referência por cenário gerada antes das cenas.
- [ ] Em toda cena: quem fala olha para o lado (para quem ouve); quem ouve de boca fechada; poucos rostos de frente.
- [ ] Closes pedidos como TIGHT CLOSE-UP; ângulos diferentes alternando nos monólogos.
- [ ] `bocas.py` conferido; `conferir_imagens.py` sem avisos (ou avisos aceitos conscientemente).
- [ ] `calados` em todo plano com mais de um rosto de frente; `takes_um_rosto: 2`, `takes_varios_rostos: 4`.
- [ ] Colab: 1 rodada → `escolher_takes.py` → folha dos planos com interação → `--mais-takes` só nos reprovados.
- [ ] Montagem: 24 fps, legenda caixa, −14 LUFS; quadros no meio de cada plano conferidos (olhar, mão, rosto certo).

## 9. Armadilhas (todas aconteceram no ia6)
| Problema | Solução |
|---|---|
| LTX mexe a boca do rosto errado (vários rostos) | Prompt começa por quem fala + `calados`; 4 takes; ouvintes de boca fechada na imagem. |
| LTX vira o rosto/olhos para a câmera | Imagem com olhar claro para o lado + frase do olhar no prompt; `vira` no escolhedor. |
| Imagem já olha para a câmera (N04b) | `conferir_imagens.py` antes do Colab; refazer a imagem. |
| InfiniteTalk solta a mão que estava nos olhos | LTX nesses planos + take fixo a olho. |
| Medida de boca dava zero em planos abertos | Recortar e ampliar a região de cada rosto (posições do `bocas.json`). |
| Correlação baixa em clipe bom | Folga de ±3 quadros + volume suavizado. |
| Medida de olhar não pegava virada | Referência = 3 primeiros quadros (a imagem) e íris + cabeça, não só cabeça. |
| Escolhedor gravava a escolha antiga por cima do take 1; takes ≥ 10 sumiam | Corrigido (compara bytes; aceita `x10`, `x11`…). |
| A 30 fps o vídeo do LTX repetia quadros | `montagem.fps: 24`. |
| Legenda terminando em "no" / "né?" sozinho | Regras da legenda caixa (seção 7). |
| Lote do ChatGPT derrubou o de outra tarefa | Nunca matar Chrome do perfil; `chatgpt.py` compartilha ou usa o gêmeo `@2`. |
| Colab sem A100 | L4 roda o LTX int8 (~2× mais lento); planejar o tempo. |
| Medida de lip-sync dava zero/absurda em plano andando ou com câmera em movimento (ia6e3) | A janela do rosto agora SEGUE a boca quadro a quadro; com câmera em arco/lateral o "vira" é ignorado (o ângulo muda de propósito). Rosto de perfil ainda dá "vira" alto à toa: conferir a olho. |
| Estranho entra no quadro no meio do take (ia6e3 E20 t2, E11 t2) | Nenhuma nota pega: folha de 4 quadros de cada take de diálogo em movimento antes de escolher. |
| `colab_rodar.sh` só baixava clipes com nome "S…" e desligou a máquina com 50 clipes "E…" dentro (ia6e3, ~3 unidades perdidas) | Corrigido: aceita qualquer id e só desliga depois de conferir que baixou TODOS os clipes gerados; se faltar, deixa a máquina ligada e avisa. |
