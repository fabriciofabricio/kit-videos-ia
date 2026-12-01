# Kit de vídeos com IA — instruções para o Claude

Anúncios e shorts verticais com IA para **qualquer marca**: imagens pelo ChatGPT/Gemini (conta, no navegador), vozes e
efeitos no ElevenLabs (API), animação open source no Colab (Wan 2.2, LTX-2.5, InfiniteTalk) ou no Flow, montagem em FFmpeg.
Responda em **português do Brasil**, em linguagem simples: quem usa pode não ser programador.

## Em toda sessão
1. Primeiro comando: **`python proximo.py`** (diz o modo ativo, o que falta configurar, os vídeos em andamento e o próximo
   passo). Não leia guias nem `marca.json` só para se situar: o script já resume.
2. Siga o **modo** que ele mostra (detalhes: `python kit/modo.py`, que imprime as regras completas do modo ativo):
   - **guiado** (explica cada etapa e espera o ok) · **pede** (para só nas decisões) · **automatico** (vai até o fim);
   - **economia ligada** (plano Pro): leitura por trecho, não abrir imagens, sem subagentes, `/clear` + `/continuar` entre
     etapas e **modelo por etapa** (Sonnet na maioria, Opus no texto criativo; o `estado.py ver` diz qual).
   Trocar: skill **`/modo`**. Cada vídeo guarda o seu modo no `ESTADO.md`.
3. Falta `.env` ou chave → **`/configurar`**. Sem marca → **`/nova-marca`**. Pedido de vídeo → **`/novo-video`** (galeria de
   formatos). Formato que não existe → **`/novo-formato`**. Retomar ou "e agora?" → **`/continuar`**.
4. Cada vídeo tem `ESTADO.md` (etapas + decisões). `python kit/estado.py ver <pasta>` diz a próxima etapa e **as linhas da
   receita** a ler; no fim de cada etapa: `python kit/estado.py feita <pasta> <N> "<resumo>"`.

## Mapa
`kit/` (config da marca e chaves, modo, estado) · `marcas/<slug>/marca.json` (marca e briefing dos produtos) ·
`gemini/`, `chatgpt/`, `flow/` (geração pela conta; `LEIA-ME.md` em cada um) · `elevenlabs/` · `modelos/video-ia/`
(kits por formato; `novo_projeto.py` cria `iaN/` na raiz) · `dialogo/` (Conspira, vozes por fala) · `lote/` · `automatico/` ·
`referencias/` (canais, landing pages, fotos) · `docs/` (receitas `PROCESSO-*.md`, `ACERTAR-DE-PRIMEIRA.md`, `MODOS.md`).
Projetos ficam **na raiz** (`ia1/`, `cr01/`...): os scripts de cada projeto acham a raiz por `Path(__file__).parents[2]`.

## Regras que não mudam (em qualquer modo)
- **Segredos:** nunca leia, mostre ou peça no chat o `.env`, `contas.json`, cookies ou perfis do Chrome. Conta nova =
  `conta login NOME` (a pessoa entra sozinha na janela). Nunca feche à força um Chrome de perfil.
- **GPU:** sempre o Colab primeiro. O RunPod (GPU por hora) só entra quando o Colab não tem GPU: `colab_rodar.sh` no modo `auto`
  faz isso sozinho se houver `RUNPOD_API_KEY` no `.env`, e mostra o custo no fim (`gpu/LEIA-ME.md`).
- **Gasto:** créditos pagos (Flow, Suno download, Colab além do combinado) só com ok (no automático: dentro do teto
  combinado). Relate o gasto real depois. Motor de cada rodada: `docs/ACERTAR-DE-PRIMEIRA.md` §0.
- **Fichas antes das cenas** (no automático, o Claude aprova comparando com o pedido).
- **Marca:** nada fixo no código; tudo do `marca.json` via `kit/config.py`. Só `promessas_permitidas` (página lida há ≤ 14
  dias). Roteiro parte de `kit.config.produto()`.
- **Telas do app/site:** nunca pela IA de imagem. Tela verde #00FF00 + conteúdo por código (`tela_app.py` é um exemplo:
  reescreva a partir de `marcas/<slug>/prints/`).
- **Comandos longos** em segundo plano. Git Bash para os `.sh` (`export MSYS_NO_PATHCONV=1` antes do Colab).
- **Lição nova** → receita do formato ou `docs/ACERTAR-DE-PRIMEIRA.md`; preferência da marca → `marca.json > notas`.
- Pessoa real em anúncio pago precisa de autorização; personagem de terceiros = fan art sem logos; não disfarce prompt para
  driblar filtro.

As receitas citam os vídeos que as validaram (ia1…ia6, cr01…, marca Faciality): esses projetos **não vêm no kit**; os JSONs
de modelo trazem o exemplo deles, para trocar pelo roteiro novo. Onde a receita diz "o usuário", leia "quem pede o vídeo".
