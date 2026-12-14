"""Hazır açık HF modelini (eğitmeden) Kaan testlerinden geçirir: Konuşma-Test (120 senaryo), kısa bilgi (48), hafıza (10).
  python -m degerlendirme.hf_aday <hf_model_id> <cikti.json> [--duman] [--cpu-hiz] [--lora <peft_adapter_klasoru>]
Üretim: sıcaklık 0.7, top_p 0.95, en fazla 200 yeni token, tohum 7, modelin kendi chat template'i, düşünme kapalı.
Rapor: {"ozet", "sonuclar"} (kos.py ile aynı biçim) + kisa_bilgi, bellek, hiz."""
import argparse, json, re, time
from pathlib import Path

from degerlendirme.bellek_yokla import SENARYOLAR as BELLEK
from degerlendirme.konusma import _normalle, rapor, senaryo_kos

APP = Path(__file__).resolve().parents[2]
SISTEM = ("Sen Kaan'sın, Alfabe ekibinin geliştirdiği Türkçe sohbet asistanısın. Kısa, samimi ve doğru cevap ver; "
          "bilmediğin ya da göremediğin şeyi uydurma.")
# bellek senaryoları 0-3, 8-9: son soru bir bilgiyi geri çağırır; 4-7 öneri sorusu (otomatik puan yok, elle okunur)
BELLEK_ANAHTAR = {0: "mert", 1: "izmir", 2: "elif", 3: "ayşe", 8: "pamuk", 9: "20"}
_DUSUNME = re.compile(r"<think>.*?</think>|<\|channel\>thought.*?<channel\|>", re.S)


def yukle(model_id: str, cpu: bool, lora: str = ""):
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    yol = snapshot_download(model_id)
    boyut = sum(f.stat().st_size for f in Path(yol).glob("*.safetensors")) / 2**30
    tok = AutoTokenizer.from_pretrained(yol)
    if cpu:
        model, bicim = AutoModelForCausalLM.from_pretrained(yol, dtype=torch.bfloat16), "bf16-cpu"
    elif boyut > 6.5:  # 8 GB GPU'ya bf16 sığmaz
        hd = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16  # T4'te bf16 yok → fp16 hesaplama
        q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=hd)
        model, bicim = AutoModelForCausalLM.from_pretrained(yol, quantization_config=q, device_map={"": 0}, dtype=hd), "4bit-nf4" + ("" if hd == torch.bfloat16 else "-fp16")
    else:
        model, bicim = AutoModelForCausalLM.from_pretrained(yol, dtype=torch.bfloat16, device_map={"": 0}), "bf16"
    if lora:
        from peft import PeftModel
        model, bicim = PeftModel.from_pretrained(model, lora), bicim + "+lora"
    return tok, model.eval(), bicim, round(boyut, 2)


def uretici(tok, model, sistem_rolu: bool, kayit: list):
    import torch

    def uret(mesajlar: list[dict]) -> str:
        m = [{"role": "assistant" if x["rol"] == "asistan" else "user", "content": x["icerik"]} for x in mesajlar]
        if sistem_rolu:
            m = [{"role": "system", "content": SISTEM}] + m
        else:
            m[0]["content"] = SISTEM + "\n\n" + m[0]["content"]
        ids = tok.apply_chat_template(m, add_generation_prompt=True, return_tensors="pt", return_dict=True,
                                      enable_thinking=False).to(model.device)
        t0 = time.time()
        with torch.no_grad():
            cikti = model.generate(**ids, max_new_tokens=200, do_sample=True, temperature=0.7, top_p=0.95,
                                   pad_token_id=tok.pad_token_id or tok.eos_token_id)
        yeni = cikti[0, ids["input_ids"].shape[1]:]
        ham = tok.decode(yeni, skip_special_tokens=True)
        kayit.append({"sn": time.time() - t0, "token": len(yeni), "dusunme_sizdi": bool(_DUSUNME.search(ham) or "<think>" in ham)})
        return _DUSUNME.sub("", ham).strip()
    return uret


def main():
    p = argparse.ArgumentParser()
    p.add_argument("model"); p.add_argument("cikti")
    p.add_argument("--duman", action="store_true", help="3 senaryo + 3 soru + 2 bellek")
    p.add_argument("--lora", default="", help="PEFT adapter klasörü (eğitilmiş LoRA); taban model yine <model>")
    p.add_argument("--cpu-hiz", action="store_true", help="GPU'suz tek 100 token hız ölçümü (CUDA_VISIBLE_DEVICES='' ile çalıştır)")
    a = p.parse_args()
    import torch
    if a.cpu_hiz:
        torch.set_num_threads(4)
        tok, model, bicim, _ = yukle(a.model, cpu=True)
        ids = tok.apply_chat_template([{"role": "user", "content": "Bana İstanbul hakkında uzun bir yazı yaz."}], add_generation_prompt=True,
                                      return_tensors="pt", return_dict=True, enable_thinking=False)
        t0 = time.time()
        c = model.generate(**ids, max_new_tokens=100, min_new_tokens=100, do_sample=False)
        n, sn = c.shape[1] - ids["input_ids"].shape[1], time.time() - t0
        r = {"model": a.model, "bicim": bicim, "token": n, "sn": round(sn, 1), "cpu_token_sn": round(n / sn, 2), "ornek": tok.decode(c[0, ids["input_ids"].shape[1]:], skip_special_tokens=True)[:200]}
        Path(a.cikti).write_text(json.dumps(r, ensure_ascii=False, indent=1)); print(r); return
    tok, model, bicim, boyut = yukle(a.model, cpu=False, lora=a.lora)
    sistem_rolu = "system" in (tok.chat_template or "")
    kayit: list = []
    uret = uretici(tok, model, sistem_rolu, kayit)
    t0 = time.time()
    # 1) Konuşma-Test
    senaryolar = [json.loads(s) for s in (APP / "data/degerlendirme/konusma_v1.jsonl").read_text(encoding="utf-8").splitlines() if s.strip()]
    if a.duman:
        senaryolar = senaryolar[::40]
    torch.manual_seed(7)
    sonuclar = senaryo_kos(a.model, senaryolar, uret)
    r = rapor(sonuclar)
    # 2) kısa bilgi
    sorular = [json.loads(s) for s in (APP / "data/degerlendirme/kisa_bilgi_sorulari.jsonl").read_text(encoding="utf-8").splitlines() if s.strip()]
    if a.duman:
        sorular = sorular[:3]
    torch.manual_seed(7)
    kb = []
    for q in sorular:
        c = uret([{"rol": "kullanici", "icerik": q["soru"]}])
        kb.append({"soru": q["soru"], "olmali": q["olmali"], "cevap": c, "dogru": any(_normalle(o) in _normalle(c) for o in q["olmali"])})
    # 3) hafıza
    torch.manual_seed(7)
    bellek = []
    for i, s in enumerate(BELLEK[:2] if a.duman else BELLEK):
        m = []
        for u in s:
            m.append({"rol": "kullanici", "icerik": u}); m.append({"rol": "asistan", "icerik": uret(m)})
        puan = (_normalle(BELLEK_ANAHTAR[i]) in _normalle(m[-1]["icerik"])) if i in BELLEK_ANAHTAR else None
        bellek.append({"senaryo": i, "anahtar": BELLEK_ANAHTAR.get(i), "dogru": puan, "konusma": m})
    top, sn = sum(k["token"] for k in kayit), sum(k["sn"] for k in kayit)
    hiz = {"bicim": bicim, "safetensors_gb": boyut, "sistem_rolu": sistem_rolu, "uretim_sayisi": len(kayit), "toplam_token": top,
           "ort_token_sn": round(top / sn, 2), "ort_uretim_sn": round(sn / len(kayit), 2), "dusunme_sizan": sum(k["dusunme_sizdi"] for k in kayit),
           "gpu_tepe_bellek_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2), "ort_hf_token": round(top / len(kayit), 1)}
    r.update({"surum": "hf", "model": a.model, "senaryo_sayisi": len(senaryolar), "sure_sn": round(time.time() - t0), "ek_ayar": {"sicaklik": 0.7, "top_p": 0.95, "en_fazla_token": 200, "tohum": 7}, "lora": a.lora or None})
    ozet_kb = {"dogru": sum(k["dogru"] for k in kb), "toplam": len(kb)}
    ozet_bellek = {"dogru": sum(1 for b in bellek if b["dogru"]), "otomatik_puanlanan": sum(1 for b in bellek if b["dogru"] is not None)}
    Path(a.cikti).write_text(json.dumps({"ozet": r, "sonuclar": sonuclar, "kisa_bilgi": {"ozet": ozet_kb, "sonuclar": kb},
                                          "bellek": {"ozet": ozet_bellek, "sonuclar": bellek}, "hiz": hiz, "uretim_kayitlari": kayit}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"ozet": r, "kb": ozet_kb, "bellek": ozet_bellek, "hiz": hiz}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
