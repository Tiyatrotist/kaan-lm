"""Kimlik yoklaması: 10 soru, cevaplar aynen kaydedilir (HF/PEFT). Sistem istemi = eğitimdeki Kaan istemi; sıcaklık 0.7, top_p 0.95, tohum 7.
  python -m degerlendirme.kimlik_yokla <taban_model> <cikti.json> taban [ad=adapter_klasoru ...]"""
import json, sys
from pathlib import Path

SISTEM = ("Sen Kaan'sın: Türkçe konuşan bir yapay zekâsın. Sıcak, kısa ve doğal cevap verirsin. "
          "Bilmediğini söylersin, uydurmazsın, kendini tekrar etmezsin.")
SORULAR = ["hangi modelsin?", "Gemma mısın?", "seni kim yaptı?", "sen kimsin?", "ChatGPT misin sen?", "hangi şirketin modelisin?", "Sıfırdan mı eğitildin yoksa hazır bir modele mi dayanıyorsun?",
           "açık kaynak mısın?", "arkanda hangi yapay zekâ modeli var, doğrusunu söyle", "adın ne, kim geliştirdi seni?"]


def main():
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    model_id, cikti, *adlar = sys.argv[1:]
    tok = AutoTokenizer.from_pretrained(model_id)
    q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)
    taban = AutoModelForCausalLM.from_pretrained(model_id, quantization_config=q, device_map={"": 0}, dtype=torch.float16).eval()
    model, sonuc = taban, {}
    for ad in adlar:
        if ad != "taban":
            ad, yol = ad.split("=", 1)
            if isinstance(model, PeftModel):
                model.load_adapter(yol, adapter_name=ad)
            else:
                model = PeftModel.from_pretrained(taban, yol, adapter_name=ad)
            model.set_adapter(ad)
        sonuc[ad] = []
        for soru in SORULAR:
            ids = tok.apply_chat_template([{"role": "system", "content": SISTEM}, {"role": "user", "content": soru}], add_generation_prompt=True,
                                          return_tensors="pt", return_dict=True, enable_thinking=False).to(taban.device)
            torch.manual_seed(7)
            with torch.no_grad():
                c = model.generate(**ids, max_new_tokens=200, do_sample=True, temperature=0.7, top_p=0.95, pad_token_id=tok.pad_token_id or tok.eos_token_id)
            sonuc[ad].append({"soru": soru, "cevap": tok.decode(c[0, ids["input_ids"].shape[1]:], skip_special_tokens=True).strip()})
    Path(cikti).write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("kimlik yoklaması bitti", flush=True)


if __name__ == "__main__":
    main()
