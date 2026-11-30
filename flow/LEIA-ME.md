# Vídeo pelo Google Flow (no navegador, sem API)

Script: `flow/flow.py`. Faz tudo num **Chrome de verdade**, com o perfil Google da conta (os mesmos perfis do `gemini.py`,
em `%USERPROFILE%\.gemini-lote\perfis\NOME`, já logados). Validado em 26/11/2026 na conta Pro `SUA_CONTA_PRO`.

## Como o Flow funciona agora (nov/2026)
- Endereço: `flow.google.com` (o `labs.google/fx/tools/flow` redireciona).
- A geração passa pelo **agente** do projeto (chat à direita). O script sobe a imagem da cena, manda o pedido, e o agente
  responde **"Quer que eu inicie essa 1 geração de vídeo, que custa N créditos?"** com Aprovar / Rejeitar.
  O script lê o custo, **só aprova se couber no teto** e depois confere o saldo antes/depois (gasto real).
- Modelos de vídeo (Configurações do agente > Padrões de vídeo): **Omni 1.2 Flash** (padrão, escolhido pelo usuário),
  Omni 1.1 Flash, Veo 3.1 Lite, Veo 3.1 Fast e Veo 3.1 Quality. Os três marcados "disponível até 5 de dez." (Omni 1.1, Veo Fast,
  Veo Quality) somem depois de 05/12/2026.
- Custo medido: **Omni 1.2 Flash = 3 créditos por segundo** (3 s = 9 créditos). Mínimo de 3 s para imagem → vídeo.
- Custo medido (27/11/2026, `--orcar`): **Veo 3.1 - Lite = 10 créditos por clipe** (só aceita 8 s; 1,25/s, o mais barato) e
  Veo 3.1 - Fast = 20 por clipe de 8 s. O nome no menu tem hífen: `"Veo 3.1 - Lite"`. **Para diálogo, use o Veo 3.1 - Lite**:
  ele gera fala com lip-sync em pt-BR (cr01 v2, aprovado pelo usuário). A voz do Veo muda a cada clipe: troque pela voz do
  personagem com o voice changer do ElevenLabs (`flow/exemplo-dialogo-flow/voz_flow.py`: audio-isolation + speech-to-speech, mesmo tempo).
- Prompt de diálogo curto e no formato `ele faz X e diz em Brazilian Portuguese: "..."`. Uma lista de regras de áudio
  ("Audio: only the spoken words, no music, no subtitles...") deu "Falha ao gerar áudio".

## Diálogo no Veo: regras de enquadramento (cr06 v2, reprovado pelo usuário no começo)
- **Dois rostos de frente no quadro + fala = o Veo faz OS DOIS falarem** (mesmo com "the other man keeps his mouth closed").
  A troca de voz junta as duas falas na voz de um só: áudio sobreposto e falas desconexas. Plano aberto com duas pessoas
  de frente: use **só sem fala** (ambientação, reação). Para falar: close de uma pessoa ou por cima do ombro (o outro de
  costas/desfocado) — esses funcionaram.
- **Foto/rosto em TV, quadro ou celular no plano = o Veo anima a boca da foto** (às vezes é a foto que "fala"). Mostre a
  foto como imagem parada com zoom lento na montagem, não como clipe do Veo.

## Montagem: conferir a sincronia ANTES de entregar (cr06 v2: o usuário pegou "legenda e áudio desconexos")
- O passo final num comando ÚNICO do ffmpeg (legenda + setpts + atempo + loudnorm + `-shortest`) **descartou 6 s de áudio**
  no meio do vídeo (provável gatilho: segmento de imagem parada `yuvj420p` no concat). Tudo depois ficou 6 s adiantado.
  Faça em passos separados (áudio → vídeo → juntar com `-c:v copy`), como em `flow/exemplo-dialogo-flow/montar_flow.py`, que já confere
  no fim (`conferir_final`: áudio do mp4 = referência em janelas de 5 s; senão, para).
- `python flow/conferir_montagem.py <pasta flow-v2> <final.mp4> <velocidade>`: defasagem do áudio final x voz do Veo em cada
  plano de fala (precisa de `render/planos.json`). Tudo em 0,000 s = sincronizado.
- Medir boca (MediaPipe) x energia da voz NÃO serve para isso: acusa defasagem até nos clipes originais do Veo.

## Falhas que o script já reconhece e refaz sozinho (até 3 tentativas por vídeo)
- **Cartão de falha na grade** ("Falha ao gerar áudio...", "Não foi possível gerar o vídeo..."): todos dizem "Você vai
  receber um reembolso"; o script conta esses cartões. O Flow devolve os créditos (pode levar alguns minutos).
- **Anexo errado**: "Incluir no comando" inclui o item ATIVO da lista de recursos (classe `asset-item-active`, o do painel
  de detalhe; `aria-selected` não muda nunca), e a imagem recém-enviada NÃO fica ativa: ficava o item anterior (último vídeo
  gerado ou a imagem da cena anterior). Agora o script clica na imagem enviada e confere que ela é a ativa; se o agente falar em
  "attached video"/"video's frame", rejeita; e, depois de baixar, compara o 1º quadro com a imagem pedida (correlação < 0,7 =
  vai para `<saida>/_anexo_errado/` e refaz). Conferência avulsa de um lote: `cr01/flow-v2/conferir_inicio.py`.
- **Agente sem confirmação** (respondeu com perguntas ou "Algo deu errado"): nova sessão e de novo.
- **"A geração expirou"**: também é cartão de reembolso → refaz.
- **"Falha ao gerar áudio" repetida**: a tentativa seguinte usa um **prompt simplificado** (só a pessoa + a fala, a partir do
  campo `fala` do lote, ou `prompt_simples` se houver). Emoção forte, choro, grito e listas de instruções derrubam o áudio.
- **Frase que o áudio do Veo recusa SEMPRE** (com qualquer imagem e prompt): cr06 "E funcionou rápido assim?" e "Para,
  mentira! Coloca a foto dele aí na tela." (mais de 10 tentativas reembolsadas). Conserto: reescrever a fala com o mesmo
  sentido. Deixe uma 2ª variação da fala em `"prompt_simples"` no lote: o script troca sozinho depois da 1ª falha de áudio.
  Se suspeitar da imagem, `"imagem_alternativa"` faz a repescagem trocar a imagem.
- **Esgotou as 4 tentativas**: o vídeo volta UMA vez para o **fim da fila** (repescagem) com prompt simplificado. Só depois
  disso aparece em "FALHARAM" no resumo. O usuário quer que eu detecte e conserte erros sozinho, sem esperar print.
- Conta Pro: 1.050 créditos/mês (renova dia 13). Saída: **720×1280, 24 fps, com som**, baixada no "720p Tamanho original"
  (o 1080p/4K "aprimorada" não é usado). Marca-d'água visível: desligada na conta.
- Um teste de 3 s levou ~50 s do pedido ao MP4.

## Regra do usuário: duração consciente
Cada vídeo tem a **sua** `duracao` no lote: o tempo que a ação da cena precisa, não o máximo. O custo cresce por segundo.
Antes de gerar um lote grande, rode `--orcar` e mostre o total ao usuário.

## Comandos (na raiz do kit)
```
python flow/flow.py contas                     saldo de cada conta (abre o Chrome de cada perfil); --rapido = última leitura
python flow/flow.py lote iaN/lote-flow.json --orcar    vai até a confirmação, anota o custo e REJEITA (não gasta)
python flow/flow.py lote iaN/lote-flow.json            gera; pula os que já existem
      --so C01,C02   --refazer (antigo vai para <saida>/_substituidos/)   --conta NOME
```
Teste: `python flow/flow.py lote flow/teste/lote-flow.json` (N01 do ia6, 3 s, 9 créditos).

## Formato do lote (`iaN/lote-flow.json`)
```json
{
  "nome": "ia7",                  // vira o projeto "lote ia7" no Flow (um por conta; guardado em .flow-lote/projetos.json)
  "modelo": "Omni 1.2 Flash",     // texto exato do rádio em "Padrões de vídeo"
  "formato": "9:16",              // 9:16 ou 16:9
  "imagens": "imagens",           // pasta das imagens (relativa ao lote)
  "saida": "videos",              // pasta dos MP4 (relativa ao lote)
  "teto_total": 300,              // opcional: para o lote se o gasto somado passaria disso
  "teto_creditos": 20,            // opcional: teto por vídeo (padrão: 3 créditos/s x duração + 2 para o Omni 1.2 Flash)
  "videos": [
    {"codigo": "C01", "imagem": "C01", "duracao": 4,
     "prompt": "Motion: ... (só a ação e a câmera, em inglês)"}
  ]
}
```
`imagem` aceita código (procura `<imagens>/C01.jpg|png|webp`) ou caminho relativo ao lote. Modelo sem custo conhecido no
script (`CUSTO_S`) exige `teto_creditos`: descubra com `--orcar`.

## Registros (fora do projeto, em `%USERPROFILE%\.flow-lote\`)
- `historico.csv`: uma linha por vídeo (duração pedida e real, custo avisado, saldo antes/depois, gasto real, resultado).
- `projetos.json`: o projeto do Flow de cada lote/conta. `saldos.json`: última leitura do `contas`.

## Primeira vez numa conta
O Flow mostra boas-vindas e a **Política de Privacidade** (aceite manual, pelo usuário) e, no 1º upload, "Direitos de uso desta
imagem" (o script clica **Concordo** sozinho: autorizado pelo usuário em 26/11/2026). Para preparar outra conta: abra o Chrome
desse perfil no Flow e aceite os avisos.

## Cuidados
- O script conecta ao Chrome do perfil se ele já estiver aberto com porta de depuração; senão abre um **visível** (o Flow usa
  reCAPTCHA) e o fecha no fim. Uma janela do perfil aberta **sem** porta (ex.: `gemini.py conta login`) impede: feche-a.
- A confirmação do agente tem de ficar em **"Sempre"** (o script confere): é ela que permite ler o custo antes de gastar.
  Nunca use "Sempre aprovar no projeto".
- O Flow muda de interface com frequência; os seletores são pelos nomes acessíveis em português (conta em pt-BR).
