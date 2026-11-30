---
name: novo-video
description: Ponto de partida de qualquer vídeo novo — confere se o kit está configurado e a marca ativa, ajuda a escolher o formato (narração, recriação, cantado, PS2, realista, lote de criativos ou automático), faz as perguntas iniciais numa rodada só e passa para a skill do formato. Use quando a pessoa pedir "fazer um vídeo", "criar um anúncio", "um criativo para a marca", "recriar este vídeo", "/novo-video", ou mandar um vídeo de referência.
---

# Novo vídeo

## 1. Pré-requisitos (sem perguntar nada ainda)
- `python doutor.py` em silêncio. Se houver ❌: diga o que falta em 2 linhas e ofereça `/configurar`.
- Marca ativa: leia `marcas/<MARCA>/marca.json` (nome, tom, notas) e `PRODUTOS.md`. Sem marca → `/nova-marca`.
- **Produto do vídeo:** se a marca tem mais de um em `produtos`, pergunte qual (na mesma rodada das perguntas iniciais;
  o `produto_principal` vem como 1ª opção). Sem nenhum produto cadastrado → peça o link da landing page e rode o passo 3-4
  da `/nova-marca` antes de seguir.
- Produto com `lido_em` de mais de 14 dias: releia (`python referencias/ler_pagina.py <urls> --saida marcas/<slug>/produtos/<id>`),
  atualize o bloco e **avise o que mudou** (preço, promessa, números) antes do roteiro.
- O roteiro sai do bloco do produto: gancho a partir de `dor`/`frases_da_pagina`, virada com `como_funciona`, prova com
  `provas` (exatamente como escritas), CTA e cartela com `oferta`/`cta`/`promessas_permitidas`. Nada de `promessas_proibidas`.
  As `ideias_de_video` do produto são bons pontos de partida para sugerir o ângulo.
- Leia `docs/ACERTAR-DE-PRIMEIRA.md` e `docs/REGRAS-DE-TRABALHO.md`.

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
- **motor** desta rodada (imagens: ChatGPT ou Gemini; vídeo: Colab, Flow ou Veo pelo Gemini) com o limite de cada conta
  (`docs/ACERTAR-DE-PRIMEIRA.md` §0);
- modo de trabalho: **passo a passo** (para nas fichas e nas folhas, padrão) ou **autonomia total** (vai até o fim, analisa
  as próprias imagens e refaz o que sair ruim). Se for autonomia total, pergunte também o teto de gasto (créditos do Flow,
  ElevenLabs, unidades do Colab).

## 4. Criar o projeto e seguir
Nome da pasta: próximo `iaN` livre na raiz (ou o nome que a pessoa quiser, sem espaços).
`python modelos/video-ia/novo_projeto.py iaN "Título" --formato <formato> --produto <id>` (o lote e o automático têm caminhos próprios:
veja a skill). Depois, carregue a skill do formato e siga a receita dela.

## 5. Ao terminar qualquer vídeo
- Entregue o caminho do `render/final.mp4` e abra o vídeo (`cmd //c start "" "<caminho>"`).
- Relate o gasto real da rodada (contas antes/depois).
- Registre lições novas na receita do formato e preferências da marca em `marca.json > notas`.
