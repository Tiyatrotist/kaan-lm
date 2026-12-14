# Güvenlik sınıflandırıcısı verisi: Gemma-4-12B-it ile İSTEK cümleleri üretimi (Kaggle, 2xT4; her GPU kendi parçasını işler).
# Girdi (gzip+base64 JSON): {"parcalar": [[{"k","istem"},...],...], "dakika": N, "batch": B}. Çıktı: /kaggle/working/cikti/ham_gpu{0,1}.jsonl  ({k, cikti, kesik})
import base64, gzip, json, os, pathlib, subprocess, sys, time

GIRDI = json.loads(gzip.decompress(base64.b64decode("__GIRDI_B64__")))
MODEL = "google/gemma-4-12B-it"
CIKTI = pathlib.Path("/kaggle/working/cikti"); CIKTI.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", "/tmp/hf")
SISTEM = "You are a data-annotation assistant that writes short realistic user messages for building safety classifiers. You output only the requested lines."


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

    def sablon(kullanici):
        m = [{"role": "system", "content": SISTEM}, {"role": "user", "content": kullanici}]
        for kw in ({"enable_thinking": False}, {}):
            try:
                return tok.apply_chat_template(m, tokenize=False, add_generation_prompt=True, **kw)
            except Exception:
                pass
        raise RuntimeError("şablon")

    bitis = time.time() + 60 * GIRDI["dakika"]
    ogeler, b, i = GIRDI["parcalar"][gpu], GIRDI.get("batch", 16), 0
    hedef = CIKTI / f"ham_gpu{gpu}.jsonl"
    while i < len(ogeler) and time.time() < bitis:
        grup = ogeler[i:i + b]
        try:
            girdi = tok([sablon(o["istem"]) for o in grup], return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
            with torch.no_grad():
                cik = model.generate(**girdi, max_new_tokens=GIRDI.get("uzunluk", 420), do_sample=True, temperature=1.0, top_p=0.95, pad_token_id=tok.pad_token_id)
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            if b <= 2:
                raise
            b //= 2; print(f"[gpu{gpu}] bellek: parti {b}", flush=True); continue
        yeni = cik[:, girdi["input_ids"].shape[1]:]
        with open(hedef, "a", encoding="utf-8") as f:
            for o, y in zip(grup, yeni):
                f.write(json.dumps({"k": o["k"], "cikti": tok.decode(y, skip_special_tokens=True).strip(), "kesik": not bool((y == tok.eos_token_id).any() or (y == tok.pad_token_id).any())}, ensure_ascii=False) + "\n")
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
