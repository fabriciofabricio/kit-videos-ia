"""Vertente IA — gera no Colab, headless (ComfyUI), cada cena com o MELHOR MODELO OPEN SOURCE para ela.

O modelo de cada cena vem do campo "modelo" do cenas.json, escolhido ANTES pelo ferramentas/escolher_modelo.py
(regras em docs/MODELOS-POR-CENA.md):
  wan22     Wan 2.2 I2V 14B + LoRA lightx2v 4 passos (rápido; padrão; com "ultimo" = primeiro + último quadro)
  wan22_hq  Wan 2.2 I2V 14B completo, 20 passos, CFG 3.5 (física fina: líquidos, mãos, tecido, objetos entrando)
  ltx25     LTX-2.5 22B destilado (Lightricks): até 20 s por clipe, 24 fps, áudio nativo, câmera e realismo
  (lip-sync continua no InfiniteTalk: comandos `doutor` e `falas`)

Uso no Colab (o notebook ia1_colab.ipynb chama estes comandos):
  python ia1_pipeline.py setup                 # ComfyUI + SÓ os modelos que o cenas.json pede + entrada (~10-20 min)
  python ia1_pipeline.py checar                # confere se os workflows batem com os nós do ComfyUI (sem gastar GPU)
  python ia1_pipeline.py cenas [--so C05,C11] [--takes 2] [--seed 1000] [--modelo wan22] [--res 480x864]
  python ia1_pipeline.py doutor [--res 480x640]
  python ia1_pipeline.py falas [--so F01,F05] [--res 480x848] [--refazer]   # falas.json: plano + áudio de cada fala
Tudo é salvo em DRIVE/saida. Se a sessão cair, rode o mesmo comando de novo: o que já existe é pulado.
LTX-2.5 é "gated" no Hugging Face: aceite a licença em huggingface.co/Lightricks/LTX-2.5 e deixe o token em HF_TOKEN
(segredo do Colab) ou em DRIVE/hf_token.txt. Sem token, ou se o LTX falhar, a cena cai para o Wan 2.2 e o lote segue.
"""
import argparse, json, os, shutil, subprocess, sys, time, urllib.request, zipfile
from pathlib import Path

# pasta do projeto no Drive = pasta onde este script foi colocado (Meu Drive/ia1, Meu Drive/ia2, ...)
DRIVE = Path(os.environ.get("IA1_DRIVE") or Path(__file__).resolve().parent)
COMFY = Path("/content/ComfyUI")
ENTRADA = Path("/content/ia1_entrada")
SAIDA = DRIVE / "saida"
URL = "http://127.0.0.1:8188"

HF22 = "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files"
HF21 = "https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files"
LTX = "https://huggingface.co/Lightricks/LTX-2.5/resolve/main"
MODELOS = {
    "wan22": [
        ("diffusion_models", f"{HF22}/diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors"),
        ("diffusion_models", f"{HF22}/diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors"),
        ("loras", f"{HF22}/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors"),
        ("loras", f"{HF22}/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors"),
        ("vae", f"{HF22}/vae/wan_2.1_vae.safetensors"),
        ("text_encoders", f"{HF21}/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors"),
    ],
    "ltx25": [   # repositório gated: precisa de HF_TOKEN com a licença aceita
        ("diffusion_models", f"{LTX}/diffusion_models/ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors"),
        ("text_encoders", f"{LTX}/text_encoders/gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors"),
        ("vae", f"{LTX}/vae/ltx-2.5-video-vae-bf16.safetensors"),
        ("vae", f"{LTX}/vae/ltx-2.5-audio-vae-bf16.safetensors"),
        ("latent_upscale_models", f"{LTX}/latent_upscale_models/ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors"),
    ],
    "doutor": [
        ("diffusion_models", "https://huggingface.co/Kijai/WanVideo_comfy_fp8_scaled/resolve/main/I2V/Wan2_1-I2V-14B-480p_fp8_e4m3fn_scaled_KJ.safetensors"),
        ("model_patches", f"{HF21}/model_patches/wan2.1_infiniteTalk_single_fp16.safetensors"),
        ("model_patches", f"{HF21}/model_patches/wan2.1_infiniteTalk_multi_fp16.safetensors"),
        ("audio_encoders", "https://huggingface.co/Kijai/wav2vec2_safetensors/resolve/main/wav2vec2-chinese-base_fp16.safetensors"),
        ("loras", "https://huggingface.co/Kijai/WanVideo_comfy/resolve/main/Lightx2v/lightx2v_I2V_14B_480p_cfg_step_distill_rank64_bf16.safetensors"),
        ("vae", f"{HF22}/vae/wan_2.1_vae.safetensors"),
        ("text_encoders", f"{HF21}/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors"),
    ],
}
MODELOS["cenas"] = MODELOS["wan22"]          # nome antigo do grupo (setup --grupo cenas)

# perfil de cada modelo de cena: grupo de arquivos, resolução padrão (vertical), fps nativo e limites de quadros
PERFIL = {
    "wan22":    {"grupo": "wan22", "res": "480x864", "fps": 16, "min": 33, "max": 121, "passo": 4},
    "wan22_hq": {"grupo": "wan22", "res": "480x864", "fps": 16, "min": 33, "max": 121, "passo": 4},
    "ltx25":    {"grupo": "ltx25", "res": "576x1024", "fps": 24, "min": 49, "max": 481, "passo": 8},
}
PADRAO = "wan22"

NEG = ("色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，"
       "多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，静止不动的画面，杂乱的背景，三条腿，背景人很多，倒着走")
NEG_LTX = "blurry, low quality, distorted, deformed hands, extra fingers, warped face, flicker, jitter, watermark, text, subtitles"
ESTILO = ", premium 3D animated feature film style, smooth natural motion, consistent character design, high detail"

# nós próprios: carregar os últimos quadros do bloco anterior e salvar quadros (para o doutor em blocos)
NOS_IA1 = r'''
import os, glob, numpy as np, torch
from PIL import Image

class IA1LoadLastFrames:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"folder": ("STRING", {"default": ""}), "last_n": ("INT", {"default": 9, "min": 1, "max": 64})}}
    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "run"
    CATEGORY = "ia1"
    @classmethod
    def IS_CHANGED(cls, **kw):
        return float("nan")
    def run(self, folder, last_n):
        files = sorted(glob.glob(os.path.join(folder, "*.png")))[-last_n:]
        imgs = [torch.from_numpy(np.array(Image.open(f).convert("RGB")).astype(np.float32) / 255.0) for f in files]
        return (torch.stack(imgs),)

class IA1SaveFrames:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"images": ("IMAGE",), "folder": ("STRING", {"default": ""}),
                             "skip_first": ("INT", {"default": 0, "min": 0, "max": 64}),
                             "start_index": ("INT", {"default": 0, "min": 0, "max": 10000000})}}
    RETURN_TYPES = ()
    FUNCTION = "run"
    OUTPUT_NODE = True
    CATEGORY = "ia1"
    def run(self, images, folder, skip_first, start_index):
        os.makedirs(folder, exist_ok=True)
        for i, im in enumerate(images[skip_first:]):
            arr = (im.cpu().numpy() * 255.0).clip(0, 255).astype(np.uint8)
            Image.fromarray(arr).save(os.path.join(folder, f"{start_index + i:06d}.png"))
        return {}

NODE_CLASS_MAPPINGS = {"IA1LoadLastFrames": IA1LoadLastFrames, "IA1SaveFrames": IA1SaveFrames}
'''


class Falha(Exception):
    """Falha de um workflow (o chamador decide: parar ou cair para outro modelo)."""


def sh(cmd):
    print("$", cmd, flush=True)
    subprocess.run(cmd, shell=True, check=True)


def aviso(txt, detalhe=""):
    """Avisos vão para o log com a palavra AVISO (o colab_rodar.sh só aborta em Traceback/Erro/OutOfMemory);
    o texto técnico completo fica em saida/avisos.txt."""
    print("AVISO: " + txt, flush=True)
    SAIDA.mkdir(parents=True, exist_ok=True)
    with open(SAIDA / "avisos.txt", "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {txt}\n{detalhe}\n\n")


# ---------------------------------------------------------------- setup
def hf_token():
    t = os.environ.get("HF_TOKEN", "").strip()
    if not t:
        try:
            from google.colab import userdata          # segredo "HF_TOKEN" do Colab (ícone de chave)
            t = (userdata.get("HF_TOKEN") or "").strip()
        except Exception:
            pass
    if not t and (DRIVE / "hf_token.txt").exists():
        t = (DRIVE / "hf_token.txt").read_text().strip()
    return t


def baixar(grupos):
    if shutil.which("aria2c") is None:
        sh("apt-get -qq install -y aria2 > /dev/null")
    tok = hf_token()
    for g in grupos:
        if g == "ltx25" and not tok:
            aviso("sem HF_TOKEN: o LTX-2.5 não foi baixado; as cenas ltx25 vão cair para o Wan 2.2. "
                  "Aceite a licença em huggingface.co/Lightricks/LTX-2.5 e salve o token (ver docs/MODELOS-POR-CENA.md).")
            continue
        for pasta, url in MODELOS[g]:
            destino = COMFY / "models" / pasta
            destino.mkdir(parents=True, exist_ok=True)
            nome = url.rsplit("/", 1)[1]
            if (destino / nome).exists() and not (destino / (nome + ".aria2")).exists():
                continue
            cab = f'--header="Authorization: Bearer {tok}" ' if (g == "ltx25" and tok) else ""
            try:
                subprocess.run(f'aria2c -q -x 16 -s 16 -c {cab}-d "{destino}" -o "{nome}" "{url}"', shell=True, check=True)
                print(f"baixado {pasta}/{nome}", flush=True)
            except subprocess.CalledProcessError:
                if g != "ltx25":
                    raise
                aviso(f"download do LTX-2.5 negado ({nome}): confira se a licença foi aceita com a conta do token; "
                      "as cenas ltx25 vão cair para o Wan 2.2.")
                break


def grupos_do_zip():
    """Lê o cenas.json/falas.json de dentro do ia1_entrada.zip e devolve só os grupos de modelos necessários."""
    zp = DRIVE / "ia1_entrada.zip"
    if not zp.exists():
        return ["wan22", "doutor"]
    g = set()
    with zipfile.ZipFile(zp) as z:
        nomes = z.namelist()
        if "cenas.json" in nomes:
            d = json.loads(z.read("cenas.json").decode("utf-8"))
            for c in d.get("cenas", []):
                if c.get("tipo") == "i2v":
                    g.add(PERFIL.get(c.get("modelo") or PADRAO, PERFIL[PADRAO])["grupo"])
            if d.get("apresentador"):
                g.add("doutor")
        if "falas.json" in nomes:
            fs = json.loads(z.read("falas.json").decode("utf-8")).get("falas", [])
            if any(f.get("motor") != "ltx" for f in fs):
                g.add("doutor")
            if any(f.get("motor") == "ltx" for f in fs):
                g.add("ltx25")
    if "ltx25" in g:
        g.add("wan22")                       # rede de segurança: a cena ltx25 cai para o Wan 2.2 se o LTX falhar
    return sorted(g) or ["wan22"]


def setup(args):
    t0 = time.time()
    if not COMFY.exists():
        sh(f"git clone -q --depth 1 https://github.com/comfyanonymous/ComfyUI {COMFY}")
    sh(f"pip -q install -r {COMFY}/requirements.txt")
    (COMFY / "custom_nodes" / "ia1_nos.py").write_text(NOS_IA1, encoding="utf-8")
    grupos = ["wan22", "ltx25", "doutor"] if args.tudo else [args.grupo] if args.grupo else grupos_do_zip()
    print("modelos deste lote:", ", ".join(grupos), flush=True)
    baixar(grupos)
    if args.so_modelos:
        print(f"setup (só modelos) ok em {(time.time() - t0) / 60:.1f} min", flush=True)
        return
    zp = DRIVE / "ia1_entrada.zip"
    if ENTRADA.exists():
        shutil.rmtree(ENTRADA)
    with zipfile.ZipFile(zp) as z:
        z.extractall(ENTRADA)
    print(f"setup ok em {(time.time() - t0) / 60:.1f} min", flush=True)


# ---------------------------------------------------------------- servidor ComfyUI
def subir_comfy():
    log = open("/content/comfy.log", "w")
    proc = subprocess.Popen([sys.executable, "main.py", "--listen", "127.0.0.1", "--port", "8188", "--disable-auto-launch"],
                            cwd=COMFY, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(300):
        try:
            urllib.request.urlopen(URL + "/system_stats", timeout=2)
            print("ComfyUI no ar", flush=True)
            return proc
        except Exception:
            if proc.poll() is not None:
                sys.exit("ComfyUI caiu na subida; veja /content/comfy.log")
            time.sleep(2)
    sys.exit("ComfyUI não subiu em 10 min; veja /content/comfy.log")


def rodar(prompt):
    req = urllib.request.Request(URL + "/prompt", data=json.dumps({"prompt": prompt}).encode(), headers={"Content-Type": "application/json"})
    try:
        pid = json.load(urllib.request.urlopen(req))["prompt_id"]
    except urllib.error.HTTPError as e:
        raise Falha("workflow recusado pelo ComfyUI:\n" + e.read().decode()[:3000])
    while True:
        time.sleep(3)
        h = json.load(urllib.request.urlopen(f"{URL}/history/{pid}"))
        if pid in h:
            st = h[pid].get("status", {})
            if st.get("status_str") == "error":
                msgs = [m for m in st.get("messages", []) if m[0] == "execution_error"]
                raise Falha("falha na execução:\n" + json.dumps(msgs, ensure_ascii=False)[:3000] + "\n(veja /content/comfy.log)")
            return h[pid]


def rodar_ou_sair(prompt):
    try:
        return rodar(prompt)
    except Falha as e:
        sys.exit("Erro: " + str(e))


# ---------------------------------------------------------------- ajuste automático aos nós do ComfyUI instalado
_INFO = {}


def object_info():
    if not _INFO:
        _INFO.update(json.load(urllib.request.urlopen(URL + "/object_info", timeout=60)))
    return _INFO


def _tipo(e):
    t = e[0] if isinstance(e, (list, tuple)) and e else e
    return "COMBO" if isinstance(t, list) else t


def _cabe(e, v):
    t = _tipo(e)
    if isinstance(v, bool):
        return t == "BOOLEAN"
    if isinstance(v, int):
        return t in ("INT", "FLOAT")
    if isinstance(v, float):
        return t == "FLOAT"
    if isinstance(v, str):
        if t == "COMBO":
            ops = e[0] if isinstance(e[0], list) else (e[1] or {}).get("options", []) if len(e) > 1 else []
            return not ops or v in ops
        return t == "STRING"
    return False


def ajustar(prompt):
    """Os nós do LTX-2.5 são novos e os nomes das entradas podem mudar entre versões do ComfyUI. Aqui cada entrada que
    não existe com aquele nome é religada pela entrada livre do MESMO TIPO (links pelo tipo da saída; valores pela ordem).
    Se faltar entrada obrigatória ou o nó não existir, levanta Falha (antes de gastar GPU)."""
    info = object_info()
    for nid, n in prompt.items():
        spec = info.get(n["class_type"])
        if spec is None:
            raise Falha(f"o nó {n['class_type']} não existe neste ComfyUI")
        req, opt = spec["input"].get("required", {}), spec["input"].get("optional", {})
        todos = {**req, **opt}
        ordem = spec.get("input_order", {})
        ordem = (ordem.get("required", []) + ordem.get("optional", [])) or (list(req) + list(opt))
        novos = {k: v for k, v in n["inputs"].items() if k in todos}
        livres = [k for k in ordem if k not in novos]
        for k, v in n["inputs"].items():
            if k in todos:
                continue
            if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str):
                tsai = info[prompt[v[0]]["class_type"]]["output"][v[1]]
                alvo = next((x for x in livres if _tipo(todos[x]) in (tsai, "*")), None)
            else:
                alvo = next((x for x in livres if _cabe(todos[x], v)), None)
            if alvo:
                novos[alvo] = v
                livres.remove(alvo)
                print(f"  ajuste: {n['class_type']}.{k} -> {alvo}", flush=True)
        faltam = []
        for k in req:
            if k in novos:
                continue
            e = req[k]
            cfg = e[1] if isinstance(e, (list, tuple)) and len(e) > 1 and isinstance(e[1], dict) else {}
            if "default" in cfg:             # valor que eu não passei: usa o padrão do próprio nó
                novos[k] = cfg["default"]
            elif _tipo(e) == "COMBO" and (e[0] if isinstance(e[0], list) else cfg.get("options")):
                novos[k] = (e[0] if isinstance(e[0], list) else cfg["options"])[0]
            else:
                faltam.append(k)
        if faltam:
            raise Falha(f"{n['class_type']} (nó {nid}) sem as entradas obrigatórias: {', '.join(faltam)}")
        n["inputs"] = novos
    return prompt


def preparar_imagem(src, dst, w, h):
    from PIL import Image
    im = Image.open(src).convert("RGB")
    alvo = w / h
    W, H = im.size
    if W / H > alvo:
        nw = round(H * alvo); im = im.crop(((W - nw) // 2, 0, (W - nw) // 2 + nw, H))
    else:
        nh = round(W / alvo); im = im.crop((0, (H - nh) // 2, W, (H - nh) // 2 + nh))
    im.resize((w, h), Image.LANCZOS).save(dst, quality=97)


# ---------------------------------------------------------------- Wan 2.2 I2V (rápido 4 passos | HQ 20 passos | 1º+último quadro)
def wf_wan(img, texto, w, h, frames, seed, quadros, ultimo=None, hq=False):
    p = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "UNETLoader", "inputs": {"unet_name": "wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors", "weight_dtype": "default"}},
        "3": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors", "strength_model": 1.0}},
        "4": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["2", 0], "lora_name": "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors", "strength_model": 1.0}},
        "5": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["3", 0], "shift": 5.0}},
        "6": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["4", 0], "shift": 5.0}},
        "7": {"class_type": "CLIPLoader", "inputs": {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan", "device": "default"}},
        "8": {"class_type": "VAELoader", "inputs": {"vae_name": "wan_2.1_vae.safetensors"}},
        "9": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["7", 0], "text": texto}},
        "10": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["7", 0], "text": NEG}},
        "11": {"class_type": "LoadImage", "inputs": {"image": img}},
        "12": {"class_type": "WanImageToVideo", "inputs": {"positive": ["9", 0], "negative": ["10", 0], "vae": ["8", 0], "start_image": ["11", 0],
                                                            "width": w, "height": h, "length": frames, "batch_size": 1}},
        "13": {"class_type": "KSamplerAdvanced", "inputs": {"model": ["5", 0], "add_noise": "enable", "noise_seed": seed, "steps": 4, "cfg": 1.0,
                                                             "sampler_name": "euler", "scheduler": "simple", "positive": ["12", 0], "negative": ["12", 1],
                                                             "latent_image": ["12", 2], "start_at_step": 0, "end_at_step": 2, "return_with_leftover_noise": "enable"}},
        "14": {"class_type": "KSamplerAdvanced", "inputs": {"model": ["6", 0], "add_noise": "disable", "noise_seed": 0, "steps": 4, "cfg": 1.0,
                                                             "sampler_name": "euler", "scheduler": "simple", "positive": ["12", 0], "negative": ["12", 1],
                                                             "latent_image": ["13", 0], "start_at_step": 2, "end_at_step": 10000, "return_with_leftover_noise": "disable"}},
        "15": {"class_type": "VAEDecode", "inputs": {"samples": ["14", 0], "vae": ["8", 0]}},
        "16": {"class_type": "IA1SaveFrames", "inputs": {"images": ["15", 0], "folder": str(quadros), "skip_first": 0, "start_index": 0}},
    }
    if hq:   # modelo completo, como o template oficial do ComfyUI: sem LoRA, 20 passos, CFG 3.5, shift 8, troca no passo 10
        del p["3"], p["4"]
        p["5"]["inputs"].update({"model": ["1", 0], "shift": 8.0})
        p["6"]["inputs"].update({"model": ["2", 0], "shift": 8.0})
        p["13"]["inputs"].update({"steps": 20, "cfg": 3.5, "end_at_step": 10})
        p["14"]["inputs"].update({"steps": 20, "cfg": 3.5, "start_at_step": 10})
    if ultimo:
        p["17"] = {"class_type": "LoadImage", "inputs": {"image": ultimo}}
        p["12"] = {"class_type": "WanFirstLastFrameToVideo", "inputs": {"positive": ["9", 0], "negative": ["10", 0], "vae": ["8", 0],
                   "start_image": ["11", 0], "end_image": ["17", 0], "width": w, "height": h, "length": frames, "batch_size": 1}}
    return p


wf_cena = wf_wan   # nome antigo


# ---------------------------------------------------------------- LTX-2.5 I2V com áudio (duas etapas, como o template oficial)
SIG1 = "1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0"
SIG2 = "0.85, 0.7250, 0.4219, 0.0"


def wf_ltx(img, texto, w, h, frames, fps, seed, prefixo):
    """Template video_ltx2_5_i2v (Comfy-Org/workflow_templates): etapa 1 em meia resolução (8 passos), upscaler latente 2x,
    etapa 2 (3 passos), CFG 1, vídeo e áudio gerados juntos e salvos num mp4 só."""
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors", "type": "ltxv", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "ltx-2.5-video-vae-bf16.safetensors"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "ltx-2.5-audio-vae-bf16.safetensors"}},
        "5": {"class_type": "LatentUpscaleModelLoader", "inputs": {"model_name": "ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors"}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": texto}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": NEG_LTX}},
        "8": {"class_type": "LTXVConditioning", "inputs": {"positive": ["6", 0], "negative": ["7", 0], "frame_rate": float(fps)}},
        "9": {"class_type": "LoadImage", "inputs": {"image": img}},
        "10": {"class_type": "LTXVPreprocess", "inputs": {"image": ["9", 0], "img_compression": 18}},
        "11": {"class_type": "EmptyLTXVLatentVideo", "inputs": {"width": w // 2, "height": h // 2, "length": frames, "batch_size": 1}},
        "12": {"class_type": "LTXVEmptyLatentAudio", "inputs": {"frames_number": frames, "frame_rate": int(fps), "batch_size": 1, "audio_vae": ["4", 0]}},
        "13": {"class_type": "LTXVImgToVideoInplace", "inputs": {"vae": ["3", 0], "image": ["10", 0], "latent": ["11", 0], "strength": 0.7, "bypass": False}},
        "14": {"class_type": "LTXVConcatAVLatent", "inputs": {"video_latent": ["13", 0], "audio_latent": ["12", 0]}},
        "15": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "16": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler_ancestral"}},
        "17": {"class_type": "ManualSigmas", "inputs": {"sigmas": SIG1}},
        "18": {"class_type": "LTXVDualCFGGuider", "inputs": {"model": ["1", 0], "positive": ["8", 0], "negative": ["8", 1], "cfg": 1.0, "cfg_audio": 1.0}},
        "19": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["15", 0], "guider": ["18", 0], "sampler": ["16", 0], "sigmas": ["17", 0], "latent_image": ["14", 0]}},
        "20": {"class_type": "LTXVSeparateAVLatent", "inputs": {"av_latent": ["19", 0]}},
        "21": {"class_type": "LTXVLatentUpsampler", "inputs": {"samples": ["20", 0], "upscale_model": ["5", 0], "vae": ["3", 0]}},
        "22": {"class_type": "LTXVImgToVideoInplace", "inputs": {"vae": ["3", 0], "image": ["10", 0], "latent": ["21", 0], "strength": 1.0, "bypass": False}},
        "23": {"class_type": "LTXVConcatAVLatent", "inputs": {"video_latent": ["22", 0], "audio_latent": ["20", 1]}},
        "24": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed + 1}},
        "25": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler_ancestral"}},
        "26": {"class_type": "ManualSigmas", "inputs": {"sigmas": SIG2}},
        "27": {"class_type": "LTXVDualCFGGuider", "inputs": {"model": ["1", 0], "positive": ["8", 0], "negative": ["8", 1], "cfg": 1.0, "cfg_audio": 1.0}},
        "28": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["24", 0], "guider": ["27", 0], "sampler": ["25", 0], "sigmas": ["26", 0], "latent_image": ["23", 0]}},
        "29": {"class_type": "LTXVSeparateAVLatent", "inputs": {"av_latent": ["28", 0]}},
        "30": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["29", 0], "vae": ["3", 0], "tile_size": 512, "overlap": 64, "temporal_size": 64, "temporal_overlap": 16}},
        "31": {"class_type": "LTXVAudioVAEDecode", "inputs": {"samples": ["29", 1], "audio_vae": ["4", 0]}},
        "32": {"class_type": "CreateVideo", "inputs": {"images": ["30", 0], "audio": ["31", 0], "fps": float(fps)}},
        "33": {"class_type": "SaveVideo", "inputs": {"video": ["32", 0], "filename_prefix": prefixo, "format": "auto", "codec": "auto"}},
    }


def ltx_disponivel():
    return all((COMFY / "models" / p / u.rsplit("/", 1)[1]).exists() for p, u in MODELOS["ltx25"])


# ---------------------------------------------------------------- LTX-2.5 A2V: imagem + VOZ PRONTA -> vídeo com lip-sync
SIG2_A2V = "0.909375, 0.725, 0.421875, 0.0"


def wf_ltx_a2v(img, audio, texto, w, h, frames, fps, seed, prefixo, forca=0.7):
    """Grafo oficial LTX-2.5_A2V_Two_Stage_Distilled (Lightricks/ComfyUI-LTXVideo, example_workflows/2.5), achatado:
    a voz entra pelo LTXVAudioVAEEncode e fica CONGELADA (SetLatentNoiseMask com SolidMask 0) nas duas etapas; o modelo
    só gera o vídeo em volta dela. Etapa 1: meia resolução, 8 passos euler_ancestral; upscaler latente 2x; etapa 2: 3
    passos euler. CFG 1 (CFGGuider). O mp4 sai com a voz ORIGINAL (não a decodificada)."""
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors", "type": "ltxv", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "ltx-2.5-video-vae-bf16.safetensors"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "ltx-2.5-audio-vae-bf16.safetensors"}},
        "5": {"class_type": "LatentUpscaleModelLoader", "inputs": {"model_name": "ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors"}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": texto}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": NEG_LTX}},
        "8": {"class_type": "LTXVConditioning", "inputs": {"positive": ["6", 0], "negative": ["7", 0], "frame_rate": float(fps)}},
        "9": {"class_type": "LoadImage", "inputs": {"image": img}},
        "10": {"class_type": "LTXVPreprocess", "inputs": {"image": ["9", 0], "img_compression": 18}},
        "40": {"class_type": "LoadAudio", "inputs": {"audio": audio}},
        "41": {"class_type": "LTXVAudioVAEEncode", "inputs": {"audio": ["40", 0], "audio_vae": ["4", 0]}},
        "42": {"class_type": "SolidMask", "inputs": {"value": 0.0, "width": 1024, "height": 1024}},
        "43": {"class_type": "SetLatentNoiseMask", "inputs": {"samples": ["41", 0], "mask": ["42", 0]}},
        "11": {"class_type": "EmptyLTXVLatentVideo", "inputs": {"width": w // 2, "height": h // 2, "length": frames, "batch_size": 1}},
        # forca = quanto o vídeo fica preso à imagem (oficial 0,7; ia6 testa 0,9 porque o LTX virava o rosto para a câmera)
        "13": {"class_type": "LTXVImgToVideoInplace", "inputs": {"vae": ["3", 0], "image": ["10", 0], "latent": ["11", 0], "strength": forca, "bypass": False}},
        "14": {"class_type": "LTXVConcatAVLatent", "inputs": {"video_latent": ["13", 0], "audio_latent": ["43", 0]}},
        "15": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "16": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler_ancestral"}},
        "17": {"class_type": "ManualSigmas", "inputs": {"sigmas": SIG1}},
        "18": {"class_type": "CFGGuider", "inputs": {"model": ["1", 0], "positive": ["8", 0], "negative": ["8", 1], "cfg": 1.0}},
        "19": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["15", 0], "guider": ["18", 0], "sampler": ["16", 0], "sigmas": ["17", 0], "latent_image": ["14", 0]}},
        "20": {"class_type": "LTXVSeparateAVLatent", "inputs": {"av_latent": ["19", 0]}},
        "21": {"class_type": "LTXVLatentUpsampler", "inputs": {"samples": ["20", 0], "upscale_model": ["5", 0], "vae": ["3", 0]}},
        "22": {"class_type": "LTXVImgToVideoInplace", "inputs": {"vae": ["3", 0], "image": ["10", 0], "latent": ["21", 0], "strength": 1.0, "bypass": False}},
        "23": {"class_type": "LTXVConcatAVLatent", "inputs": {"video_latent": ["22", 0], "audio_latent": ["43", 0]}},   # a voz original de novo
        "24": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "25": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "26": {"class_type": "ManualSigmas", "inputs": {"sigmas": SIG2_A2V}},
        "27": {"class_type": "CFGGuider", "inputs": {"model": ["1", 0], "positive": ["8", 0], "negative": ["8", 1], "cfg": 1.0}},
        "28": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["24", 0], "guider": ["27", 0], "sampler": ["25", 0], "sigmas": ["26", 0], "latent_image": ["23", 0]}},
        "29": {"class_type": "LTXVSeparateAVLatent", "inputs": {"av_latent": ["28", 0]}},
        "30": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["29", 0], "vae": ["3", 0], "tile_size": 512, "overlap": 64, "temporal_size": 128, "temporal_overlap": 32}},
        "32": {"class_type": "CreateVideo", "inputs": {"images": ["30", 0], "audio": ["40", 0], "fps": float(fps)}},
        "33": {"class_type": "SaveVideo", "inputs": {"video": ["32", 0], "filename_prefix": prefixo, "format": "auto", "codec": "auto"}},
    }


def fala_ltx(f, audio, final, res, seed):
    """Uma fala no LTX-2.5 A2V (clipe inteiro de uma vez, até ~10 s). Levanta Falha se der errado."""
    w, h = map(int, res.split("x"))
    w, h = w // 64 * 64, h // 64 * 64                      # etapa 1 = metade, múltipla de 32
    fps = PERFIL["ltx25"]["fps"]
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)]))
    frames = 1 + 8 * -(-int(round(dur * fps)) // 8)        # 1 + 8k quadros cobrindo a fala inteira
    wav = f"ia6_{f['id']}_ltx.wav"
    sh(f'ffmpeg -v error -y -i "{audio}" -af apad -t {frames / fps:.4f} -ac 2 -ar 48000 "{COMFY / "input" / wav}"')
    img = f"ia6_{f['id']}_ltx.jpg"
    preparar_imagem(next((ENTRADA / "imagens").glob(f["plano"] + ".*")), COMFY / "input" / img, w, h)
    saida_dir = COMFY / "output" / "ia1ltx"
    for x in saida_dir.glob(final.stem + "*"):
        x.unlink()
    rodar(ajustar(wf_ltx_a2v(img, wav, f.get("prompt_ltx") or f["prompt"], w, h, frames, fps, seed, f"ia1ltx/{final.stem}",
                             forca=float(f.get("forca_img", 0.7)))))
    feitos = sorted(saida_dir.glob(final.stem + "*.mp4"), key=lambda x: x.stat().st_mtime)
    if not feitos:
        raise Falha("o LTX-2.5 A2V terminou mas nenhum mp4 apareceu em output/ia1ltx")
    shutil.move(str(feitos[-1]), final)
    return frames


# ---------------------------------------------------------------- cenas: cada uma no seu modelo
def quadros_para(dur, perf):
    q = round(dur * perf["fps"] / perf["passo"]) * perf["passo"] + 1
    return max(perf["min"], min(perf["max"], q))


def gerar_wan(c, src, dst, w, h, dur, seed, texto, hq):
    perf = PERFIL["wan22_hq" if hq else "wan22"]
    frames = quadros_para(dur, perf)
    nome = f"ia1_{c['id']}.jpg"
    preparar_imagem(src, COMFY / "input" / nome, w, h)
    ultimo = None
    if c.get("ultimo"):
        ultimo = f"ia1_{c['id']}_fim.jpg"
        preparar_imagem(next((ENTRADA / "imagens").glob(c["ultimo"] + ".*")), COMFY / "input" / ultimo, w, h)
    quadros = Path(f"/content/quadros/{dst.stem}")
    shutil.rmtree(quadros, ignore_errors=True)
    rodar(wf_wan(nome, texto, w, h, frames, seed, quadros, ultimo, hq))
    sh(f'ffmpeg -v error -y -framerate 16 -i "{quadros}/%06d.png" -c:v libx264 -crf 12 -pix_fmt yuv420p "{dst}"')
    shutil.rmtree(quadros, ignore_errors=True)
    return frames


def gerar_ltx(c, src, dst, w, h, dur, seed, texto):
    perf = PERFIL["ltx25"]
    frames = quadros_para(dur, perf)
    nome = f"ia1_{c['id']}_ltx.jpg"
    preparar_imagem(src, COMFY / "input" / nome, w, h)
    if c.get("som"):                         # áudio nativo: descreva o som no prompt (ex.: "sound of rain on the window")
        texto = f"{texto}. Audio: {c['som']}"
    prefixo = f"ia1ltx/{dst.stem}"
    saida_dir = COMFY / "output" / "ia1ltx"
    for f in saida_dir.glob(dst.stem + "*"):
        f.unlink()
    rodar(ajustar(wf_ltx(nome, "Use the provided image as the first frame. " + texto, w, h, frames, perf["fps"], seed, prefixo)))
    feitos = sorted(saida_dir.glob(dst.stem + "*.mp4"), key=lambda f: f.stat().st_mtime)
    if not feitos:
        raise Falha("o LTX-2.5 terminou mas nenhum mp4 apareceu em output/ia1ltx")
    shutil.move(str(feitos[-1]), dst)
    return frames


def cenas(args):
    dados = json.loads((ENTRADA / "cenas.json").read_text(encoding="utf-8"))
    so = set(args.so.split(",")) if args.so else None
    pasta = SAIDA / "cenas"; pasta.mkdir(parents=True, exist_ok=True)
    fila = []
    for n, c in enumerate(dados["cenas"]):
        if c["tipo"] != "i2v" or (so and c["id"] not in so):
            continue
        src = next((p for p in (ENTRADA / "imagens").glob(c["id"] + ".*")), None)
        if src is None:
            print(f"!! {c['id']}: imagem não encontrada, pulando", flush=True); continue
        modelo = args.modelo or c.get("modelo") or PADRAO
        if modelo not in PERFIL:
            aviso(f"{c['id']}: modelo '{modelo}' desconhecido, usando {PADRAO}"); modelo = PADRAO
        if c.get("ultimo") and modelo == "ltx25":
            modelo = "wan22"                 # 1º+último quadro: o validado é o Wan 2.2
        dur = c.get("fim", 5) - c.get("inicio", 0) + 0.3
        takes = args.takes_hq if modelo == "wan22_hq" and not args.so else args.takes   # HQ erra pouco: 1 take basta
        for t in range(1, takes + 1):
            fila.append((c, src, modelo, dur, t, args.seed + n * 10 + t))
    resumo = {}
    for f in fila:
        resumo[f[2]] = resumo.get(f[2], 0) + 1
    print(f"{len(fila)} clipes na fila: " + ", ".join(f"{m} {q}" for m, q in sorted(resumo.items())), flush=True)
    proc = subir_comfy()
    ltx_ok = ltx_disponivel()
    if any(f[2] == "ltx25" for f in fila):
        if not ltx_ok:
            aviso("arquivos do LTX-2.5 ausentes (sem HF_TOKEN ou download negado): cenas ltx25 vão no Wan 2.2")
        else:
            try:
                ajustar(wf_ltx("x.jpg", "x", 576, 1024, 49, 24, 0, "x"))
            except Falha as e:
                ltx_ok = False
                aviso("os nós do LTX-2.5 não batem com este ComfyUI: cenas ltx25 vão no Wan 2.2", str(e))
    try:
        for i, (c, src, modelo, dur, t, seed) in enumerate(fila, 1):
            dst = pasta / f"{c['id']}_t{t}.mp4"
            if dst.exists() and not args.refazer:
                print(f"[{i}/{len(fila)}] {dst.name} já existe", flush=True); continue
            texto = c["movimento"] + dados.get("estilo", ESTILO)
            t0, usado = time.time(), modelo
            if modelo == "ltx25" and ltx_ok:
                w, h = map(int, (args.res or PERFIL["ltx25"]["res"]).split("x"))
                try:
                    frames = gerar_ltx(c, src, dst, w // 64 * 64, h // 64 * 64, dur, seed, texto)   # etapa 1 = metade, múltipla de 32
                except Falha as e:
                    aviso(f"{c['id']}: LTX-2.5 falhou, refazendo no Wan 2.2", str(e))
                    usado = "wan22"
            elif modelo == "ltx25":
                usado = "wan22"
            if usado != "ltx25":
                w, h = map(int, (args.res or PERFIL[usado]["res"]).split("x"))
                try:
                    frames = gerar_wan(c, src, dst, w, h, dur, seed, texto, hq=(usado == "wan22_hq"))
                except Falha as e:
                    sys.exit(f"Erro em {c['id']} ({usado}): {e}")
            print(f"[{i}/{len(fila)}] {dst.name}  {usado}  {frames} quadros  seed {seed}  {time.time() - t0:.0f}s", flush=True)
            with open(pasta / "modelos_usados.txt", "a", encoding="utf-8") as f:
                f.write(f"{dst.name}\t{usado}\t{frames}\t{seed}\t{time.time() - t0:.0f}s\n")
    finally:
        proc.terminate()


def checar(args):
    """Sobe o ComfyUI e confere os workflows contra os nós instalados (não gera nada)."""
    proc = subir_comfy()
    try:
        for nome, wf in [("wan22", wf_wan("x.jpg", "x", 480, 864, 33, 0, "/tmp/x")),
                         ("wan22_hq", wf_wan("x.jpg", "x", 480, 864, 33, 0, "/tmp/x", hq=True)),
                         ("wan22 1º+último", wf_wan("x.jpg", "x", 480, 864, 33, 0, "/tmp/x", ultimo="y.jpg")),
                         ("ltx25", wf_ltx("x.jpg", "x", 576, 1024, 49, 24, 0, "x")),
                         ("ltx25 a2v (falas)", wf_ltx_a2v("x.jpg", "x.wav", "x", 704, 1280, 49, 24, 0, "x"))]:
            try:
                ajustar(wf)
                arquivos = "ok" if not nome.startswith("ltx25") or ltx_disponivel() else "nós ok, mas FALTAM os arquivos (HF_TOKEN?)"
                print(f"{nome}: {arquivos}", flush=True)
            except Falha as e:
                print(f"{nome}: NÃO bate -> {e}", flush=True)
    finally:
        proc.terminate()


# ---------------------------------------------------------------- doutor (InfiniteTalk em blocos)
def wf_doutor(img, audio, w, h, seed, pasta, inicio, anterior, texto=None, duplo=None):
    p = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "Wan2_1-I2V-14B-480p_fp8_e4m3fn_scaled_KJ.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": "lightx2v_I2V_14B_480p_cfg_step_distill_rank64_bf16.safetensors", "strength_model": 1.0}},
        "3": {"class_type": "ModelPatchLoader", "inputs": {"name": "wan2.1_infiniteTalk_single_fp16.safetensors"}},
        "4": {"class_type": "CLIPLoader", "inputs": {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan", "device": "default"}},
        "5": {"class_type": "VAELoader", "inputs": {"vae_name": "wan_2.1_vae.safetensors"}},
        "6": {"class_type": "AudioEncoderLoader", "inputs": {"audio_encoder_name": "wav2vec2-chinese-base_fp16.safetensors"}},
        "7": {"class_type": "LoadAudio", "inputs": {"audio": audio}},
        "8": {"class_type": "AudioEncoderEncode", "inputs": {"audio_encoder": ["6", 0], "audio": ["7", 0]}},
        "9": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["4", 0], "text": texto or
              "A friendly cartoon doctor talks directly to the camera with natural lip movement and small hand gestures, static camera, the background stays a flat solid green"}},
        "10": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["9", 0]}},
        "11": {"class_type": "LoadImage", "inputs": {"image": img}},
        "12": {"class_type": "WanInfiniteTalkToVideo", "inputs": {"mode": "single_speaker", "model": ["2", 0], "model_patch": ["3", 0],
                                                                   "positive": ["9", 0], "negative": ["10", 0], "vae": ["5", 0],
                                                                   "width": w, "height": h, "length": 81, "start_image": ["11", 0],
                                                                   "audio_encoder_output_1": ["8", 0], "motion_frame_count": 9, "audio_scale": 1.0}},
        "14": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "15": {"class_type": "CFGGuider", "inputs": {"model": ["12", 0], "positive": ["12", 1], "negative": ["12", 2], "cfg": 1.0}},
        "16": {"class_type": "BasicScheduler", "inputs": {"model": ["12", 0], "scheduler": "normal", "steps": 6, "denoise": 1.0}},
        "17": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "18": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["17", 0], "guider": ["15", 0], "sampler": ["14", 0], "sigmas": ["16", 0], "latent_image": ["12", 3]}},
        "19": {"class_type": "VAEDecode", "inputs": {"samples": ["18", 0], "vae": ["5", 0]}},
        "20": {"class_type": "IA1SaveFrames", "inputs": {"images": ["19", 0], "folder": str(pasta), "skip_first": 9 if anterior else 0, "start_index": inicio}},
    }
    if anterior:
        p["13"] = {"class_type": "IA1LoadLastFrames", "inputs": {"folder": str(pasta), "last_n": 9}}
        p["12"]["inputs"]["previous_frames"] = ["13", 0]
    if duplo:   # (áudio silencioso, máscara de quem fala, máscara dos ouvintes): ouvintes se mexem sem mexer a boca
        a2, m1, m2 = duplo
        p["3"]["inputs"]["name"] = "wan2.1_infiniteTalk_multi_fp16.safetensors"
        p["21"] = {"class_type": "LoadAudio", "inputs": {"audio": a2}}
        p["22"] = {"class_type": "AudioEncoderEncode", "inputs": {"audio_encoder": ["6", 0], "audio": ["21", 0]}}
        p["23"] = {"class_type": "LoadImageMask", "inputs": {"image": m1, "channel": "red"}}
        p["24"] = {"class_type": "LoadImageMask", "inputs": {"image": m2, "channel": "red"}}
        p["12"]["inputs"].update({"mode": "two_speakers", "mode.audio_encoder_output_2": ["22", 0],
                                  "mode.mask_1": ["23", 0], "mode.mask_2": ["24", 0]})
    return p


def doutor(args):
    w, h = map(int, args.res.split("x"))
    FPS = 25
    pasta = SAIDA / "doutor_quadros"; pasta.mkdir(parents=True, exist_ok=True)
    audio = ENTRADA / "audio" / "narracao.mp3"
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)]))
    total = int(dur * FPS) + 1
    # áudio de trabalho: 16 kHz mono com 5 s de silêncio no fim (o último bloco passa do fim)
    base = COMFY / "input" / "ia1_narracao_pad.wav"
    sh(f'ffmpeg -v error -y -i "{audio}" -af apad=pad_dur=5 -ac 1 -ar 16000 "{base}"')
    src = next((ENTRADA / "imagens").glob("D1.*"))
    preparar_imagem(src, COMFY / "input" / "ia1_D1.jpg", w, h)
    proc = subir_comfy()
    try:
        k = 0
        while True:
            feitos = len(list(pasta.glob("*.png")))
            if feitos >= total:
                break
            anterior = feitos > 0
            offset = feitos - 9 if anterior else 0
            trecho = f"ia1_audio_{k:03d}.wav"
            sh(f'ffmpeg -v error -y -ss {offset / FPS:.4f} -t {81 / FPS + 0.5:.4f} -i "{base}" "{COMFY / "input" / trecho}"')
            t0 = time.time()
            rodar_ou_sair(wf_doutor("ia1_D1.jpg", trecho, w, h, args.seed + k, pasta, feitos, anterior))
            k += 1
            print(f"doutor: {len(list(pasta.glob('*.png')))}/{total} quadros  ({time.time() - t0:.0f}s por bloco)", flush=True)
    finally:
        proc.terminate()
    final = SAIDA / "doutor.mp4"
    sh(f'ffmpeg -v error -y -framerate {FPS} -i "{pasta}/%06d.png" -frames:v {total} -c:v libx264 -crf 12 -pix_fmt yuv420p "{final}"')
    print(f"pronto: {final}", flush=True)


# ---------------------------------------------------------------- falas (ia5: InfiniteTalk por fala, em blocos de 81 quadros)
def falas(args):
    w, h = map(int, args.res.split("x"))
    FPS = 25
    dados = json.loads((ENTRADA / "falas.json").read_text(encoding="utf-8"))
    so = set(args.so.split(",")) if args.so else None
    destino = SAIDA / "falas"; destino.mkdir(parents=True, exist_ok=True)
    fila = [f for f in dados["falas"] if not so or f["id"] in so]
    fila.sort(key=lambda f: f.get("motor") == "ltx")   # InfiniteTalk primeiro, LTX depois: carrega cada modelo uma vez só
    print(f"{len(fila)} falas na fila ({w}x{h})", flush=True)
    proc = subir_comfy()
    try:
        for n, f in enumerate(fila, 1):
            final = destino / f"{f['id']}.mp4"
            if final.exists() and not args.refazer:
                print(f"[{n}/{len(fila)}] {final.name} já existe", flush=True); continue
            if f.get("motor") == "ltx":   # LTX-2.5 A2V: clipe inteiro de uma vez; se falhar, avisa e segue o lote
                t0 = time.time()
                try:
                    fr = fala_ltx(f, ENTRADA / f["audio"], final, args.res_ltx, args.seed + n * 10)
                    print(f"[{n}/{len(fila)}] {final.name}  ltx25-a2v  {fr} quadros  {time.time() - t0:.0f}s", flush=True)
                except Falha as e:
                    aviso(f"{f['id']}: LTX-2.5 A2V falhou (o lote segue)", str(e))
                continue
            pasta = SAIDA / "falas_quadros" / f["id"]
            if args.refazer:
                shutil.rmtree(pasta, ignore_errors=True)
            pasta.mkdir(parents=True, exist_ok=True)
            audio = ENTRADA / f["audio"]
            dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)]))
            total = int(dur * FPS) + 1
            base = COMFY / "input" / f"ia5_{f['id']}_pad.wav"
            sh(f'ffmpeg -v error -y -i "{audio}" -af apad=pad_dur=5 -ac 1 -ar 16000 "{base}"')
            src = next((ENTRADA / "imagens").glob(f["plano"] + ".*"))
            img = f"ia5_{f['plano']}.jpg"
            preparar_imagem(src, COMFY / "input" / img, w, h)
            duplo = None
            if f.get("mascaras"):   # modo dois falantes: máscaras 480x848 (fala, ouvintes) + 0,3 s de silêncio p/ os ouvintes
                sil = f"ia5_{f['id']}_sil.wav"
                sh(f'ffmpeg -v error -y -f lavfi -t 0.3 -i anullsrc=r=16000:cl=mono "{COMFY / "input" / sil}"')
                ms = []
                for k, m in enumerate(f["mascaras"]):
                    nome = f"ia5_{f['id']}_m{k}.png"
                    shutil.copy(ENTRADA / m, COMFY / "input" / nome); ms.append(nome)
                duplo = (sil, ms[0], ms[1])
            t0, k = time.time(), 0
            while True:
                feitos = len(list(pasta.glob("*.png")))
                if feitos >= total:
                    break
                anterior = feitos > 0
                offset = feitos - 9 if anterior else 0
                trecho = f"ia5_{f['id']}_{k:02d}.wav"
                sh(f'ffmpeg -v error -y -ss {offset / FPS:.4f} -t {81 / FPS + 0.5:.4f} -i "{base}" "{COMFY / "input" / trecho}"')
                rodar_ou_sair(wf_doutor(img, trecho, w, h, args.seed + n * 10 + k, pasta, feitos, anterior, f["prompt"], duplo))
                k += 1
            sh(f'ffmpeg -v error -y -framerate {FPS} -i "{pasta}/%06d.png" -frames:v {total} -c:v libx264 -crf 12 -pix_fmt yuv420p "{final}"')
            print(f"[{n}/{len(fila)}] {final.name}  {dur:.1f}s  {k} bloco(s)  {time.time() - t0:.0f}s", flush=True)
    finally:
        proc.terminate()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["setup", "checar", "cenas", "doutor", "falas"])
    ap.add_argument("--so", default="", help="só estas cenas, ex.: C05,C11")
    ap.add_argument("--takes", type=int, default=2)
    ap.add_argument("--takes-hq", type=int, default=1, help="takes das cenas wan22_hq (mais lentas e mais certeiras)")
    ap.add_argument("--seed", type=int, default=1000)
    ap.add_argument("--res", default=None, help="força a resolução (senão, a padrão de cada modelo)")
    ap.add_argument("--modelo", choices=sorted(PERFIL), default=None, help="cenas: força um modelo em todas (ignora o cenas.json)")
    ap.add_argument("--refazer", action="store_true", help="regera mesmo se o arquivo já existir")
    ap.add_argument("--res-ltx", default="704x1280", help="falas no LTX-2.5 A2V: resolução final (etapa 1 = metade; <0,7 MP a boca quase não mexe)")
    ap.add_argument("--grupo", choices=sorted(MODELOS), default=None, help="setup: baixar só um grupo de modelos")
    ap.add_argument("--tudo", action="store_true", help="setup: baixar todos os modelos")
    ap.add_argument("--so-modelos", action="store_true", help="setup: só ComfyUI + modelos, sem extrair a entrada")
    a = ap.parse_args()
    if a.res is None and a.cmd in ("doutor", "falas"):
        a.res = {"doutor": "480x640", "falas": "480x848"}[a.cmd]
    {"setup": setup, "checar": checar, "cenas": cenas, "doutor": doutor, "falas": falas}[a.cmd](a)
