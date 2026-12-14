"""Kısa bilgi soruları ölçümü (model YOK): data/degerlendirme/kisa_bilgi_sorulari[_2].jsonl → ara + doğrudan cevap yolları.

Her soru için: ilk arama sonucu cevabı içeriyor mu; dogrudan_cevap/ayrinti_cevabi ne verdi; model "bilgi yok" derse
devreye giren yedek cümle (ilgili_cumle) ne verdi — ve her biri "olmali" sözcüklerinden birini içeriyor mu (şapka/büyük harf katlanır).
Varsayılan: canlı Vikipedi kapalı (ağa çıkmaz). --canli: gerçek API yolu (yerel + canlı Vikipedi, en çok ~2 istek/sn).
Kullanım: python -m rag.kisa_bilgi_olc [--kume 2] [--canli] [--eski] [-v]      (--eski: yedek cümle eski, gevşek kuralla)
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, "/srv/apps/kaan/source")
sys.path.insert(0, "/srv/apps/kaan/products/api")
import kaan_api  # noqa: E402
from rag.ara import Arayici, katla  # noqa: E402
from rag.dogrudan import dogrudan_cevap  # noqa: E402

DIZIN = Path("/srv/apps/kaan/data/degerlendirme")


def iceriyor(metin: str, olmali: list[str]) -> bool:
    m = katla(metin.lower())
    return any(katla(o.lower()) in m for o in olmali)


def main():
    eski, ayrintili, canli = "--eski" in sys.argv, "-v" in sys.argv, "--canli" in sys.argv
    kume = sys.argv[sys.argv.index("--kume") + 1] if "--kume" in sys.argv else "1"
    dosya = DIZIN / ("kisa_bilgi_sorulari.jsonl" if kume == "1" else f"kisa_bilgi_sorulari_{kume}.jsonl")
    if not canli:
        kaan_api.vikipedi_canli.ayrinti = lambda *a, **k: ""
    ar = Arayici()
    satirlar = [json.loads(s) for s in dosya.read_text().splitlines() if s.strip()]
    say = dict(son=0, son_ok=0, ilk=0, ilk3=0, dog=0, dog_ok=0, yedek=0, yedek_ok=0)
    sure = 0.0
    for s in satirlar:
        t = time.perf_counter()
        if canli:
            sonuc = kaan_api.yerel_ve_canli(ar, s["soru"], s["soru"], 3)
        else:
            sonuc = ar.ara(s["soru"], k=3)
        sure += time.perf_counter() - t
        if canli:
            time.sleep(0.5)
        ilk_ok = bool(sonuc) and iceriyor(sonuc[0]["govde"], s["olmali"])
        d = dogrudan_cevap(s["soru"], sonuc)
        if d is None:
            d, sonuc2 = kaan_api.ayrinti_cevabi(s["soru"], sonuc)
        y = kaan_api.ilgili_cumle(s["soru"], sonuc, kesin=not eski)
        say["ilk"] += ilk_ok
        say["ilk3"] += any(iceriyor(r["govde"], s["olmali"]) for r in sonuc)
        if d:
            say["dog"] += 1
            say["dog_ok"] += iceriyor(d[0], s["olmali"])
        if y:
            say["yedek"] += 1
            say["yedek_ok"] += iceriyor(y[0], s["olmali"])
        son = d or y                         # API'nin modelden önceki kararı: doğrudan cevap, yoksa model + (bilgi yok derse) yedek cümle
        say["son"] += bool(son)
        say["son_ok"] += bool(son) and iceriyor(son[0], s["olmali"])
        if ayrintili:
            print(f"{'D' + ('+' if d and iceriyor(d[0], s['olmali']) else '-') if d else '  '} "
                  f"{'Y' + ('+' if y and iceriyor(y[0], s['olmali']) else '-') if y else '  '} {'1' if ilk_ok else ' '} {s['soru']} | "
                  f"{(d[0] if d else (y[0] if y else ''))[:90]}")
    n = len(satirlar)
    print(f"soru={n} ilk_sonuc_cevabi_iceriyor={say['ilk']} ilk3={say['ilk3']} | dogrudan: verilen={say['dog']} dogru={say['dog_ok']} yanlis={say['dog'] - say['dog_ok']}"
          f" | son_cevap(dogrudan>yedek): verilen={say['son']} dogru={say['son_ok']} yanlis={say['son'] - say['son_ok']}"
          f" | yedek_cumle: verilen={say['yedek']} dogru={say['yedek_ok']} yanlis={say['yedek'] - say['yedek_ok']} | ort_arama_ms={1000 * sure / n:.0f}")


if __name__ == "__main__":
    main()
