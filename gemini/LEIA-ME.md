# Gemini em lote (sem API key, várias contas)

Script: `gemini/gemini.py` (biblioteca não oficial `gemini-webapi`). Rode tudo na raiz do kit.
As contas, os limites e o histórico ficam fora do kit, em `%USERPROFILE%\.gemini-lote\` (ou na pasta da variável
`GEMINI_LOTE_DADOS`). **Essa pasta é segredo** (cookies e perfis do Chrome = acesso à conta Google): nunca envie para ninguém.

## 0. Do zero (máquina nova ou primeira vez)
1. Python 3 + `pip install gemini-webapi==2.1.1` (versão testada; o `gemini.py` traz um remendo para ela) + Google Chrome instalado.
2. Para cada conta Google que vai gerar imagens: `python gemini/gemini.py conta login NOME` (passo 1 abaixo). Use um NOME curto
   por conta. Quanto mais contas, mais imagens seguidas sem parar: o script usa uma e, quando ela bate o limite (ou a sessão
   cai), passa sozinho para a próxima e continua o lote do ponto onde estava.
3. `python gemini/gemini.py contas` → todas devem aparecer `livre`.
4. Escreva o `iaN/lote-gemini.json` (formato no fim) e rode `python gemini/gemini.py lote iaN/lote-gemini.json --esperar`.

Capacidade observada (nov/2026): conta **Pro** fez ~95 imagens numa janela de 5 h usando só ~32% da cota (as 79 cenas do ia3
couberam numa conta Pro); conta **grátis** bate o limite com ~8 imagens. Para um vídeo inteiro, tenha ao menos 1 Pro ou várias grátis.

## 1. Cadastrar cada conta (uma vez por conta)
Desde 20/11/2026 o Google exige o conjunto completo de cookies de um navegador logado (só `__Secure-1PSID` +
`__Secure-1PSIDTS` cai na tela de login e tudo volta erro 400). Por isso cada conta tem um **perfil próprio do Chrome**:

1. Rode `python gemini/gemini.py conta login NOME`.
2. Abre uma janela do Chrome com um perfil vazio, só dessa conta. Entre na conta Google e espere o Gemini carregar.
3. Pronto: o script lê os cookies (com o domínio de cada um), fecha a janela, testa o login e salva a conta.
   **Não clique em "Sair"** nessa janela.

Daí em diante, quando os cookies salvos têm mais de 30 min, o script abre esse perfil **sem janela** e tira cookies
frescos sozinho. Os perfis ficam em `.gemini-lote/perfis/NOME/` (segredo, como o `contas.json`).
Se a conta aparecer como `COOKIES_INVALIDOS`, rode `conta login NOME` de novo (o perfil é reaproveitado).
Enquanto o lote roda, não deixe a janela desse perfil aberta (o Chrome trava o perfil; o script avisa e usa os cookies salvos).

Modo antigo (não recomendado): `conta add NOME` pede os cookies colados.

O `gemini.py` traz um remendo para a `gemini-webapi` 2.1.1 (issue #381 do GitHub): chamada de status no formato novo,
erro claro em vez de travar quando os cookies estão incompletos, e o nome do arquivo salvo sem o prefixo "data_hash_".
Quando sair uma versão nova da biblioteca, teste antes de atualizar.

Outros comandos: `conta off NOME` (pular a conta), `conta on NOME`, `conta rm NOME`.

## 2. Ver os limites
`python gemini/gemini.py contas` consulta o Google e mostra, por conta:
- o uso da janela de **5 h** e da **semanal**, e quando cada uma volta;
- a situação: `livre` ou `LIMITE até <dia hora>`;
- quantas imagens a conta fez nas últimas 5 h e nos últimos 7 dias (pelo `.gemini-lote/historico.csv`).

`--rapido` mostra o último registro sem consultar o Google.
Os detalhes e o histórico dos bloqueios (quando bateu e quando voltou) ficam em `.gemini-lote/limites.json`.

## 3. Gerar um lote
`python gemini/gemini.py lote iaN/lote-gemini.json`

- Usa a 1ª conta livre. Quando ela bate o limite, anota quando volta, troca para a próxima e **refaz o chat**
  (mensagem de contexto e anexos) na conta nova.
- Pula as imagens que já existem. Por isso dá para parar e rodar de novo.
- Se todas as contas estiverem no limite, ele diz qual volta primeiro e a que horas. Com `--esperar`, ele aguarda e continua sozinho.
- Opções:
  - `--so C03,C07`: só essas imagens.
  - `--refazer`: gera de novo; a versão antiga vai para `_substituidas/`.
  - `--takes 2`: gera 2 versões (`C01`, `C01_t2`).
  - `--conta NOME`: começa por essa conta.
- Se a imagem vier com a orientação errada (quadrada no lugar de vertical), manda a correção sozinho, no máximo 2 vezes.

Teste: `python gemini/gemini.py lote gemini/teste/lote-gemini.json` (Chat 1 do ia1: R1, R2, R3).

## Formato do lote (`iaN/lote-gemini.json`)
```json
{
  "nome": "ia2",                 // aparece no histórico
  "saida": "imagens",            // pasta das imagens, relativa ao lote
  "formato": "9:16",             // padrão; cada imagem ou chat pode ter o seu; "livre" = não conferir
  "conversa_por_imagem": false,  // true = conversa nova para cada imagem e cada take
  "modelo": "",                  // vazio = modelo padrão da conta; ver "python gemini/gemini.py modelos NOME"
  "pausa_s": [15, 40],           // pausa aleatória entre mensagens
  "chats": [
    {"nome": "banheiro",
     "anexos": ["R1", "R2"],      // código já gerado na pasta de saída, ou caminho de arquivo
     "contexto": "texto da 1ª mensagem do chat (Reply only ok)",
     "imagens": [{"codigo": "C01", "prompt": "...", "anexos": [], "formato": "9:16"}]}
  ]
}
```
**Regra:** um prompt que depende de uma imagem anterior do mesmo chat ("this same character") precisa
dessa imagem em `anexos`. Ao trocar de conta, a conversa anterior não vai junto.

## Lições do ia3 (nov/2026)
- **Troca automática também quando a sessão cai.** Antes, se a conta ficasse `UNAUTHENTICATED` no meio do lote, a imagem contava
  como falha e o lote seguia na mesma conta. Agora o script marca a conta (`COOKIES_INVALIDOS`), passa para a próxima e refaz a
  mesma imagem. Para voltar a usar a conta: `conta login NOME` (o perfil do Chrome é reaproveitado; às vezes basta isso).
- **Frase nova de limite da conta grátis** ("I can create more images as soon as your limit resets. Check your usage in
  Settings.") agora é reconhecida como limite → troca de conta, em vez de falha.
- Se mesmo assim uma imagem falhar, rode de novo só ela com outra conta: `--so C66 --refazer --conta NOME`.
- Recusa "due to interests of third-party content providers": não é limite; reescreva o prompt (outro ângulo/ação) e tente de novo.
- `anexos` de uma imagem aceitam **códigos** (`R1`, `C06`) e **caminhos** (`imagens/_substituidas/c44/base.jpg`): é assim que se
  manda "mantenha esta composição e mude só X" ou uma imagem de referência que o usuário enviou.
- Um código só é gerado se estiver dentro de algum chat do lote (no ia3 foi preciso incluir `C44R`/`R1H` numa lista de chat).
- Para corrigir várias cenas sem reescrever o lote à mão, o ia3 usou um gerador (`<projeto>/ferramentas/gerar_lote_cenas.py`) com um
  dicionário `FIX` (prompt novo + anexos da própria imagem) — copie a ideia.

- **Vídeo (Veo) pelo mesmo chat — testado em 2026-11-21 (conta Pro):** funciona com a `gemini-webapi` 2.1.1 (`out.videos[0].save(...)`). Imagem da cena anexada + "Create a short video from this image ...": ~80 s por vídeo, sai **10 s, 720×1280, 24 fps, com som**, mantendo o 1º quadro e os personagens. Gasto: ~470 créditos internos por vídeo = **~20% da janela de 5 h** (Pro tem ~2.410/5 h e ~48 mil/semana) → ~5 vídeos por 5 h e ~100 por semana por conta Pro (as imagens dividem a mesma cota, ~8 créditos cada). Não há escolha de modelo de vídeo nem último quadro pelo site (isso só pelo ElevenLabs). Contas grátis: não testadas (estavam desconectadas). Ainda não há modo `video` no `gemini.py`. Achados completos: `docs/VEO-PELO-GEMINI.md`; script do teste: `gemini/video_teste.py`.

## Cuidados
- `.gemini-lote/contas.json` guarda os cookies, que dão **acesso total** às contas Google. Não compartilhe essa pasta.
- Automatizar o chat do Gemini provavelmente vai contra os termos de uso do Google. Mantenha as pausas.
- Erro de "IP bloqueado temporariamente": trocar de conta não resolve. Espere ou mude de rede; o script para sozinho.
- Quando o Google muda o site, a biblioteca pode quebrar. Atualize com `pip install -U gemini-webapi`.
