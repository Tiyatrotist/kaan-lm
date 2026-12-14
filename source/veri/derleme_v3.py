"""Ön eğitim derlemesi v3 (Görev 9): kaynakları süzer, kaynaklar arası tekrarları eler, hedef token'a göre seçer, parquet yazar.

Gerçekçi karışım (2026-10-19 ölçümü): FineWeb-2 ~10,4 mr token, geri kalan her şey ~120 M. Plandaki %15 diyalog / %15 kitap
mümkün değil → küçük, değerli kaynaklar en çok 4 kez tekrarlanır (daha fazlası ezber), hacmi FineWeb doldurur; FineWeb'de
konuşma biçimli belgeler (soru, 1./2. şahıs: forum, yorum, soru-cevap) önce seçilir, kalan bütçe Türkçe akıcılık puanına göre.

Akış: (1) küçük kaynakların bant özetleri  (2) web dosyaları paralel taranır: temizle → puanlar + bant özetleri, `gecici/`'ye
npz (yarıda kalırsa kaldığı yerden sürer)  (3) tekrar eleme: önce küçük kaynaklar kendi içinde, sonra web onlara ve kendine
karşı  (4) web seçimi  (5) yazma: kaynaklar yeniden okunur (metin bellekte tutulmaz), `parca_NNNNN.parquet` {metin, kaynak}
+ `ISTATISTIK.md`. Karıştırma (shuffle) tokenize aşamasında yapılır.

  agir.sh derleme-v3 env PYTHONPATH=source runtime/venv/bin/python -m veri.derleme_v3 --cikti data/ham_v3/derleme
"""
from __future__ import annotations

import argparse
import json
from array import array
import re
from dataclasses import dataclass
from multiprocessing import Pool
from pathlib import Path
from typing import Iterator

import numpy as np

from rag.niyet import BIRINCI_SAHIS, IKINCI_SAHIS, kucult
from toplayicilar.kalite import kelimeler, turkce_mi, turkce_puani
from veri.dedup import imzala, kopya_maskesi
from veri.diyalog import YASAKLI
from veri.matematik import TURLER, soru_uret

APP = Path("/srv/apps/kaan")
KR_TOKEN = 4.15                 # FineWeb örneğinde karakter/token (32k tokenizer, 2026-10-19)
ESIK_KONUSMA = 0.5              # bu puanın üstündeki web belgeleri önce seçilir
EN_AZ_KARAKTER = 200
PARTI = 2000                    # imzalama partisi

BOS_SATIR = re.compile(
    r"^(?:paylaş|yorum yap|yorumlar?|yanıtla|cevapla|beğen|takip et|giriş yap|üye ol|kayıt ol|oturum aç|şifremi unuttum|"
    r"devamını oku|daha fazla|tümünü gör|ana ?sayfa|iletişim|hakkımızda|gizlilik politikası|çerez politikası|künye|"
    r"önceki|sonraki|geri dön|yukarı|menü|ara|abone ol|etiketler?:?.*|kategori:?.*|okunma:?.*|"
    r"bu soru yeni görüşlere kapandı!?.*)$", re.I)
TELIF = re.compile(r"tüm hakları saklıdır|copyright|©|çerez(?:ler)? kullan|cookie", re.I)
SPAM = re.compile(r"\b(?:eskort|escort|viagra|cialis|kumarhane|casino|bahis|iddaa|betting|porno?|sex|seks|xxx|hacklink|"
                  r"deneme bonusu|freespin|rulet|jackpot|sikiş|erotik)\w*", re.I)
SPAM_URL = re.compile(r"eskort|escort|bahis|casino|porn|sex|viagra|bonus|slot|iddaa|betting|hacklink", re.I)
SON_NOKTALAMA = (".", "!", "?", "…", ":", '"', "»", ")")


@dataclass
class Kaynak:
    ad: str
    tur: str                    # web | jsonl | diyalog | cumle | matematik
    yollar: list[str]
    tekrar: int = 1
    adet: int = 0               # matematik: üretilecek soru sayısı
    tekillestir: bool = True    # kalıp üretimli kaynakta (matematik) kapalı: sayılar dışında aynı metinler kasıtlı


# --------------------------------------------------------------------------- belge düzeyi
def temizle(metin: str, url: str = "") -> str | None:
    """Gezinme/telif/tekrar satırlarını atar; kısa, Türkçe olmayan, spam ya da küfürlü belgeyi reddeder (None)."""
    if url and SPAM_URL.search(url):
        return None
    satirlar, gorulen = [], set()
    for i, s in enumerate(metin.split("\n")):
        s = re.sub(r"[ \t]+", " ", s).strip()
        if not s or s in gorulen or BOS_SATIR.match(s) or TELIF.search(s):
            continue
        if i and not s.endswith(SON_NOKTALAMA) and len(s.split()) < 6:    # menü/etiket parçası (ilk satır başlıktır)
            continue
        gorulen.add(s)
        satirlar.append(s)
    t = "\n".join(satirlar)
    if len(t) < EN_AZ_KARAKTER:
        return None
    if len(SPAM.findall(t)) >= 2 or len(YASAKLI.findall(kucult(t))) >= 3:
        return None
    return t if turkce_mi(t) else None


def konusma_puani(metin: str) -> float:
    """0–1: soru oranı + 1./2. şahıs yoğunluğu (forum, yorum, soru-cevap yüksek; haber/ansiklopedi düşük)."""
    cumle = [c for c in re.split(r"[.!?…]+", metin) if c.strip()]
    k = kelimeler(metin)
    if not cumle or not k:
        return 0.0
    m = kucult(metin)
    soru = metin.count("?") / len(cumle)
    kisi = (len(BIRINCI_SAHIS.findall(m)) + len(IKINCI_SAHIS.findall(m))) / len(k)
    return round(0.5 * min(1.0, soru / 0.3) + 0.5 * min(1.0, kisi / 0.08), 4)


def diyalog_metni(d: dict) -> str:
    """Ön eğitimde diyalog: sistem komutu ve rol adları olmadan, tire ile konuşma (romandaki gibi)."""
    return "\n".join("— " + m["icerik"].strip() for m in d["mesajlar"] if m["rol"] in ("kullanici", "asistan"))


def matematik_metni(i: int) -> str:
    s = soru_uret(TURLER[i % len(TURLER)], 1 + (i // len(TURLER)) % 3, i)
    adimlar = "\n".join(f"{n}. {a}" for n, a in enumerate(s["cozum_adimlari"], 1))
    return f"Soru: {s['soru']}\nÇözüm:\n{adimlar}\nCevap: {s['cevap']}"


def belgeler(k: Kaynak) -> Iterator[tuple[str, str]]:
    """(metin, url) — her çağrıda aynı sırayla (yazma aşaması kaynağı yeniden okur)."""
    if k.tur == "matematik":
        for i in range(k.adet):
            yield matematik_metni(i), ""
        return
    for yol in k.yollar:
        if yol.endswith(".parquet"):
            import pyarrow.parquet as pq
            f = pq.ParquetFile(yol)
            for g in range(f.num_row_groups):
                t = f.read_row_group(g, columns=["text", "url"])
                yield from zip(t.column(0).to_pylist(), t.column(1).to_pylist())
        elif k.tur == "cumle":                      # satır başına bir cümle → 40'lık paragraflar
            satirlar = [s.strip() for s in open(yol, encoding="utf-8") if s.strip()]
            for i in range(0, len(satirlar), 40):
                yield " ".join(satirlar[i:i + 40]), ""
        else:
            with open(yol, encoding="utf-8") as f:
                for s in f:
                    if s.strip():
                        d = json.loads(s)
                        yield (diyalog_metni(d) if k.tur == "diyalog" else d["metin"]), ""


def _kucuk_hazirla(metin: str) -> str | None:
    return metin.strip() or None


# --------------------------------------------------------------------------- tarama
def _web_tara(arg) -> str:
    """Bir web dosyasını tarar → npz {gecerli, konusma, kalite, token, bant}. Varsa atlanır (kaldığı yerden sürme)."""
    k, yol, hedef = arg
    if Path(hedef).exists():
        return hedef
    # array: belge başına ~17 bayt (Python listesinde ~120 bayt olurdu; 3,4M belgelik dosyada fark ~350 MB/işçi)
    gecerli, konusma, kalite, token, imz, parti = array("b"), array("f"), array("f"), array("q"), [], []

    def bosalt():
        if parti:
            imz.append(imzala(parti))
            parti.clear()
    for metin, url in belgeler(Kaynak(k.ad, k.tur, [yol])):
        t = temizle(metin or "", url or "")
        gecerli.append(t is not None)
        konusma.append(konusma_puani(t) if t else 0.0)
        kalite.append(turkce_puani(t) if t else 0.0)
        token.append(round(len(t) / KR_TOKEN) if t else 0)
        parti.append(t or "")
        if len(parti) >= PARTI:
            bosalt()
    bosalt()
    gecici = Path(hedef).with_suffix(".yarim.npz")
    np.savez(gecici, gecerli=np.array(gecerli, bool), konusma=np.array(konusma, np.float32),
             kalite=np.array(kalite, np.float32), token=np.array(token, np.int64),
             bant=np.concatenate(imz) if imz else np.zeros((0, 1), np.uint64))
    gecici.rename(hedef)
    return hedef


def derle(kaynaklar: list[Kaynak], cikti: Path, hedef_token: int, gecici: Path, isci: int = 3,
          parca_belge: int = 200_000, parca_karakter: int = 60_000_000) -> dict:
    import pyarrow as pa
    import pyarrow.parquet as pq
    cikti, gecici = Path(cikti), Path(gecici)
    cikti.mkdir(parents=True, exist_ok=True)
    gecici.mkdir(parents=True, exist_ok=True)
    kucukler = [k for k in kaynaklar if k.tur != "web"]
    webler = [k for k in kaynaklar if k.tur == "web"]
    ist = {"kaynak": {}, "hedef_token": hedef_token}

    # (1) küçük kaynaklar: bant özetleri + tekrar eleme (kendi içlerinde)
    k_bant, k_token, k_gecerli = [], [], []
    for k in kucukler:
        metinler = [_kucuk_hazirla(m) for m, _ in belgeler(k)]
        gec = np.array([m is not None for m in metinler], bool)
        k_gecerli.append(gec)
        k_token.append(np.array([round(len(m) / KR_TOKEN) if m else 0 for m in metinler], np.int64))
        k_bant.append(np.concatenate([imzala([m or "" for m in metinler[i:i + PARTI]]) for i in range(0, len(metinler), PARTI)])
                      if metinler else np.zeros((0, imzala(["x"]).shape[1]), np.uint64))
    tum_k = np.concatenate(k_bant) if k_bant else np.zeros((0, imzala(["x"]).shape[1]), np.uint64)
    tum_k_gec = np.concatenate(k_gecerli) if k_gecerli else np.zeros(0, bool)
    k_kopya = kopya_maskesi(tum_k[tum_k_gec])
    k_sec, bas = [], 0
    kopya_tam = np.zeros(len(tum_k), bool)
    kopya_tam[np.flatnonzero(tum_k_gec)] = k_kopya
    for k, gec, tok in zip(kucukler, k_gecerli, k_token):
        kop = kopya_tam[bas:bas + len(gec)] if k.tekillestir else np.zeros(len(gec), bool)
        sec = gec & ~kop
        k_sec.append(sec)
        bas += len(gec)
        ist["kaynak"][k.ad] = {"belge": int(len(gec)), "suzulen": int((~gec).sum()), "kopya": int(kop.sum()),
                               "secilen": int(sec.sum()), "tekrar": k.tekrar, "token": int(tok[sec].sum()) * k.tekrar}
    kucuk_token = sum(v["token"] for v in ist["kaynak"].values())
    onceki = tum_k[tum_k_gec]

    # (2) web taraması (paralel, kaldığı yerden)
    isler = [(k, yol, str(gecici / f"{k.ad}_{i}.npz")) for k in webler for i, yol in enumerate(k.yollar)]
    if isci > 1 and len(isler) > 1:
        with Pool(isci) as p:
            npzler = p.map(_web_tara, isler)
    else:
        npzler = [_web_tara(a) for a in isler]
    parcalar = [dict(np.load(n)) for n in npzler]

    # (3) web tekrar eleme: küçük kaynaklara ve kendine karşı
    gec = np.concatenate([p["gecerli"] for p in parcalar]) if parcalar else np.zeros(0, bool)
    bant = (np.concatenate([p.pop("bant")[p["gecerli"]] for p in parcalar]) if parcalar      # yalnız geçerliler; kopyayı hemen bırak
            else np.zeros((0, onceki.shape[1]), np.uint64))
    kopya = np.zeros(len(gec), bool)
    if len(bant):
        kopya[np.flatnonzero(gec)] = kopya_maskesi(bant, onceki=onceki)
    del bant

    # (4) web seçimi: konuşma biçimliler önce, sonra Türkçe akıcılık; bütçe = hedef − küçük kaynaklar
    konusma = np.concatenate([p["konusma"] for p in parcalar]) if parcalar else np.zeros(0)
    kalite = np.concatenate([p["kalite"] for p in parcalar]) if parcalar else np.zeros(0)
    token = np.concatenate([p["token"] for p in parcalar]) if parcalar else np.zeros(0, np.int64)
    aday = np.flatnonzero(gec & ~kopya)
    sira = aday[np.lexsort((-kalite[aday], -(konusma[aday] >= ESIK_KONUSMA).astype(np.int8)))]
    butce = max(0, hedef_token - kucuk_token)
    secilen = np.zeros(len(gec), bool)
    secilen[sira[np.cumsum(token[sira]) <= butce]] = True
    bas = 0
    for k in webler:
        n = sum(len(p["gecerli"]) for p, (kk, _, _) in zip(parcalar, isler) if kk is k)
        s = slice(bas, bas + n)
        bas += n
        ist["kaynak"][k.ad] = {"belge": n, "suzulen": int((~gec[s]).sum()), "kopya": int(kopya[s].sum()),
                               "secilen": int(secilen[s].sum()), "tekrar": 1, "token": int(token[s][secilen[s]].sum()),
                               "konusma_secilen": int((secilen[s] & (konusma[s] >= ESIK_KONUSMA)).sum())}

    # (5) yazma — parça belge sayısıyla DEĞİL karakterle de sınırlı: 200 bin web belgesi + Arrow kopyası 3 GB'ı aştı (2026-10-20 OOM)
    del parcalar, konusma, kalite, token, sira, aday, kopya
    n_parca, tampon, karakter = 0, {"metin": [], "kaynak": []}, 0

    def yaz(metin, ad):
        nonlocal karakter
        tampon["metin"].append(metin)
        tampon["kaynak"].append(ad)
        karakter += len(metin)
        if len(tampon["metin"]) >= parca_belge or karakter >= parca_karakter:
            bosalt()

    def bosalt():
        nonlocal n_parca, karakter
        if tampon["metin"]:
            pq.write_table(pa.table(tampon), cikti / f"parca_{n_parca:05d}.parquet", compression="zstd")
            n_parca += 1
            tampon["metin"], tampon["kaynak"], karakter = [], [], 0
    for k, sec in zip(kucukler, k_sec):
        for (m, _), s in zip(belgeler(k), sec):
            if s:
                for _ in range(k.tekrar):
                    yaz(m.strip(), k.ad)
    bas = 0
    for k in webler:
        for metin, url in belgeler(k):
            if secilen[bas]:
                yaz(temizle(metin or "", url or ""), k.ad)
            bas += 1
    bosalt()
    ist["toplam_token"] = int(sum(v["token"] for v in ist["kaynak"].values()))
    ist["parca"] = n_parca
    (cikti / "istatistik.json").write_text(json.dumps(ist, ensure_ascii=False, indent=1), encoding="utf-8")
    (cikti / "ISTATISTIK.md").write_text(istatistik_md(ist), encoding="utf-8")
    return ist


def istatistik_md(ist: dict) -> str:
    top = max(ist["toplam_token"], 1)
    s = ["# Derleme v3 — istatistik", "", f"Hedef {ist['hedef_token'] / 1e9:.2f} mr token, yazılan ≈ {top / 1e9:.3f} mr token "
         f"(tahmin: karakter/{KR_TOKEN}), {ist['parca']} parça.", "",
         "| kaynak | belge | süzülen | kopya | seçilen | tekrar | token (≈) | pay | konuşma biçimli |", "|---|---|---|---|---|---|---|---|---|"]
    for ad, v in ist["kaynak"].items():
        s.append(f"| {ad} | {v['belge']:,} | {v['suzulen']:,} | {v['kopya']:,} | {v['secilen']:,} | ×{v['tekrar']} | "
                 f"{v['token'] / 1e6:,.1f} M | %{100 * v['token'] / top:.1f} | {v.get('konusma_secilen', '')} |")
    return "\n".join(s).replace(",", ".") + "\n"


def varsayilan_kaynaklar(matematik_adet: int = 200_000) -> list[Kaynak]:
    D = APP / "data"
    return [
        Kaynak("vikipedi", "jsonl", [str(D / "ham/vikipedi.jsonl")], tekrar=2),
        Kaynak("vikikaynak", "jsonl", [str(D / "ham/vikikaynak.jsonl")], tekrar=4),
        Kaynak("vikisozluk", "jsonl", [str(D / "ham/vikisozluk.jsonl")], tekrar=2),
        Kaynak("diyalog", "diyalog", [str(D / "diyalog/ham/sentetik.jsonl")], tekrar=2),
        Kaynak("tatoeba_cv", "cumle", [str(D / "ham/tatoeba/tatoeba_tur_temiz.txt"), str(D / "ham/commonvoice/commonvoice_tr_temiz.txt")], tekrar=2),
        Kaynak("matematik", "matematik", [], adet=matematik_adet, tekillestir=False),
        Kaynak("fineweb2", "web", [str(D / "ham/web.jsonl")] + sorted(str(p) for p in (D / "ham_v3/fineweb2").glob("*.parquet"))),
    ]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default=str(APP / "data/ham_v3/derleme"))
    p.add_argument("--gecici", default=str(APP / "tmp/derleme_v3"))
    p.add_argument("--hedef", type=float, default=6.8e9)
    p.add_argument("--isci", type=int, default=3)
    p.add_argument("--matematik", type=int, default=200_000)
    a = p.parse_args()
    ist = derle(varsayilan_kaynaklar(a.matematik), Path(a.cikti), int(a.hedef), Path(a.gecici), a.isci)
    print(istatistik_md(ist))


if __name__ == "__main__":
    main()
