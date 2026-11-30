# Comece aqui: do zero ao primeiro vídeo

Este kit faz anúncios e shorts verticais (9:16) com IA para **qualquer marca**, nos mesmos formatos que já foram testados e
aprovados em vídeos reais. Você conversa com o **Claude Code** e ele faz quase tudo. Você entra com as contas, a marca e as
aprovações.

Tempo para deixar tudo pronto na primeira vez: **~1 hora** (a maior parte é esperar instalação e fazer login nas contas).

---

## 1. O que você precisa ter

| Item | Para quê | Obrigatório? | Custo aproximado (nov/2026) |
|---|---|---|---|
| PC com **Windows 10/11** | o kit foi feito e testado no Windows | sim | — |
| **Claude Code** (app desktop, extensão do VS Code ou terminal) | o "diretor" que roda tudo | sim | plano **Max** recomendado (os vídeos são longos); o Pro funciona, mas o limite acaba rápido |
| **ChatGPT** Plus ou Pro **e/ou** **Gemini** (Google AI Pro) | gerar as imagens (fichas dos personagens e cenas) | pelo menos um | Pro do ChatGPT: ~1.000 imagens/24 h; Gemini Pro: ~95 imagens/5 h; contas grátis fazem pouquíssimo |
| **ElevenLabs** com acesso à API | vozes, trilha e efeitos sonoros | sim | plano Creator ou acima |
| **Google Colab Pro** | animar as imagens (vídeo open source em GPU A100/L4) | recomendado | ~US$ 10/mês; um vídeo gasta ~5-15 unidades |
| **Hugging Face** (conta grátis) | liberar o modelo LTX-2.5 (lip-sync fotorrealista) | só no formato realista | grátis |
| **Google Flow** (vem no Google AI Pro) | vídeo pelo Veo/Omni no navegador, alternativa ao Colab | opcional | créditos do plano (Pro: 1.050/mês) |
| **Suno** (conector no claude.ai) | música cantada (formato "cantado") | só nesse formato | plano do Suno |

> **Importante:** as imagens do ChatGPT/Gemini e o vídeo do Flow são gerados **pela sua conta, no navegador**, sem API.
> Isso é automação de site: vai contra os termos de uso desses serviços e pode parar de funcionar quando eles mudarem o
> site. Existe risco de a conta ser limitada. **Use contas separadas, nunca a sua conta pessoal principal.**
> Detalhes em [docs/CONTAS-E-SEGURANCA.md](docs/CONTAS-E-SEGURANCA.md).

## 2. Instalar os programas (uma vez)

Abra o **PowerShell** (menu Iniciar → digite "PowerShell") e cole, uma linha por vez:

```powershell
winget install Python.Python.3.13
winget install Git.Git
winget install Gyan.FFmpeg
winget install OpenJS.NodeJS.LTS
winget install Google.Chrome
```

Feche e abra o PowerShell de novo (para ele enxergar os programas novos). Se ainda não tem o Claude Code:
<https://claude.com/claude-code>.

## 3. Pegar o kit

Se recebeu um link do GitHub:
```powershell
cd $HOME\Documents
git clone <link-do-repositorio> kit-videos-ia
```
Se recebeu um .zip: extraia numa pasta sem acentos no caminho, por exemplo `C:\videos\kit-videos-ia`.

> Os **bancos de mídia do formato Conspira** (~1,4 GB: personagens, ganchos virais, fundos de parkour e o vídeo de exemplo)
> não cabem no git: ficam como anexo do repositório no GitHub. Só são necessários para o formato Conspira. Para baixar:
> `winget install GitHub.cli`, `gh auth login` e `python dialogo/ferramentas/bancos.py baixar` (o `/configurar` oferece isso).
> Recebeu um zip? `python dialogo/ferramentas/bancos.py extrair <arquivo.zip>`. O `python doutor.py` mostra o que falta.

## 4. Abrir no Claude Code e configurar

1. Abra a pasta `kit-videos-ia` no Claude Code.
2. Digite **`/configurar`** e siga a conversa. O Claude vai:
   - instalar os pacotes Python e baixar o que falta (`python doutor.py --instalar`);
   - criar o seu `.env` (o arquivo com as chaves; fica só no seu PC);
   - pedir a chave do ElevenLabs e o token do Hugging Face, e testar se funcionam;
   - abrir o Chrome para você **entrar** em cada conta (Gemini, ChatGPT, Google/Colab). Você só faz o login. O kit guarda a
     sessão num perfil do Chrome só dele, fora desta pasta;
   - conectar o Colab pela linha de comando;
   - rodar o **doutor** no fim: tudo tem que aparecer ✅.

### Sobre os cookies do ChatGPT e do Gemini
Você **não precisa** copiar cookies na mão. O jeito recomendado é o `conta login`: abre uma janela do Chrome, você entra
na conta, e o script guarda a sessão sozinho (e renova quando vence).

Se preferir usar os cookies do seu Chrome normal:
- **ChatGPT:** instale a extensão **Cookie-Editor**, abra chatgpt.com logado, clique em *Export → JSON*, salve o arquivo e
  diga ao Claude onde ele está. Ele roda `chatgpt.py conta importar NOME arquivo.json`, e o script **apaga o arquivo** depois.
- **Gemini:** desde nov/2026 o Google exige o conjunto completo de cookies. Colar só os principais não funciona mais. Use
  o `conta login`.

**Nunca cole cookies, chaves ou senhas no chat do Claude.** Cookies dão acesso total à conta.

## 5. Cadastrar a marca

Digite **`/nova-marca`** e mande **o link da landing page** de cada produto. O Claude abre a página como um visitante,
lê tudo (promessa, como funciona, preço, garantia, depoimentos, perguntas frequentes, cores, prints) e escreve um **briefing
de cada produto**: o que é, para quem, o que promete, o que pode e o que **não pode** ser dito nos vídeos, e ideias de vídeo.
Você confere no `marcas/<sua-marca>/PRODUTOS.md` e responde só o que ficou em dúvida. Ele também pede o logo (PNG com **fundo
transparente**) e testa a pronúncia do nome na voz.

Mudou preço ou página? Mande o link de novo: ele atualiza e mostra o que mudou. Antes de cada vídeo, se a leitura tiver mais
de 14 dias, ele relê sozinho.

Pode cadastrar várias marcas. A ativa é a que está em `MARCA=` no `.env`, e cada vídeo guarda a marca com que foi feito.

## 6. Fazer o primeiro vídeo

Digite **`/novo-video`**. O Claude abre a **galeria de formatos** no navegador: uma página com o vídeo de exemplo de cada
formato (e dos 10 estilos do lote de criativos), quanto custa, quanto tempo leva e o que você faz em cada um. Assista, clique
em **Quero este formato** (o botão copia o comando) e cole no Claude Code. Para abrir a galeria a qualquer hora:
`python galeria/gerar_galeria.py --abrir` (ou dê dois cliques em `galeria/index.html`).

Nenhum formato serve? Clique em **Criar um formato do zero** (ou digite **`/novo-formato`**): o Claude estuda a sua
referência ou ideia com você, monta a receita com as peças do kit, faz um vídeo curto de teste e o formato novo entra na
galeria.

Os formatos prontos:

| Formato | Como é | Exemplo que validou |
|---|---|---|
| **Narração** | narrador + personagem vivendo a história em 3D + apresentador no rodapé com lip-sync | anúncio de sabonete, 2 min |
| **Recriação** | refaz um vídeo de referência só com imagem + música, trocando personagem, cenário e marca | glow-up de 22 s |
| **Cantado** | o personagem canta a própria história (Suno), cena por linha da letra, legenda estilo TikTok | história de 3 min |
| **PS2** | diálogo de personagens em "cutscene de PlayStation 2", com lip-sync | esquete de comédia |
| **Realista** | diálogo de pessoas fotorrealistas com lip-sync open source (LTX-2.5) + coberturas em movimento | esquete de 1 min |
| **Conspira** | 3 personagens de desenho conversando (pack próprio ou South Park), ganchos virais e parkour de fundo | diálogo de 94 s |
| **Lote de criativos** | vários vídeos de estilos diferentes de uma vez (novela, podcast, UGC, entrevista de rua...) | 10 criativos num dia |
| **Automático** | a partir de um personagem ou ideia, copia a estrutura de um short que já performou | shorts de 20-60 s |

O que você faz em cada vídeo:
1. responde às perguntas iniciais (uma rodada só);
2. escolhe o motor de imagem/vídeo quando o Claude perguntar (ele mostra quanto limite sobra em cada conta);
3. **aprova as fichas dos personagens** antes das cenas (é a regra que mais economiza retrabalho);
4. olha as folhas de imagens e o vídeo final e diz o que mudar.

## 7. Onde ficam as coisas

| O quê | Onde |
|---|---|
| Seus vídeos | uma pasta por vídeo na raiz (`ia1/`, `ia2/`...); o final fica em `<pasta>/render/final.mp4` |
| Suas marcas e o briefing dos produtos | `marcas/<marca>/` (`marca.json`, `PRODUTOS.md`, `produtos/<id>/`) |
| Chaves | `.env` (fora do git) |
| Sessões do Gemini/Flow e do ChatGPT | `%USERPROFILE%\.gemini-lote\` e `%USERPROFILE%\.chatgpt-lote\` (fora desta pasta) |
| Receitas de cada formato | `docs/` |

## 8. Problemas comuns

| Sintoma | O que fazer |
|---|---|
| Algo não funciona e você não sabe o quê | `python doutor.py` (ou peça "roda o doutor") |
| Conta do Gemini aparece `COOKIES_INVALIDOS` | `python gemini/gemini.py conta login NOME` (o perfil é reaproveitado) |
| ChatGPT aparece `DESLOGADA` | `python chatgpt/chatgpt.py conta login NOME` |
| Colab diz "Service Unavailable" na A100 | tente de novo ou use L4 (o script já tenta) |
| O Chrome de uma conta está aberto e o script reclama | feche a janela **daquele perfil**. Nunca feche à força um Chrome que pode ser de outra tarefa |
| Limite de imagens acabou | o Claude troca de conta sozinho; com `--esperar` ele aguarda a conta voltar |

Para entender o kit por dentro: [README.md](README.md).
