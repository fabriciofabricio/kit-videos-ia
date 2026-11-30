# Acertar de primeira — o que já deu retrabalho e como evitar

> **Nota do kit:** esta receita foi escrita durante os vídeos reais que a validaram (pastas `ia1`…`ia6`, `cr01`…`cr10`,
> marcas como Faciality e Alma da Roça). Esses projetos **não vêm no kit**: os nomes mostram de onde veio cada regra.
> Onde se lê "o usuário", leia "quem pede o vídeo". Marca, site, logos e pronúncia vêm de `marcas/<marca>/marca.json`.

Vale para **todos os formatos** de vídeo IA (narrado, recriação só com música, cantado). Cada item veio de uma nota do usuário
que obrigou a refazer algo (principalmente no ia3, que teve 4 rodadas de correção). **Leia antes de escrever o primeiro prompt**
e confira a lista do fim antes de mandar qualquer coisa para o Colab.

---

## 0. Motor de imagem e de vídeo: **pergunte sempre antes de gerar**
O usuário escolhe, **antes de cada rodada de geração** (fichas, cenas, refações de imagem e animação), se usa **Gemini** ou
**ChatGPT**. Uma chamada do AskUserQuestion, com a escolha anterior como 1ª opção. Se a rodada tiver imagens **e** vídeos, faça as
duas perguntas na mesma chamada. Nunca gere sem essa resposta, nem "porque da última vez foi assim".

| | Imagens | Vídeos (animação) |
|---|---|---|
| **Gemini** (conta, sem API) | `gemini/gemini.py lote` — **validado** (ia2, ia3). Nano Banana Pro, 1536×2752. Conta Pro ~95 imagens/5 h com folga; rodízio de contas. Guia: `gemini/LEIA-ME.md` | Veo pelo chat — **validado no ia4** (10 s, 720×1280, com fala sincronizada; ~470 créditos, **4 clipes/5 h por conta Pro**; contas **grátis não têm Veo**). Lote: `<projeto>/ferramentas/veo_lote.py`. Achados: `docs/VEO-PELO-GEMINI.md` |
| **ChatGPT** (conta Pro, sem API) | `chatgpt/chatgpt.py` — login e **medição do limite prontos** (1.000 imagens/24 h). Modo `lote` **pronto** (ia4): mesmo arquivo de lote do Gemini, ~3 min/imagem, 1024×1536 recortada para 9:16. Guia: `chatgpt/LEIA-ME.md` | **Sora foi encerrado** (sora.chatgpt.com/sunset, nov/2026): não há vídeo pelo ChatGPT |
| **Colab** (open source) | — | Padrão; **o usuário roda** (Claude prepara o zip e a célula). **Cada cena no melhor modelo para ela** (Wan 2.2 rápido / Wan 2.2 HQ / LTX-2.5), escolhido antes pelo `escolher_modelo.py`: `docs/MODELOS-POR-CENA.md`. **Lip-sync fotorrealista: LTX-2.5 A2V, validado no ia6** (`docs/PROCESSO-VIDEO-REALISTA-DIALOGO.md`; Claude roda pela Colab CLI quando o usuário dá autonomia) |
| **Flow** (conta, sem API, no navegador) | — | `flow/flow.py lote` — **validado em 26/11** (conta Pro): imagem → vídeo pelo agente do flow.google.com, **Omni 1.2 Flash** (padrão do usuário; também Veo 3.1 Lite/Fast/Quality), 720×1280 com som. **3 créditos/s** (mín. 3 s); Pro tem 1.050 créditos/mês. **Duração consciente por cena** e `--orcar` antes (não gasta). Guia: `flow/LEIA-ME.md` |
| **ElevenLabs** (API, paga) | Só com pedido explícito | Veo 3.1 com 1º e último quadro; só com pedido e gasto confirmado |

Regras:
- **Mostre o limite antes de perguntar** (não gasta nada): `python gemini/gemini.py contas`, `python chatgpt/chatgpt.py contas`
  e, para vídeo, `python flow/flow.py contas --rapido` (ou sem `--rapido`) + `flow.py lote ... --orcar` para o custo do lote.
  Ponha no texto da pergunta quanto sobra em cada um e se cabe a rodada (ex.: "80 cenas: Gemini Pro cabe; ChatGPT restam 1000").
- **Fichas e cenas do mesmo motor**: os dois desenham o rosto e o estilo de um jeito diferente. Trocar de motor no meio do
  projeto exige anexar as fichas e conferir a cara. Se o usuário quiser misturar, avise disso na pergunta.
- Motor "em construção" ou "não testado": avise na opção e, se for escolhido, faça primeiro o teste de 1 imagem/1 vídeo.
- Depois de cada rodada, registre o gasto: o ChatGPT grava `historico.csv` e `limites.json` em `%USERPROFILE%\.chatgpt-lote\`
  (o Gemini em `%USERPROFILE%\.gemini-lote\`). Ao terminar, rode `contas` de novo e diga ao usuário quanto a rodada gastou.

## 1. Perguntas que precisam ser feitas logo no começo (uma chamada do AskUserQuestion)
- Protagonista (idade, gênero, aparência) e **como deve ser o "depois"** (no nicho de glow-up masculino: "looksmaxxer").
- Duração (o ia3 encurtou a referência de 8 min para ~3min30) e estilo visual (3D Pixar × fotorrealista).
- Narração falada (ElevenLabs), **história cantada (Suno)** ou só música.
- O que o produto faz **de verdade** (não prometer o que ele não entrega) e se há oferta/garantia.
- Se for recriar uma referência: o que é para manter igual e o que muda.
- **Peça já o link público da pasta `saida` do Colab** (download automático) e o logo em PNG transparente.
- **Motor de imagem e de vídeo** (Gemini ou ChatGPT; seção 0) e **contas prontas** antes da 1ª imagem:
  `python gemini/gemini.py contas` / `python chatgpt/chatgpt.py contas` (sessão caída → peça ao usuário `conta login NOME`;
  no ChatGPT também serve `conta importar NOME cookies.json`). Guias: `gemini/LEIA-ME.md`, `chatgpt/LEIA-ME.md`.

## 2. Prompts de cena (Gemini ou ChatGPT) — regras que evitam os defeitos já vistos

| Defeito que apareceu | Regra para o prompt |
|---|---|
| Pessoa "dentro do vidro" / reflexo confuso (C05, C10) | Não peça reflexo. Diga onde o corpo está: "outside on the sidewalk, feet on the ground, one step from the window, NO glass and NO reflection between him and the camera". |
| Dois celulares, um em cada mão (C39) | "ONE single phone in his right hand, the left hand empty. Only one phone in the image." |
| Tela verde na parte de trás do celular (C40) | Tela tem que estar virada para a câmera: plano **por cima do ombro** mostrando a FRENTE do celular. |
| Mão invertida (C42) | Descreva a pegada: "phone resting in the palm, thumb on the left edge, four fingers behind, exactly five fingers". |
| Cabeça atravessando o vidro do ônibus (C53) | "camera inside the bus, three-quarter angle, his head clearly inside at a normal distance from the window". |
| Pessoa em pé "dentro" da mesa (C57) | "stands at the FRONT of the room, clear empty floor between him and the table, full body, feet on the floor". |
| Personagem secundário/coadjuvante sem a cara da ficha (C66, C80) | Anexe as fichas **na própria imagem** (`anexos` da imagem, não só do chat) e diga "first attached image = X: copy his face, hair and skin EXACTLY". Ponha-o em primeiro plano, rosto grande. |
| Mão de outra pessoa segurando o celular do protagonista (C71) | "HE himself holds the phone with his own hand, arm connected to his body; nobody else, no extra hands". |
| Relação de altura errada (C63) | Diga explicitamente: "he is a head taller than her, slightly low angle, she looks UP at him". |
| Adulto de costas parecendo criança (C03) | Evite figura pequena de costas. Mostre adulto com proporção clara (ombros, altura) ou tire da cena. |
| Lugar vazio vira "gente aleatória" na animação (C03: duas mulheres sentaram) | Se a história precisa de uma pessoa ali, **coloque-a na imagem**. Se precisa vazio, escreva no movimento "nobody else enters or sits down, background stays blurred". |
| Imagem de base bagunçada → animação estranha (C45) | A imagem já tem que estar no estado do começo do movimento, limpa e simples (bancada limpa, 3 frascos), com **uma** ação. |
| Transformação que não aparece (barbearia C48/C49) | Mostre a mudança **no corte entre duas cenas** (antes bem feio → depois bem diferente), não espere a animação transformar. Exagere o "antes" (o usuário pediu cabelo mais feio e até um rato saindo dele). |
| Rosto da ficha "redesenhado" errado (cabelo diferente, barba cheia demais) | Para o rosto ficar idêntico, **não peça ao Gemini para recriar**: recorte a cabeça da ficha (`cabeca_ficha.py`, rembg) e componha. |
| Sobra do "molde" (holograma) atrás do rosto real | Gere a **cena sem o objeto** (sala vazia) e use como fundo da composição. |
| Gemini recusa "por conteúdo de terceiros" | Reescreva com outras palavras (outro ângulo/ação) e tente de novo. |
| Vídeo com lip-sync em que o personagem fala OLHANDO PARA A CÂMERA em vez de para o outro (ia6 N04b) | Na imagem, quem fala olha **claramente para o lado**: "head and eyes clearly turned toward X on the left, three-quarter profile, NOT looking at the camera". Conferir com `conferir_imagens.py` antes do Colab. |
| Ouvinte de boca aberta/sorrisão na imagem "fala" no vídeo (ia6 N10, N01) | "Y listens with the mouth closed". Poucos rostos de frente por plano; preferir close ou por cima do ombro com quem ouve de costas. |
| "Close-up" saiu igual ao plano médio (ia6 N20 = N20b) | "TIGHT CLOSE-UP… only head, neck and top of shoulders, face LARGE, NO hands, nobody else, long lens". |
| Ficha de corpo inteiro = rosto pequeno, cópia pior nas cenas (ia6 Leo) | Ficha do peito para cima, rosto grande. Para refazer a mesma pessoa, anexe a ficha antiga ("the SAME man as the attached photo"). |
| Promessa/cartela que o site não faz (ia6: "+500 estudos científicos" herdado do ia5) | Ler o site no dia e copiar só o que está lá (cartela inclusive). |
| InfiniteTalk mexe a boca de quem está OUVINDO em plano com 2+ rostos de frente (ia5 S07/S08) | Prefira plano por cima do ombro (ouvinte de costas). Se o plano tiver 2 rostos, congele a boca do ouvinte na montagem: `<projeto>/ferramentas/bocas.py` (MediaPipe) + `"congelar"` no `planos.json` (ver `<projeto>/ferramentas/montar.py`). |

Regras gerais de prompt:
- Sempre: estilo + "characters exactly as in the attached reference sheets" + "no text, no letters, no logos" + "keep faces and
  key action in the upper two thirds" (a legenda fica embaixo) + 9:16.
- Celular com o app: tela **verde chapada #00FF00**, virada para a câmera, sem interface. O app entra por código.
- Para manter a composição de uma imagem aprovada e mudar só um detalhe: anexe-a e diga "keep it IDENTICAL, change ONLY ...".
  Se o usuário mandar uma imagem como referência de posição, **use a imagem dele** como anexo.
- Ficha intermediária quando a história tiver estágios (ex.: R1H = rosto antigo com o cabelo novo, semana 1).

## 3. Movimento (Colab/Veo)
- Uma ação simples + o que não pode mudar ("the phone stays in the same place, its screen stays flat green"; "the greasy fringe stays the same").
- Cenas com celular **também animam** (o usuário quer tudo animado, não só zoom); o app é encaixado quadro a quadro depois.
- Transformação (A → B): Veo com **1º e último quadro** (quando o usuário autorizar a API) ou transição por código.

## 4. Telas do produto
- Copie a identidade do **frontend real** (cores, fonte, textos). Rostos **inteiros** nas fotos dentro das telas.
- Telas da marca com animação de entrada, nunca estáticas.

## 5. Áudio, legenda e montagem
- Comece **já na voz/canto** (corte a introdução instrumental em número inteiro de quadros).
- Legenda: estilo **TikTok palavra por palavra** (amarela e maior na palavra falada). O modo "uma linha por vez" teve bug na
  1ª frase e o usuário preferiu o TikTok.
- Normalize o áudio antes de juntar com o vídeo e **confira se não há salto** (já está no `montar.py`).
- Antes de entregar: auditoria "nenhum segmento mais velho que a imagem/clipe dele" e quadros do começo e das cenas mexidas.

## 5b. Diálogo precisa de MOVIMENTO (vale para qualquer formato com conversa)
O usuário reprovou o esquete "muito parado, só os dois conversando na cadeira" (ia6, 26/11). Já na 1ª versão:
- corte a cada ~3 s; nenhum trecho > ~8 s sem mudar de ângulo, ação ou cobertura;
- personagens em ação enquanto falam (andando, gesticulando, mão no ombro, aperto de mão), câmera em movimento, fundo vivo;
- **mostrar o que a fala descreve** com cobertura e a voz por cima (no realista: `tipo: "acao"` + `motor: "ltx"`);
- payoff visual (ficha "depois") e produto na tela (tela verde + app por código).
Receita completa e exemplo: `docs/PROCESSO-VIDEO-REALISTA-DIALOGO.md` §7b, `ia6e3/`.

## 6. Jeito de trabalhar com o usuário
- **Junte todas as notas antes de gerar** de novo; uma rodada de Colab por vez. Pergunte "mais alguma coisa antes do Colab?".
- Toda correção vem com **folha "antes | depois"** (arquivo de imagem com rótulos), aberta na tela dele.
- Se o usuário interromper, pare e espere; confira se algo foi trocado pela metade.
- Pedido ambíguo: confirme (ex.: ele escreveu "Thiago novo" querendo o Rafael; "você alterou as imagens erradas" era porque o
  vídeo ainda tinha as cenas antigas — explique que só muda depois do Colab).
- Download automático do Drive e montagem encadeada em segundo plano: ele não precisa baixar nada.
- 1 versão por imagem e 1 take por cena (preferência dele); refaça só o que ele apontar.

---

## Checklist antes de mandar para o Colab (ou para o Veo/Sora)
- [ ] O usuário escolheu o motor desta rodada (seção 0) e viu quanto sobra do limite?
- [ ] Cada personagem de cada cena está na imagem com a ficha anexada (nenhum lugar "vazio" que a IA vá preencher)?
- [ ] Celulares: tela verde de frente para a câmera, uma mão só, pegada natural, a mão é do personagem certo?
- [ ] Nenhum reflexo/vidro entre a câmera e o rosto? Ninguém atravessando vidro, mesa ou parede?
- [ ] Antes/depois exagerados e mostrados em cenas separadas?
- [ ] Movimento com uma ação + o que não muda + "nobody else enters" onde couber?
- [ ] Usuário viu a folha de todas as imagens e disse ok?
- [ ] Link público da pasta `saida` gravado em `cenas.json` (`drive_saida`)?
- [ ] (Lip-sync) Quem fala olha para quem ouve, ouvintes de boca fechada, `conferir_imagens.py` sem avisos?
- [ ] (Lip-sync LTX) `calados` nos planos com vários rostos e takes desde a 1ª rodada (2 por close, 4 com vários rostos)?

## Geração em paralelo
- Dois lotes do ChatGPT ao mesmo tempo funcionam (Chrome compartilhado ou perfil gêmeo `principal@2`; `chatgpt/LEIA-ME.md` §4).
  **Nunca** feche à força um Chrome do perfil achando que sobrou: pode ser de outra tarefa do usuário (aconteceu em 26/11).
- Enquanto as imagens saem: vozes, sons, planos. Enquanto o Colab roda: prévia da montagem com imagens paradas (`montar.py`).
