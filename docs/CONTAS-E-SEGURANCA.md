# Contas, chaves e segurança

## Onde cada segredo mora

| Segredo | Onde fica | Quem cria |
|---|---|---|
| Chave do ElevenLabs, token do Hugging Face, nome da conta Google, chave do RunPod (opcional) | `.env` na raiz do kit | você, com a skill `/configurar` |
| Chave SSH do RunPod | `%USERPROFILE%\.ssh\runpod_ed25519` | o `gpu/runpod_gpu.py`, sozinho no 1º uso |
| Sessões do Gemini e do Flow (cookies + perfil do Chrome por conta) | `%USERPROFILE%\.gemini-lote\` (`contas.json`, `perfis/NOME/`) | `python gemini/gemini.py conta login NOME` |
| Sessões do ChatGPT | `%USERPROFILE%\.chatgpt-lote\` | `python chatgpt/chatgpt.py conta login NOME` (ou `conta importar`) |
| Login do Colab CLI | cofre de senhas do Windows (serviço `google-colab-cli`) | `python <projeto>/ferramentas/colab_auth.py` |
| Gasto do Flow | `%USERPROFILE%\.flow-lote\historico.csv` | o `flow.py`, sozinho |

Nada disso vai para o git (ver `.gitignore`). As sessões ficam **fora** da pasta do kit de propósito: dá para mandar o kit
para outra pessoa sem levar as suas contas junto.

## Regras
1. **Nunca cole cookies, chaves ou senhas no chat do Claude**, nem em issue, e-mail ou WhatsApp. Cookie = acesso total à conta.
2. O Claude **nunca lê nem mostra** `contas.json`, `.env` ou os perfis. O `doutor.py` só diz se uma chave existe, nunca o valor.
3. Não clique em "Sair" dentro das janelas de perfil que o kit abre: isso derruba a sessão salva.
4. **Nunca feche à força** um Chrome de perfil achando que sobrou: pode ser outra tarefa rodando (já derrubou um lote).
5. Para mandar o kit a alguém: `git push` para um repositório **privado**, ou zip **sem** o `.env`. Confira com `git status`
   que nenhum `.env`, `cookies*.json` ou pasta de projeto entrou.

## Por que perfis próprios do Chrome (e não o seu Chrome normal)
- O Chrome 136+ bloqueia a automação no perfil padrão e criptografa os cookies (App-Bound Encryption). Um perfil próprio por
  conta é o único jeito estável.
- O Google passou a exigir o **conjunto completo** de cookies de um navegador logado (nov/2026). Por isso o `conta login`
  lê os cookies direto do perfil, com o domínio de cada um, e renova sozinho a cada 30 min sem abrir janela.
- O ChatGPT bloqueia quem manda só cookies (Cloudflare). Por isso o `chatgpt.py` controla um Chrome de verdade, com janela
  visível (pode ficar minimizada).

## Riscos que você precisa conhecer
- **Termos de uso:** automatizar o ChatGPT, o Gemini e o Flow pela conta (sem API) vai contra os termos desses serviços. A conta
  pode ser limitada ou bloqueada. Use contas dedicadas.
- **Quebra:** quando o site muda, o script pode parar de funcionar. Os guias `gemini/LEIA-ME.md`, `chatgpt/LEIA-ME.md` e
  `flow/LEIA-ME.md` registram como cada um foi consertado até hoje. Peça ao Claude para diagnosticar e consertar.
- **Gasto real:** ElevenLabs, créditos do Flow, downloads do Suno e unidades do Colab custam dinheiro. O kit mede o
  gasto antes/depois e o Claude pede o seu ok antes de gastar créditos pagos.
- **Pessoas reais e marcas de terceiros:** anúncio pago com rosto de pessoa real precisa de autorização. Personagem de jogo
  ou série = fan art, sem logos. Não disfarce prompt para driblar filtro de conteúdo de terceiros.
- **Promessas:** só diga o que o site da marca diz no dia (`marca.json > promessas_permitidas`). Já aconteceu de um número
  antigo ("+500 estudos científicos") passar de um vídeo para outro depois que o site mudou.
- **Licenças:** o LTX-2.5 é grátis só para empresas com faturamento abaixo de US$ 10 mi/ano. O Remotion (usado em partes
  antigas) é grátis só até 3 pessoas; por isso a montagem é FFmpeg puro. As fontes Segoe UI e Arial são da Microsoft: o kit
  copia do seu Windows e não as redistribui.
