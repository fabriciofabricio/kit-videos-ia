---
name: video-conspira
description: Formato Conspira: 3 personagens de desenho conversando sobre o produto (pack próprio ou South Park), ganchos virais e parkour de fundo, render no Remotion. Use em "formato Conspira", "South Park falando do produto", "personagens de desenho conversando" ou "/video-conspira".
---

# Formato Conspira (personagens de desenho + ganchos + parkour)

> **Modo e estado:** `python kit/estado.py ver <pasta>` mostra o modo do vídeo, a etapa e as linhas da receita dela.
> Economia ligada: leia só esse trecho (a lista abaixo já é o resumo da receita); desligada: a receita inteira antes.
> Fim de etapa: `python kit/estado.py feita <pasta> <N> "<resumo>"`. Guiado: explique cada etapa e espere o ok;
> pede: pare só nas decisões; automático: siga até o fim dentro do teto de gasto.

**Receita completa:** `docs/PROCESSO-VIDEO-DIALOGO.md` (por que funciona, arco da copy em 8 passos, pipeline, riscos).
Exemplo que validou, com todos os arquivos: `dialogo/exemplo-v1/` (94 s, pack South Park).

## 0. Antes de tudo: elenco e direitos (uma pergunta)
Pergunte qual elenco usar e mostre o risco em 1 linha cada:
- **Pack próprio da marca** (recomendado para anúncio de empresa): mesmos 3 papéis com personagens criados para a marca, que
  viram ativo dela. Modelo de como gerar: `dialogo/elenco/faciality/` (`lote-fichas.json`) → fichas no ChatGPT/Gemini →
  6 emoções × boca fechada/aberta → `recortar_pack.py`.
- **South Park / Rick and Morty** (`dialogo/elenco/south-park/`, `dialogo/elenco/series/`): foram usados em vídeo **pessoal e
  orgânico** no projeto de origem. Personagens são propriedade de terceiros: em anúncio pago a plataforma pode reprovar e a marca
  fica exposta. Uso por conta e risco de quem pede. As vozes do Cartman/Kyle eram clones da conta de origem (`COLE_O_SEU_CLONE`
  no pack): use Voice Design "no estilo" em vez de clonar dublador. Family Guy é recusado pelos dois motores de imagem.
- Ganchos virais e parkour de Minecraft do banco também são de terceiros: para anúncio pago, troque por banco livre/gravação própria/clipe gerado no Colab.

## 1. Pré-requisitos
- Bancos presentes (`python doutor.py` → linhas "Conspira": ganchos, fundos, poses). Faltando: `python dialogo/ferramentas/bancos.py baixar` (release do GitHub) ou `extrair <zip>`.
- Remotion: `cd dialogo/app && npm install` (uma vez). Node.js instalado.
- Marca ativa com logo e o produto do vídeo (`marca.json > produtos`), lido há ≤ 14 dias.

## 2. Por vídeo
1. **Projeto:** `dialogo/<projeto>/` (nome curto). Copie a marca: `marcas/<slug>/` → `dialogo/<projeto>/marca/` (sem `prints`).
2. **Roteiro** (`dialogo/<projeto>/roteiro.json`, formato do `exemplo-v1`): arco da seção 2 da receita, ~220 palavras/min.
   - 1ª frase = ordem direta ao espectador, começa no 0,0 s; o cético entra no 6º segundo; a marca só nos últimos ~15%.
   - Objeções, mecanismo e provas saem do bloco do produto (`objecoes_e_respostas`, `como_funciona`, `provas`,
     `frases_da_pagina`); só `promessas_permitidas`. `cta` = palavra para comentar (ex. "Comenta <MARCA>").
   - Cada fala: `papel`, `pose` (emoção), `texto`, e opcionalmente `gancho` (arquivo do banco) ou cartela.
3. **Ganchos:** escolha no `dialogo/ganchos/indice.json` pelos `gatilhos` que batem com as palavras das 2-3 primeiras falas
   (a palavra dispara o vídeo: "corre" → corrida). Faltou? `python dialogo/ferramentas/ganchos.py buscar "<busca em inglês>"`
   → `previa <ids>` (olhe a folha) → `baixar <id> <ini> <fim> <categoria/nome> --gatilhos "..."`. Referência masculina =
   ícone masculino, antes/depois real, academia; nada de passarela/dança (reprovado). Cartela de resultado mostra só o depois.
4. **Vozes:** `python dialogo/ferramentas/vozes.py dialogo/<projeto> --pausa 0.2 --ritmo 1.2` (tempo de cada letra, falas
   niveladas em −16 LUFS, rabo cortado, pronúncia da marca automática).
5. **Montar:** `python dialogo/ferramentas/montar.py dialogo/<projeto> [--fundo parkour-shaders-4k-ceu.mp4 --fundo-ini 40]`
   (da raiz do kit) → `render/public` + `render/props.json` (logo, nome e site da marca entram sozinhos).
6. **Quadros de teste:** `cd dialogo/app && node scripts/render-dialogo.mjs ../<projeto>/render ../<projeto>/entrega/teste --stills 30,400,<cartela>`
   → pergunte se a pessoa quer olhar ou se você analisa.
7. **Render:** `node scripts/render-dialogo.mjs ../<projeto>/render ../<projeto>/entrega/bruto.mp4` → loudnorm −14 LUFS
   (`ffmpeg -i bruto.mp4 -af loudnorm=I=-14:TP=-1.0:LRA=9 -c:v copy final.mp4`) → `POST.txt` → apague `C:\remotion-tmp`.

## 3. Variações baratas
O mesmo diálogo com 3-5 trincas de gancho diferentes = 3-5 criativos sem gerar nada novo (só trocar `gancho` e re-renderizar).

## 4. Armadilhas conhecidas
- Randy "desconfiado" sai com o rosto vermelho: evite essa pose.
- O filtro do ChatGPT recusa parte das edições "só a boca" de personagens de série: rode de novo os que faltarem (Gemini aceita
  South Park e Rick and Morty).
- Clipes no Remotion precisam ser re-codificados sem quadros B (o `montar.py` já faz).
- Rode o `montar.py` da raiz do kit (de dentro de `render/public` ele não consegue apagar a pasta).
