---
name: nova-marca
description: Cadastra uma marca nova (ou atualiza uma existente) no kit — cria marcas/<slug>/ com marca.json, logos em PNG transparente (normal, branco e escuro), promessas permitidas lidas do site no dia, cores, cartela final e a regra de pronúncia do nome testada de ouvido no ElevenLabs; deixa a marca ativa no .env. Use quando a pessoa disser "nova marca", "cadastrar minha empresa", "trocar de marca", "atualizar o site da marca", "o nome está sendo falado errado" ou "/nova-marca".
---

# Nova marca

Tudo que é da marca mora em `marcas/<slug>/`. Os scripts leem daqui pelo `kit/config.py`; nada de marca fica no código.

## 1. Perguntas (uma chamada do AskUserQuestion + texto livre)
Peça em texto: **nome**, **site**, **@ do Instagram/TikTok**, o que o produto faz em uma frase, o público, e se há oferta
(preço, cupom, garantia). Na mesma chamada do AskUserQuestion:
- Tom da marca: amigo zoeiro / especialista calmo / empolgado de TikTok / outro.
- O produto tem app ou site que deve aparecer na tela do celular nos vídeos? (sim → vou pedir prints)
- Tem personagem/mascote recorrente com voz própria?

## 2. Criar a pasta
`slug` = nome em minúsculas, sem acento, com hífens. Copie `marcas/_modelo/` para `marcas/<slug>/` e preencha o `marca.json`
com as respostas. Ponha `MARCA=<slug>` no `.env` (edite só essa linha).

## 3. Logo
Peça o logo em **PNG com fundo transparente** e que ela o coloque em `marcas/<slug>/` (passe o caminho absoluto).
Gere com Pillow:
- `logo-escuro.png`: o próprio logo recortado rente (bbox do alfa), com as cores originais;
- `logo-branco.png`: a mesma forma toda em branco (RGB = 255, alfa preservado).
Se só houver logo com fundo branco: recorte com `rembg` e **avise** que a borda fica melhor com o PNG transparente original.
Leia as cores dominantes do logo para `cores` (confirme com ela).

## 4. Ler o site NO DIA
Abra o site (busca/fetch) e anote em `promessas_permitidas` **só** o que está escrito lá: números, garantias, prova social,
"sem cirurgia" etc. Grave `site_lido_em` com a data de hoje. O que for duvidoso (preço estranho, número antigo, promessa
médica) vai para `promessas_proibidas`. Mostre a lista e peça confirmação. *Lição:* um número antigo já passou de um vídeo
para outro depois que o site mudou.

## 5. Pronúncia (se o nome é estrangeiro, inventado ou tem sigla)
1. Proponha 3-5 grafias faladas em `pronuncia_testes` (ex.: "Faciáliti", "Fa-ci-á-li-ti") e a frase de teste.
2. `python elevenlabs/eleven.py pronuncia --voz media` → mande os links dos mp3 para ela ouvir.
3. A escolhida vira a regra em `pronuncia` (regex → grafia falada). Faça uma regra própria para o **site** falado (ex.:
   `marca\.com\.br` → "Marca ponto com ponto bêérri"; "bê erre" e "BR" já foram reprovados em outro projeto).
4. Se a legenda precisar reconhecer a grafia falada de volta, ponha `legenda_rx` (regex que casa as variações faladas).
Nome em português comum: deixe `pronuncia` vazio.

## 6. Cartela e telas
- Preencha `cartela` com textos curtos e verdadeiros (título, benefício em 2 linhas, prova social, botão).
- Se tem app/site: peça prints em `marcas/<slug>/prints/`. Na hora do primeiro vídeo com celular, reescreva o
  `ferramentas/tela_app.py` do projeto copiando a identidade real (cores, fonte, textos); o do kit é o exemplo de um app de
  análise facial.
- Vozes fixas de personagens recorrentes vão em `vozes_fixas` (escolhidas por amostras).

## 7. Conferir
`python doutor.py` → a seção "Marca ativa" tem que estar ✅. Resuma o que foi salvo em 3-4 linhas.
