---
name: novo-video
description: Começa qualquer vídeo novo — confere o kit e a marca, abre a galeria de formatos, faz as perguntas iniciais numa rodada (incluindo o modo guiado/pede/automático) e passa para a skill do formato. Use em "fazer um vídeo", "criar um anúncio", "recriar este vídeo", "/novo-video" ou quando mandarem um vídeo de referência.
---

# Novo vídeo

## 1. Pré-requisitos (sem perguntar nada ainda)
- `python proximo.py` (se ainda não rodou nesta sessão). Se houver ❌: diga o que falta em 2 linhas e ofereça `/configurar`.
  Sem marca → `/nova-marca`. Guarde o **modo** que ele mostra: ele decide quanto você pergunta e quanto lê.
- Marca ativa: do `marca.json` leia só `nome`, `tom`, `notas` e o bloco do produto do vídeo (economia ligada: Grep, não o
  arquivo todo; `PRODUTOS.md` só se a pessoa pedir para conferir).
- **Produto do vídeo:** se a marca tem mais de um em `produtos`, pergunte qual (na mesma rodada das perguntas iniciais;
  o `produto_principal` vem como 1ª opção). Sem nenhum produto cadastrado → peça o link da landing page e rode o passo 3-4
  da `/nova-marca` antes de seguir.
- Produto com `lido_em` de mais de 14 dias: releia (`python referencias/ler_pagina.py <urls> --saida marcas/<slug>/produtos/<id>`),
  atualize o bloco e **avise o que mudou** (preço, promessa, números) antes do roteiro.
- O roteiro sai do bloco do produto: gancho a partir de `dor`/`frases_da_pagina`, virada com `como_funciona`, prova com
  `provas` (exatamente como escritas), CTA e cartela com `oferta`/`cta`/`promessas_permitidas`. Nada de `promessas_proibidas`.
  As `ideias_de_video` do produto são bons pontos de partida para sugerir o ângulo.
- Economia desligada: leia `docs/ACERTAR-DE-PRIMEIRA.md` e `docs/REGRAS-DE-TRABALHO.md`. Economia ligada: só o §0 do
  `ACERTAR-DE-PRIMEIRA.md` agora; o resto por trecho, na etapa em que ele vale (`kit/estado.py ver` aponta).

## 2. Escolher o formato
Se a pessoa já disse o formato ou mandou uma referência que deixa claro, pule para o §3.

Senão, **mostre a galeria primeiro**: `python galeria/gerar_galeria.py --abrir` (abre no navegador uma página com o vídeo de
exemplo de cada formato e dos 10 estilos do lote, custo, tempo e o que a pessoa faz). Diga em 2 linhas: "abri a galeria;
assista aos exemplos e clique em *Quero este formato* (copia o comando) ou em *Criar um formato do zero*; cole aqui".
Se ela preferir escolher por aqui, use AskUserQuestion com a tabela abaixo.
Nenhum serve, ou a referência não se parece com nenhum → `/novo-formato`.

| Formato | Quando usar | Skill |
|---|---|---|
| Narração + apresentador | explicar produto com história, narrador e mascote em 3D | `/video-narracao` |
| Recriação só com música | refazer um vídeo de referência curto, trocando personagem, cenário e marca | `/video-recriacao` |
| História cantada | o personagem canta a própria história (Suno), clima de clipe | `/video-cantado` |
| Diálogo PS2 | comédia/esquete com personagens estilo videogame antigo, lip-sync | `/video-ps2` |
| Diálogo fotorrealista | pessoas "reais" conversando (novela, podcast, rua), lip-sync open source | `/video-realista` |
| Conspira | 3 personagens de desenho (pack próprio ou South Park) conversando sobre ganchos virais e parkour | `/video-conspira` |
| Lote de criativos | vários vídeos de estilos diferentes de uma vez, para testar no mercado | `/lote-criativos` |
| Automático | personagem famoso ou ideia, copiando a estrutura de um short que já performou | `/video-automatico` |
| Formato novo | ideia ou referência que nenhum formato acima cobre (vira receita + card na galeria) | `/novo-formato` |

Ajude a decidir com 1 linha por opção e recomende uma (ex.: "para testar anúncio pago: realista; para orgânico de nicho: automático").

## 3. Perguntas iniciais (uma rodada só, junto da escolha do formato quando der)
O que a skill do formato vai precisar logo de cara:
- protagonista (idade, gênero, aparência) e **como deve ser o "depois"** (simpático e bonito, não sério/imponente);
- duração-alvo e estilo visual (3D Pixar × fotorrealista × PS2);
- se há referência: o que manter igual e o que muda;
- qual produto (se houver mais de um) e o ângulo (das `ideias_de_video` dele);
- **motor** desta rodada (imagens: ChatGPT ou Gemini; vídeo: Colab ou Flow) com o limite de cada conta
  (`docs/ACERTAR-DE-PRIMEIRA.md` §0);
- **modo deste vídeo**, com o padrão do kit como 1ª opção: **guiado** (explico cada etapa e espero o ok), **pede** (paro nas
  fichas, folhas, motor e gastos) ou **automático** (vou até o fim, analiso as folhas e refaço o que sair ruim). Se for
  automático, pergunte também o **teto de gasto** (créditos do Flow, ElevenLabs, unidades do Colab) e os motores padrão,
  porque depois não pergunto mais.
- No modo **guiado**, antes das perguntas mostre em 4-6 linhas o caminho do formato escolhido (as etapas, quem faz cada uma,
  tempo total e gasto típico) para a pessoa saber o que vem.

## 4. Criar o projeto e seguir
Nome da pasta: próximo `iaN` livre na raiz (ou o nome que a pessoa quiser, sem espaços).
`python modelos/video-ia/novo_projeto.py iaN "Título" --formato <formato> --produto <id> --modo <modo>` (cria também o
`ESTADO.md` com as etapas). Lote, automático e Conspira têm pastas próprias (veja a skill): crie o estado com
`python kit/estado.py criar <pasta> --formato lote|automatico|conspira --modo <modo>`. Grave as respostas da rodada inicial
com `python kit/estado.py nota <pasta> "..."` (protagonista, duração, motor, teto). Depois, carregue a skill do formato e
siga: `python kit/estado.py ver <pasta>` diz a etapa e o trecho da receita.

## 5. Ao terminar qualquer vídeo
- Entregue o caminho do `render/final.mp4` e abra o vídeo (`cmd //c start "" "<caminho>"`).
- Relate o gasto real da rodada (contas antes/depois).
- Registre lições novas na receita do formato e preferências da marca em `marca.json > notas`.
