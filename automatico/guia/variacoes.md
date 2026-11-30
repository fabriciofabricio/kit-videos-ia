# Shorts de variações da mesma pessoa

Premissa: a mesma pessoa, na mesma foto e na mesma pose, e só uma coisa muda: o formato do rosto, o penteado, a barba, as sobrancelhas, a gordura do rosto. As variações são geradas pelo **usuário no chat da IA**, a partir de uma foto base, com prompts que você escreve. Você alinha tudo e faz as transições.

Há **três modos**, e quem escolhe é o usuário (pergunta do modo, na parada das fotos da SKILL.md):
- **Automático pelo Gemini:** os mesmos prompts do modo uma por uma, mas quem gera é você, pela integração `gemini/gemini.py`. Ela entra nas contas do usuário pelos cookies, sem API key, troca de conta no limite e anota quando cada limite volta. Seções 1, 2 e 4 + "Modo automático".
- **Uma por uma, à mão:** um prompt e uma conversa no Gemini por imagem, feitos pelo usuário. Maior qualidade: resolução cheia, rosto mais natural e fiel. Seções 1 a 4.
- **Todas em uma imagem** (modo grade): uma geração só, com todos os rostos numa grade, no ChatGPT ou no Gemini. Mais rápido, um pouco menos de qualidade. Seções 1 e 2 + "Modo grade".

Ferramenta: `ferramentas/variacoes.py`:
- `guia`: uma por uma, à mão;
- `lote`, `takes` e `escolher`: automático;
- `grade` e `separar`: modo grade;
- `alinhar` e `morph`: todos os modos.

O `fazer.py` roda `alinhar` + `morph` sozinho quando as imagens mudam.

## 1. Reconhecer e planejar (na análise do original)
- Na tabela de cenas, marque cada estado que a pessoa assume e o momento exato em que ele entra (a palavra da fala, ex. "quadrado" em 12,3 s), e como o original passa de um para o outro (corte, dissolve, morph, deslize).
- Liste as variações na ordem do vídeo. A foto base pode aparecer também (como "antes" ou "normal"); nesse caso ela entra na `sequencia` como `base`.
- Se a pessoa principal for alguém conhecido, as variações aplicadas a ela devem ser neutras ou elogiosas (regra de tom da SKILL.md).

## 2. Escrever o `variacoes/variacoes.json`
Use a receita do atributo (abaixo) e ajuste ao short. Campos em inglês (`mudar`, `manter`, `alvo`) vão para o prompt; os em português (`atributo`, `base`, `titulo`, `momento`) vão para o guia do usuário.

```json
{
  "atributo": "formato do rosto",
  "mudar": "the face shape (jawline, chin, cheekbones and forehead width)",
  "manter": ["hair, hairline and hairstyle", "facial hair"],
  "base": "<requisitos da foto base, da receita>",
  "quadro": {"largura": 1000, "altura": 1255, "rosto_y": 0.47, "rosto_altura": 0.42, "fundo": "transparente"},
  "sequencia": ["base", "oval", "redondo", "quadrado"],
  "variacoes": [
    {"nome": "oval", "titulo": "Rosto oval", "alvo": "an oval face shape: ...", "momento": "\"oval\" em 12,3 s"}
  ]
}
```
- `quadro`: tamanho do cartão onde a pessoa aparece no template e o lugar do rosto nele. Meça no frame do original: altura da caixa do rosto (sobrancelha ao queixo, mais ou menos) dividida pela altura do cartão = `rosto_altura`; centro do rosto = `rosto_y`. Fundo `transparente` quando a pessoa aparece recortada sobre o cartão; `manter` quando o original mostra a foto com fundo.
- `alvo`: descreva a forma de um jeito **visual e mensurável** (larguras relativas, ângulos, comprimento), não só o nome. A IA erra menos com "jaw as wide as the forehead, angular corners" do que com "square face".
- Variações vizinhas precisam ser **distinguíveis**: oval e redondo, por exemplo, diferem na proporção altura/largura; deixe isso explícito nos dois `alvo`.
- Caso especial de uma variação: `manter_extra` (lista) e `nao_mudar` (frase extra no fim do prompt).

Para o modo grade, cada variação também leva `"rotulo"` (o nome em inglês, ex. `"ROUND"`) e `"contraste"` (veja "Modo grade"). Escreva os dois sempre: não atrapalham o modo uma por uma.

Depois rode `python ferramentas/variacoes.py guia` (gera `GUIA.md` e `prompts/NN_<nome>.txt`).

## 3. Guiar o usuário (parada das fotos)
No chat, em pt-BR e curto:
1. **A foto base**: os requisitos da receita, em lista, e o caminho absoluto da pasta `variacoes/` onde salvar `base.jpg`. Se você tiver achado uma foto pública boa (`fotos-da-pessoa.md`), já salve como `base.jpg` e mostre-a; ele usa essa mesma no Gemini.
2. **O passo a passo** do Gemini: conversa nova para cada imagem; anexar sempre a foto base original; colar o prompt; gerar 2 vezes e escolher; baixar em tamanho máximo; salvar com o nome indicado.
3. **Cada prompt num bloco de código** (para ele copiar com um clique), com o nome do arquivo em cima. Diga que os mesmos prompts estão em `variacoes/prompts/` e no `GUIA.md`.
4. Peça que avise quando as imagens estiverem na pasta.

## 4. Conferir o que ele mandou
Rode `python ferramentas/variacoes.py alinhar <v>` e olhe `variacoes/CONFERENCIA.jpg` com Read. Para cada imagem:
- **Mesma pessoa?** olhos, sobrancelhas, nariz e boca iguais aos da base.
- **A mudança está clara e certa?** O formato pedido se lê de primeira e é diferente das outras variações.
- **Nada mais mudou?** Cabelo, barba, roupa, luz, cor e fundo como na base (a não ser o que a variação muda).
- **Alinhamento:** correlação de 0,90 ou mais é boa; abaixo de 0,85, a pose mudou: peça outra. Na linha de baixo (meio a meio com a base), olhos e nariz têm de ficar nítidos.
- **Defeitos:** orelhas, dentes ou pele estranhos, marca d'água dentro do recorte, cor diferente das outras.

Para cada imagem reprovada, diga ao usuário qual é, o porquê e o que fazer, com o texto pronto:
- virou outra pessoa, mudou a pose, a luz ou o fundo: gerar de novo, em conversa nova, a partir da base;
- mudança fraca: na mesma conversa, `Keep this image exactly the same, but make the change stronger and more obvious: <o que falta>.`;
- mudou outra coisa junto: na mesma conversa, `Keep this image exactly the same, but restore the <o que mudou> exactly as in the original photo.`

Só siga para o vídeo com todas aprovadas.

## Modo automático: você gera no chat do Gemini, pela integração
É a mesma receita do modo uma por uma: uma conversa nova por imagem, sempre com a foto base anexada, e os mesmos prompts do `guia`. A diferença é quem gera: o `gemini/gemini.py`, na raiz do repositório. Ele usa a biblioteca não oficial `gemini-webapi` e as contas que o usuário cadastrou pelos cookies (`gemini/LEIA-ME.md`).

Contas, limites e histórico ficam fora do repositório, em `%USERPROFILE%\.gemini-lote\`. **Nunca leia nem mostre o `contas.json`**: ele guarda os cookies, que dão acesso às contas Google.

1. **Contas:** `python gemini/gemini.py contas --rapido` (na raiz do repositório) mostra quais contas estão livres e quando volta o limite das outras. Sem conta: mande o usuário para `gemini/LEIA-ME.md`, seção 1. O cadastro (`conta add`) ele faz no terminal dele, porque pede os cookies.
2. **Foto base:** igual ao modo uma por uma (`variacoes/base.jpg`, seção 3, item 1). Se você achou uma foto pública boa, nem precisa parar para pedir.
   - **Cabelo cobrindo o contorno** (formato do rosto): guarde a original como `variacoes/base_cabelo_solto.jpg` e ponha no json `"base_preparo": {"de": "base_cabelo_solto.jpg", "prompt": "<prompt da base com cabelo preso, da receita>"}`. Sem `base.*` na pasta, o `lote` gera só a base e para.
   - Confira essa base com `takes` (mesma pessoa? rosto inteiro à mostra?) e fique com uma pelo `escolher base:<n>`. Ponha o penteado novo no `"manter"` e rode o `lote` de novo.
3. **Gerar:** `python ferramentas/variacoes.py lote [variante]`. Rode com `run_in_background`, porque leva ~1 min por imagem, com pausas.
   - O comando escreve `variacoes/lote-gemini.json` e gera **2 takes por variação** (`<nome>.png` e `<nome>_t2.png`). Pula as variações que já têm imagem.
   - Opções:
     - `--takes 1`: só uma versão (economiza limite);
     - `--so a,b`: só essas variações;
     - `--refazer`: gera de novo; a antiga vai para `_substituidas/`;
     - `--conta NOME`: começa por essa conta;
     - `--esperar`: se todas baterem o limite, espera a primeira voltar e continua.
   - Opcional no json: `"modelo_gemini"`, o nome do modelo visto em `python gemini/gemini.py modelos NOME`. Vazio = o padrão da conta.
4. **Escolher os takes:** `python ferramentas/variacoes.py takes [variante]` gera `variacoes/TAKES.jpg`, com a base e cada take alinhado a ela, mais a correlação. Olhe com Read e escolha por variação, com os critérios da seção 4 (mesma pessoa, mudança clara, nada mais mudou, correlação ≥ 0,90). Grave a escolha com `python ferramentas/variacoes.py escolher [variante] redondo:1 quadrado:2 ...`. Os outros takes vão para `individuais/`.
5. **Conferir:** `alinhar` e `CONFERENCIA.jpg`, como na seção 4. Para cada reprovada, não peça nada ao usuário:
   - mudança fraca ou parecida com a vizinha: deixe o `alvo` dela mais forte e mensurável (ou acrescente `nao_mudar`);
   - mudou outra coisa junto: ponha essa parte em `manter_extra`;
   - rode `python ferramentas/variacoes.py lote --refazer --so <nome>`, depois `takes`, `escolher` e `alinhar` de novo.

   No máximo 2 rodadas por imagem. Se continuar ruim, mostre ao usuário a imagem e o prompt para ele gerar à mão.
6. **Limites:** quando todas as contas batem o limite, o `gemini.py` para e diz qual conta volta primeiro e a que horas. O histórico fica em `%USERPROFILE%\.gemini-lote\limites.json`. Diga isso ao usuário e pergunte se ele prefere esperar (rodar de novo com `--esperar`) ou gerar o que falta à mão pelo `GUIA.md` (rode `guia`). O lote pula o que já foi gerado. Se aparecer "IP bloqueado temporariamente", trocar de conta não resolve: avise e pare.

## Modo grade: todas as variações numa imagem só
O que aprendemos no caso da Bruna (`qoves-bruna-formato-rosto/variacoes/grade/`, tentativas v1 a v5):
- **A IA, numa grade, muda pouco e deixa os quadros parecidos** (quadrado x triangular, oval x alongado x diamante). Mais texto no prompt não resolve sozinho.
- **Naturalidade vem primeiro.** Deformar o rosto para um contorno-molde desenhado por nós (antes ou depois da IA) deixou o queixo fino ou gordo demais: caricato. Nunca faça isso.
- **O que funcionou:** (1) base com **cabelo preso** no formato do rosto; (2) prompt com **"contraste"** entre os vizinhos parecidos; (3) **"intensidade": 3**, que multiplica a mudança que a própria IA fez (fluxo óptico, com olhos, nariz e boca protegidos): direção e anatomia são as da IA, então continua natural. 4 já fica caricato.
- **Formato da grade:** tela 3:2 com quadros quadrados, sem faixas sobrando (com faixas, a IA reenquadra os quadros). É o 1536x1024 do ChatGPT e um formato nativo do Gemini. Cada rosto sai com uns 480 px; o `separar` devolve a nitidez da foto base (cílios, fios, pele) sem mexer no formato.

### Passo 0 (só formato do rosto e gordura do rosto): base com cabelo preso
Com cabelo solto cobrindo testa, têmporas ou laterais do rosto, nenhuma geração separa bem os formatos (no caso da Bruna, nem uma por uma). Se a foto base tiver cabelo assim, a primeira geração do usuário é a base com o cabelo preso (o prompt está em "Receitas > Formato do rosto"; uma edição simples, que a IA faz bem). Ele anexa a foto original, cola o prompt e salva o resultado; você guarda a original como `variacoes/base_cabelo_solto.jpg` e a nova como `variacoes/base.png`, olha se o rosto continua o da pessoa e põe o penteado novo no `"manter"` do json (ex. `"sleek high bun hairstyle, pulled back tightly, with the middle part"`; sem "hairline", senão a testa não pode mudar). Esse penteado vale para o vídeo todo (a base também aparece nele), como a Madison de coque no short da Qoves. Cabelo curto, já preso ou que não cobre o contorno: pule o passo 0.

### Passos
1. No `variacoes.json`: `"grade": {"colunas": 3, "proporcao": [3, 2]}`, `"intensidade"` (3 para formato do rosto; 2 a 3 para gordura do rosto; 1 para barba, cabelo, sobrancelha: lá a mudança não é de forma) e, em cada variação, `"rotulo"` e `"contraste"`. O contraste é uma frase em inglês que compara a variação com as vizinhas parecidas, citadas por `{nome}` (vira "cell N (RÓTULO)" no prompt): `"Compared with {quadrado}, the forehead and cheekbones are as wide as the jaw"`. Ponha contraste em todo par que pode sair parecido. Com mais de 6 variações, use `"colunas": 4` (4x2).
2. `python ferramentas/variacoes.py grade` -> `variacoes/grade/1_grade_base.jpg` (a base repetida), `2_foto_original.*`, `PROMPT.txt` e `grade.json`.
3. **No chat** (pt-BR, curto): os caminhos absolutos das duas imagens, a anexar **nesta ordem** (a grade e depois a foto original); conversa nova; no ChatGPT, formato **paisagem (1536x1024)**; no Gemini, o modelo que der a maior resolução; gerar 2 ou 3 vezes e salvar a melhor como `variacoes/grade/resultado.png`. O prompt inteiro num bloco de código.
4. Quando ele avisar: `python ferramentas/variacoes.py separar <v>` (sem arquivo, usa `grade/resultado.*`). Ele corta pelas linhas pretas, alinha cada quadro à base (correlação de 0,90 ou mais), devolve a nitidez, aplica a intensidade e grava `variacoes/<nome>.png` (imagens antigas com o mesmo nome vão para `variacoes/individuais/`). Se ele disser que achou um número errado de faixas, a IA mexeu nas linhas pretas: peça outra geração.
5. **Confira no olho**, lado a lado com a base e também de perto (recorte em resolução cheia):
   - cada formato se lê de primeira e é diferente dos outros;
   - nada caricato: queixo em "V", bochecha inchada, sobrancelha esticada;
   - mesma pessoa, mesmo cabelo, roupa e luz.
   Formato fraco ou parecido com outro: suba a `"intensidade"` só dele (3,5) e rode `separar` de novo. Formato exagerado: baixe a dele (2 a 2,5). Quadro errado (virou outra pessoa, outro formato, mudou a pose): na mesma conversa, `Keep this image exactly the same, but in cell <N> (<posição>), <o que corrigir>.`, salve o novo resultado e rode `separar` de novo; ou refaça só essa variação pelo prompt individual (`guia`), salva com o mesmo nome depois do `separar`.
6. Siga com `alinhar` + `morph` (o `fazer.py` roda os dois sozinho) e confira os stills do vídeo: o contorno pontilhado de cada formato precisa cair no rosto.

Se o usuário não gostar do resultado da grade, o caminho de maior qualidade continua sendo o modo uma por uma.

## 5. No template
- Imagens prontas em `variantes/<v>/media/var_<nome>.png` (a base em `var_base.png`), todas com o mesmo recorte: só a variação muda.
- Transições em `media/morph/<a>__<b>_<i>.png`, com `i` de 1 a quadros-1, na ordem da `sequencia`. Para mudar a duração, rode `python ferramentas/variacoes.py morph <v> <quadros>` (30 fps: 12 quadros = 0,4 s).
- Faça como o original: se ele usa morph ou dissolve, troque o `src` do `<img>` quadro a quadro durante a transição (como o `ciclo` do template de referência) e termine em `var_<b>.png` no tempo da palavra; se usa corte seco, troque direto no tempo da palavra.
- O que o original desenha por cima (contorno do formato, rótulo com o nome, setas) vem do config e entra junto com a troca.
- Com efeitos sonoros, um `swipe` ou `whoosh` curto em cada troca (veja `efeitos-sonoros.md`).

---

## Receitas por atributo

### Formato do rosto
- `mudar`: `the face shape (jawline, chin, cheekbones and forehead width)`
- `manter`: `["hair, hairline and hairstyle", "facial hair"]`
- `base`: de frente, olhando para a câmera, expressão neutra e boca fechada; **cabelo curto ou preso para trás**, com testa, têmporas, maçãs do rosto e mandíbula totalmente à mostra (cabelo ou barba cobrindo o contorno esconde o formato); sem barba ou com barba bem curta; luz uniforme, sem sombra forte; fundo liso; cabeça e ombros com bastante margem em volta; rosto com pelo menos 600 px de altura.
- `rotulo` (modo grade): ROUND, SQUARE, OVAL, OBLONG, DIAMOND, TRIANGLE, HEART.
- `contraste` (modo grade; tire as frases de formatos que o short não tem):
  - redondo: `Compared with {quadrado}, the jaw has no corners at all and the cheeks are fuller and softer; compared with {triangular}, the cheeks are as wide as the jaw.`
  - quadrado: `Compared with {triangular}, the forehead and cheekbones are as wide as the jaw, so the sides of the face are straight and vertical; compared with {redondo}, the jaw corners are clearly angular.`
  - oval: `Compared with {diamante}, the cheekbones are not prominent and the chin is softly rounded, not narrow; compared with {alongado}, the face is shorter and its sides curve gently inward.`
  - alongado: `Compared with {oval}, the face is clearly longer (a longer lower face and chin) and the sides are straight and parallel instead of tapering.`
  - diamante: `Compared with {oval}, the cheekbones are clearly wider and higher, and the temples and the chin are narrower.`
  - triangular: `Compared with {quadrado}, the forehead, temples and cheeks are clearly narrower than the jaw, so the face widens from top to bottom.`
- Prompt da base com cabelo preso (modo grade, passo 0; troque o penteado se for homem de cabelo comprido, ex. `combed straight back`):
  ```
  Edit the attached photo. This is a precise, photorealistic edit of a real photo, not a new image.

  CHANGE ONLY the hairstyle: the hair is now pulled back tightly into a sleek, polished high bun with a clean middle part, like a red-carpet slicked-back bun, so that the whole outline of the face is visible: forehead, hairline, temples, ears, cheekbones, jawline and chin. No loose strands on the face or neck.

  KEEP EXACTLY THE SAME:
  - the same person: identity, age, skin tone and skin texture, eyes, eyebrows, nose, lips and ears
  - the same face shape and proportions: do not slim, widen or reshape the face, jaw or chin
  - the same head position, angle and size in the frame: front-facing, looking straight at the camera
  - the same neutral expression, mouth closed
  - the same makeup, clothing and accessories
  - the same lighting, colors, white balance, focus and background
  - the same image size, aspect ratio and crop

  Do not change anything else. Do not beautify, smooth the skin or change the age. The result must look like an unedited real photo of the same person, taken in the same session. Use the highest resolution available.
  ```
- `alvo` (no modo grade, sem "pointed": o prompt da grade proíbe queixo pontudo; use "narrow, softly defined chin" no diamante):
  - oval: `an oval face shape: the face is about one and a half times longer than it is wide, the cheekbones are the widest part, the forehead is slightly wider than the jaw, and the jaw and chin are softly rounded.`
  - redondo: `a round face shape: the face is about as wide as it is long, with full cheeks, a soft rounded jawline with no visible angles and a short rounded chin.`
  - quadrado: `a square face shape: the forehead, cheekbones and jaw are about the same width, with a wide, strong, angular jaw with sharp corners and a broad flat chin.`
  - retangular/alongado: `an oblong (rectangular) face shape: the face is clearly longer than it is wide, with the forehead, cheekbones and jaw about the same width, straight sides and an angular jaw.`
  - triangular: `a triangle face shape: the jaw is clearly the widest part of the face, wider than the cheekbones, and the forehead is narrow.`
  - coração: `a heart face shape: a wide forehead and wide cheekbones that taper down to a narrow, slightly pointed chin.`
  - diamante: `a diamond face shape: wide, high and prominent cheekbones, with a narrow forehead and a narrow, pointed chin.`

### Penteado / corte de cabelo
- `mudar`: `the hairstyle (the haircut, length, volume and styling of the hair on the head)`
- `manter`: `["face shape and jawline", "natural hair color", "hairline position", "facial hair"]`
- `base`: de frente, expressão neutra; **cabelo curto ou médio** (a IA cria cabelo novo melhor do que esconde cabelo comprido); testa à mostra; cabeça inteira com **bastante espaço acima** (para topete e volume caberem no quadro) e orelhas visíveis; sem boné ou acessório; fundo liso.
- `alvo` (exemplos): buzz cut `a very short buzz cut, the same length all over (about 3 mm)`; crew cut `a crew cut: short tapered sides and back, slightly longer on top (about 3 cm) brushed forward and up`; textured crop `a textured French crop: short faded sides, a messy textured top pushed forward with a short straight fringe`; quiff `a quiff: short sides, longer hair on top swept up and back at the front with volume`; pompadour `a pompadour: short sides, long hair on top combed up and back with high volume at the front`; slick back `a slicked-back style: medium-length hair combed straight back, neat and sleek`; risca lateral `a classic side part: short tapered sides, medium top combed to one side with a clean part`; curtains `a middle-part curtain hairstyle: medium-length hair parted in the center, falling to both sides of the forehead`; médio `medium-length flowing hair down to the ears, swept back naturally`; longo `long hair down to the shoulders, loose`; coque `long hair tied back in a man bun`; mullet `a modern mullet: short on the top and sides, longer at the back of the neck`.

### Barba
- `mudar`: `the facial hair (beard and mustache)`
- `manter`: `["hair and hairstyle", "face shape and jawline under the beard"]`
- `base`: de frente, **sem barba ou com barba bem rala** (pôr barba é mais confiável do que tirar); mandíbula, queixo e pescoço à mostra; boca fechada; fundo liso.
- `alvo` (exemplos): `a clean-shaven face, no beard or stubble`; `light stubble (2-day beard)`; `heavy stubble (about one week of growth), even and dense`; `a short, neatly trimmed boxed beard with sharp lines on the cheeks and neck`; `a full, thick beard about 3 cm long, well groomed`; `a long beard about 10 cm long`; `a goatee (chin beard and mustache only), cheeks shaved`; `a mustache only, rest of the face shaved`.

### Gordura do rosto / definição
- `mudar`: `the amount of facial fat (cheeks, under the chin and around the jawline)`
- `manter`: `["hair and hairstyle", "facial hair", "bone structure (cheekbones, jaw and chin bones)"]`
- `base`: de frente, expressão neutra, mandíbula e pescoço à mostra, luz lateral suave (para a definição aparecer), fundo liso.
- `alvo` (exemplos): `a lean face with low body fat: defined cheekbones, slightly hollow cheeks and a sharp, clearly visible jawline`; `a face with high body fat: fuller, rounder cheeks, a soft jawline and some fat under the chin`.

### Sobrancelhas, óculos, linha do cabelo e outros
Mesma lógica:
- `mudar` = só aquela parte, descrita com precisão (`the eyebrows (shape and thickness)`, `the glasses frames`, `the hairline (height and shape of the hairline on the forehead)`);
- `manter` = tudo o que fica perto dela e poderia mudar junto;
- `base` = a parte bem visível e no estado mais simples (sem óculos para testar óculos, testa à mostra para hairline).
