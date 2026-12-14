"""Ret ölçümü: modelin "bilmem/söyleyemem" kalıbını ne sıklıkla kullandığı (Konuşma-Test'in 12 senaryosundan çok daha geniş).

İstem grupları (data/dpo/olc_istemleri.jsonl, ilk koşuda kurulur; DPO-2 eğitimi bu kullanıcı mesajlarını DIŞLAR):
  val_bilmeme / val_capa : DPO-1 doğrulama çiftlerinin istemleri
  ek_bilmeme             : bilmeme dosyalarından 100 ek istem
  ek_capa                : SFT-3 karışımından 100 selam/kimlik/vedalaşma/duygu/günlük istemi (ilk tur)
Her istem için 2 örnek, sıcaklık 0.7 (Konuşma-Test ayarları), sabit tohum. Ret = veri/dpo_cift.RET regex'i.
Kullanım (kök = ~/kaan/repo):  python -I source/degerlendirme/ret_olc.py --ckpt workspaces/temel/en_iyi.pt --cikti raporlar/ret-olc-sft3.json
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from veri.dpo_cift import CAPA_DOSYASI, RET, bilmeme_adaylari, cevap_uret, satirlar  # noqa: E402

KATEGORILER = ["selamlasma", "kimlik", "vedalasma", "duygu", "gunluk"]


def istemleri_kur(kok: Path, yol: Path) -> list[dict]:
    if yol.exists():
        return satirlar(yol)
    dpo1 = [c for ad in ("egitim", "dogrulama") for c in satirlar(kok / "data/dpo" / f"{ad}.jsonl")]
    kullanilan = {m["icerik"] for c in dpo1 for m in c["mesajlar"] if m["rol"] == "kullanici"}
    istemler = [{"grup": "val_" + c["tur"], "mesajlar": c["mesajlar"]}
                for c in satirlar(kok / "data/dpo/dogrulama.jsonl")]
    rnd = random.Random(7)
    ek = bilmeme_adaylari(kok, random.Random(1337))
    ek = [h for h in ek if h["mesajlar"][1]["icerik"] not in {i["mesajlar"][1]["icerik"] for i in istemler if i["grup"] == "val_bilmeme"}]
    istemler += [{"grup": "ek_bilmeme", "mesajlar": h["mesajlar"][:-1]} for h in rnd.sample(ek, 100)]
    havuz = {k: [] for k in KATEGORILER}
    for h in satirlar(kok / CAPA_DOSYASI):
        if h.get("kategori") in havuz and h.get("kaynak") == "sentetik" and "_kaynak" in h and h["mesajlar"][1]["icerik"] not in kullanilan:
            havuz[h["kategori"]].append(h["mesajlar"][:2])
    for k in KATEGORILER:
        istemler += [{"grup": "ek_capa", "mesajlar": m} for m in rnd.sample(havuz[k], 20)]
    yol.write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in istemler), encoding="utf-8")
    return istemler


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--kok", default=str(Path(__file__).resolve().parents[2]))
    p.add_argument("--ckpt", required=True)
    p.add_argument("--cikti", required=True)
    p.add_argument("--ornek", type=int, default=2)
    a = p.parse_args()
    kok = Path(a.kok)
    istemler = istemleri_kur(kok, kok / "data/dpo/olc_istemleri.jsonl")
    import torch
    from cekirdek.egitim import checkpoint_yukle
    from cekirdek.tokenizer import Tokenizer

    model, _ = checkpoint_yukle(kok / a.ckpt, "cuda")
    tok = Tokenizer(kok / "data/tokenizer_v2/tokenizer.model")
    torch.manual_seed(2026)
    sonuclar = []
    for i in istemler:
        cevaplar = [cevap_uret(model, tok, i["mesajlar"]) for _ in range(a.ornek)]
        sonuclar.append({**i, "cevaplar": cevaplar})
    ozet = {}
    for grup in sorted({s["grup"] for s in sonuclar}):
        c = [x for s in sonuclar if s["grup"] == grup for x in s["cevaplar"]]
        ozet[grup] = {"istem": sum(s["grup"] == grup for s in sonuclar), "ret_orani": round(sum(bool(RET.search(x)) for x in c) / len(c), 4),
                      "ort_sozcuk": round(sum(len(x.split()) for x in c) / len(c), 1)}
    for ad, gruplar in (("bilmeme", ("val_bilmeme", "ek_bilmeme")), ("capa", ("val_capa", "ek_capa"))):
        c = [x for s in sonuclar if s["grup"] in gruplar for x in s["cevaplar"]]
        ozet[ad] = {"ret_orani": round(sum(bool(RET.search(x)) for x in c) / len(c), 4), "ort_sozcuk": round(sum(len(x.split()) for x in c) / len(c), 1)}
    Path(kok / a.cikti).parent.mkdir(parents=True, exist_ok=True)
    (kok / a.cikti).write_text(json.dumps({"ozet": ozet, "sonuclar": sonuclar}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(ozet, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
