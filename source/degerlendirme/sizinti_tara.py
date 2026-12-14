"""Değerlendirme sorularının eğitim verisiyle örtüşmesini tarar.
Kullanım: sizinti_tara.py [--isaretle]   (--isaretle: örtüşen değerlendirme satırlarına "sizinti": true ekler; satır silinmez, anlamı değişmez)
Çıktı: data/degerlendirme/sizinti_listesi.json"""
import glob, json, re, sys
from pathlib import Path

KOK = Path("/srv/apps/kaan")
DEG = KOK / "data/degerlendirme"
SETLER = ["kisa_bilgi_sorulari", "kisa_bilgi_sorulari_2", "ayrinti_sorulari", "konusma_v1"]
EGITIM = ["data/sohbet*/*.jsonl", "data/sohbet_urun_*/*.jsonl", "data/dpo/*.jsonl", "data/diyalog/**/*.jsonl",
          "data/guvenlik_sinif_v1/egitim.jsonl", "workspaces/*/egitim_kaydi.jsonl"]


def normalle(s: str) -> str:
    """Türkçe küçük harf (İ→i, I→ı), noktalama ve boşluk atılır."""
    s = s.replace("İ", "i").replace("I", "ı").lower()
    return re.sub(r"[\W_]+", "", s)


def metinler(satir: dict) -> list[str]:
    """Bir jsonl satırındaki soru metinleri: kullanıcı mesajları, 'soru', 'metin', 'prompt'."""
    m = [x.get("icerik", "") for x in satir.get("mesajlar") or [] if isinstance(x, dict) and x.get("rol") in ("kullanici", "user")]
    m += [satir[k] for k in ("soru", "metin", "prompt") if isinstance(satir.get(k), str)]
    return [t for t in m if isinstance(t, str)]


def satirlar(yol):
    for l in open(yol, encoding="utf-8", errors="replace"):
        try:
            x = json.loads(l)
        except ValueError:
            continue
        if isinstance(x, dict):
            yield x


def egitim_kumesi() -> set[str]:
    kume = set()
    for g in EGITIM:
        for y in glob.glob(str(KOK / g), recursive=True):
            for x in satirlar(y):
                kume.update(n for n in map(normalle, metinler(x)) if n)
    return kume


def ortusenler(ad: str, kume: set[str]) -> list[dict]:
    """Eğitim kümesiyle örtüşen değerlendirme satırları (id = 0 tabanlı satır sırası). konusma_v1 için yalnız ilk kullanıcı mesajı."""
    sonuc = []
    for i, x in enumerate(satirlar(DEG / f"{ad}.jsonl")):
        t = metinler(x)[:1]
        if t and normalle(t[0]) in kume:
            sonuc.append({"id": i, "metin": t[0]})
    return sonuc


if __name__ == "__main__":
    kume = egitim_kumesi()
    liste = {ad: ortusenler(ad, kume) for ad in SETLER}
    for ad, l in liste.items():
        n = sum(1 for _ in satirlar(DEG / f"{ad}.jsonl"))
        print(f"{ad:24s} örtüşen {len(l):3d} / {n}")
    (DEG / "sizinti_listesi.json").write_text(json.dumps(liste, ensure_ascii=False, indent=1), encoding="utf-8")
    if "--isaretle" in sys.argv:
        for ad, l in liste.items():
            ids = {o["id"] for o in l}
            yol = DEG / f"{ad}.jsonl"
            satir = [json.loads(s) for s in open(yol, encoding="utf-8") if s.strip()]
            for i, x in enumerate(satir):
                x.pop("sizinti", None)
                if i in ids:
                    x["sizinti"] = True
            yol.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in satir), encoding="utf-8")
