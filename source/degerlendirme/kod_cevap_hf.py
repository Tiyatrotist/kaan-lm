"""Kod görevlerine HF/PEFT ile cevap üretir (kod_olc.py --cevaplar ile sınanır; model kodu burada ÇALIŞTIRILMAZ).
  python -m degerlendirme.kod_cevap_hf <taban_model> <cikti_klasoru> taban [ad=adapter_klasoru ...]
Sistem istemi = canlıdaki kod niyeti istemi; sıcaklık 0.2, top_p 0.95, tohum 7, en fazla 600 yeni token (kod_olc ile aynı). 'taban' en başta verilmeli (adaptörsüz)."""
import json, sys, time
from pathlib import Path

from degerlendirme.kod_olc import GOREV_YOLU, KOD_SISTEM_EK, SISTEM


def main():
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    model_id, cikti, *adlar = sys.argv[1:]
    tok = AutoTokenizer.from_pretrained(model_id)
    q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)
    taban = AutoModelForCausalLM.from_pretrained(model_id, quantization_config=q, device_map={"": 0}, dtype=torch.float16).eval()
    gorevler = [json.loads(s) for s in GOREV_YOLU.read_text(encoding="utf-8").splitlines() if s.strip()]
    model = taban
    for ad in adlar:
        yol = None
        if ad != "taban":
            ad, yol = ad.split("=", 1)
            if isinstance(model, PeftModel):
                model.load_adapter(yol, adapter_name=ad)
            else:
                model = PeftModel.from_pretrained(taban, yol, adapter_name=ad)
            model.set_adapter(ad)
        sonuc = {}
        for g in gorevler:
            ids = tok.apply_chat_template([{"role": "system", "content": SISTEM + KOD_SISTEM_EK}, {"role": "user", "content": g["istem"]}], add_generation_prompt=True,
                                          return_tensors="pt", return_dict=True, enable_thinking=False).to(taban.device)
            torch.manual_seed(7)
            with torch.no_grad():
                c = model.generate(**ids, max_new_tokens=600, do_sample=True, temperature=0.2, top_p=0.95, pad_token_id=tok.pad_token_id or tok.eos_token_id)
            yeni = c[0, ids["input_ids"].shape[1]:]
            sonuc[g["id"]] = {"cevap": tok.decode(yeni, skip_special_tokens=True).strip(), "token": len(yeni)}
        Path(cikti, f"kod_cevap_{ad}.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), encoding="utf-8")
        print("kod cevapları:", ad, len(sonuc), flush=True)


if __name__ == "__main__":
    main()
