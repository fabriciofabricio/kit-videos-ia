# Recriar um short da Qoves em pt-BR

> **Nota do kit:** esta receita foi escrita durante os vídeos reais que a validaram (pastas `ia1`…`ia6`, `cr01`…`cr10`,
> marcas como Faciality e Alma da Roça). Esses projetos **não vêm no kit**: os nomes mostram de onde veio cada regra.
> Onde se lê "o usuário", leia "quem pede o vídeo". Marca, site, logos e pronúncia vêm de `marcas/<marca>/marca.json`.

**Origem:** no projeto que gerou este guia, a marca era a dona do canal (Qoves) e adaptava os próprios shorts 1:1. **Para outra marca, vale a regra de direitos da skill `/video-automatico` §0:** copie a estrutura, reescreva o conteúdo, não reaproveite imagem/áudio/logo/texto literal de canal alheio. Onde este guia diz "Qoves", leia "canal de referência".
Caso de referência, já feito e aprovado: `automatico/caso-modelo/` (leia o `LEIA-ME.md` e o `ROTEIRO.md` antes de começar).

O fluxo tem **3 paradas** em que você espera o usuário: as perguntas iniciais, as fotos (só se ele for mandar, ou se o short for de variações da mesma pessoa; nesse caso ela começa com a pergunta do modo de gerar as imagens) e a aprovação do roteiro. A narração e os efeitos sonoros você gera sozinho pela API do ElevenLabs. Fora delas, decida tudo sozinho: cenas, animações, cortes, efeitos, textos da tela. Não faça outras perguntas. Ele escreve em pt-BR e responda em pt-BR.

## Parada 1: perguntas iniciais
Pule o que a mensagem dele já responder (ex. "faz um com o Casimiro" já diz que tem personagem e quem é).

**Pergunta 1** (AskUserQuestion): "Vai ter uma pessoa como personagem principal do vídeo?"
- **Sim, uma pessoa específica:** o rosto dela entra no lugar do exemplo do short original.
- **Não, só recriar:** o vídeo fica igual ao original, em português e com as mesmas cores.

**Se Sim**, peça o nome da pessoa (em texto, sem lista) e faça a **Pergunta 2** (AskUserQuestion): "Tem fotos específicas dessa pessoa que devem ser usadas?"
- **Sim, vou mandar as fotos:** crie a pasta do projeto (veja "Pasta do projeto" abaixo) e `fotos-<pessoa>/originais/` dentro dela. Passe ao usuário o caminho absoluto, diga que tipo de foto serve e espere ele avisar que colocou.
  Serve: de frente, expressão neutra, cabelo, queixo e ombros à mostra, sem nada na frente do rosto (microfone, mão). Se o short compara dois estados (com e sem barba, antes e depois), mande uma foto de cada, de preferência na mesma pose.
  Quando ele avisar, liste a pasta e confira se as fotos servem. Só peça outra se alguma não servir mesmo, e diga o porquê.
- **Não, pode procurar fotos públicas:** siga `references/fotos-da-pessoa.md` depois de escolher o short. A escolha das fotos depende do que o short precisa mostrar.

**Se Não** e ele ainda não indicou o short, pergunte (AskUserQuestion): "Qual short você quer recriar?"
- **Vou mandar o link.**
- **Escolha você:** pegue o de mais views que se adapte bem. Use os critérios 1, 4 e 5 de `references/escolher-short.md`.

**Pergunta da marca** (sempre, nos dois casos; vai junto da Pergunta 1 na mesma chamada do AskUserQuestion): "Qual nome de marca deve aparecer no lugar da QOVES, caso ela esteja no vídeo original?"
- **A marca ativa** (`marcas/<marca>/marca.json`: nome, site, @).
- **Manter QOVES.**
- Qualquer outro nome, que ele digita em "Other".

**Pergunta dos efeitos sonoros** (sempre; vai na mesma chamada do AskUserQuestion): "Quer o vídeo com efeitos sonoros?"
- **Com efeitos sonoros:** efeitos pontuais e sincronizados com a imagem (whoosh, pop, riser, impacto...), no estilo dos vídeos curtos em alta, para aumentar a retenção. Siga `references/efeitos-sonoros.md`.
- **Sem efeitos sonoros:** só a narração e os efeitos que o próprio original já tiver.

**Pergunta da voz** (sempre; vai na mesma chamada do AskUserQuestion): "Qual voz deve narrar o vídeo? (amostras em elevenlabs/amostras/)"
- **Voz grave:** masculina grossa (Lucas), o padrão dos vídeos BR. Amostra: `elevenlabs/amostras/grave.mp3`.
- **Voz média:** masculina média (Amanndev). Amostra: `elevenlabs/amostras/media.mp3`.
- **Voz feminina:** (Raquel). Amostra: `elevenlabs/amostras/feminina.mp3`.

Antes de chamar o AskUserQuestion, escreva uma mensagem curta com os links clicáveis das três amostras ([grave.mp3](elevenlabs/amostras/grave.mp3), [media.mp3](elevenlabs/amostras/media.mp3), [feminina.mp3](elevenlabs/amostras/feminina.mp3)), dizendo que dá para ouvir cada narrador antes de escolher. Se faltar alguma amostra (ou uma voz mudou no `config.json`), rode antes `python elevenlabs/eleven.py amostras`: ele gera só as que faltam ou mudaram.

Os nomes `grave`, `media` e `feminina` são as chaves das vozes em `elevenlabs/config.json`. Registre a escolha no `ROTEIRO.md`.

A marca escolhida substitui **toda** aparição da marca do original:
- logo ou nome no fechamento;
- marca d'água;
- texto na tela;
- site ou @ falado na narração (o original costuma dizer "qoves.com" ou "link na bio").

Com a marca ativa, o site e o @ vêm do `marca.json` e entram onde o original mostra ou fala o site e o @ do canal. Guarde o nome em `marca.nome`, o site em `marca.site` e o @ em `marca.arroba` no `comum/config.js`.

**Pronúncia da marca:** escreva o nome e o site normalmente no `NARRACAO.txt`; o `elevenlabs/eleven.py` troca sozinho pela grafia falada (`marcas/<marca>/marca.json > pronuncia`) antes de mandar à API, e a legenda volta para a grafia oficial (`gerar_legendas.py`). Nunca escreva a grafia falada à mão. Teste novas grafias com `python elevenlabs/eleven.py pronuncia`.

## Pasta do projeto
Crie `qoves-<pessoa-ou-tema>-<tema>/` na raiz do workspace (ex. `automatico/caso-modelo/`, `qoves-formato-rosto/`), com a mesma estrutura do caso de referência. Veja `references/producao.md`.

## Escolher o short
- **Com personagem:** analise o canal inteiro e escolha o short que melhor se adapta àquela pessoa. Siga `references/escolher-short.md`.
- **Sem personagem:** use o link do usuário, ou escolha pelos critérios acima.

Registre a escolha no `ROTEIRO.md`, na seção "Como o vídeo foi escolhido".

## Shorts de variações da mesma pessoa
Quando o short mostra a mesma pessoa, na mesma pose, mudando uma coisa (formato do rosto, penteado, barba, gordura do rosto...), as imagens das variações são geradas pelo usuário no chat da IA (Gemini ou ChatGPT), com prompts que você escreve. Siga `references/variacoes.md`:
1. Na análise do original, liste os estados da pessoa, a palavra em que cada um entra e o tipo de transição.
2. Escreva `variacoes/variacoes.json` com a receita do atributo (já com os campos dos dois modos: `alvo`, `rotulo`, `contraste`).
3. **Parada das fotos.** Antes da pergunta, rode `python gemini/gemini.py contas --rapido` (na raiz do repositório) para saber se há contas do Gemini cadastradas e livres. Depois faça a **pergunta do modo** (AskUserQuestion): "Como você quer gerar as imagens das variações?"
   - **Automático pelo Gemini:** é o modo uma por uma, só que você gera tudo sozinho pela integração com o chat do Gemini. Ela usa as contas cadastradas, troca de conta quando o limite acaba e anota quando cada limite volta. Ele só precisa da foto base. Marque **(Recomendado)** se houver conta ativa e livre. Sem conta cadastrada, diga na descrição que antes é preciso cadastrar uma (`gemini/LEIA-ME.md`, uns 2 minutos por conta).
   - **Uma por uma, à mão:** uma conversa por imagem no Gemini. Dá mais trabalho, mas é a maior qualidade: cada imagem sai em resolução cheia, com o rosto mais natural e fiel à pessoa. Marque (Recomendado) se não houver conta cadastrada.
   - **Todas em uma imagem:** uma geração só (uma grade com todos os rostos) no ChatGPT ou no Gemini. Bem mais rápido; cada rosto sai pequeno (a nitidez volta da foto base) e a diferença entre as variações é reforçada por nós. Para formato do rosto, a foto base precisa estar com o cabelo preso (se não estiver, é uma geração simples a mais).

   Depois da resposta:
   - **Automático:** siga "Modo automático" em `references/variacoes.md`. Em resumo:
     1. Garanta a `variacoes/base.jpg`.
     2. Rode `python ferramentas/variacoes.py lote` em segundo plano.
     3. Rode `takes` e escolha o melhor take de cada variação com `escolher`.
     4. Rode `alinhar` e confira.

     Ele só entra se você precisar da foto base ou se todas as contas estiverem no limite. Nesse caso, diga a que horas a primeira conta volta e pergunte se ele prefere esperar (`--esperar`) ou gerar o que falta à mão.
   - **Uma por uma, à mão:** rode `python ferramentas/variacoes.py guia` e mostre no chat:
     - a foto base que ele deve usar (requisitos e caminho da pasta);
     - o passo a passo do Gemini;
     - cada prompt num bloco de código, com o nome do arquivo.

     A foto base também vale para quem respondeu que tem fotos ou que você deve procurar fotos públicas: ela vai em `variacoes/base.jpg`.
   - **Todas em uma imagem:** siga "Modo grade" em `references/variacoes.md` (base com cabelo preso, quando for o caso; `grade`; as duas imagens a anexar e o prompt num bloco de código).
4. Quando as imagens estiverem na pasta:
   - **Automático:** confira o `CONFERENCIA.jpg`. Para cada reprovada, reforce o `alvo` dela no json e rode `lote --refazer --so <nome>`. Use no máximo 2 rodadas por imagem; se continuar ruim, peça essa imagem à mão.
   - **Uma por uma, à mão:** rode `alinhar`, confira o `CONFERENCIA.jpg` e peça de novo só as imagens reprovadas, dizendo o porquê e o texto de correção.
   - **Todas em uma imagem:** rode `separar` (com `"intensidade"`), confira de perto e siga com `alinhar`.

Essa parada pode ir junto com a Parada 2 (roteiro), na mesma mensagem, para ele fazer as duas coisas de uma vez.

## Analisar o original e escrever o roteiro
Siga `references/producao.md`, partes 1 e 2. O resultado é:
- `referencia/` com o short em 1080p, os frames com tempo e a transcrição com tempo;
- cada imagem do vídeo (pessoas, rostos, fotos do estudo) num arquivo próprio em `comum/media/`, com nome claro, e a pasta `trocas/` pronta, com `trocas.json`, `LEIA-ME.txt` e `MAPA.jpg` (veja `references/trocas.md`);
- `ROTEIRO.md` com a tabela de cenas do original (tempo, locução, tela, transição, efeitos) e o roteiro pt-BR sincronizado;
- `NARRACAO.txt` só com o texto que vai ser falado (é ele que vai para a API);
- com efeitos sonoros: o plano de efeitos na tabela do `ROTEIRO.md` e, para sons fora da lista padrão, o `EFEITOS.txt` com os prompts (veja `references/efeitos-sonoros.md`).

## Parada 2: aprovar o roteiro
Mostre no chat o roteiro pt-BR (tempo | locução | tela), a voz escolhida e, com efeitos, a lista de efeitos por cena. Pergunte se pode gerar o áudio. Gerar gasta créditos do ElevenLabs, então só gere depois do "ok".

Na mesma mensagem, mostre o mapa das imagens que podem ser trocadas (`<projeto>/trocas/MAPA.jpg`, com Read e com o link clicável da pasta) e diga: "Se quiser trocar alguma imagem do vídeo por uma sua (uma pessoa, um rosto do estudo), coloque a foto em `<caminho absoluto>/trocas/` com o nome do quadro, ex. `est_com1.jpg`. Pode ser agora ou depois do vídeo pronto." Veja `references/trocas.md`.

Se ele pedir mudanças no texto, ajuste o `ROTEIRO.md` e o `NARRACAO.txt` e mostre de novo.

## Gerar o áudio (ElevenLabs, automático)
Rode da raiz do repositório (detalhes em `references/elevenlabs.md`):
1. `python elevenlabs/eleven.py testar`: confere a chave, os créditos e as vozes.
2. `python elevenlabs/eleven.py narracao <projeto> --voz <grave|media|feminina>`: grava `comum/audio/voz_eleven.mp3`.
3. Com efeitos sonoros: `python elevenlabs/eleven.py efeitos <projeto> <nome> <nome> ...` com os efeitos do plano. Ele reusa o que já está em `sfx-biblioteca/`, gera só o que falta e copia para `comum/audio/sfx/`.

Ouça o resultado pela transcrição do `fazer.py` (passo 3 de "Gerar o vídeo"): se uma palavra saiu errada (nome, sigla, número), ajuste a grafia no `NARRACAO.txt` e rode a narração de novo com `--refazer`.

Se o `testar` acusar falta de chave ou de voice_id, ou a API recusar (sem créditos), avise o usuário do problema e caia no modo manual: peça que ele gere a narração no site do ElevenLabs com o texto do `NARRACAO.txt` e mande o arquivo; copie-o para `comum/audio/voz_eleven.mp3`. Os efeitos que faltarem, gere em Python, como diz `references/efeitos-sonoros.md`.

Não comece o vídeo antes de ter o áudio: os tempos das cenas saem da narração real.

## Gerar o vídeo
Siga `references/producao.md`, parte 3:
1. A narração já está em `comum/audio/voz_eleven.mp3`. O `fazer.py` percebe o mp3 novo e refaz a voz, os tempos e as legendas sozinho.
2. Monte o template das cenas e as fotos. Com efeitos sonoros, preencha o `sfx` do `comum/config.js` a partir dos tempos de `T`, seguindo `references/efeitos-sonoros.md`.
3. Rode `fazer.py <v> fotos` e olhe as fotos de conferência você mesmo, comparando com os frames do original. Corrija até ficar certo.
4. Rode o render final e a verificação.

## Mostrar
- Abra o vídeo para o usuário: `start "" "<caminho absoluto do mp4>"` (Windows).
- Mostre `out/<v>_conferencia.jpg` com Read.
- Termine com um resumo curto: o link para o mp4, o short de origem, as decisões que você tomou sozinho (cenas que mudaram, fotos usadas e de onde vieram) e o que ficou pendente.
- Se usou foto pública de alguém, avise que anúncio pago precisa de autorização de imagem.

## Identidade visual (vale para todo vídeo)
- **Cores iguais às do original:** fundo, textos, destaques (círculos, setas, botão), cartões e linhas usam as mesmas cores do short da Qoves. Tire os valores dos frames do original (conta-gotas nos frames de `referencia/`) e guarde em `cores` no `comum/config.js`. Não use a paleta do caso de referência (`automatico/caso-modelo/`), que foi personalizada.
- **Fechamento:** o nome da marca ativa no lugar da marca do canal, com a linha "@ARROBA · SITE" (do `marca.json`) embaixo, no lugar do @ e do site do canal.
- **CTA:** o benefício principal da marca (de `promessas_permitidas`) e "Link na bio".
- **Formato:** 1080x1920, 30 fps, legenda palavra por palavra. Dinâmica e ritmo iguais aos do original. Efeitos sonoros conforme a pergunta dos efeitos: os do original sempre ficam, e os extras só entram com "Com efeitos sonoros".
- **Tom com pessoa real:** a conclusão do vídeo, aplicada a ela, tem que ser elogiosa ou neutra. Nunca zoeira com o rosto de alguém.
