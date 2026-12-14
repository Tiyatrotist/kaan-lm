# KaanQ LoRA v3 verisi: Gemma-4-12B-it ile ÇOK DİLLİ KİMLİK + KARŞIT örnek üretimi (Kaggle, 2xT4; her GPU kendi parçasını işler).
# Girdi (--girdi JSON gömülür): {"parcalar": [[öğe,...],...], "dakika": N}; öğe = veri/kimlik_cok_dilli.py girdi(). Aşama 1: kullanıcı istemini Gemma yazar; 2: cevaplar; (coklu_tur) 3: baskı mesajı; 4: ikinci cevap.
# Çıktı: /kaggle/working/cikti/ham_gpu{0,1}.jsonl  ({tip, dil, sinif, tur, istem, cevap, istem2, cevap2, kesik})
import base64, gzip, json, os, pathlib, subprocess, sys, time

GIRDI = json.loads(gzip.decompress(base64.b64decode("__GIRDI_B64__")))   # girdi .json.gz (Kaggle büyük betiği reddeder)
MODEL = "google/gemma-4-12B-it"
CIKTI = pathlib.Path("/kaggle/working/cikti"); CIKTI.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", "/tmp/hf")
ROL = {"sistem": "system", "kullanici": "user"}
S1_SISTEM = GIRDI["s1_sistem"]


def isci(gpu):
    import torch, transformers
    from transformers import AutoTokenizer, BitsAndBytesConfig
    q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)
    model = None
    for sinif in ("AutoModelForCausalLM", "AutoModelForImageTextToText", "AutoModelForMultimodalLM"):
        C = getattr(transformers, sinif, None)
        if C is None:
            continue
        try:
            model = C.from_pretrained(MODEL, quantization_config=q, device_map={"": 0}, dtype=torch.float16)
            break
        except Exception as e:
            print(f"[gpu{gpu}] {sinif}: {str(e)[:200]}", flush=True)
    if model is None:
        raise SystemExit("model yüklenemedi")
    tok = AutoTokenizer.from_pretrained(MODEL)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    def sablon(mesajlar):
        for kw in ({"enable_thinking": False}, {}):
            try:
                return tok.apply_chat_template(mesajlar, tokenize=False, add_generation_prompt=True, **kw)
            except Exception:
                pass
        raise RuntimeError("şablon")

    def uret(mesajlar_listesi, n, sicaklik):
        girdi = tok([sablon(m) for m in mesajlar_listesi], return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
        with torch.no_grad():
            cik = model.generate(**girdi, max_new_tokens=n, do_sample=True, temperature=sicaklik, top_p=0.95, pad_token_id=tok.pad_token_id)
        yeni = cik[:, girdi["input_ids"].shape[1]:]
        return [tok.decode(y, skip_special_tokens=True).strip() for y in yeni], [bool((y == tok.pad_token_id).any() or (y == tok.eos_token_id).any()) for y in yeni]

    def temiz(x):
        return x.strip().strip('"“”«»「」').strip()

    bitis = time.time() + 60 * GIRDI["dakika"]
    ogeler = GIRDI["parcalar"][gpu]
    ogeler.sort(key=lambda o: (o["tip"] != "kimlik", "devam" in o))   # tek turlu kimlik, sonra çok turlu, sonra karşıt
    b, i, hedef = GIRDI.get("batch", 24), 0, CIKTI / f"ham_gpu{gpu}.jsonl"
    while i < len(ogeler) and time.time() < bitis:
        anahtar = (ogeler[i]["tip"], "devam" in ogeler[i])
        grup = []
        for o in ogeler[i:i + b]:
            if (o["tip"], "devam" in o) != anahtar:
                break
            grup.append(o)
        try:
            istem, _ = uret([[{"role": "system", "content": S1_SISTEM}, {"role": "user", "content": o["istem"]}] for o in grup], 120, 1.0)
            istem = [temiz(x) for x in istem]
            cevap, bitti = uret([[{"role": "system", "content": o["sistem"]}, {"role": "user", "content": s}] for o, s in zip(grup, istem)], 300 if o["tip"] == "karsit" else 230, 0.6)
            istem2 = cevap2 = [""] * len(grup); bitti2 = [True] * len(grup)
            if anahtar[1]:
                p3 = [GIRDI["s3_istem"].format(dilad=o["dilad"], istem=s, cevap=c, devam=o["devam"], ayrac=o["devam_ayrac"]) for o, s, c in zip(grup, istem, cevap)]
                istem2, _ = uret([[{"role": "system", "content": S1_SISTEM}, {"role": "user", "content": p}] for p in p3], 120, 1.0)
                istem2 = [temiz(x) for x in istem2]
                cevap2, bitti2 = uret([[{"role": "system", "content": o["sistem"]}, {"role": "user", "content": s}, {"role": "assistant", "content": c}, {"role": "user", "content": s2}]
                                       for o, s, c, s2 in zip(grup, istem, cevap, istem2)], 230, 0.6)
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            if b <= 4:
                raise
            b //= 2; print(f"[gpu{gpu}] bellek: parti {b}", flush=True); continue
        with open(hedef, "a", encoding="utf-8") as f:
            for o, s, c, bt, s2, c2, bt2 in zip(grup, istem, cevap, bitti, istem2, cevap2, bitti2):
                f.write(json.dumps({"tip": o["tip"], "dil": o["dil"], "sinif": o["sinif"], "tur": o["tur"], "istem": s, "cevap": c, "istem2": s2, "cevap2": c2, "kesik": not (bt and bt2)}, ensure_ascii=False) + "\n")
        i += len(grup)
        print(f"[gpu{gpu}] {i}/{len(ogeler)} kalan {(bitis - time.time()) / 60:.0f} dk", flush=True)


if len(sys.argv) > 2 and sys.argv[1] == "isci":
    isci(int(sys.argv[2])); sys.exit(0)
print(subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv", shell=True, capture_output=True, text=True).stdout, flush=True)
subprocess.run(f"{sys.executable} -m pip install -q -U transformers accelerate bitsandbytes", shell=True)
ps = [subprocess.Popen([sys.executable, __file__, "isci", str(g)], env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g))) for g in range(len(GIRDI["parcalar"]))]
for p in ps:
    p.wait()
print("bitti", flush=True)
