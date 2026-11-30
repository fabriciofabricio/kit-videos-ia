# Processo: vídeo-diálogo de personagens em cutscene de PS2, com lip-sync (receita do ia5)

> **Nota do kit:** esta receita foi escrita durante os vídeos reais que a validaram (pastas `ia1`…`ia6`, `cr01`…`cr10`,
> marcas como Faciality e Alma da Roça). Esses projetos **não vêm no kit**: os nomes mostram de onde veio cada regra.
> Onde se lê "o usuário", leia "quem pede o vídeo". Marca, site, logos e pronúncia vêm de `marcas/<marca>/marca.json`.

Receita do **ia5** ("Nunca foi sobre o cabelo", Faciality), **aprovado pelo usuário como PERFEITO na v3** (24/11/2026).
Comédia curta em diálogo (3 personagens, ~30 falas, ~80 s), cortes a cada fala, legenda amarela, virada final para o produto
e cartela "link na bio". Exemplo completo de cada arquivo: a pasta `ia5/`. Custos reais e versões: `ia5/RELATORIO.md`.

> **Antes de tudo:** `docs/ACERTAR-DE-PRIMEIRA.md` (motor de cada rodada, limites). Projeto novo:
> `python modelos/video-ia/novo_projeto.py iaN "Nome" --formato ps2` (copia o kit `modelos/video-ia/ps2-dialogo/`:
> ferramentas, pipeline do Colab, fontes e JSONs de exemplo já preenchidos com o ia5 para servir de modelo).

---

## 0. Regras combinadas com o usuário
| Assunto | Regra |
|---|---|
| Motor | Perguntar antes de cada rodada (imagens: ChatGPT ou Gemini; ação: Veo do Gemini ou Veo do ElevenLabs), mostrando o limite. No ia5 o usuário deu **autonomia total** (memória `ia5-autonomia-total`); confirmar se vale para o projeto novo. |
| Fichas | Gerar **só as fichas** dos personagens e **parar** para o usuário aprovar. Cenas só depois. |
| Vozes | Escolha de voz é gosto: gerar **4 amostras com a mesma fala** e perguntar. Voz aprovada vira permanente para o personagem (ex.: memória `voz-gabriel`). |
| API paga de vídeo | Veo do ElevenLabs só como plano B do Gemini e dentro do teto combinado (ia5: 30 mil créditos). |
| Análise | Perguntar antes de analisar takes, salvo autonomia dada. |

---

## 1. As decisões e o porquê de cada uma

| Decisão | Por quê (o que aconteceu no ia5) |
|---|---|
| **Estética "cutscene de PS2"** (low-poly, textura borrada, cabelo em blocos, luz assada, serrilhado, 480i) | Pedido do usuário; dá identidade e disfarça imperfeições da IA (rosto low-poly tolera mais). |
| **Descrever o PS2 em detalhe no prompt** + anexar a ficha PS2 | Anexar quadros de um vídeo "3D moderno" como estilo puxava o visual para longe do PS2. O bloco de estilo validado está em `imagens.json` (`estilo_cena`, `estilo_ficha`). |
| **Imagens no ChatGPT**, toda cena com **fichas + imagem do cenário anexadas** | Mantém rosto, roupa e lugar iguais entre planos. Cenário = um plano de referência (no ia5, V04 barbearia e V05 boteco). |
| **Cenários brasileiros** (barbearia de bairro, boteco de esquina ao pôr do sol) | Público BR; a referência era americana (lanchonete anos 50). |
| **Copiar a decupagem da referência plano a plano** (35 cortes medidos quadro a quadro → 42 planos) | A 1ª versão juntava vários planos num clipe longo e ficava lenta. Cortar a cada fala dá o ritmo do original. |
| **Vozes no ElevenLabs, 1 chamada por fala, com tempo por letra** (`vozes.py`) | Voz fixa e consistente por personagem; o tempo de cada palavra dá legenda exata sem Whisper e a linha do tempo do vídeo. |
| **Ritmo 1,18× e pausa 0,2 s entre falas** | Comédia rápida como a referência (~194 palavras/min). O `--ritmo` acelera sem mudar o tom. |
| **Lip-sync no InfiniteTalk** (Colab), não o Veo falando | O Veo inventa a própria voz e a fala varia de clipe a clipe; o InfiniteTalk anima a imagem com a voz fixa do ElevenLabs. |
| **Modo dois falantes com máscaras** (`mascaras.py`) em todo plano com mais de um rosto | O InfiniteTalk de 1 falante mexia a boca de todo mundo. A 1ª correção ("congelar a boca" de quem ouve na montagem) **partiu o rosto no nariz**: a cabeça mexia e a boca ficava parada. Com máscaras, quem ouve recebe silêncio e se mexe naturalmente, de boca fechada. |
| **Ações sem fala no Veo** (Gemini; plano B ElevenLabs Veo 3.1 Fast) | Movimento de corpo e de câmera (andar, sentar, câmera lenta) sai muito melhor no Veo do que no InfiniteTalk. |
| **Nada de imagem parada com zoom** (`tipo: cod`) | O zoom por FFmpeg treme (o usuário reclamou). Até o plano de estabelecimento vira vídeo (`acao` com `camera` de avanço lento + luzes piscando). |
| **Transição "invade o quadro" com Wan 2.2 primeiro/último quadro** (`ultimo` no planos.json) | Um personagem entrando no plano do outro tem que ser contínuo, não um corte nem um deslize. Primeiro quadro = último quadro do plano anterior; último = imagem do plano seguinte. O clipe é acelerado para caber no tempo. |
| **Trilha com deixas da história** (entra no boteco, fica lenta na "aura", para com arranhão em "a música parou", volta) | Piadas do roteiro viram som; configurado no bloco `montagem` do planos.json. |
| **Cor mais quente** nos planos da "aura" | Reforça o momento mágico do personagem descolado. |
| **Legenda amarela por frase** (Arial Bold 72, contorno preto, 360 px do rodapé) | Igual à referência; legível no celular. |
| **Cartela final por código** (logo + "análise facial personalizada" + "link na bio") | CTA limpo, sem gasto de IA. |
| **Último plano: o personagem principal sozinho, com o celular mostrando o app** | Pedido do usuário (v4): o CTA fica no personagem que o público admira, e o app aparece de verdade. A tela verde + o encaixe por código deixam o app nítido e fiel; a IA desenhando a tela erra textos. |
| **Montagem por quadros exatos** | Arredondar cada plano separadamente dessincronizava ~0,7 s no fim. |

---

## 2. Passo a passo

### 2.1 Roteiro *(Claude)*
1. Analisar a referência: `ffprobe`, folha de quadros, cortes (`select='gt(scene,0.15)'`) e transcrição com tempo.
2. Adaptar para pt-BR e virar para o produto **sem perder a piada**. Escrever `ROTEIRO.md` (personagens + cena a cena) e
   `roteiro.json` (`papel` + `texto` por fala; marca escrita normal, a pronúncia "Faciáliti" é automática).
3. Decupagem: `PLANOS-HIBRIDO.md` (tabela plano × fala × motor × imagem) → `planos.json`. Regras para os planos:
   - cada fala = 1 plano de quem fala (fala longa: dividir com `palavras`);
   - plano com mais de um rosto de frente → marcar `ouvintes`;
   - quem fala de costas / fora de quadro → reação de quem ouve (fala por cima);
   - sem plano parado; sem plano de "ir embora" que não leva a nada (o usuário cortou dois);
   - quem fala tem que **olhar para quem faz sentido** (no ia5 a Eduarda falava com o Gabriel em vez do Pedro: refeito);
   - movimentos de entrada **em direção** ao destino (no ia5 o Pedro "voltava" andando para longe da mesa: refeito).

### 2.2 Personagens e imagens *(ChatGPT)*
1. Fichas: preencher `fichas` e `personagens` no `imagens.json` (foto de referência em `referencia/` quando houver).
   `python iaN/ferramentas/lote_imagens.py` → `python chatgpt/chatgpt.py lote iaN/lote-imagens.json --so R1,R2,...`
   **Parar e pedir aprovação.** Ficha que anexa outra do mesmo lote (ex.: R3 "depois" ← R1) vai numa 2ª chamada `--so`.
2. Cenários: 1 plano de estabelecimento por cenário, gerado primeiro (vira `ref` do cenário para os outros).
3. Planos: preencher `planos` (`quem`, `cenario`, `texto`) → gerar. Conferir numa folha de revisão (rostos, roupa, quem
   olha para quem). Refazer só o que falhar (`--refazer --so N37`).

### 2.3 Vozes *(ElevenLabs)*
1. Elenco: `dialogo/elenco/iaN/pack.json` (voice_id + ajustes por papel). Buscar vozes brasileiras na biblioteca
   (`/v1/shared-voices?language=pt&accent=brazilian&gender=male`), gerar amostras, o usuário escolhe.
   Referência aprovada: a voz escolhida (voice_id no pack.json) com stability 0.28, style 0.6, speed 1.1. Com stability 0.45 e
   style 0.25 ele soou "catatônico".
2. `python dialogo/ferramentas/vozes.py iaN --pausa 0.2 --ritmo 1.18` → `audio/voz.wav`, `tempos.json`.
3. `python iaN/ferramentas/audio_extra.py` → trilha + efeitos (estilo no bloco `audio_extra` do planos.json).
4. Conferir a duração: `python iaN/ferramentas/linha.py` lista cada plano com início e duração.

### 2.4 Lip-sync *(Colab, InfiniteTalk)*
1. `python iaN/ferramentas/bocas.py` → acha as bocas de cada plano (`bocas.json`, folha `revisao_bocas_ids.jpg`).
2. `python iaN/ferramentas/mascaras.py` → máscaras + `revisao_mascaras.jpg` (**verde = fala, vermelho = ouve**). Corrigir
   no planos.json: detecção falsa (mão, ventilador) → `falantes`; rosto de perfil não achado → `rostos_extra`.
   Reação sem ninguém falando: dar a máscara 1 a um dos rostos (máscara vazia pode quebrar o nó).
3. `python iaN/ferramentas/empacotar.py [--so S01,S02]` → `colab/ia1_entrada.zip`.
4. `cd iaN && bash ferramentas/colab_rodar.sh "falas --refazer --seed 3000" "cenas --takes 2 --seed 4000 --refazer"`
   Esse script pede a GPU (A100 e, se não houver, L4), sobe tudo, mantém a sessão viva, baixa cada clipe assim que sai e
   desliga a máquina no fim. Login da Colab CLI: `docs/COLAB-CLI.md`.
   Tempo: setup ~10 min. Cada bloco de 3,2 s leva ~2 min na A100 e ~4-6 min na L4.

### 2.5 Ações *(Veo)*
1. `veo_acao.json`: prefixo/sufixo PS2 validados + 1 prompt por plano de ação (o movimento, com direção clara).
2. `cd iaN && python ferramentas/veo_lote.py --arquivo veo_acao.json --so S05,S06` (Gemini; a janela de 5 h dá ~4 clipes).
   Sem cota: `python ferramentas/acao.py --so S05` (Veo 3.1 Fast ElevenLabs, 2.424 créditos/4 s; `camera` no plano
   troca o "Static camera."). Sessão do Gemini caída: `python gemini/gemini.py conta login NOME`.
3. Conferir 5 quadros de cada clipe: direção do movimento, rosto, estilo. Ajustar `dur` / `ini_clip`.

### 2.5b Celular mostrando o app (CTA) *(ChatGPT + código)*
1. Imagem do personagem segurando o celular com a **tela verde**. Frase que funcionou: "With his right hand he holds his
   smartphone up at chest height, next to his face but NOT covering it, the screen facing the camera, big and clearly
   visible (about a quarter of the image width). The phone screen faces the camera and is a flat, solid, evenly lit pure
   chroma green (#00FF00) rectangle, with no interface, no reflections and no text on it." (ia5: N41).
2. Prévia do encaixe: `python iaN/ferramentas/tela_celular.py --previa iaN/imagens/N41.jpg previa.jpg`.
   Tela = `tela_app.py` (`analise`: rosto com pontos + itens "APROVADO" + barra de progresso; `FOTO` = ficha mostrada;
   `pts`/`lin` calibrados para esse rosto).
3. No planos.json, `"tela": "analise"` no plano (e na transição que termina nele). O plano vai normal para o InfiniteTalk
   com a tela verde; o `montar.py` encaixa o app depois, em perspectiva, quadro a quadro, sem borda verde, e a animação
   continua de um plano para o outro.
4. Personagem entrando no plano do celular: Wan primeiro/último quadro com `ultimo` = a imagem do celular (ia5: o Gabriel
   tira o Pedro do quadro e levanta o celular). Gerar 2 takes e escolher o de fundo estável.

### 2.6 Montagem *(FFmpeg)*
1. Bloco `montagem` do planos.json: `cor_quente`, deixas da `trilha`, `efeitos`, `cartela`.
2. `python iaN/ferramentas/montar.py --saida final.mp4` (planos em cache; `--refazer S07,S12` força).
   Antes de remontar do zero, mover `render/seg/` para outra pasta: o cache não percebe clipe novo com a mesma duração.
3. QA: quadros nas emendas críticas (entradas, invasão, fim) e nos planos com ouvintes; loudness ~ −14 LUFS.
4. Entrega: `entregas/AAAA-MM-DD_nome.mp4` + `.txt` (legenda do post). A versão anterior vira `_vN`.

### 2.7 Trocar a voz de um personagem depois de pronto
- O tempo das falas muda → refazer **só os planos em que ele fala** (`empacotar.py --so ...` + `colab_rodar.sh`).
- Usar o mesmo `--ritmo`/`--pausa` deixa as falas dos outros idênticas (conferir comparando o `tempos.json`).
- `ferramentas/trocar_voz.py PAPEL` estica a voz nova palavra a palavra até o tempo antigo, sem Colab. Só usar se as
  durações forem parecidas (±15%); com voz 1,5× mais lenta soaria forçado.

---

## 3. Prompts que funcionaram
- **Estilo PS2 (cena e ficha):** `modelos/video-ia/ps2-dialogo/modelos/imagens.json` (`estilo_cena`, `estilo_ficha`).
- **Veo:** prefixo "Animate it as a PlayStation 2-era IN-ENGINE GAME CUTSCENE, keeping EXACTLY the same low-poly game
  graphics…" + sufixo "Static camera. Nobody else appears. No dialogue… No subtitles… Vertical 9:16." (`veo_acao.json`).
  Movimento sempre com direção explícita ("walks BACK TOWARD the table and the camera… never turns away").
- **InfiniteTalk:** "<quem> talks with clear, natural lip movement, an expressive face and small head movements. Nobody
  else talks; everyone else in the frame listens with the mouth closed…" + estilo PS2 (`empacotar.py`).
- **Wan 2.2 (invasão):** "the dark-haired young man suddenly leans into the frame from the right and pushes in front of
  the camera, nudging the blond young man back to the left, quick playful motion, handheld close-up". Gerar 2 takes e escolher.

## 4. Custos e tempo de referência (ia5 v3, ~80 s, 42 planos)
Colab 17,5 unidades · ElevenLabs 8.802 créditos (3 clipes Veo + vozes) · Gemini 8 clipes Veo · ChatGPT ~85 imagens.
Num projeto novo, acertando de primeira: ~8-10 unidades de Colab e ~2-5 mil créditos do ElevenLabs. Detalhe em `ia5/RELATORIO.md`.

## 5. Armadilhas (todas aconteceram no ia5)
| Problema | Solução |
|---|---|
| Rosto "partido no nariz", cabeça de quem ouve tremendo | Modo dois falantes; nunca congelar a boca na montagem. |
| Pessoa que não fala mexendo a boca | Marcar `ouvintes` no plano (e conferir `revisao_mascaras.jpg`). |
| Imagem parada tremendo | Não usar `cod`; transformar em `acao` no Veo. |
| Sessão do Colab caiu e perdeu os clipes | `colab_rodar.sh` (célula ocupada + download imediato). |
| "Service Unavailable" na A100 | Falta de máquina no Google; o script cai para L4. |
| ChatGPT não enviava o prompt (anexos subindo) | Corrigido no `chatgpt/lote_chatgpt.py` (confere se enviou e repete). |
| Gemini "UNAUTHENTICATED" | `python gemini/gemini.py conta login NOME`. |
| Gemini sem cota de vídeo | Volta em 5 h; plano B `acao.py` (ElevenLabs). |
| Voz nova soou "catatônica" | stability menor (0.28) e style maior (0.6); gerar amostras antes. |
| Ritmo errado na remontagem de vozes | O `ritmo` real fica no `roteiro.json`; conferir as falas dos outros personagens antes de aplicar. |
| `colab_rodar.sh` só baixava clipes com id "S…" e desligava a máquina com os outros dentro (aconteceu no ia6e3) | Corrigido no kit (26/11): aceita qualquer id e só desliga depois de baixar TODOS os clipes; se faltar, deixa ligada e avisa. |
