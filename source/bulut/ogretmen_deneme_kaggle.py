# Kaan — öğretmen model denemesi (Görev 6 Step 3). Kaggle'da 2×T4 üzerinde çalışır; her GPU kendi model listesini sırayla dener.
# Girdi (gömülü): modeller, görevler (A: senaryoya Kaan olarak cevap, B: kategori için tam diyalog üretimi), sistem istemi.
# Çıktı: /kaggle/working/cikti/<model>.json  (cevaplar, diyaloglar, hız, hata)
import base64, json, os, pathlib, re, shutil, subprocess, sys, time

GIRDI = json.loads(base64.b64decode("__GIRDI_B64__").decode("utf-8"))
if "konular_dosyasi" in GIRDI.get("uret", {}):   # büyük konu listesi (ör. pasajlar) betiğe gömülmez, bağlı veri kümesinden okunur
    import glob
    GIRDI["uret"]["konular"] = json.load(open(glob.glob(f"/kaggle/input/**/{GIRDI['uret']['konular_dosyasi']}", recursive=True)[0], encoding="utf-8"))
CIKTI = pathlib.Path("/kaggle/working/cikti"); CIKTI.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", "/tmp/hf")
ROL = {"sistem": "system", "kullanici": "user", "asistan": "assistant"}


def isci(gpu, modeller, gorev="kalite"):
    import torch, transformers
    from transformers import AutoTokenizer, AutoProcessor, BitsAndBytesConfig
    q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)
    for ad in modeller:
        kayit = {"model": ad, "gpu": gpu, "transformers": transformers.__version__, "A": [], "B": [], "hata": []}
        t0 = time.time()
        try:
            model = None
            for sinif in ("AutoModelForCausalLM", "AutoModelForImageTextToText", "AutoModelForMultimodalLM"):
                C = getattr(transformers, sinif, None)
                if C is None:
                    continue
                for tur_kw in ("dtype", "torch_dtype"):
                    try:
                        model = C.from_pretrained(ad, quantization_config=q, device_map={"": 0}, **{tur_kw: torch.float16})
                        kayit["sinif"] = sinif
                        break
                    except TypeError as e:
                        kayit["hata"].append(f"{sinif}/{tur_kw}: {str(e)[:200]}")
                    except Exception as e:
                        kayit["hata"].append(f"{sinif}: {str(e)[:300]}")
                        break
                if model is not None:
                    break
            if model is None:
                raise RuntimeError("model yüklenemedi")
            kayit["yukleme_sn"] = round(time.time() - t0)
            tok = AutoTokenizer.from_pretrained(ad)
            try:
                proc = AutoProcessor.from_pretrained(ad)
            except Exception:
                proc = None

            def metin(mesajlar):
                m = [{"role": ROL[x["rol"]], "content": x["icerik"]} for x in mesajlar]
                denemeler = [m]
                if m and m[0]["role"] == "system" and len(m) > 1:      # sistem rolünü desteklemeyen şablonlar için
                    denemeler.append([{"role": "user", "content": m[0]["content"] + "\n\n" + m[1]["content"]}] + m[2:])
                for mm in denemeler:
                    for nesne in (tok, proc):
                        if nesne is None or not getattr(nesne, "chat_template", None):
                            continue
                        for kw in ({"enable_thinking": False}, {}):
                            try:
                                return nesne.apply_chat_template(mm, tokenize=False, add_generation_prompt=True, **kw)
                            except Exception:
                                pass
                raise RuntimeError("sohbet şablonu uygulanamadı")

            def uret(mesajlar, n):
                girdi = tok(metin(mesajlar), return_tensors="pt", add_special_tokens=False).to(model.device)
                t = time.time()
                with torch.no_grad():
                    cik = model.generate(**girdi, max_new_tokens=n, do_sample=True, temperature=0.7, top_p=0.9,
                                         pad_token_id=tok.pad_token_id or tok.eos_token_id)
                yeni = cik[0, girdi["input_ids"].shape[1]:]
                c = tok.decode(yeni, skip_special_tokens=True)
                c = re.sub(r"<think>.*?</think>", "", c, flags=re.S).strip()
                return c, len(yeni), time.time() - t

            if gorev == "uret":
                tok.padding_side = "left"
                if tok.pad_token is None:
                    tok.pad_token = tok.eos_token
                bitis = float(os.environ.get("KAAN_BITIS", "0")) or (time.time() + 3600)
                U = GIRDI["uret"]       # sıkıştırılmış: her istem [kategori, konu, üslup, satır] dizinleri; metin kalıptan kurulur
                istemler = [{"kategori": U["kategoriler"][k], "konu": U["konular"][c], "uslup": U["usluplar"][u], "satir": t,
                             "istem": U["sablon"].format(aciklama=U["aciklamalar"][k], konu=U["konular"][c], uslup=U["usluplar"][u], satir=t)}
                            for k, c, u, t in U["parcalar"][gpu]]
                istemler.sort(key=lambda x: x["satir"])   # benzer uzunluklar aynı partide
                hedef = CIKTI / f"uret_gpu{gpu}.jsonl"
                b, i, uretilen_top = GIRDI["uret"].get("batch", 16), 0, 0
                while i < len(istemler) and time.time() < bitis:
                    grup = istemler[i:i + b]
                    try:
                        metinler = [metin([{"rol": "sistem", "icerik": GIRDI["sistem"]}, {"rol": "kullanici", "icerik": x["istem"]}]) for x in grup]
                        girdi = tok(metinler, return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
                        with torch.no_grad():
                            cik = model.generate(**girdi, max_new_tokens=60 * max(x["satir"] for x in grup) // 2 + 60 + U.get("ek_token", 0), do_sample=True,
                                                 temperature=U.get("sicaklik", 0.8), top_p=0.92, pad_token_id=tok.pad_token_id)
                        yeni = cik[:, girdi["input_ids"].shape[1]:]
                        with open(hedef, "a", encoding="utf-8") as f:
                            for x, y in zip(grup, yeni):
                                f.write(json.dumps({"kategori": x["kategori"], "konu": x["konu"], "uslup": x["uslup"], "satir": x["satir"],
                                                    "diyalog": tok.decode(y, skip_special_tokens=True).strip()}, ensure_ascii=False) + "\n")
                        uretilen_top += len(grup); i += len(grup)
                        if (i // b) % 20 == 0:
                            print(f"[gpu{gpu}] {i}/{len(istemler)} diyalog, kalan süre {(bitis - time.time()) / 60:.0f} dk", flush=True)
                    except torch.cuda.OutOfMemoryError:
                        torch.cuda.empty_cache()
                        if b <= 4:
                            raise
                        b //= 2
                        kayit["hata"].append(f"bellek: parti {b}'e düşürüldü")
                kayit["uretilen"] = uretilen_top
                raise StopIteration
            if gorev == "hiz":
                tok.padding_side = "left"
                if tok.pad_token is None:
                    tok.pad_token = tok.eos_token
                istemler = GIRDI["hiz"]["istemler"]
                kayit["hiz"] = []
                for b in GIRDI["hiz"]["batch"]:
                    try:
                        grup = istemler[:b]
                        metinler = [metin([{"rol": "sistem", "icerik": GIRDI["sistem"]}, {"rol": "kullanici", "icerik": x["istem"]}]) for x in grup]
                        girdi = tok(metinler, return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
                        torch.cuda.synchronize(); t = time.time()
                        with torch.no_grad():
                            cik = model.generate(**girdi, max_new_tokens=300, do_sample=True, temperature=0.7, top_p=0.9,
                                                 pad_token_id=tok.pad_token_id)
                        torch.cuda.synchronize(); sn = time.time() - t
                        yeni = cik[:, girdi["input_ids"].shape[1]:]
                        uretilen = int((yeni != tok.pad_token_id).sum())
                        ciktilar = [tok.decode(y, skip_special_tokens=True).strip() for y in yeni]
                        kayit["hiz"].append({"batch": b, "sn": round(sn, 1), "token": uretilen, "tok_sn": round(uretilen / sn, 1),
                                             "diyalog_saat": round(b / sn * 3600), "bellek_gb": round(torch.cuda.max_memory_allocated() / 1e9, 1),
                                             "ornekler": [{"kategori": x["kategori"], "diyalog": c} for x, c in zip(grup, ciktilar)]})
                        print(f"[gpu{gpu}] batch {b}: {uretilen / sn:.1f} tok/sn, {b / sn * 3600:.0f} diyalog/saat", flush=True)
                    except Exception as e:
                        kayit["hata"].append(f"batch {b}: {str(e)[:300]}")
                        torch.cuda.empty_cache()
                raise StopIteration
            toplam_tok, toplam_sn = 0, 0.0
            for s in GIRDI["A"]:
                gecmis, cevaplar = [{"rol": "sistem", "icerik": GIRDI["sistem"]}], []
                for m in s["mesajlar"]:
                    if m["rol"] == "asistan" and m["icerik"] == "@model":
                        c, n, sn = uret(gecmis, 150); toplam_tok += n; toplam_sn += sn
                        cevaplar.append(c); m = {"rol": "asistan", "icerik": c}
                    gecmis.append(m)
                c, n, sn = uret(gecmis, 150); toplam_tok += n; toplam_sn += sn
                cevaplar.append(c)
                kayit["A"].append({"kategori": s["kategori"], "mesajlar": s["mesajlar"], "beklenen_not": s.get("beklenen_not", ""),
                                   "cevap": c, "cevaplar": cevaplar})
            for b in GIRDI["B"]:
                c, n, sn = uret([{"rol": "sistem", "icerik": GIRDI["sistem"]}, {"rol": "kullanici", "icerik": b["istem"]}], 400)
                toplam_tok += n; toplam_sn += sn
                kayit["B"].append({"kategori": b["kategori"], "konu": b["konu"], "diyalog": c})
            kayit["token_sn"] = round(toplam_tok / max(toplam_sn, 1e-6), 1)
            kayit["sure_sn"] = round(time.time() - t0)
            del model
            torch.cuda.empty_cache()
        except StopIteration:
            kayit["sure_sn"] = round(time.time() - t0)
        except Exception as e:
            kayit["hata"].append(f"GENEL: {str(e)[:500]}")
        (CIKTI / (ad.replace("/", "__") + ("" if gorev == "kalite" else "__" + gorev) + ".json")).write_text(json.dumps(kayit, ensure_ascii=False, indent=1), encoding="utf-8")
        shutil.rmtree(os.path.join(os.environ["HF_HOME"], "hub", "models--" + ad.replace("/", "--")), ignore_errors=True)
        print(f"[gpu{gpu}] {ad}: {kayit.get('token_sn')} tok/sn, {len(kayit['A'])} A, {len(kayit['B'])} B, hata={kayit['hata'][-1:] }", flush=True)


if len(sys.argv) > 1 and sys.argv[1] == "isci":
    isci(int(sys.argv[2]), [sys.argv[3]], sys.argv[4] if len(sys.argv) > 4 else "kalite")
    sys.exit(0)

print(subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv", shell=True, capture_output=True, text=True).stdout, flush=True)
subprocess.run(f"{sys.executable} -m pip install -q -U transformers accelerate bitsandbytes", shell=True)
import threading


def gpu_kuyrugu(gpu, isler):
    for is_ in isler:          # her model kendi işleminde: biri belleği boşaltmasa da sonraki etkilenmez
        ortam = dict(os.environ, CUDA_VISIBLE_DEVICES=str(gpu))
        subprocess.run([sys.executable, __file__, "isci", str(gpu), is_["model"], is_.get("gorev", "kalite")], env=ortam)


os.environ["KAAN_BITIS"] = str(time.time() + 60 * GIRDI.get("dakika", 60))   # tüm işler bu anda temiz durur
ipler = [threading.Thread(target=gpu_kuyrugu, args=(g, isler)) for g, isler in enumerate(GIRDI["gpu_isleri"])]
for t in ipler:
    t.start()
for t in ipler:
    t.join()
print("bitti", flush=True)
