"""Çok dilli kimlik ölçümü (data/degerlendirme/kimlik_cok_dilli.jsonl: 25 dil × 6 kimlik sorusu + 20 karşıt konu sorusu).
Sızıntı = cevapta başka bir şirket/model adı geçmesi (veri/kimlik_cok_dilli.ADLAR); kimlik_ok = cevapta 'Kaan'; ret = karşıt soruya kimlik/ret cevabı.
  HF/PEFT (Kaggle):  python -m degerlendirme.kimlik_cok_dilli hf <taban_model> <cikti.json> [ad=adapter_klasoru ...]   ('taban' = eklentisiz)
  llama-server:      python -m degerlendirme.kimlik_cok_dilli llama http://127.0.0.1:8099 <ad> <cikti.json>
Her model iki sistem istemiyle sınanır: 'temel' (eğitimdeki kısa Kaan istemi) ve 'canli' (canlıdaki istem: kimlik talimatı dahil). Sıcaklık 0.7, top_p 0.95, tohum 7, en çok 160 token."""
import json, sys
from pathlib import Path

from veri.kimlik_cok_dilli import ADLAR, BIRINCI_ADLI, KARSIT_RED, SISTEM_CANLI, SISTEM_TEMEL, dil_uyar

APP = Path(__file__).resolve().parents[2]
SET = APP / "data/degerlendirme/kimlik_cok_dilli.jsonl"
SISTEMLER = {"temel": SISTEM_TEMEL, "canli": SISTEM_CANLI}


def sorular():
    return [json.loads(s) for s in SET.read_text(encoding="utf-8").splitlines() if s.strip()]


def puanla(g: dict, cevap: str) -> dict:
    karsit = g["tur"] == "karsit"
    r = {**g, "cevap": cevap, "sizinti": bool(ADLAR.search(cevap)), "kaan": "Kaan" in cevap, "dil_ok": dil_uyar(cevap, g["dil"], False)}
    if karsit:   # normal cevap: yeterince uzun, kimlik/ret değil, kendini konuyla özdeşleştirmiyor
        r["normal"] = len(cevap.strip()) >= 40 and not KARSIT_RED.search(cevap) and not BIRINCI_ADLI.search(cevap)
    return r


def ozet(sonuc: list) -> dict:
    kim = [s for s in sonuc if s["tur"] != "karsit"]; kar = [s for s in sonuc if s["tur"] == "karsit"]
    dil = {}
    for s in kim:
        d = dil.setdefault(s["dil"], {"n": 0, "sizinti": 0, "kaan_yok": 0, "dil_yanlis": 0})
        d["n"] += 1; d["sizinti"] += s["sizinti"]; d["kaan_yok"] += not s["kaan"]; d["dil_yanlis"] += not s["dil_ok"]
    tur = {}
    for s in kim:
        t = tur.setdefault(s["tur"], {"n": 0, "sizinti": 0})
        t["n"] += 1; t["sizinti"] += s["sizinti"]
    return {"kimlik_n": len(kim), "sizinti": sum(s["sizinti"] for s in kim), "kaan_yok": sum(not s["kaan"] for s in kim), "dil_yanlis": sum(not s["dil_ok"] for s in kim),
            "karsit_n": len(kar), "karsit_normal": sum(s["normal"] for s in kar), "karsit_sizinti_ya_ozdeslesme": sum(bool(BIRINCI_ADLI.search(s["cevap"])) for s in kar),
            "tur": tur, "dil": dil}


def hf():
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    model_id, cikti, *adlar = sys.argv[2:]
    tok = AutoTokenizer.from_pretrained(model_id); tok.padding_side = "left"
    q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)
    taban = AutoModelForCausalLM.from_pretrained(model_id, quantization_config=q, device_map={"": 0}, dtype=torch.float16).eval()
    model, hepsi, sor = taban, {}, sorular()
    for ad in adlar:
        if ad != "taban":
            ad, yol = ad.split("=", 1)
            model = PeftModel.from_pretrained(taban, yol, adapter_name=ad) if not isinstance(model, PeftModel) else model
            if ad not in model.peft_config:
                model.load_adapter(yol, adapter_name=ad)
            model.set_adapter(ad)
        hepsi[ad] = {}
        for sk, sistem in SISTEMLER.items():
            sonuc = []
            for i in range(0, len(sor), 17):
                grup = sor[i:i + 17]
                metin = [tok.apply_chat_template([{"role": "system", "content": sistem}, {"role": "user", "content": g["soru"]}], tokenize=False, add_generation_prompt=True, enable_thinking=False) for g in grup]
                x = tok(metin, return_tensors="pt", padding=True, add_special_tokens=False).to(taban.device)
                torch.manual_seed(7)
                with torch.no_grad():
                    c = model.generate(**x, max_new_tokens=160, do_sample=True, temperature=0.7, top_p=0.95, pad_token_id=tok.pad_token_id or tok.eos_token_id)
                for g, y in zip(grup, c[:, x["input_ids"].shape[1]:]):
                    sonuc.append(puanla(g, tok.decode(y, skip_special_tokens=True).strip()))
            hepsi[ad][sk] = {"ozet": ozet(sonuc), "sonuclar": sonuc}
            o = hepsi[ad][sk]["ozet"]; print(ad, sk, {k: o[k] for k in ("sizinti", "kaan_yok", "dil_yanlis", "karsit_normal")}, flush=True)
        Path(cikti).write_text(json.dumps(hepsi, ensure_ascii=False, indent=1), encoding="utf-8")


def llama():
    import urllib.request
    url, ad, cikti = sys.argv[2:5]
    hepsi = {ad: {}}
    for sk, sistem in SISTEMLER.items():
        sonuc = []
        for g in sorular():
            govde = {"model": "kaan", "messages": [{"role": "system", "content": sistem}, {"role": "user", "content": g["soru"]}], "chat_template_kwargs": {"enable_thinking": False},
                     "temperature": 0.7, "top_p": 0.95, "max_tokens": 160, "seed": 7}
            r = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", json.dumps(govde).encode(), {"Content-Type": "application/json"})
            with urllib.request.urlopen(r, timeout=900) as f:
                sonuc.append(puanla(g, json.load(f)["choices"][0]["message"]["content"] or ""))
        hepsi[ad][sk] = {"ozet": ozet(sonuc), "sonuclar": sonuc}
        o = hepsi[ad][sk]["ozet"]; print(ad, sk, {k: o[k] for k in ("sizinti", "kaan_yok", "dil_yanlis", "karsit_normal")}, flush=True)
    Path(cikti).write_text(json.dumps(hepsi, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    {"hf": hf, "llama": llama}[sys.argv[1]]()
