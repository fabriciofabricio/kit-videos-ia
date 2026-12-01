# Colab pela linha de comando (Colab CLI oficial do Google) — validado no ia5 (24/11/2026)

> **Nota do kit:** esta receita foi escrita durante os vídeos reais que a validaram (pastas `ia1`…`ia6`, `cr01`…`cr10`,
> marcas como Faciality e Alma da Roça). Esses projetos **não vêm no kit**: os nomes mostram de onde veio cada regra.
> Onde se lê "o usuário", leia "quem pede o vídeo". Marca, site, logos e pronúncia vêm de `marcas/<marca>/marca.json`.

Substitui "subir no Drive + abrir o notebook + clicar nas células". O Claude faz tudo sozinho, sem navegador.

## Instalação e login (uma vez)
- `python -m pip install google-colab-cli` → `colab.exe` (na pasta Scripts do seu Python; o doutor.py acha)
  (o README diz "só Linux/macOS", mas no Windows os comandos abaixo funcionaram).
- Login sem intervenção: `python <projeto>/ferramentas/colab_auth.py` — roda `colab usage`, abre o link de OAuth no Chrome do
  perfil `%USERPROFILE%\.gemini-lote\perfis\SUA_CONTA_PRO` (conta com o **Colab Pro**), aprova e devolve o código.
  O token fica no keyring do Windows (serviço `google-colab-cli`).

## Uso (no Git Bash use `export MSYS_NO_PATHCONV=1`, senão `/content/...` vira caminho do Windows)
| O quê | Comando |
|---|---|
| Saldo de unidades | `colab usage` |
| Máquina A100 (se der "Service Unavailable", tente de novo; plano B `--gpu L4`) | `colab new -s ia5 --gpu A100` |
| Mandar arquivo | `colab upload -s ia5 local.zip /content/ia5/local.zip` |
| Rodar comando | `printf '%s\n' '!comando' \| colab exec -s ia5 --timeout 0` |
| Trabalho longo | `'!cd /content/ia5 && (python x.py > log.txt 2>&1) > /dev/null 2>&1 &'` (o exec fica preso enquanto roda; o progresso se lê baixando o log) |
| Ler o log / baixar resultado | `colab download -s ia5 /content/ia5/log.txt local.txt` (usa a API de arquivos, funciona com o kernel ocupado) |
| Desligar (para de gastar) | `colab stop -s ia5` |

O `ia1_pipeline.py` roda igual fora do Drive: `IA1_DRIVE=/content/ia5 python ia1_pipeline.py setup --grupo doutor` e depois `falas`.
Medido no ia5: setup ~10 min (30 GB de modelos); InfiniteTalk ~80 s por bloco de 81 quadros (3,2 s de vídeo) na A100.

## Sem GPU no Colab: RunPod (validado em 01/12/2026)
Quando as 5 tentativas (A100 x3, L4 x2) falham, o `colab_rodar.sh` em modo `auto` aluga uma GPU no RunPod e roda o mesmo
lote, com o mesmo zip e os mesmos comandos, por SSH em vez da Colab CLI. Exige `RUNPOD_API_KEY` no `.env`. Use `--motor colab`
para nunca alugar. Teste medido: L40S a US$ 1,09/h, setup 3,4 min, lote curto inteiro por US$ 0,23. Guia: `gpu/LEIA-ME.md`.

