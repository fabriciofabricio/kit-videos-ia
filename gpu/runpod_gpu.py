"""RunPod: GPU alugada como reserva (ou substituta) do Colab, para o MESMO lote do ia1_pipeline.py.

O colab_rodar.sh de cada projeto chama este script quando o motor é "runpod" (ou "auto" e o Colab não tem GPU).
Só biblioteca padrão. Chave: linha RUNPOD_API_KEY=... no .env da raiz do kit (nunca no chat).

Comandos:
  python gpu/runpod_gpu.py checar                 # confere a chave, mostra saldo, pods ligados e preço/estoque das GPUs
  python gpu/runpod_gpu.py ligar --nome ia9       # aluga a 1ª GPU livre da lista, espera o SSH e imprime:  PRONTO <pod> <ip> <porta> <US$/h> <gpu>
  python gpu/runpod_gpu.py estado --pod ID        # status e custo até agora
  python gpu/runpod_gpu.py desligar --pod ID      # APAGA o pod (para de cobrar tudo)
  python gpu/runpod_gpu.py parar --pod ID         # só para (GPU solta; o disco /workspace fica, cobra centavos/mês)
  python gpu/runpod_gpu.py listar                 # pods da conta (achar algum esquecido ligado)

Opções no .env (todas opcionais):
  RUNPOD_GPUS=NVIDIA A100 80GB PCIe,NVIDIA L40S   # ordem de preferência (padrão: lista GPUS abaixo)
  RUNPOD_MAX_HORA=3.0                             # não aluga GPU acima deste preço (US$/h)
  RUNPOD_IMAGEM=runpod/pytorch:...                # imagem Docker (precisa de python+torch+CUDA e sshd)
  RUNPOD_DISCO=200                                # GB de disco do contêiner (modelos ficam aqui)
"""
import argparse, json, os, socket, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

for _f in (sys.stdout, sys.stderr):                      # acentos certos no terminal do Windows
    try:
        _f.reconfigure(encoding="utf-8")
    except Exception:
        pass
RAIZ = Path(__file__).resolve().parent.parent           # raiz do kit
API = "https://api.runpod.io/graphql"
CHAVE_SSH = Path.home() / ".ssh" / "runpod_ed25519"

# >= 40 GB de VRAM (LatentSync pede ~18 GB; Wan 2.2 14B e LTX-2.5 rodam folgados). Ordem = custo/benefício
# (preços vistos no painel em 01/12/2026, Secure): L40S 1,09 | A100 2,09-2,19 | RTX PRO 6000 2,69 | A6000 0,69 | A40 0,59 (lentas).
# Nome que a API não reconhece só gera um aviso e passa para o próximo; `checar` lista os ids exatos.
GPUS = [
    "NVIDIA L40S",
    "NVIDIA L40",
    "NVIDIA A100 80GB PCIe",
    "NVIDIA A100-SXM4-80GB",
    "NVIDIA RTX PRO 6000 Blackwell Server Edition",
    "NVIDIA RTX PRO 6000 Blackwell Workstation Edition",
    "NVIDIA RTX 6000 Ada Generation",
    "NVIDIA RTX A6000",
    "NVIDIA A40",
]
IMAGEM = "runpod/pytorch:2.8.0-py3.11-cuda12.8.1-cudnn-devel-ubuntu22.04"


def env():
    d = {}
    f = RAIZ / ".env"
    if f.exists():
        for linha in f.read_text(encoding="utf-8", errors="ignore").splitlines():
            if "=" in linha and not linha.lstrip().startswith("#"):
                k, v = linha.split("=", 1)
                d[k.strip()] = v.strip().strip('"').strip("'")
    d.update({k: v for k, v in os.environ.items() if k.startswith("RUNPOD_")})
    return d


CFG = env()


def chave():
    k = CFG.get("RUNPOD_API_KEY", "")
    if not k:
        sys.exit("falta RUNPOD_API_KEY no .env (raiz do kit) (crie em runpod.io > Settings > API Keys)")
    return k


def gql(query, variaveis=None):
    corpo = json.dumps({"query": query, "variables": variaveis or {}}).encode()
    req = urllib.request.Request(API, data=corpo, headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {chave()}", "User-Agent": "gpu-runner/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            resp = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        texto = e.read().decode(errors="ignore")[:400]
        if e.code in (401, 403):
            sys.exit(f"RunPod recusou a chave (HTTP {e.code}). Confira RUNPOD_API_KEY no .env. {texto}")
        raise RuntimeError(f"HTTP {e.code}: {texto}")
    if resp.get("errors"):
        raise RuntimeError("; ".join(x.get("message", str(x)) for x in resp["errors"]))
    return resp.get("data") or {}


# ---------------------------------------------------------------- consultas
def precos():
    """{gpu_id: (US$/h sob demanda, estoque, VRAM)}; vazio se a API mudar (não impede de alugar)."""
    try:
        d = gql("query { gpuTypes { id memoryInGb lowestPrice(input: {gpuCount: 1}) { uninterruptablePrice stockStatus } } }")
    except Exception as e:
        print(f"(não consegui ler os preços: {e})", flush=True)
        return {}
    out = {}
    for g in d.get("gpuTypes") or []:
        lp = g.get("lowestPrice") or {}
        out[g["id"]] = (lp.get("uninterruptablePrice"), lp.get("stockStatus"), g.get("memoryInGb"))
    return out


def pod(pid):
    d = gql("""query($id: String!) { pod(input: {podId: $id}) { id name desiredStatus costPerHr
        machine { gpuDisplayName } runtime { uptimeInSeconds ports { ip isIpPublic privatePort publicPort type } } } }""",
            {"id": pid})
    return d.get("pod")


def meus_pods():
    d = gql("query { myself { clientBalance currentSpendPerHr pods { id name desiredStatus costPerHr runtime { uptimeInSeconds } } } }")
    return d.get("myself") or {}


# ---------------------------------------------------------------- ssh
def chave_ssh():
    if not CHAVE_SSH.exists():
        CHAVE_SSH.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "runpod-shorts", "-f", str(CHAVE_SSH)], check=True)
    return Path(str(CHAVE_SSH) + ".pub").read_text().strip()


def ssh_ok(ip, porta):
    try:
        socket.create_connection((ip, porta), timeout=5).close()
    except OSError:
        return False
    r = subprocess.run(["ssh", "-i", str(CHAVE_SSH), "-p", str(porta), "-o", "StrictHostKeyChecking=no",
                        "-o", "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=10", "-o", "LogLevel=ERROR",
                        "-o", "BatchMode=yes", f"root@{ip}", "nvidia-smi --query-gpu=name --format=csv,noheader"],
                       capture_output=True, text=True, timeout=40)
    return r.returncode == 0 and r.stdout.strip() != ""


# ---------------------------------------------------------------- ações
def ligar(a):
    pub = chave_ssh()
    lista = [g.strip() for g in CFG.get("RUNPOD_GPUS", "").split(",") if g.strip()] or GPUS
    teto = float(CFG.get("RUNPOD_MAX_HORA", "3.0"))
    tabela = precos()
    entrada = {
        "cloudType": "ALL", "gpuCount": 1, "name": a.nome[:60], "imageName": CFG.get("RUNPOD_IMAGEM", IMAGEM),
        "containerDiskInGb": int(CFG.get("RUNPOD_DISCO", "200")), "volumeInGb": 30, "volumeMountPath": "/workspace",
        "minVcpuCount": 8, "minMemoryInGb": 48, "ports": "22/tcp", "supportPublicIp": True, "startSsh": True,
        "env": [{"key": "PUBLIC_KEY", "value": pub}],
    }
    for g in lista:
        preco, estoque, _ = tabela.get(g, (None, None, None))
        if preco and preco > teto:
            print(f"{g}: US$ {preco:.2f}/h acima do teto (RUNPOD_MAX_HORA={teto}); pulando", flush=True)
            continue
        try:
            d = gql("mutation($e: PodFindAndDeployOnDemandInput!) { podFindAndDeployOnDemand(input: $e) { id costPerHr } }",
                    {"e": dict(entrada, gpuTypeId=g)})
        except RuntimeError as e:
            print(f"{g}: {str(e)[:120]}", flush=True)
            continue
        p = d.get("podFindAndDeployOnDemand") or {}
        pid = p.get("id")
        if not pid:
            print(f"{g}: sem máquina", flush=True)
            continue
        custo = p.get("costPerHr") or preco or 0
        if custo and custo > teto:
            print(f"{g}: saiu a US$ {custo}/h, acima do teto; apagando", flush=True)
            desligar_id(pid)
            continue
        print(f"{g}: pod {pid} criado (US$ {custo}/h); esperando ligar e o SSH responder...", flush=True)
        ip = porta = None
        t0 = time.time()
        while time.time() - t0 < a.espera * 60:
            try:
                info = pod(pid) or {}
            except Exception:
                info = {}
            for pt in ((info.get("runtime") or {}).get("ports") or []):
                if pt.get("privatePort") == 22 and pt.get("isIpPublic"):
                    ip, porta = pt["ip"], pt["publicPort"]
            if ip and ssh_ok(ip, porta):
                print(f"PRONTO {pid} {ip} {porta} {custo} {g.replace(' ', '_')}", flush=True)
                return
            time.sleep(10)
        print(f"{g}: o pod não ficou acessível em {a.espera} min; apagando e tentando a próxima GPU", flush=True)
        desligar_id(pid)
    sys.exit("RunPod: nenhuma GPU da lista disponível agora (ou todas acima do teto)")


def desligar_id(pid):
    for k in range(3):
        try:
            gql("mutation($id: String!) { podTerminate(input: {podId: $id}) }", {"id": pid})
            return True
        except Exception as e:
            print(f"(falha ao apagar {pid}: {e}; tentativa {k + 1}/3)", flush=True)
            time.sleep(5)
    return False


def custo_texto(info):
    up = ((info or {}).get("runtime") or {}).get("uptimeInSeconds") or 0
    h = (info or {}).get("costPerHr") or 0
    return f"{up / 3600:.2f} h x US$ {h}/h = ~US$ {up / 3600 * h:.2f}"


def cmd_desligar(a):
    try:
        info = pod(a.pod)
        if info:
            print("custo desta sessão:", custo_texto(info))
    except Exception:
        pass
    print("pod apagado" if desligar_id(a.pod) else f"NÃO consegui apagar o pod {a.pod}: apague em runpod.io/console/pods")


def cmd_parar(a):
    gql("mutation($id: String!) { podStop(input: {podId: $id}) { id desiredStatus } }", {"id": a.pod})
    print("pod parado (GPU solta; /workspace guardado)")


def cmd_estado(a):
    info = pod(a.pod)
    if not info:
        sys.exit("pod não existe")
    print(info.get("desiredStatus"), (info.get("machine") or {}).get("gpuDisplayName"), "|", custo_texto(info))


def cmd_listar(a):
    m = meus_pods()
    print(f"saldo: US$ {m.get('clientBalance')}  | gastando agora: US$ {m.get('currentSpendPerHr')}/h")
    for p in m.get("pods") or []:
        up = ((p.get("runtime") or {}).get("uptimeInSeconds") or 0) / 3600
        print(f"  {p['id']}  {p.get('name')}  {p.get('desiredStatus')}  US$ {p.get('costPerHr')}/h  ligado há {up:.1f} h")


def cmd_checar(a):
    cmd_listar(a)
    tabela = precos()
    lista = [g.strip() for g in CFG.get("RUNPOD_GPUS", "").split(",") if g.strip()] or GPUS
    print(f"\nGPUs da lista (teto US$ {CFG.get('RUNPOD_MAX_HORA', '3.0')}/h):")
    for g in lista:
        preco, estoque, vram = tabela.get(g, (None, None, None))
        print(f"  {g:50s} {str(vram or '?'):>4} GB  US$ {preco if preco is not None else '?'}/h  estoque: {estoque or '-'}"
              + ("" if not tabela or g in tabela else "   <- id NÃO existe na API"))
    outras = sorted((v[0] or 99, k, v) for k, v in tabela.items() if k not in lista and (v[2] or 0) >= 40)
    if outras:
        print("\nOutras GPUs >= 40 GB na API (para pôr em RUNPOD_GPUS, se quiser):")
        for _, k, (preco, estoque, vram) in outras:
            print(f"  {k:50s} {vram:>4} GB  US$ {preco if preco is not None else '?'}/h  estoque: {estoque or '-'}")
    print(f"\nchave SSH: {CHAVE_SSH} ({'ok' if CHAVE_SSH.exists() else 'será criada no 1º ligar'})")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("ligar"); s.add_argument("--nome", required=True); s.add_argument("--espera", type=int, default=12)
    s.set_defaults(f=ligar)
    for n, f in (("desligar", cmd_desligar), ("parar", cmd_parar), ("estado", cmd_estado)):
        s = sub.add_parser(n); s.add_argument("--pod", required=True); s.set_defaults(f=f)
    sub.add_parser("listar").set_defaults(f=cmd_listar)
    sub.add_parser("checar").set_defaults(f=cmd_checar)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
