# Kaan — OGM kitap sayfalarının toplu OCR'ı (BLUEPRINT §4.1; pilot: bulut/ocr_pilot_kaggle.py, seçilen mod tam@1120).
# Kaggle 2×T4; Gemma-4-12B-it 4-bit, gerisi fp32 (fp16'da NaN → boş metin). Her GPU sayfaların yarısını (gpu::2) işler.
# Girdi (gömülü): {"model", "istem", "sayfalar": [{"ad", "ders"}], "dakika", "batch", "butce", "en_cok_token"}
#   Sayfa resimleri bağlı veri kümesinde: /kaggle/input/**/<ad>.webp (ya da oradaki sayfalar.zip içinde)
# Çıktı: /kaggle/working/cikti/gpu<N>.jsonl (sayfa başına satır, her sayfada diske yazılır) + gpu<N>__bilgi.json
#   Süre dolarsa kalan sayfalar yazılmaz; sunucudaki sürücü (veri/ocr_toplu.py surucu) onları sonraki oturuma verir.
import base64, glob, json, os, pathlib, re, subprocess, sys, time

GIRDI = json.loads(base64.b64decode("__GIRDI_B64__").decode("utf-8"))
CIKTI = pathlib.Path("/kaggle/working/cikti"); CIKTI.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", "/tmp/hf")
ATLA = ["vision_tower", "embed_vision", "audio_tower", "embed_audio", "lm_head"]   # 4-bit'e çevrilmeyecek modüller


def isci(gpu):
    import torch, transformers
    from PIL import Image
    from transformers import AutoProcessor, AutoModelForImageTextToText, BitsAndBytesConfig, StoppingCriteria, StoppingCriteriaList
    from transformers import LogitsProcessor, LogitsProcessorList

    class Tekrar(StoppingCriteria):
        """Son 200 üretilmiş tokende ≤8 farklı token varsa o sayfa durur ("[?]", "\\quad" döngüleri; 1. turda sayfaların ~%24'ü
        1.600 token sınırına kadar döndü ve partiyi bekletti). 64'lük pencere 1. tur verisinde 26 sayfada gerçek metni kesti, 200 kesmedi."""
        def __init__(self, istem):
            self.istem = istem
        def __call__(self, ids, scores, **kw):
            if ids.shape[1] - self.istem < 200:
                return torch.zeros(ids.shape[0], dtype=torch.bool, device=ids.device)
            return torch.tensor([len(set(r[-200:].tolist())) <= 8 for r in ids], device=ids.device)

    class NoktaSiniri(LogitsProcessor):
        """Art arda 2 nokta tokeninden sonra nokta yasak: kitaptaki cevap satırlarını model binlerce nokta yazıyordu ve
        noktalardan sonra sayfanın kalan metni geliyordu (durdurucu orada keserse metin kaybolur)."""
        def __init__(self, nokta):
            self.nokta = nokta
        def __call__(self, ids, scores):
            son = torch.isin(ids[:, -2:], self.nokta).all(dim=1)
            scores[son.nonzero(as_tuple=True)[0].unsqueeze(1), self.nokta] = -float("inf")
            return scores
    bilgi = {"gpu": gpu, "transformers": transformers.__version__, "hata": [], "bitti": 0, "oom_dusus": 0}
    bitis = float(os.environ["KAAN_BITIS"])
    DT = torch.float32
    q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=DT, llm_int8_skip_modules=ATLA)
    t0 = time.time()
    model = AutoModelForImageTextToText.from_pretrained(GIRDI["model"], quantization_config=q, device_map={"": 0}, dtype=DT)
    proc = AutoProcessor.from_pretrained(GIRDI["model"])
    proc.tokenizer.padding_side = "left"
    ozel = torch.tensor(proc.tokenizer.all_special_ids, device="cuda")
    nokta = torch.tensor([i for i in range(len(proc.tokenizer)) if (t := proc.tokenizer.decode([i]).strip()) and set(t) <= {".", "…"}],
                         device="cuda")
    # öz-denetim (iş başlamadan): durdurucu ve nokta sınırı beklendiği gibi mi
    d = torch.tensor([[5] * 10 + [7, 8] * 100, [5] * 10 + list(range(1000, 1200))], device="cuda")
    assert Tekrar(10)(d, None).tolist() == [True, False]
    n = int(nokta[0]); d = torch.tensor([[1, n, n], [1, 2, n]], device="cuda")
    p = NoktaSiniri(nokta)(d, torch.zeros(2, len(proc.tokenizer), device="cuda"))
    assert p[0, n] == -float("inf") and p[1, n] == 0 and p[0, 2] == 0
    bilgi["nokta_token"] = len(nokta)
    bilgi["yukleme_sn"] = round(time.time() - t0)
    yollar = {pathlib.Path(p).stem: p for p in glob.glob("/kaggle/input/**/*.webp", recursive=True)}
    if not yollar:                                    # veri kümesi tek zip olarak geldiyse (Kaggle açmadıysa)
        import zipfile
        acik = pathlib.Path(f"/tmp/sayfalar{gpu}")
        for z in glob.glob("/kaggle/input/**/*.zip", recursive=True):
            zipfile.ZipFile(z).extractall(acik)
        yollar = {p.stem: str(p) for p in acik.rglob("*.webp")}
    bilgi["resim"] = len(yollar)

    def uret(sayfalar):
        metinler, resimler = [], []
        for s in sayfalar:
            m = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": GIRDI["istem"]}]}]
            try:
                metinler.append(proc.apply_chat_template(m, tokenize=False, add_generation_prompt=True, enable_thinking=False))
            except TypeError:
                metinler.append(proc.apply_chat_template(m, tokenize=False, add_generation_prompt=True))
            resimler.append([Image.open(yollar[s["ad"]]).convert("RGB")])
        g = proc(text=metinler, images=resimler, padding=True, return_tensors="pt", max_soft_tokens=GIRDI["butce"]).to("cuda")
        for k, v in g.items():
            if hasattr(v, "is_floating_point") and v.is_floating_point():
                g[k] = v.to(DT)
        t = time.time()
        with torch.no_grad():
            cik = model.generate(**g, max_new_tokens=GIRDI["en_cok_token"], do_sample=False, repetition_penalty=1.05,
                                 stopping_criteria=StoppingCriteriaList([Tekrar(g["input_ids"].shape[1])]),
                                 logits_processor=LogitsProcessorList([NoktaSiniri(nokta)]))
        yeni = cik[:, g["input_ids"].shape[1]:]
        sn = (time.time() - t) / len(sayfalar)
        cikan = []
        for s, y in zip(sayfalar, yeni):
            metin = re.sub(r"<think>.*?</think>", "", proc.tokenizer.decode(y, skip_special_tokens=True), flags=re.S).strip()
            cikan.append({"ad": s["ad"], "ders": s["ders"], "metin": metin, "token": int((~torch.isin(y, ozel)).sum()),
                          "sn": round(sn, 1)})
        return cikan

    benim = GIRDI["sayfalar"][gpu::2]
    hedef = CIKTI / f"gpu{gpu}.jsonl"
    batch, i, son_sure = GIRDI.get("batch", 1), 0, 0.0
    while i < len(benim):
        if time.time() + son_sure * 1.5 > bitis:      # sonraki parti süreyi aşacaksa dur (çıktı kaydedilsin)
            bilgi["hata"].append(f"süre doldu: {len(benim) - i} sayfa kaldı"); break
        parti = benim[i:i + batch]
        t = time.time()
        try:
            kayitlar = uret(parti)
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            if batch > 1:
                batch = 1; bilgi["oom_dusus"] += 1; continue
            kayitlar = [{"ad": s["ad"], "ders": s["ders"], "hata": "bellek yetmedi"} for s in parti]
        except Exception as e:
            torch.cuda.empty_cache()
            kayitlar = [{"ad": s["ad"], "ders": s["ders"], "hata": str(e)[:300]} for s in parti]
        son_sure = time.time() - t
        with open(hedef, "a", encoding="utf-8") as f:
            for k in kayitlar:
                if "hata" not in k and not k["metin"]:
                    k["hata"] = "boş çıktı"
                f.write(json.dumps(k, ensure_ascii=False) + "\n")
        bilgi["bitti"] += sum("hata" not in k for k in kayitlar)
        print(f"[gpu{gpu}] {i + len(parti)}/{len(benim)} b{batch} {son_sure:.0f} sn", flush=True)
        if i == 0 and all("hata" in k for k in kayitlar):    # ilk parti tümüyle düşerse boşuna dönme
            bilgi["hata"].append(f"ilk partide hata, durduruldu: {kayitlar[0]['hata']}"); i += len(parti); break
        i += len(parti)
    bilgi["batch_son"] = batch
    bilgi["sure_sn"] = round(time.time() - t0)
    (CIKTI / f"gpu{gpu}__bilgi.json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=1), encoding="utf-8")


if len(sys.argv) > 1 and sys.argv[1] == "isci":
    try:
        isci(int(sys.argv[2]))
    except Exception as e:
        (CIKTI / f"gpu{sys.argv[2]}__bilgi.json").write_text(json.dumps({"hata": [f"GENEL: {str(e)[:800]}"]}, ensure_ascii=False))
        raise
    sys.exit(0)

print(subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv", shell=True, capture_output=True, text=True).stdout, flush=True)
subprocess.run(f"{sys.executable} -m pip install -q -U transformers accelerate bitsandbytes", shell=True)
os.environ["KAAN_BITIS"] = str(time.time() + 60 * GIRDI["dakika"])
import threading

ipler = [threading.Thread(target=lambda g=g: subprocess.run([sys.executable, __file__, "isci", str(g)],
                                                            env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)))) for g in (0, 1)]
for t in ipler:
    t.start()
for t in ipler:
    t.join()
print("bitti", flush=True)
