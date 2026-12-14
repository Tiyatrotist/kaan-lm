# Kaan — seçme-eleme aday cevap üretimi (Görev 13 Step 3b). Kaggle 2×T4: her GPU bağlamların yarısına N aday cevap üretir.
# Girdi (gömülü): kod paketi (cekirdek, tar.gz/base64), N, sıcaklık, token sınırları. Veri kümesi: baglamlar.json, kaan_*_fp16.pt, tokenizer.model.
# Çıktı: /kaggle/working/cikti/aday_gpu<i>.jsonl  {"id", "adaylar": [...]}  (süre dolunca temiz durur; yazılan satırlar kalır)
import base64, glob, io, json, os, pathlib, subprocess, sys, tarfile, time

GIRDI = json.loads(base64.b64decode("__GIRDI_B64__").decode("utf-8"))
CIKTI = pathlib.Path("/kaggle/working/cikti"); CIKTI.mkdir(parents=True, exist_ok=True)
KOK = pathlib.Path("/tmp/kaan/source")
tarfile.open(fileobj=io.BytesIO(base64.b64decode(GIRDI["kod"])), mode="r:gz").extractall(KOK)
subprocess.run("pip -q install sentencepiece pyyaml 2>&1 | tail -1", shell=True)
BITIS = time.time() + 60 * GIRDI.get("dakika", 120)


def bul(desen):
    return glob.glob(f"/kaggle/input/**/{desen}", recursive=True)[0]


def isci(gpu: int, n_gpu: int):
    sys.path.insert(0, str(KOK))
    import torch
    from cekirdek.ayarlar import ModelAyarlari
    from cekirdek.ince_ayar import sohbet_istemi
    from cekirdek.model import GPT
    from cekirdek.tokenizer import Tokenizer
    from cekirdek.uretim import uret
    tok = Tokenizer(bul("tokenizer.model"))
    ck = torch.load(bul("kaan_*_fp16.pt"), map_location="cpu", weights_only=False)
    model = GPT(ModelAyarlari(**ck["model_ayarlari"]))
    model.load_state_dict({k: v.float() for k, v in ck["model"].items()})
    model = model.half().to(f"cuda:{gpu}").eval()
    son = tok.token_kimligi("<|son|>")
    baglamlar = json.load(open(bul("baglamlar.json"), encoding="utf-8"))[gpu::n_gpu]
    with open(CIKTI / f"aday_gpu{gpu}.jsonl", "a", encoding="utf-8") as f:
        for i, b in enumerate(baglamlar):
            if time.time() > BITIS:
                break
            ids = sohbet_istemi(tok, [{"rol": "sistem", "icerik": GIRDI["sistem"]}] + b["mesajlar"])
            sinir = GIRDI["uzun_token"] if b["kategori"] in GIRDI["uzun_kategori"] else GIRDI["token"]
            adaylar = []
            with torch.no_grad():
                for j in range(GIRDI["n"]):
                    torch.manual_seed(1000 * i + j)
                    adaylar.append(tok.coz(uret(model, ids, sinir, GIRDI["sicaklik"], 50, 0.95, dur_tokenlari={son},
                                                tekrar_cezasi=GIRDI["tekrar_cezasi"])).strip())
            f.write(json.dumps({"id": b["id"], "adaylar": adaylar}, ensure_ascii=False) + "\n"); f.flush()
            if i % 100 == 0:
                print(f"[gpu{gpu}] {i}/{len(baglamlar)} kalan {(BITIS - time.time()) / 60:.0f} dk", flush=True)


if __name__ == "__main__":
    import torch.multiprocessing as mp
    import torch
    n = torch.cuda.device_count()
    print("GPU:", n, flush=True)
    mp.spawn(isci, args=(n,), nprocs=n, join=True)
    print("bitti", flush=True)
