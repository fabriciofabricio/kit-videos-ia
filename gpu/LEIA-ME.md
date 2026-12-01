# Sem GPU no Colab? RunPod como reserva

**Regra: o Colab vem sempre primeiro.** Quando o Google não tem GPU livre (o Colab responde "Service Unavailable"),
o mesmo lote roda numa GPU alugada por hora no [RunPod](https://www.runpod.io). Os comandos, o zip e os modelos são os mesmos,
e o resultado também: o código que roda na GPU é o mesmo `colab/ia1_pipeline.py`.

```
bash ferramentas/colab_rodar.sh "cenas --takes 2" "falas"                   # padrão (auto): Colab; sem GPU lá => RunPod
bash ferramentas/colab_rodar.sh --motor colab  "cenas --takes 2"            # só Colab (nunca aluga)
bash ferramentas/colab_rodar.sh --motor runpod "cenas --takes 2"            # direto no RunPod
```

No modo `auto`, o script pede ao Colab uma A100 (3 tentativas) e depois uma L4 (2 tentativas). Só se as cinco falharem ele
aluga no RunPod. Sem `RUNPOD_API_KEY` no `.env`, o kit funciona como antes: só Colab.

## Validado (01/12/2026, lote curto: 1 cena Wan 2.2 HQ + 1 fala com lip-sync)

| Etapa | Colab (A100) | RunPod (L40S, US$ 1,09/h) |
|---|---|---|
| Setup (ComfyUI + modelos) | 5,1 min | 3,4 min |
| Cena Wan 2.2 HQ, 53 quadros | 212 s | 268 s |
| Fala com lip-sync, 2,3 s | 157 s | 109 s |
| Total com a máquina ligada | ~20 min | 12,6 min = **US$ 0,23** |

Tudo baixou sozinho e o pod foi apagado no fim.

## Configurar (uma vez, ~5 min)

1. Crie a conta em runpod.io e adicione crédito em **Billing**. US$ 10 dão ~9 a 12 h de L40S, o que equivale a uns 8 a 11
   vídeos de uma rodada.
2. Em **Settings > API Keys > Create API Key**, escolha a permissão **All**. A chave só aparece uma vez.
3. No `.env` da raiz do kit, acrescente `RUNPOD_API_KEY=...`. Nunca cole a chave no chat.
4. Confira com `python gpu/runpod_gpu.py checar`. Ele não gasta nada e mostra o saldo, as máquinas ligadas e o preço e o
   estoque de cada GPU. A chave SSH (`~/.ssh/runpod_ed25519`) é criada sozinha no primeiro uso. Não precisa cadastrar nada
   no site e **não crie pods pelo site**: o script cria e apaga.

Opcional, para o Claude Code consultar a conta pelo chat: `claude plugin marketplace add runpod/runpod-plugins-official`,
depois `claude plugin install runpod@runpod`, depois `/reload-plugins` e `/mcp` > runpod > Sign in. Os scripts não usam isso:
eles usam a chave do `.env`.

## Quanto custa

| GPU (ordem da lista) | VRAM | US$/h (dez/2026) | Observação |
|---|---|---|---|
| L40S | 48 GB | 0,79–1,09 | a 1ª: preço de A100 do Colab |
| L40 | 48 GB | ~0,69 | |
| A100 80GB (PCIe/SXM) | 80 GB | 1,19–2,19 | |
| RTX PRO 6000 | 96 GB | 1,69–2,79 | a mais rápida abaixo do teto |
| RTX 6000 Ada / A6000 / A40 | 48 GB | 0,35–0,69 | baratas e mais lentas (último recurso) |

Um vídeo usa de 30 min a 1h40 de máquina ligada (geração + ~5 min de setup). Cada rodada de refação conta de novo.

## Opções no `.env` (todas opcionais)

| Variável | Padrão | O que faz |
|---|---|---|
| `GPU_MOTOR` | `auto` | motor quando não se passa `--motor` (`auto`, `colab`, `runpod`) |
| `RUNPOD_AUTO` | ligado | `nao` = no modo auto, não aluga sozinho: avisa e para |
| `RUNPOD_MAX_HORA` | `3.0` | não aluga GPU acima desse preço (US$/h). `1.2` = só L40S/L40/A6000/A40 |
| `RUNPOD_GPUS` | lista acima | ordem de preferência (ids do RunPod separados por vírgula; o `checar` lista os ids) |
| `RUNPOD_MAX_HORAS` | `8` | o vigia para o pod depois disso, aconteça o que acontecer |
| `RUNPOD_SEM_SINAL_MIN` | `60` | o vigia para o pod se o PC parar de dar sinal por esse tempo |
| `RUNPOD_IMAGEM` | `runpod/pytorch:2.8.0-py3.11-cuda12.8.1-cudnn-devel-ubuntu22.04` | imagem Docker do pod |
| `RUNPOD_DISCO` | `200` | GB de disco para os modelos |

## Proteção de gasto

- No fim do lote o pod é **apagado** e o custo da sessão aparece no terminal.
- Um **vigia** dentro do pod o **para** (a GPU deixa de cobrar) se o PC sumir por 60 min ou se passar de 8 h. Um pod parado
  guarda `/workspace/<projeto>` com os clipes e custa centavos por mês até ser apagado.
- O id do pod ligado fica em `<projeto>/runpod-pod.txt`.
- Achar um pod esquecido: `python gpu/runpod_gpu.py listar`. Apagar: `python gpu/runpod_gpu.py desligar --pod ID`.
- O "gastando agora" do `listar` demora alguns minutos para zerar depois que o pod é apagado. Se a lista de pods está vazia,
  nada está cobrando.

## Como não ficar sem GPU

- O script tenta cada GPU da lista (todas com 40 GB ou mais) em qualquer datacenter, Secure ou Community. A primeira livre serve.
- Se um pod não ficar acessível em 12 min, ele é apagado e o script tenta a próxima GPU.
- Não usamos disco de rede de propósito: ele prende o pod a um datacenter só, e aí há menos GPU disponível. O custo disso é
  baixar os modelos a cada lote (~3–5 min).

## Diferenças do Colab (o script já trata)

- O pod vem sem ffmpeg, aria2, unzip e libgl1: o `roda.sh` instala tudo isso antes do setup.
- A pasta do projeto fica em `/workspace/<projeto>`, que sobrevive a uma parada. O ComfyUI e os modelos continuam em `/content`.
- A comunicação é por SSH/scp (IP público do pod), não pela Colab CLI. O Git Bash do Windows já traz `ssh` e `scp`.
- Vários projetos numa máquina só: `bash lote/supervisor.sh [--motor ...] NOME "proj:cmds" ...` segue a mesma regra
  (Colab primeiro, RunPod de reserva). Ainda sem teste real no RunPod (o projeto único, `colab_rodar.sh`, foi validado).
