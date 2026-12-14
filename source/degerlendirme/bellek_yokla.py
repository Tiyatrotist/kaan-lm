"""Çok turlu bellek ve öneri yoklaması: her senaryoda kullanıcı mesajları sırayla verilir, model kendi cevaplarıyla devam eder.
  python -m degerlendirme.bellek_yokla <checkpoint> <cikti.json>   (tohum 7, sıcaklık 0.7, kural/RAG yok)"""
import json, sys
import torch
from degerlendirme.kos import yerel_uretici

SENARYOLAR = [
    ["selam ben mert", "bugün biraz yorgunum", "adım neydi?"],
    ["ben izmirde yaşıyorum", "bugün hava çok sıcak", "hangi şehirde yaşıyordum?"],
    ["kardeşimin adı elif", "bu hafta okula başladı", "kardeşimin adı neydi"],
    ["selam kaan ben ayşe", "lgs'ye hazırlanıyorum", "matematik çok zor geliyor", "benim adım ne?"],
    ["en sevdiğim renk mavi", "odamı boyayacağım", "sence hangi rengi seçmeliyim?"],
    ["köpek sahiplendim ama adını koyamadım, ne koyayım?"],
    ["canım çok sıkılıyor ne yapsam"],
    ["hafta sonu evde ne pişirsem, pratik bir şey öner"],
    ["kedimin adı pamuk", "çok yaramaz bir kedi", "kedimin adı neydi?"],
    ["ben 20 yaşındayım", "okulda robotik kulübüne giriyorum", "kaç yaşındaydım?"],
]

if __name__ == "__main__":
    torch.manual_seed(7)
    uret = yerel_uretici(sys.argv[1], {"sicaklik": 0.7})
    cikti = []
    for s in SENARYOLAR:
        m = []
        for u in s:
            m.append({"rol": "kullanici", "icerik": u})
            m.append({"rol": "asistan", "icerik": uret(m)})
        cikti.append(m)
        print(" | ".join(("K: " if x["rol"] == "kullanici" else "KAAN: ") + x["icerik"] for x in m), flush=True)
    json.dump({"model": sys.argv[1], "sonuclar": cikti}, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
