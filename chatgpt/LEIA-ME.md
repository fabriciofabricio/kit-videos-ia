# ChatGPT / Sora pela conta (sem API key)

Script: `chatgpt/chatgpt.py`. Rode na raiz do kit. Ele controla um **Chrome de verdade** com um perfil próprio por
conta, porque o site do ChatGPT bloqueia robôs que mandam só cookies. Contas, perfis e gasto ficam fora do projeto, em
`%USERPROFILE%\.chatgpt-lote\` (ou na pasta da variável `CHATGPT_LOTE_DADOS`).

Quando usar este ou o Gemini: o usuário escolhe antes de cada rodada (`docs/ACERTAR-DE-PRIMEIRA.md`, seção 0).

## Situação (21/11/2026)
| Parte | Situação |
|---|---|
| Login da conta | **Pronto.** Conta `principal`, plano Pro (`promax`), sessão até 19/02/2027 |
| Ler limite e registrar gasto | **Pronto** (`contas`). Pro: **1.000 imagens por janela de 24 h**; deep research 250/mês |
| Imagens em lote (`lote`) | **Pronto e testado (ia4, 21/11/2026).** ~3 min por imagem com anexos; sai 1024×1536 e é recortada para 9:16 |
| Vídeo pelo Sora | **Encerrado pela OpenAI** (sora.chatgpt.com/sunset, nov/2026). Vídeo: Colab (open source) ou Flow (`flow/LEIA-ME.md`) |

## 1. Cadastrar a conta (uma vez)
Dois jeitos:
- **Importar do seu Chrome normal (usado na conta `principal`):** instale a extensão **Cookie-Editor**, abra o chatgpt.com
  logado, clique em Export → JSON, salve num arquivo e rode
  `python chatgpt/chatgpt.py conta importar NOME "caminho\cookies-chatgpt.json"`. O script **apaga o arquivo** depois de importar.
  Nunca cole os cookies no chat: eles dão acesso total à conta (`cookies*.json` está no `.gitignore`).
- **Logar numa janela própria:** `python chatgpt/chatgpt.py conta login NOME`. Abre o Chrome com o ChatGPT e o Sora. Entre nos
  dois e feche a janela.

Não clique em "Sair" do ChatGPT (nem no Chrome normal, se o login foi importado). Se a conta aparecer `DESLOGADA`, repita.
Outros comandos: `conta off NOME`, `conta on NOME`, `conta rm NOME`.

## 2. Limite e gasto
`python chatgpt/chatgpt.py contas` (não gasta nada) mostra, por conta:
- quanto **resta** de cada recurso (imagens, deep research) e **quando volta**, lido do próprio ChatGPT;
- **gasto nesta janela**: a queda do "resta" entre leituras (cada leitura fica em `limites.json`);
- quanto o lote fez em 24 h e 7 dias (`historico.csv`, uma linha por imagem/vídeo: data, conta, tipo, lote, código,
  resultado, quanto restava depois).

Se o gasto do ChatGPT for maior que o do `historico.csv`, a diferença é uso pelo chat normal.
`--rapido` mostra a última leitura sem abrir o Chrome.

## 3. Gerar imagens em lote
`python chatgpt/chatgpt.py lote iaN/lote-gemini.json [--so C01,C02] [--refazer] [--conta NOME]`
- Lê **o mesmo arquivo de lote do Gemini** (chats > imagens: `codigo`, `prompt`, `anexos`). Uma conversa nova por imagem.
- Abre a janela do Chrome da conta (precisa ficar aberta; pode minimizar). Anexa os arquivos, digita o prompt, envia.
- **Imagem pega da própria página**: quando aparece "Response complete", lê a `img[alt^="Generated image"]` (blob já carregado,
  1024×1536) — **nenhum pedido ao servidor**. A API da conversa (`/backend-api/conversation/<id>` + `files/download`) é só
  último recurso. **Não consulte a API em laço:** com 3 abas a cada 3 s o ChatGPT devolveu **HTTP 429** por vários minutos
  (cara de robô). Com a página, 3 abas rodaram sem 429.
- `--abas 3` (padrão): 3 imagens ao mesmo tempo; só uma aba digita por vez, com 6–15 s de intervalo. ~1 imagem/min no total.
- A página muda (21/11: o campo de texto perdeu o `#prompt-textarea`; o botão virou `aria-label="Send"`).
- O ChatGPT entrega **1024×1536 (2:3)**. Com `"formato": "9:16"` o script recorta o centro para 864×1536; a original fica em
  `<saida>/_bruto/`. Por isso o prompt pede para manter pessoas e ação nos 85% centrais da largura.
- **Depois de salvar a imagem na pasta, apaga a conversa no ChatGPT** (pedido do usuário; inclui a da tentativa que falhou).
  Se a imagem não vier, a conversa fica lá para recuperar. `--manter-chats` desliga a exclusão.
- A URL passa por um id **provisório** (`/c/local-chatgpt%3A...`) antes do definitivo: só vale um UUID (isso travou o lote no 1º dia).
- Toda chamada ao navegador tem limite de tempo e há uma linha de progresso por minuto.
- Pula o que já existe; `--refazer` move a antiga para `_substituidas/`. Grava cada imagem no `historico.csv`.
- Se uma geração não for reconhecida, a imagem continua na conversa do ChatGPT: dá para recuperar pelo id da conversa
  (`lote_chatgpt.baixar`).

## 4. Vários processos ao mesmo tempo (testado em 26/11/2026)
O Chrome só aceita uma janela por perfil. O `chatgpt.py` resolve isso sozinho, sem um processo derrubar o outro:
- **Processos que usam este `chatgpt.py`** (lotes, `contas`) **compartilham o mesmo Chrome**: quem chega depois se conecta
  ao que está aberto e usa **abas próprias**. Só uma aba digita por vez em todos os processos (trava em arquivo). O Chrome
  só é fechado pelo **último** processo que sair. Registro: `.chatgpt-lote\uso\<perfil>.json`.
- **Perfil ocupado por um programa de fora** (ex.: script próprio de outra sessão do Claude abrindo o mesmo perfil):
  nada de pegar carona nem de fechar o Chrome dele. O lote usa o **perfil gêmeo** `principal@2` (outro Chrome, mesma
  conta). Na 1ª vez o login é copiado do Chrome de fora (só leitura dos cookies) e fica salvo no gêmeo. Se o programa de
  fora usou o perfil nas últimas 2 h, os lotes já vão direto para o gêmeo (ele reabre o Chrome a toda hora).
- Se o Chrome cair no meio (fechado por fora), as imagens em andamento **voltam para a fila** (não contam como falha) e o
  lote retoma sozinho.
- O limite (1.000 imagens/24 h no Pro) é da conta: é dividido entre todos os processos.
- **Nunca** "limpe" à força um Chrome do perfil achando que sobrou: em 26/11 isso derrubou o lote de outra tarefa.

## Cuidados
- Sem janela, o chatgpt.com e o sora.chatgpt.com param na verificação do Cloudflare ("Just a moment..."). A leitura do limite
  funciona mesmo assim, mas a **geração vai precisar da janela aberta** (pode ficar minimizada, não feche durante o lote).
- Automatizar o site vai contra os termos de uso da OpenAI e pode bloquear a conta. Mantenha pausas entre os pedidos.
- `.chatgpt-lote\perfis\` e `contas.json` são segredo: não compartilhe nem leia em voz alta.
