"""Yaklaşık tekrar eleme (Görev 9): MinHash + LSH bantları, ilk görülen belge korunur.

Belge → küçük harf/noktalamasız kelimeler → 5'li kelime parçaları (shingle) → 128 MinHash → b bant × r satır.
Aynı bandı paylaşan iki belge kopya sayılır (doğrulama yok; eşik bant seçimiyle ayarlanır, FineWeb'in yaptığı gibi).
Bellek: belge başına yalnız b × 8 bayt bant özeti tutulur (13,6M FineWeb belgesi, b=9 → ~1 GB) → `agir.sh` 3 GB sınırına sığar.

  imzala(metinler) -> (N, b) uint64      kopya_maskesi(imzalar, onceki=None) -> (N,) bool (True = kopya, at)
  tekillestir(belgeler, esik) -> Iterator[str]   (küçük girdiler için kolaylık; hepsini bellekte tutar)

Kaynaklar arası kullanım: önce Vikipedi/kitaplar imzalanır, FineWeb onlara karşı `onceki=` ile elenir.
"""
from __future__ import annotations

import re
import zlib
from functools import lru_cache
from typing import Iterable, Iterator

import numpy as np

IZIN = 128                  # MinHash sayısı
PARCA = 5                   # shingle: ardışık kelime sayısı
ASAL = np.uint64((1 << 61) - 1)
_r = np.random.default_rng(20261019)
A = _r.integers(1, 1 << 32, IZIN, dtype=np.uint64)
B = _r.integers(0, 1 << 32, IZIN, dtype=np.uint64)
C = _r.integers(1, 1 << 63, IZIN, dtype=np.uint64) | np.uint64(1)    # bant özeti katsayıları (tek sayı)
KELIME = re.compile(r"\w+")


@lru_cache(maxsize=None)
def bant_sec(esik: float) -> tuple[int, int]:
    """Benzerlik eşiğine (Jaccard) en yakın LSH eşiği (1/b)^(1/r) veren (b, r); b*r ≤ 128. Eşitlikte az bant (az bellek)."""
    adaylar = [(abs((1 / b) ** (1 / r) - esik), b, r) for b in range(2, 33) for r in range(2, 33) if b * r <= IZIN]
    _, b, r = min(adaylar)
    return b, r


def kelimeler(metin: str) -> list[str]:
    """Büyük/küçük harf ve Türkçe i/ı farkı, boşluk ve noktalama yok sayılır."""
    return KELIME.findall(metin.lower().replace("̇", "").replace("ı", "i"))


def _minhash(metin: str) -> np.ndarray:
    k = kelimeler(metin)
    if len(k) < PARCA:                                         # kısa belge: tek parça = tüm metin (tam eşleşme)
        h = np.array([zlib.crc32(" ".join(k).encode())], dtype=np.uint64)
    else:
        w = np.fromiter((zlib.crc32(x.encode()) for x in k), dtype=np.uint64, count=len(k))
        h = np.zeros(len(k) - PARCA + 1, dtype=np.uint64)
        for j in range(PARCA):                                 # yuvarlanan karma: Σ w[i+j]·31^j (mod 2^32)
            h = (h * np.uint64(31) + w[j:len(w) - PARCA + 1 + j]) & np.uint64(0xFFFFFFFF)
        h = np.unique(h)
    en_kucuk = np.full(IZIN, ASAL, dtype=np.uint64)
    for i in range(0, len(h), 4096):                           # uzun belgede bellek sınırlı
        p = h[i:i + 4096]
        en_kucuk = np.minimum(en_kucuk, ((A[:, None] * p[None, :] + B[:, None]) % ASAL).min(axis=1))
    return en_kucuk


def imzala(metinler: Iterable[str], esik: float = 0.85) -> np.ndarray:
    """(N, b) uint64 bant özetleri."""
    b, r = bant_sec(esik)
    satirlar = [_minhash(m) for m in metinler]
    if not satirlar:
        return np.zeros((0, b), dtype=np.uint64)
    mh = np.stack(satirlar)[:, :b * r].reshape(len(satirlar), b, r)
    return (mh * C[:b * r].reshape(b, r)).sum(axis=2, dtype=np.uint64)    # taşma bilerek: 2^64 modunda karma


def kopya_maskesi(imzalar: np.ndarray, onceki: np.ndarray | None = None) -> np.ndarray:
    """True = kendinden önceki bir belgeyle (ya da `onceki` kümesindeki biriyle) en az bir bandı paylaşıyor."""
    n0 = 0 if onceki is None else len(onceki)
    tum = imzalar if onceki is None else np.concatenate([onceki, imzalar])
    kopya = np.zeros(len(tum), dtype=bool)
    for j in range(tum.shape[1]):
        sira = np.argsort(tum[:, j], kind="stable")          # eşit özetlerde küçük sıra önce: ilk görülen korunur
        s = tum[sira, j]
        kopya[sira[1:][s[1:] == s[:-1]]] = True
    return kopya[n0:]


def tekillestir(belgeler: Iterable[str], esik: float = 0.85) -> Iterator[str]:
    belgeler = list(belgeler)
    maske = kopya_maskesi(imzala(belgeler, esik))
    return (d for d, k in zip(belgeler, maske) if not k)


def olc(parquetler: list[str], oran: float, esik: float, tohum: int = 0) -> dict:
    """Parquet'lerin rastgele `oran` kadar satır grubunda kopya oranı + hız (tam derleme süresi tahmini için)."""
    import time

    import pyarrow.parquet as pq
    rng = np.random.default_rng(tohum)
    metinler, toplam = [], 0
    for yol in parquetler:
        f = pq.ParquetFile(yol)
        toplam += f.metadata.num_rows
        for g in sorted(rng.choice(f.num_row_groups, max(1, round(f.num_row_groups * oran)), replace=False)):
            metinler += f.read_row_group(int(g), columns=["text"]).column(0).to_pylist()
    t = time.time()
    imz = imzala(metinler, esik)
    sn = time.time() - t
    maske = kopya_maskesi(imz)
    ornek = [metinler[i][:150].replace("\n", " ") for i in np.flatnonzero(maske)[:5]]
    return {"belge": len(metinler), "kopya": int(maske.sum()), "kopya_orani": round(float(maske.mean()), 4), "esik": esik,
            "bant": bant_sec(esik), "belge_sn": round(len(metinler) / sn), "tum_belge": toplam,
            "tum_tahmini_saat_1_cekirdek": round(toplam / (len(metinler) / sn) / 3600, 1), "ornek_kopyalar": ornek}


if __name__ == "__main__":
    import argparse
    import json
    p = argparse.ArgumentParser(description="Kopya oranı ölçümü: python -m veri.dedup PARQUET... --oran 0.01")
    p.add_argument("parquet", nargs="+")
    p.add_argument("--oran", type=float, default=0.01)
    p.add_argument("--esik", type=float, default=0.85)
    a = p.parse_args()
    print(json.dumps(olc(a.parquet, a.oran, a.esik), ensure_ascii=False, indent=1))
