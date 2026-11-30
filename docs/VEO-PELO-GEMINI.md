# Veo pelo Gemini web (sem ElevenLabs, sem API key) — achados do teste

> **Nota do kit:** esta receita foi escrita durante os vídeos reais que a validaram (pastas `ia1`…`ia6`, `cr01`…`cr10`,
> marcas como Faciality e Alma da Roça). Esses projetos **não vêm no kit**: os nomes mostram de onde veio cada regra.
> Onde se lê "o usuário", leia "quem pede o vídeo". Marca, site, logos e pronúncia vêm de `marcas/<marca>/marca.json`.

Teste feito em **2026-11-21** com a mesma biblioteca e as mesmas contas que geram as imagens (`gemini/gemini.py`,
`gemini-webapi` 2.1.1). Objetivo: saber se dá para animar as cenas dos vídeos pelo Veo do próprio site do Gemini,
quanto limite isso gasta, quantos vídeos cabem e quais modelos existem.

**Resultado: funciona.** Os dois vídeos de teste estão em `ia3/revisao/teste_veo_gemini/`
(`teste1_C45_frascos.mp4` e `teste2_C57_aperto_de_mao.mp4`). Script do teste: `gemini/video_teste.py`.

---

## Como foi feito
1. Abre a conta pelo `gemini.py` (mesmo login/cookies do perfil do Chrome; ver `gemini/LEIA-ME.md`).
2. Chat novo, **imagem da cena anexada** e o pedido:
   `Create a short video from this image (animate it, keep the same scene, the same characters and the 3D animated style): <movimento>. Vertical 9:16.`
3. A biblioteca espera a resposta "pendente" (o vídeo leva ~1 min), e o resultado vem em `out.videos[0]`;
   `await out.videos[0].save(path=..., filename=...)` baixa o `.mp4` e a miniatura `.jpg`.
4. Não precisa escolher modelo: o site aciona o Veo sozinho quando o pedido é de vídeo.

```
python gemini/video_teste.py ia3/imagens/C45.jpg PASTA_SAIDA SUA_CONTA_PRO "the man gently sets the third bottle down ..."
python gemini/video_teste.py --cota SUA_CONTA_PRO
```

## O que sai
| Item | Valor medido |
|---|---|
| Tempo por vídeo | ~78–80 s |
| Duração | **10 s** (fixa; não dá para pedir 4 s) |
| Resolução / fps | 720×1280 (9:16), 24 fps, H.264 |
| Áudio | **vem com som** gerado pelo Veo (AAC) — descartar na montagem, usamos a música |
| Fidelidade | começa na imagem enviada e mantém personagens, cenário e estilo 3D |
| Qualidade | nível Veo: no teste 2 (duas pessoas, aperto de mão) saiu natural, sem mãos estranhas — bem melhor que o Wan do Colab em interação |

## Quanto limite gasta (conta Pro SUA_CONTA_PRO)
O Gemini mede tudo em **créditos internos** (`usage_info`: `current_5h` e `weekly`), compartilhados entre chat, imagens e vídeos.

| Momento | Janela de 5 h | Semanal |
|---|---|---|
| Antes | 0% (≈2.410 créditos) | 8% |
| Depois do vídeo 1 (C45) | 20% (restam 1.930) | 9% (restam 44.078) |
| Depois do vídeo 2 (C57) | 39% (restam 1.464) | 10% (restam 43.612) |

- **Cada vídeo ≈ 466–480 créditos ≈ 20% da janela de 5 h ≈ 1% da semana** (o gasto foi igual nos dois).
- Para comparar: uma **imagem** custa ~8 créditos (95 imagens usaram ~32% da janela) → 1 vídeo ≈ 60 imagens.

## Quantos vídeos dá para gerar
| Conta | Por janela de 5 h | Por semana | Observação |
|---|---|---|---|
| **Pro** | **~5 vídeos** | **~100 vídeos** (se não gastar com imagens) | testado |
| Grátis | **0: não tem Veo** | — | testado no ia4 (21/11): o Gemini responde "upgrade your subscription" |

- Um vídeo como o ia3 (~70 cenas animadas): **~3 dias com 1 conta Pro** rodando sozinho (espera cada janela voltar);
  ~1 dia com 3 contas Pro.
- Quando o limite acaba, o site para de gerar (o log da biblioteca mostra "stopped generating ... daily usage limit");
  o rodízio de contas do `gemini.py` serviria igual ao das imagens.

## Em lote (ia4, 21/11/2026)
- `iaN/ferramentas/veo_lote.py` (copiar do `ia4/`): lê `veo.json` (imagem + prompt de cada clipe), Pro primeiro, espera a
  janela voltar (`--esperar`), mostra o limite antes de cada clipe, salva `saida/cenas/<ID>_t1.mp4`.
- Medido: **~456–471 créditos por clipe**, 65–76 s cada; 4 clipes por janela de 5 h da Pro (2.400 créditos).
- Com **538 créditos** a Pro **recusou** o 5º clipe ("limite"): o Veo exige folga acima do custo. O script só tenta com ≥ 600.
- As falas vêm no áudio do clipe (diálogo em português com boca sincronizada); a fala rápida é pedida no prompt. Cada clipe
  custa o mesmo, com fala curta ou longa: para economizar, junte falas do mesmo enquadramento num clipe.

## Modelos
- A conta lista só modelos de **chat**: `Auto` (gemini-auto), `Ajuda no dia a dia` (4 Hydrogen), `Análise mais profunda`
  (4 Neon), `Programação e tarefas complexas` (4 Carbon) — `python gemini/gemini.py modelos NOME`.
- O **Veo não aparece como modelo** e não dá para escolher a versão (rápida × qualidade) nem saber qual foi usada.
- Pelo site **só vai o 1º quadro**. Transformação com 1º **e** último quadro (ex.: C43/C44 do ia3) continua sendo pelo
  ElevenLabs (`<projeto>/ferramentas/eleven_video.py --inicio/--fim`).

## Comparação com os outros caminhos de vídeo
| | Veo pelo Gemini web | Veo pelo ElevenLabs | Colab (Wan 2.2) | Sora (OpenAI) |
|---|---|---|---|---|
| Custo extra | nenhum (assinatura Pro) | créditos do ElevenLabs (4 s ≈ 2.424) | unidades do Colab | US$ por segundo (API) |
| Quem roda | Claude, automático | Claude (só com pedido) | usuário | — (não testado) |
| Volume | ~5 a cada 5 h por conta Pro | alto | alto | alto pela API |
| 1º + último quadro | não | **sim** | não | só 1º, pelo que se sabe |
| Duração | 10 s fixos | 4, 6 ou 8 s | até ~7,5 s | 4/8/12 s |
| Qualidade | alta | alta | média (erra mãos, interação) | alta |

Sora: possível pela API paga (~US$ 0,10/s no Sora 2 padrão, preço a confirmar); pelo site/app é frágil, contra os termos e
os vídeos baixados vêm com marca d'água. Não compensa para nós hoje.

## Cuidados para usar no fluxo
- **10 s fixos × cenas de 1–6 s:** peça a ação **logo no começo** ("in the first 2 seconds ...") e use só o trecho certo
  (`_cortes` no `escolhas.json`); acelerar 10 s para 2 s fica rápido demais.
- Descartar o áudio do Veo (o `montar.py` já usa só a trilha).
- É um caminho de **rodar sozinho por horas/dias** (limite de ~5 por 5 h por conta). Para prazo curto, misture com Colab/ElevenLabs.
- Mesmas regras de prompt de cena do `docs/ACERTAR-DE-PRIMEIRA.md` (uma ação, o que não muda, "nobody else enters").
- Automatizar o site provavelmente vai contra os termos do Google (igual às imagens): manter pausas entre pedidos.

## Próximo passo (ainda não feito)
Um modo **`gemini.py video`** em lote: lê `cenas.json` (imagem + `movimento` de cada cena, `--so`), gera pelo site com o
rodízio de contas e o controle de limite que já existem para as imagens, salva em `saida/cenas/<ID>_t1.mp4` e cai direto
na montagem automática (o Colab vira opcional). Modelo híbrido sugerido: Veo do Gemini para as cenas difíceis/importantes,
Colab para as simples, ElevenLabs para transformações com 1º e último quadro.
