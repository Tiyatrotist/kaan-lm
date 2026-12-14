# Kaan ürün sohbeti v3 (sohbet + KOD + KİMLİK(çok dilli) + KARŞIT): google/gemma-4-E2B-it üzerine QLoRA (v2 ile AYNI ayarlar; yalnız veri farklı) + ölçümler (Kaggle T4).
# Girdi (--girdi JSON, gömülü): {"mod": "duman"|"tam", "adim": <en çok adım, 0=1 epoch>, "dakika": <eğitim süre sınırı>}
# Çıktı /kaggle/working: adapter/, egitim_kaydi.jsonl, aday-gemma4-e2b-lora3.json, kod_cevap_*.json, kimlik_cok_dilli.json (+ ckpt/)
import base64, glob, json, math, os, random, subprocess, sys, tarfile, time
from pathlib import Path

GIRDI = json.loads(base64.b64decode("__GIRDI_B64__"))
MOD, MODEL = GIRDI["mod"], "google/gemma-4-E2B-it"
W = Path("/kaggle/working"); APP = W / "app"
os.environ["HF_HOME"] = "/tmp/hf"
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
T0 = time.time()


def sh(c):
    print("$", c, flush=True); return subprocess.run(c, shell=True).returncode


print(subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv", shell=True, capture_output=True, text=True).stdout, flush=True)
sh(f"{sys.executable} -m pip install -q -U transformers peft accelerate bitsandbytes")
import torch, transformers, peft
print("transformers", transformers.__version__, "peft", peft.__version__, "torch", torch.__version__, flush=True)

# --- veri/kod ---
import shutil
girdi = Path(glob.glob("/kaggle/input/**/ayrinti_sft.jsonl", recursive=True)[0]).parent
shutil.copytree(girdi / "kod", APP, dirs_exist_ok=True)   # Kaggle kod.tar.gz'yi kod/ altına açar
satirlar = []
for f in sorted(girdi.glob("*.jsonl")):
    satirlar += [json.loads(s) for s in f.read_text(encoding="utf-8").splitlines() if s.strip()]
print("satır:", len(satirlar), flush=True)
rnd = random.Random(7); idx = list(range(len(satirlar))); rnd.shuffle(idx)
n_val = round(len(idx) * 0.05)
val_idx, tr_idx = idx[:n_val], idx[n_val:]

from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
tok = AutoTokenizer.from_pretrained(MODEL)
ROL = {"sistem": "system", "kullanici": "user", "asistan": "assistant"}
MAXL = int(GIRDI.get("maxl", 1536))   # kod örnekleri kırpılmasın; uzunsa atılır (sayı raporlanır). Bellek yetmezse 1024'e düşer


def kodla(satir):
    """(input_ids, labels): yalnız asistan dönüşlerinin içeriği + <turn|> etiketli; şablon modelin kendisinden."""
    m = [{"role": ROL[x["rol"]], "content": x["icerik"]} for x in satir["mesajlar"]]
    son = max(i for i, x in enumerate(m) if x["role"] == "assistant")
    tam = tok.apply_chat_template(m[:son + 1], tokenize=False, enable_thinking=False)
    aralik = []
    for i, x in enumerate(m[:son + 1]):
        if x["role"] != "assistant":
            continue
        on = tok.apply_chat_template(m[:i], tokenize=False, add_generation_prompt=True, enable_thinking=False)
        biter = tok.apply_chat_template(m[:i + 1], tokenize=False, enable_thinking=False)
        assert tam.startswith(biter) and biter.startswith(on), "şablon öneki tutarsız"
        aralik.append((len(on), len(biter.rstrip("\n"))))
    e = tok(tam, add_special_tokens=False, return_offsets_mapping=True)
    ids = e["input_ids"]
    lab = [i if any(a <= s < b for a, b in aralik) else -100 for i, (s, en) in zip(ids, e["offset_mapping"])]
    return ids, lab


ATILAN_KAT = {}


def kodla_hepsi(ix):
    out, atilan = [], 0
    for i in ix:
        ids, lab = kodla(satirlar[i])
        if len(ids) > MAXL:
            atilan += 1; ATILAN_KAT[satirlar[i].get("kategori", "diger")] = ATILAN_KAT.get(satirlar[i].get("kategori", "diger"), 0) + 1; continue
        out.append((ids, lab))
    return out, atilan


def hazirla():
    global tr, va, a1, a2
    tr, a1 = kodla_hepsi(tr_idx); va, a2 = kodla_hepsi(val_idx)
    print(f"kodlandı (MAXL {MAXL}): eğitim {len(tr)} (>{MAXL} token atılan {a1}), doğrulama {len(va)} (atılan {a2}), "
          f"ort uzunluk {sum(len(x[0]) for x in tr) / len(tr):.0f}, etiketli token oranı {sum(sum(l != -100 for l in x[1]) for x in tr) / sum(len(x[0]) for x in tr):.2f}", flush=True)


hazirla()
print("kategori sayıları (eğitim+doğrulama):", {k: sum(1 for s_ in satirlar if s_.get("kategori") == k) for k in ("kod", "kimlik", "karsit")}, flush=True)
ornek = tr[0]
print("ÖRNEK etiketli kısım:", repr(tok.decode([i for i, l in zip(*ornek) if l != -100])), flush=True)
print("ÖRNEK ham:", repr(tok.decode(ornek[0])[:400]), flush=True)

# --- model ---
q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)
model = AutoModelForCausalLM.from_pretrained(MODEL, quantization_config=q, device_map={"": 0}, dtype=torch.float16)
print(type(model).__name__, "yüklendi", round(time.time() - T0), "sn; bellek", round(torch.cuda.memory_allocated() / 2**30, 2), "GB", flush=True)
model.config.use_cache = False
model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
from peft import LoraConfig, get_peft_model
HEDEF = r".*language_model.*\.(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)"
model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules=HEDEF, task_type="CAUSAL_LM"))
model.print_trainable_parameters()
for n, p in model.named_parameters():
    if p.requires_grad:
        p.data = p.data.float()

BUTCE = 2048   # mikro-yığın başına dolgulu token (262k kelime dağarcığı: logit belleği bunu sınırlar)
HEDEF_SEQ = 32


def yiginlar(veri, karistir, tohum=0):
    """uzunluğa göre gruplanmış mikro-yığınlar → her adım ≥32 dizi biriktiren adımlar."""
    o = list(range(len(veri))); r = random.Random(tohum)
    if karistir:
        r.shuffle(o)
    parca = [sorted(o[i:i + 512], key=lambda k: len(veri[k][0])) for i in range(0, len(o), 512)]
    mikro = []
    for p in parca:
        cur = []
        for k in p:
            if cur and (len(cur) + 1) * len(veri[k][0]) > BUTCE:
                mikro.append(cur); cur = []
            cur.append(k)
        if cur:
            mikro.append(cur)
    if karistir:
        r.shuffle(mikro)
    return mikro


def tensor(veri, grup):
    L = max(len(veri[k][0]) for k in grup)
    ids = torch.full((len(grup), L), tok.pad_token_id); lab = torch.full((len(grup), L), -100); att = torch.zeros((len(grup), L), dtype=torch.long)
    for j, k in enumerate(grup):
        a, b = veri[k]
        ids[j, :len(a)] = torch.tensor(a); lab[j, :len(b)] = torch.tensor(b); att[j, :len(a)] = 1
    return ids.cuda(), lab.cuda(), att.cuda()


def kayip_toplam(grup, veri):
    ids, lab, att = tensor(veri, grup)
    with torch.autocast("cuda", dtype=torch.float16):
        logit = model(input_ids=ids, attention_mask=att, use_cache=False).logits
    hedef = lab[:, 1:]; mask = hedef != -100
    ls = logit[:, :-1][mask].float()
    return torch.nn.functional.cross_entropy(ls, hedef[mask], reduction="sum"), int(mask.sum())


def dogrulama():
    model.eval(); tot, n = 0.0, 0
    with torch.no_grad():
        for g in yiginlar(va, False):
            s, c = kayip_toplam(g, va); tot += float(s); n += c
    model.train(); return tot / n


# en uzun örnekle bellek sınaması; sığmazsa MAXL 1024'e düşer
def sinama():
    model.train()
    en = max(range(len(tr)), key=lambda k: len(tr[k][0]))
    s_, c = kayip_toplam([en], tr); (s_ / c).backward(); model.zero_grad(set_to_none=True)


try:
    sinama()
    print("bellek sınaması tamam (en uzun örnek", max(len(x[0]) for x in tr), "token); tepe GB", round(torch.cuda.max_memory_allocated() / 2**30, 2), flush=True)
except torch.cuda.OutOfMemoryError:
    torch.cuda.empty_cache(); MAXL = 1024; ATILAN_KAT.clear(); hazirla(); sinama(); print("UYARI: 1536 sığmadı, MAXL=1024'e düşürüldü", flush=True)
print("uzunluk sınırında atılan (kategoriye göre):", ATILAN_KAT, flush=True)

# adımlar
mikro = yiginlar(tr, True, 7)
adimlar, cur, nseq = [], [], 0
for g in mikro:
    cur.append(g); nseq += len(g)
    if nseq >= HEDEF_SEQ:
        adimlar.append(cur); cur, nseq = [], 0
TOPLAM = len(adimlar)
if GIRDI.get("adim"):
    TOPLAM = min(TOPLAM, GIRDI["adim"])
print(f"adım sayısı (1 epoch): {len(adimlar)}, koşulacak: {TOPLAM}", flush=True)
params = [p for p in model.parameters() if p.requires_grad]
opt = torch.optim.AdamW(params, lr=2e-4, weight_decay=0.0)
WU = max(1, round(TOPLAM * 0.03))
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: (s + 1) / WU if s < WU else 0.5 * (1 + math.cos(math.pi * (s - WU) / max(1, TOPLAM - WU))))
scaler = torch.amp.GradScaler("cuda")
KAYIT = (W / "egitim_kaydi.jsonl").open("a", encoding="utf-8")


def yaz(d):
    d["gecen_sn"] = round(time.time() - T0); KAYIT.write(json.dumps(d, ensure_ascii=False) + "\n"); KAYIT.flush(); print(d, flush=True)


def kaydet(yol):
    model.save_pretrained(yol)


ESIK = max(1, TOPLAM // 5)
yaz({"olay": "baslangic", "dogrulama": round(dogrulama(), 4), "adim_toplam": TOPLAM, "maxl": MAXL, "atilan": ATILAN_KAT, "egitim_ornek": len(tr)})
model.train(); t_egit = time.time(); tokenler = 0; sonlandi = "tamam"
for adim in range(TOPLAM):
    gruplar = adimlar[adim]
    n_lab = sum(int((torch.tensor(tr[k][1][1:]) != -100).sum()) for g in gruplar for k in g)
    top = 0.0
    for g in gruplar:
        s, c = kayip_toplam(g, tr)
        scaler.scale(s / n_lab).backward(); top += float(s); tokenler += sum(len(tr[k][0]) for k in g)
    scaler.unscale_(opt)
    gn = float(torch.nn.utils.clip_grad_norm_(params, 1.0))
    if not math.isfinite(top) or not math.isfinite(gn):
        yaz({"olay": "uyari_sonlu_degil", "adim": adim + 1, "kayip": top / n_lab, "grad_norm": gn})
    scaler.step(opt); scaler.update(); opt.zero_grad(set_to_none=True); sched.step()
    if (adim + 1) % 10 == 0 or adim == 0:
        yaz({"adim": adim + 1, "kayip": round(top / n_lab, 4), "lr": sched.get_last_lr()[0], "grad_norm": round(gn, 3), "olcek": scaler.get_scale(),
             "tok_sn": round(tokenler / (time.time() - t_egit)), "bellek_tepe_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2)})
    if (adim + 1) % ESIK == 0 or adim + 1 == TOPLAM:
        yaz({"olay": "dogrulama", "adim": adim + 1, "dogrulama": round(dogrulama(), 4)}); kaydet(W / "ckpt")
    if GIRDI.get("dakika") and (time.time() - t_egit) / 60 > GIRDI["dakika"]:
        sonlandi = f"sure_siniri_adim_{adim + 1}"; yaz({"olay": "sure_siniri", "adim": adim + 1}); break
kaydet(W / "adapter")
yaz({"olay": "bitti", "durum": sonlandi, "egitim_sn": round(time.time() - t_egit)})
del model, opt; torch.cuda.empty_cache()

# --- eklentili modeli test et (ayrı süreçlerde, temiz bellek) ---
env = dict(os.environ, PYTHONPATH=str(APP / "source"))
v2 = glob.glob("/kaggle/input/**/v2adapter/adapter_config.json", recursive=True)
v2 = str(Path(v2[0]).parent) if v2 else None
ek = [f"lora2={v2}"] if v2 else []
def calistir(arg):
    r = subprocess.run([sys.executable] + arg, env=env, cwd=str(APP)); print("çıkış kodu", r.returncode, arg[:3], "toplam sn", round(time.time() - T0), flush=True)
calistir(["-m", "degerlendirme.kimlik_cok_dilli", "hf", MODEL, str(W / "kimlik_cok_dilli.json")] + ek + [f"lora3={W / 'adapter'}"])
calistir(["-m", "degerlendirme.kod_cevap_hf", MODEL, str(W), "taban"] + ek + [f"lora3={W / 'adapter'}"])
calistir(["-m", "degerlendirme.hf_aday", MODEL, str(W / "aday-gemma4-e2b-lora3.json"), "--lora", str(W / "adapter")] + (["--duman"] if MOD == "duman" else []))
