"""Doutor do kit: confere se tudo está instalado e conectado, e diz como consertar o que faltar.

  python doutor.py              confere programas, pacotes, .env, marca e arquivos (não gasta nada, não abre navegador)
  python doutor.py --rede       + testa as chaves (ElevenLabs, Hugging Face) pela internet, sem gastar crédito
  python doutor.py --contas     + mostra o limite das contas do Gemini, ChatGPT e Flow (lê o status, não gera nada)
  python doutor.py --instalar   instala os pacotes Python, baixa o modelo de rosto do MediaPipe, copia as fontes do
                                Windows e cria o .env a partir do .env.example (se não existir)

Nunca imprime o valor de chaves ou cookies.
"""
import importlib, json, os, shutil, subprocess, sys, urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

OK, ERRO, AVISO = "✅", "❌", "⚠️ "
problemas = []
MEDIAPIPE_URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/"
                 "face_landmarker.task")
PACOTES = {  # módulo -> pacote do pip
    "gemini_webapi": "gemini-webapi", "playwright": "playwright", "curl_cffi": "curl_cffi", "PIL": "Pillow",
    "numpy": "numpy", "scipy": "scipy", "cv2": "opencv-python", "mediapipe": "mediapipe", "rembg": "rembg[cpu]",
    "requests": "requests", "faster_whisper": "faster-whisper", "edge_tts": "edge-tts", "yt_dlp": "yt-dlp",
    "ddgs": "ddgs", "gdown": "gdown",
}
PASTAS_FONTES = [RAIZ / "modelos/video-ia/fontes", RAIZ / "modelos/video-ia/ps2-dialogo/fontes",
                 RAIZ / "modelos/video-ia/realista-dialogo/fontes"]


def linha(estado, texto, conserto=""):
    print(f"  {estado} {texto}")
    if estado == ERRO:
        problemas.append((texto, conserto))
    elif conserto and estado == AVISO:
        print(f"      → {conserto}")


def chrome():
    for p in [os.environ.get("PROGRAMFILES", r"C:\Program Files"), os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
              os.environ.get("LOCALAPPDATA", "")]:
        c = Path(p) / "Google/Chrome/Application/chrome.exe"
        if c.exists():
            return c
    return shutil.which("chrome")


def colab_exe():
    from kit.config import env
    if env("COLAB_EXE") and Path(env("COLAB_EXE")).exists():
        return Path(env("COLAB_EXE"))
    w = shutil.which("colab")
    if w:
        return Path(w)
    base = Path(os.environ.get("APPDATA", "")) / "Python"
    achados = sorted(base.glob("Python3*/Scripts/colab.exe")) if base.exists() else []
    return achados[-1] if achados else None


def instalar():
    print("Instalando pacotes Python (pode levar alguns minutos)...")
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(RAIZ / "requirements.txt")], check=False)
    destino = RAIZ / "modelos/mediapipe/face_landmarker.task"
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        print("Baixando o modelo de rosto do MediaPipe...")
        urllib.request.urlretrieve(MEDIAPIPE_URL, destino)
    for f in ("segoeui.ttf", "arialbd.ttf"):
        win = Path("C:/Windows/Fonts") / f
        for pasta in PASTAS_FONTES:
            if win.exists() and pasta.exists() and not (pasta / f).exists():
                shutil.copy2(win, pasta / f)
    if not (RAIZ / ".env").exists():
        shutil.copy2(RAIZ / ".env.example", RAIZ / ".env")
        print("Criei o .env a partir do .env.example: preencha (a skill /configurar ajuda).")
    print("Pronto. Rodando a conferência...\n")


def conferir_programas():
    print("Programas")
    v = sys.version_info
    linha(OK if v >= (3, 11) else ERRO, f"Python {v.major}.{v.minor}", "instale o Python 3.11+ em python.org (marque 'Add to PATH')")
    for prog, dica in [("ffmpeg", "winget install Gyan.FFmpeg  (depois feche e abra o terminal)"),
                       ("ffprobe", "vem junto com o ffmpeg"),
                       ("git", "winget install Git.Git  (traz o Git Bash, usado pelos scripts .sh do Colab)"),
                       ("bash", "vem com o Git for Windows")]:
        linha(OK if shutil.which(prog) else ERRO, prog, dica)
    linha(OK if shutil.which("node") else AVISO, "Node.js (só para o vídeo automático / HyperFrames)",
          "winget install OpenJS.NodeJS.LTS")
    c = chrome()
    linha(OK if c else ERRO, "Google Chrome", "instale o Chrome: os logins do Gemini/ChatGPT/Flow usam perfis próprios dele")
    cx = colab_exe()
    linha(OK if cx else AVISO, "Colab CLI (colab.exe)", "python -m pip install google-colab-cli  (o Colab também pode ser rodado à mão no navegador)")
    if cx and not shutil.which("colab"):
        linha(AVISO, f"colab.exe fora do PATH ({cx.parent})",
              "os scripts .sh chamam 'colab': adicione essa pasta ao PATH do Windows (Configurações > Variáveis de ambiente)")


def conferir_pacotes():
    print("Pacotes Python")
    faltam = []
    for mod, pac in PACOTES.items():
        try:
            importlib.import_module(mod)
        except Exception:
            faltam.append(pac)
    if faltam:
        linha(ERRO, "faltam: " + ", ".join(faltam), "python doutor.py --instalar")
    else:
        linha(OK, f"{len(PACOTES)} pacotes instalados")


def conferir_env():
    from kit.config import env
    print(".env (segredos — só digo se existe, nunca o valor)")
    if not (RAIZ / ".env").exists():
        linha(ERRO, ".env não existe", "copy .env.example .env  (ou python doutor.py --instalar) e preencha com a skill /configurar")
        return
    for k, obrig, dica in [("ELEVENLABS_API_KEY", True, "elevenlabs.io > Developers > API Keys"),
                           ("MARCA", True, "rode a skill /nova-marca"),
                           ("CONTA_GOOGLE", False, "nome da conta Google com Colab Pro (gemini.py conta login NOME)"),
                           ("HF_TOKEN", False, "só para o LTX-2.5 (formato realista): huggingface.co/settings/tokens"),
                           ("RUNPOD_API_KEY", False, "reserva do Colab sem GPU (GPU alugada por hora): ver gpu/LEIA-ME.md")]:
        tem = bool(env(k))
        linha(OK if tem else (ERRO if obrig else AVISO), k + (" preenchido" if tem else " vazio"), dica)


def conferir_marca():
    from kit.config import env
    print("Marca ativa")
    slug = env("MARCA")
    if not slug:
        linha(ERRO, "nenhuma marca ativa", "rode a skill /nova-marca")
        return
    p = RAIZ / "marcas" / slug / "marca.json"
    if not p.exists():
        linha(ERRO, f"marcas/{slug}/marca.json não existe", "rode a skill /nova-marca")
        return
    try:
        m = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        linha(ERRO, f"marca.json inválido: {e}", "corrija o JSON")
        return
    linha(OK, f"{m.get('nome')} ({slug})")
    for k, arq in (m.get("arquivos") or {}).items():
        if arq and not k.startswith("_"):
            linha(OK if (p.parent / arq).exists() else ERRO, f"{k}: {arq}", f"ponha o arquivo em marcas/{slug}/{arq}")
    from datetime import date
    prods = [x for x in (m.get("produtos") or []) if x.get("id") and not x["id"].startswith("id-do-produto")]
    if not prods:
        linha(AVISO, "nenhum produto cadastrado", "rode /nova-marca com o link da landing page do produto")
    for x in prods:
        try:
            idade = (date.today() - date.fromisoformat(x.get("lido_em", ""))).days
        except ValueError:
            idade = None
        pag = p.parent / (x.get("fonte") or f"produtos/{x['id']}/pagina.md")
        if idade is None or not pag.exists():
            linha(AVISO, f"produto {x['id']}: sem leitura da página", "rode /nova-marca (atualizar produto)")
        elif idade > 14:
            linha(AVISO, f"produto {x['id']}: página lida há {idade} dias", "releia antes do próximo roteiro (preço e promessas mudam)")
        else:
            linha(OK, f"produto {x['id']}" + (" (principal)" if x["id"] == m.get("produto_principal") else "") + f", lido há {idade} dia(s)")
    if not m.get("pronuncia"):
        linha(AVISO, "sem regra de pronúncia", "se o nome da marca é estrangeiro ou inventado, teste com  python elevenlabs/eleven.py pronuncia")
    if not m.get("promessas_permitidas"):
        linha(AVISO, "sem promessas_permitidas", "leia o site e anote o que a marca promete de verdade (evita prometer o que ela não faz)")


def conferir_arquivos():
    print("Arquivos baixados")
    mp = RAIZ / "modelos/mediapipe/face_landmarker.task"
    linha(OK if mp.exists() else ERRO, "modelo de rosto do MediaPipe", "python doutor.py --instalar")
    # bancos do formato Conspira (mídia fora do git: release do GitHub, dialogo/ferramentas/bancos.py)
    try:
        g = json.loads((RAIZ / "dialogo/ganchos/indice.json").read_text(encoding="utf-8"))["ganchos"]
        faltam_g = [x["arquivo"] for x in g if not (RAIZ / "dialogo/ganchos" / x["arquivo"]).exists()]
        linha(OK if not faltam_g else AVISO, f"Conspira: ganchos {len(g) - len(faltam_g)}/{len(g)}",
              "python dialogo/ferramentas/bancos.py baixar  (ou copie a pasta dialogo/ do kit original)")
    except Exception:
        linha(AVISO, "Conspira: dialogo/ganchos/indice.json não encontrado")
    fundos = list((RAIZ / "dialogo/fundos").glob("*.mp4"))
    linha(OK if fundos else AVISO, f"Conspira: fundos de parkour {len(fundos)}", "python dialogo/ferramentas/bancos.py baixar  (ou copie a pasta dialogo/ do kit original)")
    pngs = list((RAIZ / "dialogo/elenco").glob("*/*/*.png"))
    linha(OK if pngs else AVISO, f"Conspira: poses do elenco {len(pngs)} PNG", "python dialogo/ferramentas/bancos.py baixar  (ou copie a pasta dialogo/ do kit original)")
    nm = (RAIZ / "dialogo/app/node_modules/remotion").exists()
    linha(OK if nm else AVISO, "Conspira: Remotion instalado" if nm else "Conspira: Remotion não instalado",
          "cd dialogo/app && npm install  (só para o formato Conspira)")
    falta_fonte = [str(p.relative_to(RAIZ)) for p in PASTAS_FONTES if not (p / "segoeui.ttf").exists()]
    linha(OK if not falta_fonte else AVISO, "fontes do Windows copiadas (Segoe UI, Arial Bold)", "python doutor.py --instalar")


def conferir_rede():
    from kit.config import env
    import requests
    print("Chaves (pela internet, sem gastar)")
    k = env("ELEVENLABS_API_KEY")
    if k:
        try:
            r = requests.get("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": k}, timeout=20)
            if r.ok:
                s = r.json()
                livre = s.get("character_limit", 0) - s.get("character_count", 0)
                linha(OK, f"ElevenLabs: plano {s.get('tier')}, {livre:,} créditos livres".replace(",", "."))
            else:
                linha(ERRO, f"ElevenLabs recusou a chave (HTTP {r.status_code})", "gere outra chave com as permissões do .env.example")
        except Exception as e:
            linha(AVISO, f"ElevenLabs sem resposta: {e}")
    t = env("HF_TOKEN")
    if t:
        try:
            r = requests.get("https://huggingface.co/api/whoami-v2", headers={"Authorization": f"Bearer {t}"}, timeout=20)
            linha(OK if r.ok else ERRO, "Hugging Face: token " + ("válido" if r.ok else f"recusado (HTTP {r.status_code})"),
                  "crie um token de leitura em huggingface.co/settings/tokens")
            r2 = requests.head("https://huggingface.co/api/models/Lightricks/LTX-2.5", headers={"Authorization": f"Bearer {t}"}, timeout=20)
            if not r2.ok:
                linha(AVISO, "não consegui confirmar o acesso ao LTX-2.5", "aceite a licença em huggingface.co/Lightricks/LTX-2.5")
        except Exception as e:
            linha(AVISO, f"Hugging Face sem resposta: {e}")
    cx = colab_exe()
    if cx:
        r = subprocess.run([str(cx), "usage"], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        saida = (r.stdout + r.stderr).strip().splitlines()
        logado = r.returncode == 0 and not any("accounts.google.com" in l for l in saida)
        linha(OK if logado else AVISO, "Colab CLI: " + (saida[-1][:90] if logado and saida else "não logado"),
              "python <um projeto>/ferramentas/colab_auth.py  (ou peça à skill /configurar)")


def conferir_contas():
    print("Contas pelo navegador (só leitura do limite)")
    for nome, cmd in [("Gemini", [sys.executable, "gemini/gemini.py", "contas"]),
                      ("ChatGPT", [sys.executable, "chatgpt/chatgpt.py", "contas"]),
                      ("Flow", [sys.executable, "flow/flow.py", "contas", "--rapido"])]:
        try:
            r = subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
            out = (r.stdout or r.stderr).strip()
            print(f"  --- {nome} ---")
            print("\n".join("    " + l for l in out.splitlines()[-12:]) or "    (sem contas cadastradas)")
        except subprocess.TimeoutExpired:
            linha(AVISO, f"{nome}: demorou demais para responder")


def main():
    if "--instalar" in sys.argv:
        instalar()
    print(f"Doutor do kit — {RAIZ}\n")
    conferir_programas(); print()
    conferir_pacotes(); print()
    conferir_env(); print()
    conferir_marca(); print()
    conferir_arquivos(); print()
    if "--rede" in sys.argv or "--contas" in sys.argv:
        conferir_rede(); print()
    if "--contas" in sys.argv:
        conferir_contas(); print()
    if problemas:
        print(f"{ERRO} {len(problemas)} coisa(s) para consertar:")
        for t, c in problemas:
            print(f"   - {t}" + (f"\n       → {c}" if c else ""))
        sys.exit(1)
    print(f"{OK} Tudo certo para começar.")


if __name__ == "__main__":
    main()
