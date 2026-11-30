# ElevenLabs: narração e efeitos pela API

Ferramenta: `elevenlabs/eleven.py`, na raiz do repositório (fora dos projetos, para todos usarem a mesma chave, vozes e biblioteca de efeitos). Rode sempre da raiz.

## Configuração
- `.env` na raiz do kit: `ELEVENLABS_API_KEY=...`. Não vai para o git. Nunca escreva a chave em outro arquivo, no chat ou em log.
- `elevenlabs/config.json`:
  - `vozes.grave`, `vozes.media`, `vozes.feminina`: `voice_id` e `ajustes` (stability, similarity_boost, style, use_speaker_boost, speed). Voz da biblioteca pública que ainda não está na conta é adicionada sozinha pelo `testar`, `amostras` ou `narracao`;
  - `texto_amostra`: a frase das amostras de voz;
  - `modelo_voz`: `eleven_multilingual_v2` (bom em pt-BR);
  - `efeitos`: prompt e duração padrão de cada efeito da tabela de `efeitos-sonoros.md`.

## Comandos
| Comando | O que faz |
|---|---|
| `python elevenlabs/eleven.py testar` | confere a chave, mostra os créditos livres e o nome de cada voz |
| `python elevenlabs/eleven.py amostras` | gera `elevenlabs/amostras/<voz>.mp3` com o `texto_amostra` do config, para o usuário ouvir antes de escolher a voz (só refaz as que faltam ou mudaram; `--refazer` força) |
| `python elevenlabs/eleven.py narracao <projeto> --voz grave` | lê `<projeto>/NARRACAO.txt` e grava `<projeto>/comum/audio/voz_eleven.mp3` (+ `voz_eleven.json` com voz, ajustes e hash do texto) |
| `... narracao <projeto> --variante <v>` | grava em `variantes/<v>/audio/`, para uma variante com narração própria (ex. outro nome de pessoa) |
| `... narracao <projeto> --texto <arquivo>` | usa outro texto no lugar do `NARRACAO.txt` |
| `... narracao ... --refazer` | gera outro take mesmo com texto e voz iguais (o anterior fica em `voz_eleven_anterior.mp3`) |
| `python elevenlabs/eleven.py efeitos <projeto> whoosh pop riser` | gera em `sfx-biblioteca/` os que faltam e copia para `<projeto>/comum/audio/sfx/` |
| `... efeitos <projeto>` (sem nomes) | usa os nomes do `sfx` do `comum/config.js` e os do `EFEITOS.txt` |
| `... efeitos ... --refazer` | gera de novo, mesmo se já estiver na biblioteca |

Sem `--refazer`, a narração não é gerada de novo se o texto, a voz e os ajustes forem os mesmos: não gasta crédito à toa.

## Texto da narração
- Linhas que começam com `#` são ignoradas.
- Uma frase por parágrafo. A quebra de linha vira uma pausa curta na fala.
- Números por extenso e grafia fonética de nomes estrangeiros ("Dixon", "Kóves"). Siglas que devem ser soletradas, escreva soletradas.
- **Marca:** escreva o nome e o site da marca normalmente. O `eleven.py` aplica sozinho a pronúncia aprovada, definida em `marcas/<marca>/marca.json` > `pronuncia`. `python elevenlabs/eleven.py pronuncia` gera amostras de cada grafia (`pronuncia_testes`) em `elevenlabs/amostras/pronuncia/`.

## Efeitos
- A API gera no mínimo 0,5 s. Efeitos mais curtos (pop, clique) são gerados com 0,5 s e cortados na duração do config, com fade no fim.
- O arquivo sai pronto para o `mixar.py`: `.wav` mono, 16-bit, 44,1 kHz, sem silêncio no começo.
- Prompt próprio para um efeito do projeto: linha `nome | duração | prompt em inglês` no `<projeto>/EFEITOS.txt`. Ele tem prioridade sobre o padrão do config.
- Efeito que o original já tem (ex. `tique_a`, extraído do short) fica em `comum/audio/sfx/` e não precisa de prompt.
- Gerou e ficou ruim? Ajuste o prompt no `EFEITOS.txt` e rode com `--refazer` só aquele nome.

## Erros comuns
- "falta a API key" ou "sem voice_id": falta preencher `.env` ou `config.json`. Avise o usuário e use o modo manual (SKILL.md).
- 401: chave errada ou sem permissão de Text to Speech / Sound Effects / leitura de usuário e vozes.
- Sem créditos (402 ou "quota"): avise o usuário com os créditos que o `testar` mostrou.

## Final com o site
O site sai certo direto da narração: escreva o site no `NARRACAO.txt` e o `eleven.py` aplica a regra do site do
`marca.json > pronuncia` (ex.: "Marca ponto com ponto bêérri"; "bê erre" e "BR" já foram reprovados de ouvido). A legenda
junta o site falado de volta numa palavra só (`gerar_legendas.py`, lendo `marca.json > site`). Use `eleven_multilingual_v2`
(o v3 acertou pronúncias difíceis, mas o áudio foi achado pior).
