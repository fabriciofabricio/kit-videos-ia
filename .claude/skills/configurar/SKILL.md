---
name: configurar
description: Configura o kit do zero numa máquina nova, guiando a pessoa passo a passo (pacotes, .env, ElevenLabs, Hugging Face, login das contas Gemini/ChatGPT/Google, Colab, RunPod opcional, modo de trabalho) até o doutor ficar verde. Use em "configurar", "instalar", "primeira vez", "conectar minha conta", "o doutor deu erro" ou "/configurar".
---

# Configurar o kit (do zero)

Guia para mim. A pessoa pode não ser técnica: um passo por vez, linguagem simples, e confirme que deu certo antes do próximo.
A configuração é **sempre guiada**, seja qual for o modo: comece cada passo com **"Passo N de 8: <nome>"**, diga em 1-2
linhas o que vai acontecer e **o que ela vai ver na tela**, e termine com "✅ pronto" ou com o que deu errado e o conserto.
Quando ela precisar fazer algo fora do terminal (site, janela do Chrome), dê o caminho clicável exato
(ex.: elevenlabs.io → Developers → API Keys) e espere ela dizer "feito".
**Nunca peça nem aceite chaves, cookies ou senhas no chat.** Quando precisar de uma chave, peça que a pessoa cole no `.env`
(abra o arquivo para ela) ou rode um comando que pede a chave no terminal dela.

## 0. Diagnóstico
`python doutor.py` → mostre o resumo em 3-5 linhas. Pule as etapas que já estão ✅.
Se faltar programa (Python, ffmpeg, git, Chrome, Node): passe os comandos `winget` do `COMECE-AQUI.md` §2 e peça que ela
feche e abra o terminal/Claude Code depois.

## 1. Pacotes e arquivos
`python doutor.py --instalar` (pip + modelo de rosto do MediaPipe + fontes do Windows + `.env` a partir do `.env.example`).
Demora alguns minutos: rode em segundo plano e avise. Se o `mediapipe` ou o `rembg` falharem no pip, a causa costuma ser
uma versão do Python nova demais: diga o erro e sugira o Python 3.12/3.13.

## 2. Perguntas (uma chamada do AskUserQuestion, até 4 perguntas)
- **Plano do Claude** (Pro · Max 5x · Max 20x) e **como prefere que eu trabalhe** (guiado · pede · automático; explique
  cada um em 1 linha, como em `docs/MODOS.md`). Grave já: `python kit/modo.py <modo> --plano <plano>`. Plano Pro liga a
  economia: conte as 3 ajudas dela (trocar o modelo quando eu avisar: Sonnet na maioria, Opus no roteiro; `/clear`
  quando eu sugerir; `/continuar`).
- Quais contas de imagem ela tem: ChatGPT (Plus/Pro), Gemini (Google AI Pro), as duas, ou só grátis?
- Tem Colab Pro? Tem Google Flow (AI Pro)? Vai usar o formato realista (precisa de Hugging Face)?
- Vai usar música cantada (Suno)?
Com as respostas, monte a lista do que configurar e mostre-a antes de começar, como checklist numerado (só os passos que
se aplicam a ela, com o tempo de cada um). Marque cada item com ✅ ao terminar e mostre a lista de novo a cada 2-3 passos,
para ela ver quanto falta.

## 3. ElevenLabs
1. Explique: elevenlabs.io → Developers → API Keys → criar chave com as permissões listadas no `.env.example`.
2. Abra o `.env` para ela colar em `ELEVENLABS_API_KEY=` (não leia o arquivo; peça que avise quando salvar).
3. Teste: `python doutor.py --rede` (mostra plano e créditos, nunca a chave). Depois `python elevenlabs/eleven.py testar`.
4. Gere as amostras das vozes padrão: `python elevenlabs/eleven.py amostras` e mande os links dos mp3 para ela ouvir.

## 4. Contas de imagem (perfil próprio do Chrome por conta)
Explique antes, em 2 linhas: "vai abrir uma janela do Chrome separada; você entra na conta e espera carregar; não clique em
Sair; a sessão fica guardada fora desta pasta". Avise do risco dos termos de uso (contas dedicadas).

**Gemini** (para cada conta; nome curto, ex. `principal`, `reserva1`):
`python gemini/gemini.py conta login NOME` → espere ela logar → `python gemini/gemini.py contas` deve mostrar `livre`.
Mais contas = mais imagens seguidas (rodízio automático no limite e na sessão caída).

**ChatGPT** (escolha com ela):
- janela própria: `python chatgpt/chatgpt.py conta login NOME` (entra e fecha a janela);
- ou cookies do Chrome normal: extensão **Cookie-Editor** → chatgpt.com logado → Export → JSON → salvar num arquivo →
  `python chatgpt/chatgpt.py conta importar NOME "<caminho do arquivo>"` (o script apaga o arquivo depois).
Confira com `python chatgpt/chatgpt.py contas` (mostra imagens restantes na janela de 24 h).

**Gemini por cookies colados** (`conta add`) não funciona desde nov/2026 (o Google exige o conjunto completo). Se ela pedir
"usar meus cookies" no Gemini, explique isso e use o `conta login`.

## 5. Google: Colab e Flow
1. A conta com Colab Pro precisa de um perfil no kit: se ainda não fez no passo 4, `python gemini/gemini.py conta login NOME`.
2. Ponha no `.env`: `CONTA_GOOGLE=NOME` (e, se ela quiser, `EMAIL_GOOGLE=`). Isso você pode escrever, porque não é segredo:
   edite só essa linha.
3. Colab CLI: `python -m pip install google-colab-cli` (o `--instalar` já instala). Login sem intervenção:
   `python modelos/video-ia/realista-dialogo/ferramentas/colab_auth.py` (abre o OAuth no perfil da conta e aprova sozinho).
   Confira com `colab usage` (mostra as unidades). Se o doutor avisar "colab.exe fora do PATH", ajude a pôr a pasta no PATH:
   os scripts `.sh` do Colab chamam `colab` direto.
   Se ela preferir rodar o Colab à mão no navegador, tudo bem: as receitas têm a "célula única" para colar.
4. Flow (opcional): `python flow/flow.py contas --rapido` com a mesma conta. Aceitar os termos de uma conta nova no Flow é
   com ela, na janela.

## 6. Hugging Face (só formato realista / LTX-2.5)
1. huggingface.co → criar conta → abrir huggingface.co/Lightricks/LTX-2.5 → **aceitar a licença**.
2. huggingface.co/settings/tokens → token de **leitura** → colar em `HF_TOKEN=` no `.env`.
3. `python doutor.py --rede`.

## 6b. RunPod (opcional: reserva quando o Colab está sem GPU)
Ofereça só se a pessoa já ficou sem GPU no Colab ou quer garantia. O Colab continua sendo sempre o primeiro.
1. runpod.io → criar conta → **Billing** → crédito (US$ 10 dão ~8-11 vídeos). Não criar pods pelo site.
2. **Settings > API Keys > Create API Key** (permissão **All**) → colar em `RUNPOD_API_KEY=` no `.env`.
3. `python gpu/runpod_gpu.py checar` (saldo e preços; não gasta). Teto de preço e outras opções: `gpu/LEIA-ME.md`.

## 7. Suno (só formato cantado)
O formato cantado usa o conector do Suno no claude.ai (Configurações → Conectores), quando disponível na conta dela. Sem o
conector, a alternativa é gerar a música no site suno.com à mão, baixar o mp3 e a letra, e seguir a receita a partir do
alinhamento. Explique isso e siga.

## 7b. Bancos do formato Conspira (opcional, ~1,4 GB)
Só se a pessoa quiser o formato Conspira (pergunte na rodada do §2). Kit veio pelo GitHub: `winget install GitHub.cli`,
`gh auth login` (ela faz no navegador) e `python dialogo/ferramentas/bancos.py baixar`. Veio por zip: já estão na pasta.
Depois: `cd dialogo/app && npm install`.

## 8. Fim
1. `python doutor.py --contas` → tudo ✅ (avisos ⚠️ de itens opcionais podem ficar).
2. Se não há marca: ofereça `/nova-marca`.
3. Resuma em 4-6 linhas o que ficou configurado e o limite de cada conta.
4. Abra a galeria de formatos (`python galeria/gerar_galeria.py --abrir`) e diga que, para começar, é só `/novo-video`.
5. `python proximo.py` e mostre a linha do modo: lembre que `/modo` troca e `/continuar` retoma qualquer coisa.
