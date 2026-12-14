# Kaan — OGM kitap sayfası OCR pilotu (BLUEPRINT §4.1). Kaggle 2×T4; Gemma-4-12B-it (4-bit, gerisi fp32) sayfa
# resminden metin + LaTeX çıkarır. Her GPU kendi mod listesini sırayla dener; her mod kendi alt sürecinde.
# Girdi (gömülü): {"model", "istem", "sayfalar": [{"ad", "ders"}], "gpu_isleri": [[mod, ...], ...], "dakika", "hiz_batch"}
#   Sayfa resimleri bağlı Kaggle veri kümesinde: /kaggle/input/**/<ad>.{webp,png} (betiğe gömülürse Kaggle 400 veriyor).
#   mod: "tam_280" | "tam_1120" | "yarim_1120"  (tam/yarim = sayfa bütün mü, boş satırdan ikiye mi bölünür; sayı = görsel token bütçesi)
# Çıktı: /kaggle/working/cikti/<mod>.jsonl (sayfa başına metin, token, saniye) + <mod>__bilgi.json (sürüm, hız ölçümü, hatalar)
import base64, glob, json, os, pathlib, re, subprocess, sys, time

GIRDI = json.loads(base64.b64decode("__GIRDI_B64__").decode("utf-8"))
CIKTI = pathlib.Path("/kaggle/working/cikti"); CIKTI.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", "/tmp/hf")
ATLA = ["vision_tower", "embed_vision", "audio_tower", "embed_audio", "lm_head"]   # 4-bit'e çevrilmeyecek modüller


def bol(resim):
    """Sayfayı ortaya en yakın boş (en açık) satırdan ikiye böler; satır yarıdan kesilmesin."""
    gri = resim.convert("L")
    w, h = gri.size
    px = gri.load()
    def murekkep(y):
        return sum(255 - px[x, y] for x in range(0, w, 4))
    y = min(range(int(h * 0.4), int(h * 0.6)), key=lambda y: (murekkep(y), abs(y - h // 2)))
    return [resim.crop((0, 0, w, y)), resim.crop((0, y, w, h))]


def isci(gpu, mod):
    import torch, transformers
    from PIL import Image
    from transformers import AutoProcessor, AutoModelForImageTextToText, BitsAndBytesConfig
    bilgi = {"mod": mod, "gpu": gpu, "transformers": transformers.__version__, "hata": []}
    bitis = float(os.environ["KAAN_BITIS"])
    butce = int(mod.split("_")[1])
    # fp16 KULLANMA: Gemma etkinlikleri fp16 sınırını aşıyor → NaN → hep pad üretir, metin boş (pilot v2'de 48 sayfa böyle gitti).
    # T4'te bf16 yok; fp32 yavaş ama doğru.
    DT = torch.float32
    q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=DT,
                           llm_int8_skip_modules=ATLA)
    t0 = time.time()
    model = AutoModelForImageTextToText.from_pretrained(GIRDI["model"], quantization_config=q, device_map={"": 0}, dtype=DT)
    proc = AutoProcessor.from_pretrained(GIRDI["model"])
    bilgi["yukleme_sn"] = round(time.time() - t0)
    bilgi["goruntu_isleyici"] = {k: v for k, v in proc.image_processor.to_dict().items() if isinstance(v, (int, float, str, bool))}

    def girdiler(resimler):
        """resimler: her istek için bir PIL listesi (yarım modda 2 parça)."""
        metinler = []
        for parca in resimler:
            icerik = [{"type": "image"} for _ in parca] + [{"type": "text", "text": GIRDI["istem"]}]
            m = [{"role": "user", "content": icerik}]
            try:
                metinler.append(proc.apply_chat_template(m, tokenize=False, add_generation_prompt=True, enable_thinking=False))
            except TypeError:
                metinler.append(proc.apply_chat_template(m, tokenize=False, add_generation_prompt=True))
        proc.tokenizer.padding_side = "left"
        g = proc(text=metinler, images=resimler, padding=True, return_tensors="pt", max_soft_tokens=butce).to(model.device)
        for k, v in g.items():                     # resim tensörleri modelin türüne
            if hasattr(v, "is_floating_point") and v.is_floating_point():
                g[k] = v.to(DT)
        return g

    def uret(resimler, n):
        g = girdiler(resimler)
        torch.cuda.synchronize(); t = time.time()
        with torch.no_grad():
            cik = model.generate(**g, max_new_tokens=n, do_sample=False, repetition_penalty=1.05)
        torch.cuda.synchronize()
        yeni = cik[:, g["input_ids"].shape[1]:]
        ozel = torch.tensor(proc.tokenizer.all_special_ids, device=yeni.device)
        metin = [re.sub(r"<think>.*?</think>", "", proc.tokenizer.decode(y, skip_special_tokens=True), flags=re.S).strip() for y in yeni]
        return metin, [int((~torch.isin(y, ozel)).sum()) for y in yeni], time.time() - t, int(g["input_ids"].shape[1])

    def hazirla(s):
        yol = sorted(glob.glob(f"/kaggle/input/**/{s['ad']}.*", recursive=True))[0]
        r = Image.open(yol).convert("RGB")
        return bol(r) if mod.startswith("yarim") else [r]

    hedef = CIKTI / f"{mod}.jsonl"
    for n, s in enumerate(GIRDI["sayfalar"]):
        if time.time() > bitis:
            bilgi["hata"].append("süre doldu"); break
        try:
            metin, tok, sn, girdi_tok = uret([hazirla(s)], 3000)
            kayit = {"ad": s["ad"], "ders": s["ders"], "mod": mod, "metin": metin[0], "token": tok[0], "sn": round(sn, 1),
                     "girdi_token": girdi_tok, "tok_sn": round(tok[0] / sn, 1), "bellek_gb": round(torch.cuda.max_memory_allocated() / 1e9, 1)}
            if not metin[0]:
                kayit["hata"] = "boş çıktı (NaN/taşma?)"
        except Exception as e:
            torch.cuda.empty_cache()
            kayit = {"ad": s["ad"], "ders": s["ders"], "mod": mod, "hata": str(e)[:500]}
        with open(hedef, "a", encoding="utf-8") as f:
            f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
        print(f"[gpu{gpu} {mod}] {s['ad']}: {kayit.get('token')} tok, {kayit.get('sn')} sn {kayit.get('hata', '')[:120]}", flush=True)
        if n == 0 and "hata" in kayit:             # ilk sayfa düşerse mod boşuna dönmesin
            bilgi["hata"].append(f"ilk sayfada hata, mod durduruldu: {kayit['hata'][:300]}")
            break

    # toplu üretim hızı (5.600 sayfa tahmini için): ilk B sayfa tek partide
    for b in GIRDI.get("hiz_batch", []):
        if time.time() > bitis - 600:
            break
        try:
            metin, tok, sn, _ = uret([hazirla(s) for s in GIRDI["sayfalar"][:b]], 1500)
            bilgi.setdefault("hiz", []).append({"batch": b, "sn": round(sn, 1), "token": sum(tok), "tok_sn": round(sum(tok) / sn, 1),
                                                "sayfa_saat": round(b / sn * 3600), "bellek_gb": round(torch.cuda.max_memory_allocated() / 1e9, 1)})
            print(f"[gpu{gpu} {mod}] batch {b}: {sum(tok) / sn:.1f} tok/sn, {b / sn * 3600:.0f} sayfa/saat", flush=True)
        except Exception as e:
            torch.cuda.empty_cache()
            bilgi["hata"].append(f"hız batch {b}: {str(e)[:300]}")
    bilgi["sure_sn"] = round(time.time() - t0)
    (CIKTI / f"{mod}__bilgi.json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=1), encoding="utf-8")


if len(sys.argv) > 1 and sys.argv[1] == "isci":
    try:
        isci(int(sys.argv[2]), sys.argv[3])
    except Exception as e:
        (CIKTI / f"{sys.argv[3]}__bilgi.json").write_text(json.dumps({"mod": sys.argv[3], "hata": [f"GENEL: {str(e)[:800]}"]},
                                                                      ensure_ascii=False), encoding="utf-8")
        raise
    sys.exit(0)

print(subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv", shell=True, capture_output=True, text=True).stdout, flush=True)
subprocess.run(f"{sys.executable} -m pip install -q -U transformers accelerate bitsandbytes", shell=True)
import threading

os.environ["KAAN_BITIS"] = str(time.time() + 60 * GIRDI.get("dakika", 120))


def gpu_kuyrugu(gpu, modlar):
    for mod in modlar:
        subprocess.run([sys.executable, __file__, "isci", str(gpu), mod], env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(gpu)))


ipler = [threading.Thread(target=gpu_kuyrugu, args=(g, m)) for g, m in enumerate(GIRDI["gpu_isleri"])]
for t in ipler:
    t.start()
for t in ipler:
    t.join()
print("bitti", flush=True)
