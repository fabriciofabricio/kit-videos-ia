# Melhor modelo open source por cena (Colab) — criado em 25/11/2026

> **Nota do kit:** esta receita foi escrita durante os vídeos reais que a validaram (pastas `ia1`…`ia6`, `cr01`…`cr10`,
> marcas como Faciality e Alma da Roça). Esses projetos **não vêm no kit**: os nomes mostram de onde veio cada regra.
> Onde se lê "o usuário", leia "quem pede o vídeo". Marca, site, logos e pronúncia vêm de `marcas/<marca>/marca.json`.

**Regra:** antes de gerar o Colab de qualquer vídeo, o Claude analisa **cena por cena** qual modelo open source
anima melhor aquela cena e grava a escolha no `cenas.json`. O Colab gera cada cena no modelo dela.
O `empacotar.py` **se recusa** a gerar o Colab se alguma cena i2v estiver sem modelo.

## Os modelos do kit (todos rodam no ComfyUI do mesmo notebook)

| `modelo` | O que é | Ponto forte | Ponto fraco | Saída |
|---|---|---|---|---|
| `wan22` | Wan 2.2 I2V 14B fp8 + LoRA lightx2v **4 passos** (Apache 2.0) | Rápido e barato (~1-2 min/clipe na A100), validado no ia1-ia5, ótimo no estilo 3D/cartoon | Erra física fina (líquido, vapor, objetos que caem/entram); perde qualidade depois de ~5 s | 480x864, 16 fps, até 121 quadros |
| `wan22` + `"ultimo"` | Wan 2.2 **primeiro + último quadro** | Transição contínua entre dois planos (validado no ia5) | — | idem |
| `wan22_hq` | Wan 2.2 I2V 14B **completo**: 20 passos, CFG 3.5, shift 8 (template oficial do ComfyUI) | Física e detalhe: líquidos, espuma, vapor, tecido, mãos, objeto escorregando/caindo | ~10x mais lento (~8-15 min/clipe, **estimativa**); por isso gera **1 take** (`--takes-hq`) | 480x864, 16 fps |
| `ltx25` | **LTX-2.5** 22B destilado int8 (Lightricks, ago/2026), duas etapas + upscaler latente | **Clipe longo (até 20 s)**, **áudio nativo** junto com o vídeo, várias tomadas num clipe, câmera e realismo | **Lip-sync validado no ia6** (modo A2V: voz pronta do ElevenLabs, `falas` com `"motor": "ltx"`; ver `docs/PROCESSO-VIDEO-REALISTA-DIALOGO.md`). Vícios: falante errado com vários rostos e rosto virando para a câmera (tratados com prompt + takes). Repositório "gated" (precisa de token); licença grátis só abaixo de US$ 10 mi/ano de faturamento | 576x1024, 24 fps, com áudio |
| (InfiniteTalk) | Wan 2.1 + InfiniteTalk | Lip-sync do apresentador/falas | — | comandos `doutor`/`falas` |

Ficaram de fora, de propósito: **Wan 2.5/2.6/2.7** (não têm pesos abertos; só API), **MiniMax H3** (33B, só 768p
aberto, licença restrita e pesado demais para o Colab), **HunyuanVideo 1.5** (não ganha do Wan 2.2/LTX-2.5 em nada que usamos).
Reavaliar quando sair modelo novo com pesos abertos.

## Como o Claude decide (ordem de prioridade)

`ferramentas/escolher_modelo.py` aplica estas regras ao `movimento`, à duração e aos campos da cena, e o Claude **confere a
tabela** com o roteiro na cabeça. A regra é um ponto de partida, não a palavra final.

1. Tem `"ultimo"` → **`wan22`** (1º + último quadro).
2. Tem `"som"` (som ambiente que a cena precisa: `"som": "rain on the window, distant thunder"`) → **`ltx25`**.
3. O movimento pede mais de uma tomada ("cut to", "shot 1 / shot 2") → **`ltx25`**.
4. Dura **mais de 7 s** (passa dos 121 quadros do Wan) → **`ltx25`**.
5. Tem física fina (pour, splash, drop of, foam, steam, smoke, melts, flows down, water falls, falls in slow motion,
   slides off, cloth, hair blows, hands apply/rub…) → **`wan22_hq`**.
6. Câmera elaborada (orbit, dolly, tracking, drone, FPV…) **em estilo realista** → **`ltx25`**.
7. Realismo fotográfico/UGC com mais de 5 s → **`ltx25`**.
8. O resto (personagem que vira, sorri, aponta; push-in; até ~5 s) → **`wan22`**.

> **Projeto fotorrealista com lip-sync no LTX (ia6/ia6e3): as cenas de ação/cobertura SEM fala também vão no LTX-2.5, pelo
> modo A2V com SILÊNCIO** (plano `tipo: "acao"`, `motor: "ltx"`, `movimento` + `camera`; `empacotar.py` gera o áudio mudo).
> Validado no ia6e3 (26/11): 10 coberturas fotorrealistas com física (água espirrando, café com vapor, laser, faixa sendo
> amarrada, gente andando/abraçando, travelling e tilt) saíram boas em 2 takes, ~25 s/clipe na A100, 704×1280 — mesmo
> visual dos planos de fala e um modelo só no Colab. O caminho `cenas` + `ltx25` (I2V com áudio nativo) continua sem teste.

O que o Claude confere à mão (a regra não enxerga):
- **Falso positivo de física:** "his shoulders drop", "soap bar" (produto), "fire" no sentido de "despedir". Troque para `wan22`.
- **Física escondida:** "the cream spreads", "glitter swirls", "the box opens and the bottle pops out". Suba para `wan22_hq`.
- **Cena-chave** (gancho, transformação, final) com movimento difícil: vale `wan22_hq` mesmo curta.
- **Estilo do vídeo:** em 3D/cartoon (ia1-ia4) o Wan é o mais testado; o LTX-2.5 brilha mais no realista.
- **Custo:** se o lote passar de ~90 min de A100 (o script avisa), corte HQ/LTX onde o ganho for pequeno.
- Para travar uma escolha manual: `"modelo": "wan22_hq", "modelo_motivo": "...", "modelo_fixo": true` na cena.

## Fluxo

```
cd iaN
python ferramentas/escolher_modelo.py      # tabela + estimativa; grava "modelo" e "modelo_motivo" em cada cena
# Claude revisa a tabela, corrige com modelo_fixo e mostra ao usuário o resumo (modelos + unidades estimadas)
python ferramentas/empacotar.py            # recusa se faltar modelo; o notebook já sai com as células certas
```
No Colab: `setup` baixa **só** os modelos que o `cenas.json` pede (LTX-2.5 = ~38 GB a mais). `checar` confere os workflows
contra os nós do ComfyUI sem gastar GPU. `cenas` gera cada cena no seu modelo e registra o que rodou de verdade (modelo,
quadros, seed, tempo) em `saida/cenas/modelos_usados.txt`. **Use esse arquivo para trocar as estimativas de tempo do
`escolher_modelo.py` (MIN_CLIPE) pelos tempos medidos.**

## Redes de segurança (o lote nunca para por causa do LTX)
- Sem `HF_TOKEN`, download negado, nó do LTX diferente do esperado ou falha na geração: **a cena cai para o `wan22`**,
  com `AVISO` no log e o detalhe técnico em `saida/avisos.txt`.
- Os nós do LTX-2.5 são novos: antes de gerar, o pipeline lê os nós instalados (`/object_info`) e religa entradas com nome
  diferente pelo tipo; se faltar algo obrigatório, avisa e usa o Wan (sem gastar GPU com um workflow quebrado).
- Refação (`empacotar.py --so C05`): mantém o modelo da cena; dá para forçar outro com `cenas --so C05 --modelo wan22_hq --refazer`.

## LTX-2.5: liberar uma vez (usuário)
1. Entrar em huggingface.co/Lightricks/LTX-2.5 com a conta do Hugging Face e **aceitar a licença**.
2. Criar um token de leitura em huggingface.co/settings/tokens.
3. Colab pelo navegador: salvar como **segredo `HF_TOKEN`** (ícone de chave) e liberar para o notebook.
   Colab pela CLI (`colab_rodar.sh`): pôr `HF_TOKEN=...` no `.env (raiz do kit)` (fica fora do git).

## Primeira vez com o LTX-2.5 (validar antes de confiar)
> **26/11/2026 — validado no ia6 para LIP-SYNC (A2V)**: ~30-60 s/clipe na A100, ~60-120 s na L4, 704×1280. As cenas de AÇÃO
> (`cenas` com `ltx25`, sem voz) continuam não testadas: siga o roteiro abaixo nelas.
Ainda não rodou num vídeo nosso. No 1º vídeo com cenas `ltx25`: rode `checar` logo depois do `setup`, gere só 1 cena
(`cenas --so C09 --takes 1`), compare com o Wan e registre aqui o tempo real, o uso de memória (A100 40 GB) e a qualidade.
Se não couber na A100 40 GB, use a A100 80 GB/H100 quando houver, ou mantenha `wan22`/`wan22_hq`.
