# KaanQ LoRA v2 verisi: Gemma-4-12B-it ile KOD + KİMLİK örneği üretimi (Kaggle, 2xT4; her GPU kendi parçasını işler).
# Girdi (--girdi JSON gömülür): {"parcalar": [[öğe,...],...], "dakika": N}; öğe = veri/kod_kimlik.py girdi(). Aşama 1: kullanıcı istemini Gemma yazar; aşama 2: Gemma cevaplar.
# Çıktı: /kaggle/working/cikti/ham_gpu{0,1}.jsonl  ({tip, dil, konu, tur, sinif, istem, cevap, kesik})
import base64, gzip, json, os, pathlib, subprocess, sys, time

GIRDI = json.loads(gzip.decompress(base64.b64decode("__GIRDI_B64__")))   # girdi .json.gz (Kaggle büyük betiği reddeder)
MODEL = "google/gemma-4-12B-it"
CIKTI = pathlib.Path("/kaggle/working/cikti"); CIKTI.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", "/tmp/hf")
ROL = {"sistem": "system", "kullanici": "user"}
S1_SISTEM = "Sen Türkçe yazan, gerçek insanlar gibi mesaj yazan bir kullanıcı simülatörüsün. Yalnızca istenen mesajı yazarsın."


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

    def sablon(sistem, kullanici):
        m = [{"role": "system", "content": sistem}, {"role": "user", "content": kullanici}]
        for kw in ({"enable_thinking": False}, {}):
            try:
                return tok.apply_chat_template(m, tokenize=False, add_generation_prompt=True, **kw)
            except Exception:
                pass
        raise RuntimeError("şablon")

    def uret(sistemler, kullanicilar, n, sicaklik):
        girdi = tok([sablon(s, k) for s, k in zip(sistemler, kullanicilar)], return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
        with torch.no_grad():
            cik = model.generate(**girdi, max_new_tokens=n, do_sample=True, temperature=sicaklik, top_p=0.95, pad_token_id=tok.pad_token_id)
        yeni = cik[:, girdi["input_ids"].shape[1]:]
        return [tok.decode(y, skip_special_tokens=True).strip() for y in yeni], [bool((y == tok.pad_token_id).any() or (y == tok.eos_token_id).any()) for y in yeni]

    bitis = time.time() + 60 * GIRDI["dakika"]
    ogeler = GIRDI["parcalar"][gpu]
    ogeler.sort(key=lambda o: o["tip"] != "kimlik")   # kimlik önce (kısa); kod öğeleri tohum sırasıyla (karışık)
    b, i, hedef = GIRDI.get("batch", 24), 0, CIKTI / f"ham_gpu{gpu}.jsonl"
    while i < len(ogeler) and time.time() < bitis:
        tip = ogeler[i]["tip"]
        grup = []
        for o in ogeler[i:i + b]:
            if o["tip"] != tip:
                break
            grup.append(o)
        try:
            istem, _ = uret([S1_SISTEM] * len(grup), [o["istem"] for o in grup], 350 if tip == "kod" else 80, 1.0)
            istem = [x.strip().strip('"“”').strip() for x in istem]
            cevap, bitti = uret([o["sistem"] for o in grup], istem, 720 if tip == "kod" else 160, 0.6)
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            if b <= 4:
                raise
            b //= 2; print(f"[gpu{gpu}] bellek: parti {b}", flush=True); continue
        with open(hedef, "a", encoding="utf-8") as f:
            for o, s, c, bt in zip(grup, istem, cevap, bitti):
                f.write(json.dumps({"tip": o["tip"], "dil": o["dil"], "konu": o["konu"], "tur": o["tur"], "sinif": o.get("sinif", ""), "istem": s, "cevap": c, "kesik": not bt}, ensure_ascii=False) + "\n")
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
