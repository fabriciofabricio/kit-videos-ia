# Vídeo-diálogo de personagens (molde "Conspira") — modelo e plano de automação

> **Nota do kit:** receita escrita no projeto de origem (vídeo `v1-faciality`, que vem no kit como `dialogo/exemplo-v1/`).
> Onde se lê "o usuário", leia "quem pede o vídeo". Marca, logo, site e pronúncia vêm de `marcas/<marca>/marca.json`, e o pitch
> vem do bloco do produto (`produtos[]`), nunca do texto antigo desta receita.
> **Antes de usar com outra empresa, leia a seção 4 (personagens, vozes e clipes de terceiros).**

Status: **pipeline pronto e validado** (v1, 23/11/2026). Referência de origem: um anúncio de sabonete em formato de conversa
entre personagens com cupom (análise feita no projeto de origem; o arquivo não vem no kit).

## 1. O formato em uma frase
Um **anúncio disfarçado de conversa** entre 3 personagens de desenho (o conspiracionista, o cético e o cientista), recortados com
contorno brilhante, por cima de **3 vídeos-gancho** (0–10 s) e depois de **gameplay de parkour**, com legenda de 1–3 palavras;
a marca só aparece nos últimos ~15% do vídeo.

## 2. Por que funciona (o que não pode faltar)
| Peça | Função | Regra |
|---|---|---|
| Gancho 1 (0–2,5 s) | parar o dedo do **público** (homem: velocidade, força, carro) | ilustra **literalmente** o verbo da 1ª frase ("corre") |
| Gancho 2 (2,5–4 s) | ligar ao tema | literal da 2ª frase ("pega aquele sabonete") |
| Gancho 3 (4–10 s) | satisfatório **do tema** (cortar sabonete) | segura até a 1ª troca de personagem |
| 1ª frase | ordem direta ao espectador | começa no 0,0 s; ele participa ("vira e lê o rótulo") |
| Cético | dá voz às objeções do público | entra no 6º segundo; 3–4 falas curtas, uma piada |
| Cientista | autoridade e mecanismo | termos técnicos reais + tradução em linguagem de rua |
| Conspiracionista | denúncia, história pessoal, solução, CTA | "eu usava, até o dia que..." antes da marca |
| Gameplay | retenção visual contínua | do 10 s até o fim, sem cortes de cena |
| Cartelas | provam o que é dito | 1 a cada ~5–8 s, no topo, sobre o substantivo da fala |
| Fecho | identidade, não venda | "isso não é frescura, é o mínimo que tu devia fazer" |

Arco da copy (8 passos): ordem → objeção → inimigo ("eles") → mecanismo 1 → mecanismo 2 → "todo mundo usa" → história pessoal →
solução genérica → **marca** → benefício racional → cupom → fecho de identidade. Ritmo: ~220 palavras/min, pausas de 0,2 s.

## 3. Como produzir: o que é feito UMA vez (banco fixo) e o que é feito POR VÍDEO
### Banco fixo (reaproveitado em todos os vídeos)
| Banco | Conteúdo | Como fazer |
|---|---|---|
| `dialogo/elenco/<nome>/` | ~8 poses PNG sem fundo (neutro, explicando, braços cruzados, mão no queixo, mãos pra cima, dedo levantado, mãos juntas "maquiavélico", rindo), `ficha.json` (cor do contorno, voice_id, função, apelidos, jeito de falar) | ChatGPT/Gemini: 1 ficha → poses com a ficha anexada, fundo chapado → `rembg`. ~24 imagens no total, **uma vez só** |
| `dialogo/ganchos/` | clipes de 2–6 s com `indice.json` de tags (`masculino:velocidade`, `masculino:academia`, `banheiro:pegar-sabonete`, `satisfatorio:cortar-sabonete`, `satisfatorio:espuma`...) | baixar (yt-dlp) ou gerar no Colab; recortar em 9:16 |
| `dialogo/fundos/` | 2–3 gameplays de parkour longos, 1080×1920 | baixar uma vez; o render sorteia um trecho |
| `dialogo/trilhas/` | 2–3 trilhas neutras | ElevenLabs Music ou Suno; −24 dB sob as vozes |
| Vozes | 1 voz por personagem | ElevenLabs **Voice Design** (descrição do timbre), voice_id na ficha |

### Por vídeo (automático, sem paradas)
1. **Roteiro** (`roteiro.json`): o Claude escreve o diálogo no arco da seção 2, a partir do tema + produto. Para O Aristocrata, usa as
   objeções e frases da landing page (`marca.json > produtos[]`: `dor`, `objecoes_e_respostas`, `frases_da_pagina`). Cada fala: personagem, pose, texto, cartela
   opcional (busca ou arquivo).
2. **Vozes**: 1 chamada do ElevenLabs por fala → junta com 0,15–0,2 s de pausa → o tempo de cada fala sai exato.
   faster-whisper só para o tempo de cada palavra (legenda).
3. **Ganchos**: escolhe 3 clipes do banco pelas tags que batem com as 2 primeiras frases (se faltar, avisa qual gravar/gerar).
4. **Cartelas**: `referencias/buscar_foto.py` para fotos genéricas; produto e mascote da pasta da marca; ChatGPT só se a web não tiver.
5. **Render**: composição Remotion `DialogoConspira` (em `dialogo/app/`) lendo o `roteiro.json`: ganchos → transição chicote → gameplay,
   personagem com contorno + balanço + entrada com desfoque, legenda 1–3 palavras acima da cabeça, cartelas, trilha. Depois `loudnorm` −14 LUFS.
6. **Conferência**: folha com 1 quadro por fala; entrega em `entregas/AAAA-MM-DD_<tema>.mp4` + `POST.txt`.

**Variações baratas para teste de anúncio:** o mesmo corpo do diálogo com 3–5 trincas de gancho diferentes = 3–5 criativos sem
gerar nada de novo (só re-render).

## 3b. Decisões do usuário (23/11/2026) e o que já está pronto
- **Uso orgânico** (vídeo curto, não anúncio pago).
- **Ganchos por palavra-chave:** a palavra falada dispara o vídeo viral que a ilustra ("corre" → corrida masculina; "sabonete" →
  corte satisfatório de sabonete). Banco em `dialogo/ganchos/` com `indice.json` (gatilhos regex, janela utilizável, fonte, views).
  Achar e baixar sozinho: busca no YouTube só de vídeos curtos ordenados por views
  (`https://www.youtube.com/results?search_query=<busca>&sp=CAMSAhgB` no yt-dlp `--flat-playlist`), prévia de 30 s em 480p →
  folha de quadros → trecho bom recortado em 1080×1920, 30 fps, sem áudio.
- **Produto dos vídeos (projeto de origem): uma marca de análise facial** (glow-up masculino). Ganchos do
  banco por tema: `satisfatorio-cabelo` (degradê), `satisfatorio-barba` (aparo), `pele-rotina` (lavando o rosto),
  `rosto-transformacao` (mewing 31 dias / 8 meses), `masculino-academia` (treino pesado, Henry Cavill) (+ os de corrida/sabonete do piloto).
  **Foco em looksmaxxing** (pedido do usuário): `looksmax-antes-depois` (morador de rua → barbeado, BEFORE/AFTER barba+cabelo,
  looksmaxxing 30 dias, compilação de glow ups do TikTok), `looksmax-rotina` (montagem de rotina), `masculino-referencia`
  (Patrick Bateman tirando a máscara, cortado em 6,5 s). **Nada de modelo de passarela/dança**: o usuário achou "afeminado";
  referência de homem bonito = ícone masculino (Bateman, Cavill), antes e depois real, academia.
  **Influenciadores do nicho:** `looksmax-influencer` (Androgenic mogando na rua, camp de looksmaxxing com notas PSL, frame
  mogging, Clavicular em close e sendo "mogado") e `looksmax-feminino` (criadoras: rostos "qual é mais atraente", face card,
  hábitos que deixam feio, "li 472 estudos", glow up, mulher escolhendo looksmaxxers). O Clavicular responde a processo por
  estupro (2026): nota 3 no índice, usar só se o usuário aceitar o risco para a marca.
- **Ferramenta:** `python dialogo/ferramentas/ganchos.py buscar|previa|baixar|limpar` (ajuda no topo do arquivo). `baixar` já
  recorta em vertical (`--x` = centro do recorte) e grava no `indice.json`; depois confira a folha e ajuste a `janela` (trecho útil).
  Antes + depois de um vídeo longo num clipe só: `baixar <id> "8-13+1268-1278" 0 ...` (trechos colados). `previa --passo 1.5`
  para quadros mais próximos. Edits de looksmaxxing com música costumam ser foto parada ou ter mulheres: conferir a folha.
- **Fundo:** parkour de Minecraft com shaders, em `dialogo/fundos/` (n_Dv4JMiwK8, 5,5 mi views, 2 trechos de 4 min; XBIaqOm0RKQ,
  727 mil, 7 min), já em vertical. O render sorteia o arquivo e o ponto de início.
- **Elenco em packs** (`dialogo/elenco/LEIA-ME.md`): mesmos 3 papéis, pack trocável. O Claude não desenha personagens de terceiros;
  os PNGs desse pack vêm do usuário, ou o Claude cria um pack próprio com os mesmos papéis.
- Disco: cada fundo de 4 min ocupa ~200 MB; os bancos que vêm no kit somam ~1,4 GB (ganchos 406 MB, fundos 792 MB, elenco 170 MB).

## 3c. Pipeline construído (exemplo: `dialogo/exemplo-v1/`, 23/11/2026)
Projeto `dialogo/<projeto>/` com `roteiro.json` (falas: papel, pose = emoção, texto, gancho/cartela, `transicao`; `ritmo`).
1. `python dialogo/ferramentas/vozes.py <projeto>` → ElevenLabs por fala **com tempo de cada letra** (legenda exata, sem
   Whisper), regra de pronúncia da marca (`marca.json > pronuncia`), `--ritmo` (atempo; 1.22 deu 215 palavras/min) → `audio/voz.wav` + `tempos.json`.
   Cada fala sai **nivelada em −16 LUFS** (compressor leve + ganho + limitador): sem isso o Cartman ficava 11 dB acima do Kyle.
   O **rabo de cada fala é cortado** onde a voz acaba (−38 dB): o ElevenLabs estica a última palavra e deixa estalo + silêncio.
   Números redondos (100…1000) vão **por extenso para a voz** e ficam em algarismo na legenda ("500" → "quinhentos").
   **Pitch:** sai do bloco do produto (`promessas_permitidas`, `frases_da_pagina`, `provas`). No projeto de origem, um número
   antigo ("+500 estudos") ficou no roteiro depois que o site mudou: por isso a página é relida quando tem mais de 14 dias.
2. `python dialogo/ferramentas/recortar_pack.py <pack>` → PNG sem fundo (rembg isnet-anime), 1000 px de altura.
3. `python dialogo/ferramentas/montar.py <projeto>` → corta ganchos/cartelas/parkour e grava `render/public` (~100 MB) +
   `render/props.json`.
4. `cd dialogo/app && node scripts/render-dialogo.mjs ../<projeto>/render ../<projeto>/entrega/bruto.mp4`
   (`--stills 30,400` para quadros de teste). Composição `dialogo/app/src/videos/dialogo/DialogoConspira.tsx`, entrada
   `dialogo/app/src/dialogo.tsx`. Na 1ª vez: `cd dialogo/app && npm install`. Depois: loudnorm −14 LUFS.
   Rode os passos 1-3 da raiz do kit (se o terminal estiver dentro de `render/public`, o montar.py não consegue apagar a pasta).
   A cartela final (logo, nome, site, "comente") vem da marca: `montar.py` copia o logo e grava `marca` no `props.json`.
   Os clipes usam `Video` do `@remotion/media` e são re-codificados sem quadros B: o `OffthreadVideo` dava "No frame found at position".

**Cartelas de antes/depois:** quando a fala é sobre o resultado ("irreconhecível", "acertando o rosto"), a cartela mostra **só o
depois**, nunca o antes feio (pedido do usuário, 23/11). Para isso: `glowup-so-depois_W5qpT6YJJo8` (janela 2,6–6,6 s). As
compilações de glow up (`glowup-tiktok-compilacao`) abrem no antes com acne: usar só se a fala for sobre o antes.

**Elenco South Park (uso pessoal no projeto de origem):** `dialogo/elenco/south-park/pack.json` → Cartman (conspiracionista), Kyle (cético), Randy (cientista, voz Lendário, escala 1.15). As vozes do Cartman e do Kyle eram
**clones de voz da conta de origem** e não funcionam em outra conta: o `pack.json` vem com `COLE_O_SEU_CLONE`. Prefira
Voice Design "no estilo" (seção 4) a clonar a voz de um dublador.
Imagens de origem em `dialogo/elenco/series/` (6 emoções × boca fechada/aberta; lotes do ChatGPT em `series/gerar_lotes.py`).
A boca abre/fecha a cada 3 quadros durante cada palavra. Randy "desconfiado" sai com o rosto vermelho: evitar.
O filtro do ChatGPT recusa parte das edições "só a boca" (11 de 18 no 1º lote): rodar de novo os que faltarem.

## 4. Riscos e escolhas (decidir antes de construir)
- **Personagens de terceiros** (Peter/Brian de Family Guy, Rick de Rick and Morty) são de Disney/Fox e Warner. Em **anúncio pago**
  da marca, a Meta pode reprovar ou derrubar por propriedade intelectual e isso pesa na conta de anúncios. Recomendado: **elenco
  próprio com os mesmos arquétipos** (vira ativo da marca). Imitar a voz de dublador por clonagem fere os termos do ElevenLabs;
  Voice Design "no estilo" (gordão bonachão, voz rouca de cientista) é permitido.
- **Ganchos virais de outras pessoas** (o fisiculturista) também têm dono: para anúncio pago, prefira banco livre (Pexels) ou clipe gerado no Colab.
- **Gameplay de Minecraft**: comum no formato; para anúncio pago, dá para trocar por parkour/corrida genérica gerada ou gravada.

### No kit: o que vem pronto e o que usar com outra empresa
| Banco | Onde | Uso recomendado com outra marca |
|---|---|---|
| Packs de série (South Park, Rick and Morty) | `dialogo/elenco/south-park/`, `dialogo/elenco/series/` | **só uso pessoal/orgânico e por conta e risco de quem usa**; para anúncio de empresa, crie um pack próprio |
| Pack próprio de exemplo (Tonhão, Kaique, Dr. Otávio) | `dialogo/elenco/faciality/` (fichas + `lote-fichas.json`) | modelo de como gerar um elenco próprio da marca no ChatGPT/Gemini |
| Ganchos virais | `dialogo/ganchos/` + `indice.json` | clipes de terceiros (YouTube): em anúncio pago, troque por banco livre (Pexels), clipe do Colab/Flow ou gravação própria |
| Fundos de parkour (Minecraft) | `dialogo/fundos/` + `indice.json` | idem; dá para gerar/gravar um parkour genérico |
| Exemplo completo | `dialogo/exemplo-v1/` (roteiro, tempos, áudio, props e o vídeo entregue) | ver como cada arquivo fica; o vídeo é da marca de origem |

Esses bancos somam ~1,4 GB e **não vão para o git** (o GitHub não aceita arquivos desse tamanho): passe a pasta do kit por
zip/Drive, ou peça os bancos à parte. O `doutor.py` avisa se faltarem. Ganchos novos: `ganchos.py buscar|previa|baixar`.
