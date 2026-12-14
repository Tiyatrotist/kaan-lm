# Kaan — Kaggle iş betiği (kendi kendine yeter). Sunucu bu dosyayı doldurup `kaggle kernels push` ile gönderir.
# Sunucu aşağıdaki yer tutucuları doldurur: kod paketi (tar.gz/base64), YAML ayarı, deney adı, çalışma modu.
import base64, glob, io, json, os, pathlib, shutil, subprocess, sys, tarfile, time

T0 = time.time()
KOK = pathlib.Path("/tmp/kaan")
CIKTI = pathlib.Path("/kaggle/working/cikti")
DENEY = "__DENEY__"
MOD = "__MOD__"          # "egit" (ön eğitim, çok GPU) | "ince-ayar" (sohbet SFT, tek GPU)
KOD_B64 = "__KOD_B64__"
AYAR = r'''__AYAR__'''


def sh(komut, **kw):
    print("$", komut, flush=True)
    return subprocess.run(komut, shell=True, **kw)


CIKTI.mkdir(parents=True, exist_ok=True)
tarfile.open(fileobj=io.BytesIO(base64.b64decode(KOD_B64)), mode="r:gz").extractall(KOK / "source")


def bul(ad):
    adaylar = glob.glob(f"/kaggle/input/**/{ad}", recursive=True)
    return adaylar[0] if adaylar else None


# --- veri ---
for ad, hedef in (("egitim.bin", "data/islenmis"), ("dogrulama.bin", "data/islenmis"),
                  ("bilgi.json", "data/islenmis"), ("tokenizer.model", "data/tokenizer")):
    kaynak = bul(ad)
    assert kaynak, f"{ad} /kaggle/input altında yok: {os.listdir('/kaggle/input')}"
    (KOK / hedef).mkdir(parents=True, exist_ok=True)
    os.symlink(kaynak, KOK / hedef / ad)
(KOK / "config").mkdir(exist_ok=True)
(KOK / "config" / "kos.yaml").write_text(AYAR, encoding="utf-8")

(KOK / "workspaces" / DENEY).mkdir(parents=True, exist_ok=True)
TEMEL = None
if MOD == "egit":
    # --- önceki turdan devam (kernel_sources çıktısı) ---
    onceki = sorted(glob.glob("/kaggle/input/**/son.pt", recursive=True), key=os.path.getmtime)
    if onceki:
        print("önceki checkpoint bulundu:", onceki[-1], flush=True)
        shutil.copy(onceki[-1], KOK / "workspaces" / DENEY / "son.pt")
else:
    # --- ince ayar: temel model + sohbet verisi ---
    TEMEL_AD = "__TEMEL_AD__"   # en_iyi.pt (varsayılan) | son.pt (tavlama sonu: en_iyi ön eğitimin v3 kaybından gelir)
    adaylar = sorted(glob.glob(f"/kaggle/input/**/{TEMEL_AD}", recursive=True), key=os.path.getmtime)
    assert adaylar, f"ince ayar için temel {TEMEL_AD} bulunamadı (kernel_sources / veri kümesi eksik?)"
    TEMEL = adaylar[-1]
    print("temel model:", TEMEL, flush=True)
    (KOK / "data" / "sohbet").mkdir(parents=True, exist_ok=True)
    for j in glob.glob("/kaggle/input/**/*.jsonl", recursive=True):
        if "metrikler" in os.path.basename(j):   # önceki kernel'in eğitim metrikleri, sohbet verisi değil
            continue
        os.symlink(j, KOK / "data" / "sohbet" / os.path.basename(j))
    print("sohbet dosyaları:", os.listdir(KOK / "data" / "sohbet"), flush=True)

sh("pip -q install sentencepiece pyyaml" + (" bitsandbytes" if "adamw8bit" in AYAR else "") + " 2>&1 | tail -1")
import torch

n = torch.cuda.device_count()
adlar = [torch.cuda.get_device_name(i) for i in range(n)]
print("GPU:", n, adlar, flush=True)
sh("nvidia-smi --query-gpu=name,memory.total --format=csv")

env = {**os.environ, "PYTHONUNBUFFERED": "1", "KAAN_ENV": "/yok", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"}   # parçalanmayı azaltır (prova 1: 2.7 GB boşa ayrılmıştı)
cd = f"cd {KOK}/source && "
if MOD == "ince-ayar":
    komut = f"{cd}python kaan_cli.py --ayar {KOK}/config/kos.yaml ince-ayar --temel {TEMEL}"
elif n > 1:
    komut = f"{cd}python -m torch.distributed.run --nproc_per_node={n} --master_port=29531 kaan_cli.py --ayar {KOK}/config/kos.yaml egit"
else:
    komut = f"{cd}python kaan_cli.py --ayar {KOK}/config/kos.yaml egit"
with open(CIKTI / "log.txt", "w") as g:
    print("$", komut, flush=True)
    p = subprocess.Popen(komut, shell=True, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for satir in p.stdout:
        sys.stdout.write(satir); g.write(satir)
    kod = p.wait()

# --- çıktıları topla (büyük veri kopyalanmaz) ---
ws = KOK / "workspaces" / DENEY
for ad in ("son.pt", "en_iyi.pt", "metrikler.jsonl", "ayarlar.json", "SURE_DOLDU"):
    if (ws / ad).exists():
        shutil.copy(ws / ad, CIKTI / ad)
json.dump({"cikis_kodu": kod, "gpu_sayisi": n, "gpu": adlar, "sure_sn": round(time.time() - T0)},
          open(CIKTI / "ozet.json", "w"))
print("bitti; çıkış kodu", kod, "süre", round(time.time() - T0), "sn", flush=True)
sys.exit(0 if kod == 0 else 1)
