# Processo: vídeo de HISTÓRIA CANTADA (Suno) — receita do ia3

> **Nota do kit:** esta receita foi escrita durante os vídeos reais que a validaram (pastas `ia1`…`ia6`, `cr01`…`cr10`,
> marcas como Faciality e Alma da Roça). Esses projetos **não vêm no kit**: os nomes mostram de onde veio cada regra.
> Onde se lê "o usuário", leia "quem pede o vídeo". Marca, site, logos e pronúncia vêm de `marcas/<marca>/marca.json`.

Receita do **ia3** ("Faciality: o protocolo do Rafael", 3min29s, aprovado pelo usuário em 2026-11-21: "o vídeo ficou perfeito").
Um personagem **canta a própria história** (largado, fundo do poço, descobre o produto, se dá bem). Animação 3D estilo Pixar,
legenda TikTok palavra por palavra e o app/produto mostrado em telas montadas por código.
Recria o formato de um anúncio de referência narrado em inglês (8 min, mulher traída que descobre um creme) no contexto do nosso produto.

**Leia antes:** [docs/ACERTAR-DE-PRIMEIRA.md](ACERTAR-DE-PRIMEIRA.md). Ele lista tudo o que gerou retrabalho no ia3 e como evitar já no
primeiro prompt; esta receita só diz a ordem das etapas.
Exemplo completo de cada arquivo: a pasta `ia3/`. Kit: `python modelos/video-ia/novo_projeto.py iaN "Nome" --formato cantado`.

---

## 0. Quem faz o quê

| Etapa | Quem | Ferramenta |
|---|---|---|
| Análise da referência, roteiro adaptado, letra | Claude | ffmpeg, faster-whisper |
| Música cantada | Claude, com **ok do usuário para os créditos de download** | MCP do Suno (`claude_ai_suno_musica`) |
| Fichas e cenas (imagens) | Claude gera, **usuário valida**; **motor escolhido pelo usuário antes de gerar** (`docs/ACERTAR-DE-PRIMEIRA.md`, seção 0) | `gemini/gemini.py` ou `chatgpt/chatgpt.py` |
| Animação em lote | **Usuário escolhe antes**: Colab (usuário roda; Claude prepara o zip e a célula), Gemini (Veo) ou ChatGPT (Sora) pela conta (Claude roda) | Colab (Wan 2.2) / Veo / Sora |
| Animação de cenas pontuais/transformações | Claude, **só quando o usuário pedir** e aprovar o gasto | ElevenLabs Veo 3.1 (`eleven_video.py`) |
| Download do Colab, telas do app, montagem, legenda | Claude, sozinho | `drive_sync.py`, `tela.py`, `montar.py` |

---

## 1. Analisar a referência  *(Claude)*
- `ffprobe`; cortes com `select='gt(scene,0.2)'`; **folhas de 1 quadro a cada 3 s** (`fps=1/3,...,tile=6x5`) para um vídeo longo.
- Transcrição com faster-whisper (rode **sem** `python -I`: o pacote está no site-packages do usuário).
- Monte a tabela de atos com os tempos (no ia3: gancho → passado → fundo do poço → mentor → ceticismo → mecanismo → semanas →
  clímax com o ex → reflexão → venda direta). É essa estrutura que se adapta, não as cenas.

## 2. Adaptar a história ao produto  *(Claude propõe, usuário aprova)*
- Troque o "produto milagroso" pelo diferencial real do nosso produto. No ia3 a virada foi
  **"eu seguia um protocolo feito pro rosto de outra pessoa"** (a Faciality analisa as fotos e monta o protocolo pessoal).
- **Pergunte de uma vez** (ver ACERTAR-DE-PRIMEIRA): protagonista, duração, estilo visual, o que o app faz de verdade, oferta.
  No ia3 ficou: Rafael 32 anos, ~3min30, 3D Pixar, protocolo = corte + barba + pele 3 passos + sono, sem oferta.
- O "se dar bem" precisa aparecer em **vários campos** (trabalho: promoção; amor: a ex trava no casamento; social: a moça pergunta
  o segredo), não só no espelho.

## 3. Música cantada no Suno  *(Claude, MCP do Suno)*
Ferramentas (carregar com ToolSearch `select:mcp__claude_ai_suno_musica__...`): `account-usage`, `audio-create`, `audio-wait`,
`audio-download`, `audio-lyrics-alignment`.

1. `account-usage`: créditos e modelos (no ia3: Pro, 2.500 créditos/mês, 20 downloads/mês, modelos `v6-mini`, `v6`, `v6-wild`).
2. `audio-create` em **modo custom** (letra própria). Cada chamada gera **2 versões**. Parâmetros que funcionaram:
   - `model`: `v6` · `vocal_gender`: `male` · `title`: o gancho (ia3: "Rosto de Outra Pessoa")
   - `style` (o estilo do ia3, que o usuário aprovou como "bem legal" e com cara de viral no Brasil):
     ```
     sertanejo sofrência, brazilian portuguese male vocal, emotional storytelling, acoustic guitar and piano,
     sad first half, then big beat switch to upbeat piseiro forró eletrônico with pisadinha keyboard,
     catchy viral chorus, TikTok hit, modern brazilian pop production
     ```
   - `negative_style`: `english vocals, rock, metal, female vocals, opera`
   - **Por que esse estilo:** sertanejo é o gênero brasileiro de história de ex (o público se reconhece no drama); a **virada para
     piseiro** no glow-up é um recurso viral de TikTok/Reels e casa com a virada visual do personagem.
3. **Estrutura da letra** (tags do Suno em inglês, letra em pt-BR) — cada seção = um ato da história:
   ```
   [Intro - soft piano, sofrência]
   [Verse 1]            gancho: a cena da traição/perda (o restaurante, o anel, o rival)
   [Pre-Chorus]         o passado: o que ele largou por ela, a frase que doeu ("Rafa, você se largou")
   [Chorus - sofrência] o fundo do poço: o reflexo, os defeitos, as tentativas erradas (TikTok, influencer)
   [Verse 2]            o mentor aparece (o amigo que fez glow-up)
   [Bridge - half spoken] o diálogo-chave e a frase-mecanismo ("pro rosto de outra pessoa")
   [Build-up]           o produto: fotos → análise → protocolo (a marca aparece aqui)
   [Beat Switch - piseiro, upbeat]
   [Verse 3]            semanas 1, 2, 4, 6 (uma conquista por linha)
   [Verse 4]            se dá bem no trabalho
   [Chorus - explosive] o clímax com a ex/rival + "não foi milagre... foi um protocolo feito pro meu rosto"
   [Post-Chorus]        alguém pergunta o segredo → mostra o app (marca)
   [Outro - slow, emotional]  reflexão + chamada direta + site cantado + "seis semanas, foi o que bastou pra mim"
   ```
   - A marca aparece **3 vezes** (mecanismo, pós-refrão, final). O site foi escrito como `Faciality ponto com ponto br` e o Suno
     cantou certo; a palavra "Faciality" saiu bem pronunciada.
   - Diálogos entre aspas funcionam. Frases curtas e com rima seguram o ritmo; o piseiro canta ~1,7 s por linha.
   - O ia3 deu 3min19 (v1) e **3min37 (v2, a escolhida)** com 79 linhas.
4. `audio-wait` com os 2 `ids` e `until: complete`. Mande os links `suno.com/song/<id>` para o usuário ouvir e escolher.
5. `audio-download`: a 1ª chamada responde `requires_credit` → **pergunte ao usuário** e só então chame com `confirm: true`.
   Baixe a URL com `curl` para `audio/musica.mp3`.
6. `audio-lyrics-alignment`: na 1ª chamada vem `processing`; chame de novo. Vem o tempo de **cada pedaço de palavra**.
   **Grave já em arquivo** `audio/palavras_suno.txt` (uma linha da letra por linha: `palavra@início-fim`; formato no `ia3/`):
   a resposta só existe no chat e não dá para salvar direto, então transcreva na hora (juntar pedaços sem espaço inicial
   à palavra anterior). É disso que saem as cenas e a legenda palavra por palavra.
7. `python ferramentas/batidas.py audio/musica.mp3`: ataques fortes (pulso do ia3: 0,43/0,86 s). Trechos de piano suave quase
   não têm ataque forte (lá o corte segue o começo da frase).

## 4. Cenas sobre a letra  *(Claude)*
Modelo: `<projeto>/ferramentas/gerar_cenas_musica.py` (gera `cenas.json`, `audio/linhas.json` e `audio/palavras.json`).
- **Uma cena por linha cantada** (junte 2 linhas curtas quando fizer sentido); cenas extras nos trechos instrumentais
  (a virada do piseiro ganhou cena própria: ele joga o moletom velho no cesto).
- Corte = ataque forte mais próximo de 0,1 s antes da linha (janela −0,35/+0,12 s). Resultado no ia3: 79 cenas de 0,9 a 6 s.
- **Comece já cantando:** corte a introdução instrumental com `trilha_inicio` = 0,1 s antes da 1ª palavra, arredondado para um
  **número inteiro de quadros** (224/30 = 7,4667 s), e `fade_in` 0,05. Inteiro de quadros = nenhum segmento já renderizado muda de tamanho.
- Cada cena tem `visual` (pt, para o usuário revisar) e `movimento` (inglês, para o Colab/Veo).
- Tipos: `i2v` (anima), `still` (zoom), `tela` (montada por código: celular com o app, telas da marca, transições).

## 5. Fichas e imagens  *(Claude gera; usuário valida as fichas antes das cenas)*
- **Imagens pelo Gemini web, sem API key, com várias contas:** instalação, cadastro de cada conta (`conta login NOME`, perfil
  próprio do Chrome), limites e rodízio automático em [gemini/LEIA-ME.md](../gemini/LEIA-ME.md). Antes de começar:
  `python gemini/gemini.py contas` (uma conta Pro aguenta as ~80 cenas; contas grátis param com ~8 imagens).
  Rode o lote em segundo plano com `--esperar`; se uma conta cair, ele troca sozinho e avisa o `conta login` a fazer.
- Fichas: R1 protagonista ANTES, R2 DEPOIS, R3 ex, R4 rival, R5 mentor (+ fichas intermediárias quando a história pedir, como a
  R1H = rosto antigo com o cabelo novo). **1 versão de cada** (preferência do usuário). Mostre folha lado a lado.
- Para nicho de glow-up masculino o "depois" agradou **"looksmaxxer"** (mandíbula marcada, olhar intenso, corte com degradê, barba
  desenhada, ombros largos, meio sorriso) — e o mentor também. Gere como edição da ficha anterior para manter a identidade.
- Cenas: `<projeto>/ferramentas/gerar_lote_cenas.py` (6 chats por ambiente; cada chat anexa só as fichas de quem aparece;
  `FIX` = prompt corrigido + anexos da própria imagem). Siga as regras de prompt do ACERTAR-DE-PRIMEIRA.
- Folhas de revisão: `python ferramentas/folhas_cenas.py` (10 por folha, com código e trecho da letra). Correções: folha
  "antes | depois" só das refeitas.

## 6. Animar  *(usuário no Colab; Veo só quando pedido)*
- `python ferramentas/empacotar.py` (todas as i2v) ou `--so C03,C04` (só as refeitas; no zip elas viram i2v).
- Sempre a **célula única** (monta o Drive, acha o script com glob, confere o zip, roda e desliga). Nunca mande linha com `{P}`
  para colar em célula do notebook gerado (o `P` só existe na célula única). Padrão: `--takes 1`.
- Peça ao usuário a **pasta `saida` pública** e grave o link em `cenas.json` → `drive_saida`. A partir daí:
  `python ferramentas/drive_sync.py [--so ...]` baixa sozinho (lista pelo embeddedfolderview, baixa com gdown, descarta arquivo
  ainda subindo e **recusa a versão antiga** se houver `saida/cenas/_substituidas/<ID>_t1_v1.mp4` com o mesmo md5).
  Deixe em segundo plano encadeado com a montagem: `drive_sync && montar cenas --refazer ... && montar legenda && montar video`.
- **Transformações** (holograma → rosto, antes → depois): o melhor resultado foi o **Veo 3.1 Fast pelo ElevenLabs com 1º e último
  quadro** (`eleven_video.py C43 --take 3 --dur 4 --inicio imagens/A.jpg --fim imagens/B.jpg --prompt ...`): ele interpola até a
  imagem final aprovada. 4 s = 2.424 créditos. No `escolhas.json`: take 3 + `_encaixar` (o clipe cabe inteiro na cena).
  **Só com pedido explícito do usuário e confirmando o gasto.**

## 7. Telas do app e da marca  *(Claude)*
- Baseie no **frontend real** do produto (código do site/app da sua marca, se você tiver acesso; senão, prints do site):
  cores do `globals.css`, fonte Geist/Geist Mono (copiada de `web/node_modules/next/dist/next-devtools/server/font/` para
  `fontes/`; o PIL abre woff2 e o eixo de peso), títulos com parte em destaque, etiquetas mono, textos reais do app
  ("Analisando as suas fotos"). Não precisa ser igual; precisa parecer o app.
- `ferramentas/tela.py` + `tela_app.py`: acha a tela verde (maior mancha), encaixa o app **em perspectiva**; se a cena tiver
  `anima: true` e o clipe existir, faz isso **em cada quadro** do vídeo com os cantos suavizados (média de 7 quadros).
  Tira o verde da borda (despill), dos dedos (`luz_da_tela`) e do rosto (`despill` por caixas em `TELAS`).
- Rostos nas telas: **inteiros** (retrato vertical da cabeça ao pescoço). Telas da marca com entrada animada (logo sobe com
  quique, textos em sequência, flutuação).
- Transição por código "A → linha de luz → B": `transicao_holograma.py` (alternativa grátis ao Veo). Para o rosto final ficar
  **idêntico à ficha**, monte as imagens A/B recortando a cabeça da ficha (`cabeca_ficha.py`, rembg) sobre a **sala vazia**
  (gere a cena sem o objeto/holograma e use como fundo, senão sobra o "molde").

## 8. Montagem  *(Claude)*
```
python ferramentas/montar.py cenas [--refazer C03,C04]   # segmentos (tela -> tela_<id>.py)
python ferramentas/montar.py legenda                     # TikTok palavra por palavra (audio/palavras.json)
python ferramentas/montar.py video                       # render/final.mp4 + render/sem_legenda.mp4
```
- O áudio é normalizado **antes**, em `render/audio_norm.wav`, e a duração é conferida (o loudnorm dentro do filter_complex
  perdeu 2 janelas de 3 s no ia3: a música "pulava" de 1:03 para 1:09).
- Depois de cada vídeo: confira o áudio (`ffprobe ... packet=pts_time` sem saltos; pacotes × 1024/48000 = duração) e se
  nenhum segmento está mais velho que a fonte (imagem/clipe).
- Legenda: Montserrat Black 88, y 1300, maiúsculas, a palavra cantada amarela e 116%, destaques (marca, produto) em verde.

## 9. Entrega
`render/final.mp4` (ia3: 1080×1920, 30 fps, 3min29s, −14 LUFS) e `sem_legenda.mp4`. Atualize `PROGRESSO.md`.

---

## Linha do tempo real do ia3 (para estimar)
Análise + adaptação: ~1 h · Suno (2 versões, escolha, alinhamento): ~15 min · fichas + 79 cenas no Gemini: ~2 h · Colab 72 cenas
(1 take, A100): ~1h30 · telas + montagem: ~1 h · **4 rodadas de notas do usuário** (o que o ACERTAR-DE-PRIMEIRA quer eliminar).
