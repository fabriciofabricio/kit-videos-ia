---
name: video-automatico
description: Short pronto a partir de um personagem (ex. "Jason do GTA 6") ou de uma ideia para o Brasil, copiando a estrutura do short que mais performou num canal de referência; narração ElevenLabs, foto web + ChatGPT, montagem HTML/GSAP. Use em "vídeo automático com <personagem>", "faz sozinho", "ideias que performariam no Brasil" ou "/video-automatico".
---

# Vídeo automático (molde de um canal que já performa)

> **Modo e estado:** `python kit/estado.py ver <pasta>` mostra o modo do vídeo, a etapa e as linhas da receita dela.
> Economia ligada: leia só esse trecho (a lista abaixo já é o resumo da receita); desligada: a receita inteira antes.
> Fim de etapa: `python kit/estado.py feita <pasta> <N> "<resumo>"`. Guiado: explique cada etapa e espere o ok;
> pede: pare só nas decisões; automático: siga até o fim dentro do teto de gasto.

A pessoa dá **um personagem** (Modo A) ou pede **uma ideia** (Modo B) e eu entrego o mp4 pronto, sem perguntas no meio.

## 0. Regras do modo automático
- **Modo do kit:** em `automatico` (o normal deste formato) vale tudo abaixo. Em `pede`, pare só 2 vezes: na
  escolha do molde (tabela de notas + plano B) e no roteiro antes da narração. Em `guiado`, explique cada etapa em 2 linhas antes.
  Economia ligada: olhe só folhas reduzidas (quadros a cada 1 s, não 0,5 s) e no máximo 1 folha por conferência.
- **Sem paradas** (no modo automático). O pedido dispensa a pergunta do motor (imagens = **ChatGPT**; Gemini se o ChatGPT falhar 2 vezes), a
  validação da imagem-base e a aprovação do roteiro. Registre cada decisão no `ROTEIRO.md` do projeto ("Decisões"). Só pare
  se algo **bloquear** (sessão caída, ElevenLabs sem crédito): diga o que falta e o comando para resolver.
- Padrões: marca ativa (`marca.json`); voz `media` do `elevenlabs/config.json`; efeitos poucos e pontuais (§6); duração
  parecida com a do original (20-60 s); 1 versão por imagem, no máximo 2 refações.
- Neste modo **posso olhar imagens e quadros** (use folhas reduzidas para gastar pouco).
- **Pessoa real:** parte de foto pública; a conclusão sobre ela é elogiosa ou neutra, nunca zoeira. Na entrega, lembre que
  anúncio **pago** com rosto de pessoa real precisa de autorização. Personagem de jogo: fan art, sem logos.
- **Direitos do molde:** copie a **estrutura** que performou (gancho, ordem das cenas, ritmo, tipo de transição, cores
  genéricas). Reescreva o roteiro com as suas palavras e os dados verdadeiros. Não reaproveite imagens, áudio, logo ou texto
  literal do canal de outra empresa. Se o canal de referência for **da própria marca** (ou tiver autorização), pode adaptar 1:1.

## 1. Por que copiar o que performou (lição cara)
Um lote de 10 vídeos com formato inventado (foto parada + zoom + "análises" genéricas por cima, render próprio em Python,
efeitos e música demais, pessoas fictícias no lugar do famoso) foi reprovado como "horrível". No lugar: **estrutura de um
short que já deu certo, cena por cena**, o personagem real a partir de uma foto, roteiro adaptado frase a frase, poucos efeitos.

## 2. Ferramentas
| Para | Onde |
|---|---|
| Coletar métricas + roteiros (com tempo) dos Shorts de um canal | `python referencias/canal.py <link do canal> --saida referencias/<canal>` (`--atualizar` se a coleta tiver mais de 14 dias) |
| Pré-selecionar moldes por termo e força | `python referencias/buscar.py "<regex em inglês ou pt>" --canal <canal> --dur 20-60 --top 30` e `--ver <id>` |
| Fotos do personagem | `python referencias/buscar_foto.py "<busca 1>; <busca 2>" --saida automatico/<proj>/fotos-<pessoa>/web` → `FOLHA.jpg` |
| Imagem com a foto anexada | `python chatgpt/chatgpt.py lote <arquivo.json> [--so COD --refazer]` |
| Narração e efeitos | `python elevenlabs/eleven.py narracao automatico/<proj> --voz media` / `efeitos automatico/<proj> <nomes>` |
| Como analisar, montar o template, renderizar | `automatico/guia/RECRIAR-SHORT.md` + `producao.md`, `escolher-short.md`, `efeitos-sonoros.md`, `fotos-da-pessoa.md` |
| Caso aprovado para copiar a estrutura | `automatico/caso-modelo/` (`LEIA-ME.md`, `ROTEIRO.md`, `template/`, `ferramentas/`) |

Leia o `RECRIAR-SHORT.md` e o `producao.md` antes da 1ª etapa. Eles vêm de um projeto em que a marca **era dona** do canal
de referência; onde dizem "Qoves", leia "canal de referência", e aplique a regra de direitos do §0.

**Canal de referência:** se a pessoa não indicou, pergunte **uma vez**, na primeira vez que usar o modo (é a única pergunta),
qual canal do nicho serve de molde, ou proponha 2-3 grandes do nicho e use o escolhido. Guarde em `marca.json > notas`.

## 3. Modo A: personagem escolhido
1. **Perfil** (3-5 itens): o que é marcante no rosto/estilo, por que falam dele agora, o público. Daí saem os termos de busca.
2. **Pré-seleção:** `buscar.py "<termos>"` + `buscar.py --top 40` (moldes genéricos fortes: "Por que X é tão...", "X vs Y",
   "Você prefere..."). Leia 8-12 roteiros: **continua verdadeiro e interessante com o personagem no lugar?**
3. **Escolha** com notas 0-5: encaixe ×3, prova (força no canal ≥ 70) ×2, tom (conclusão elogiosa/neutra) ×2,
   viabilidade das imagens ×1, duração ×1. Guarde 1 plano B. Tabela no `ROTEIRO.md`.
4. **Estudar o original:** copie `automatico/caso-modelo/` para `automatico/<pessoa>-<tema>/` (sem `variantes/exemplo`
   se não precisar). Baixe em 1080p (`yt-dlp -f "bv*[height<=1080]+ba/b"`), folha de quadros a cada 0,5 s, **tabela de
   cenas**: tempo | fala | tela | transição | animação do texto | cor | efeito. Anote rosto (tamanho/posição), legenda, trilha
   (silêncio absoluto nas pausas = sem trilha), efeitos e onde aparece a marca do canal.
5. **Roteiro pt-BR:** uma frase por frase do original, mesmo ritmo (o português sai 15-25% maior: enxugue; meta até +10% de
   duração). Gancho e fechamento citam o personagem. Não invente estudo nem número. CTA com o produto principal da marca
   (`marca.json > produtos`: `cta`, `promessas_permitidas`; o tema do molde tem que conversar com a `dor` do produto).
   `NARRACAO.txt` com números por extenso e a marca escrita normal (a pronúncia é automática). `POST.txt`: 1ª linha = pergunta
   que gera comentário + 5-8 hashtags.
6. **Narração:** `eleven.py testar` → `narracao`. Confira a transcrição: nome errado → corrija a grafia e `--refazer`.
   O vídeo só começa depois do áudio (os tempos saem da voz real).
7. **Foto → imagem:** `buscar_foto.py`; escolha 1-2 fotos (rosto grande, nítido, sem nada na frente; descarte fan art de rosto
   diferente). Lote do ChatGPT com a foto anexada: "recreate THIS exact person ... studio portrait ... 9:16, face in the upper
   two thirds, no text". Variações (com/sem barba etc.): anexe a imagem aprovada, "keep EVERYTHING identical, change ONLY x",
   e **exagere** a diferença. Confira lado a lado com a foto (é claramente ele?). Confira os traços citados no roteiro contra
   a imagem gerada antes da narração.
8. **Montagem** (`producao.md` parte 3): `template/index.html` reproduz cada cena da tabela; tempos em `comum/config.js` a partir
   de `palavras.json` (cena entra 0,05-0,1 s antes da palavra). `python ferramentas/fazer.py <v> fotos t1,t2,...` → compare cada
   still com o quadro do original. Render: `python ferramentas/fazer.py <v>` (mixa e roda o `verificar.py`). No mp4 final,
   `loudnorm=I=-14:TP=-1.0:LRA=9` (o pipeline entrega ~−16,6 LUFS).
9. **Conferência:** folha meu × original (mesmo ritmo e cara); personagem reconhecível; voz limpa; nenhuma marca do canal
   sobrando; fechamento com a marca ativa; começa na voz (0-0,3 s).
10. **Entrega:** `entregas/<AAAA-MM-DD>_<pessoa>-<tema>.mp4` + `POST.txt`; abrir o vídeo; resumo (molde + views, por quê, foto,
    decisões, o que ficou fraco).

## 4. Modo B: ideia própria para o Brasil
1. Dos dados do canal (`referencias/<canal>/RESUMO.md`): top por views, por comentários, em alta no último ano, duração × views →
   5-8 **moldes** que se repetem no topo.
2. Busca rápida do que está em alta no Brasil agora (BBB, novela, futebol, música, influenciadores, games, séries, TikTok BR).
3. Cruzar molde × assunto em 5 ideias (título, gancho 0-2 s, molde + views, por que funciona no Brasil, notas). Se pediu **só
   ideias**, entregue e pare. Se pediu o vídeo, escolha a melhor e siga o Modo A a partir do passo 3.

## 5. Lições técnicas (de vídeos já feitos)
- Personagem de jogo: retrato "foto de estúdio realista" com 2 capturas oficiais anexadas ficou muito parecido.
- Trailer widescreen tem faixas pretas embutidas: meça e recorte só a imagem.
- Clipes como sequência de JPG (30 fps) pré-carregados; o nº de quadros no template tem que bater com a pasta.
- Whisper erra nomes: corrija em `comum/audio/palavras.json` e grave `voz_eleven.sha1` (senão o `fazer.py` refaz a voz).
- yt-dlp com 403: `pip install -U yt-dlp`. Confira o espaço livre no C: antes do render (falha com < 1 GB).

## 6. Áudio limpo
- 4 a 8 efeitos num short de 30-45 s (≤ 1 a cada ~5 s): gancho, viradas com movimento (whoosh), revelação (riser + impacto, 1
  vez), CTA (pop). Frase sem mudança visual = sem efeito. Nunca efeito em cima de nome, número ou conclusão.
- Volumes: pop/clique/ding 0,10-0,15; whoosh 0,12-0,18; riser 0,10-0,15; impacto 0,25 só fora da fala.
- Música só se o original tiver, ~−24 dB abaixo da voz.

## 7. Registro
`ROTEIRO.md` do projeto (candidatos e notas, tabela de cenas, roteiro, fotos e prompts, decisões). Lição nova → uma linha no §5.
