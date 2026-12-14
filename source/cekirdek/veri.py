"""Ham metinden eğitim verisine.

Akış:  data/ham/*.txt | *.jsonl  ->  temizle (metin.py)  ->  tokenize  ->  data/islenmis/{egitim,dogrulama}.bin

.bin dosyası nedir? Tüm tokenların art arda yazıldığı düz bir uint16 dizisi. Eğitim
sırasında dosyayı RAM'e yüklemeden (np.memmap ile) rastgele parçalar okuruz. Böylece
100 GB'lık veriyle bile 7.7 GB RAM yeterli olur. Ders: dersler/02-veri.md
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Iterator

import numpy as np
import torch

from .metin import kaliteli_mi, normalize_et
from .tokenizer import EOS_ID, Tokenizer

VERI_TIPI = np.uint16  # 65535'e kadar sözlük boyutu için yeterli ve yarı yer kaplar


def belgeleri_oku(klasor: str | Path) -> Iterator[str]:
    """Ham klasördeki belgeleri tek tek üretir (hepsini RAM'e almaz).

    Desteklenen biçimler:
      - .txt   : her dosya bir belge. (Dosya içinde belgeleri ayırmak isterseniz
                 aralarına tek başına '<<<BELGE>>>' yazılmış bir satır koyun.)
      - .jsonl : her satır bir JSON nesnesi; metin "metin" (veya "text") alanında.
      - .parquet: "metin" (veya "text") sütunu (derleme v3 çıktısı).

    SİZİN SIRANIZ: Başka biçimleriniz (csv, html...) varsa buraya ekleyin.
    """
    klasor = Path(klasor)
    dosyalar = sorted(p for p in klasor.rglob("*") if p.suffix in {".txt", ".jsonl", ".parquet"})
    if not dosyalar:
        raise FileNotFoundError(f"{klasor} içinde .txt, .jsonl veya .parquet dosyası yok.")
    for dosya in dosyalar:
        if dosya.suffix == ".parquet":
            import pyarrow.parquet as pq
            pf = pq.ParquetFile(dosya)
            sutun = "metin" if "metin" in pf.schema_arrow.names else "text"
            for g in range(pf.num_row_groups):
                yield from pf.read_row_group(g, columns=[sutun]).column(0).to_pylist()
        elif dosya.suffix == ".txt":
            icerik = dosya.read_text(encoding="utf-8", errors="replace")
            for belge in icerik.split("\n<<<BELGE>>>\n"):
                yield belge
        else:
            with open(dosya, encoding="utf-8") as f:
                for satir in f:
                    satir = satir.strip()
                    if not satir:
                        continue
                    nesne = json.loads(satir)
                    yield nesne.get("metin") or nesne.get("text") or ""


def temiz_belgeler(klasor: str | Path) -> Iterator[str]:
    for belge in belgeleri_oku(klasor):
        belge = normalize_et(belge)
        if kaliteli_mi(belge):
            yield belge


def _dogrulamaya_mi(belge: str, oran: float) -> bool:
    """Belgeyi içeriğinin özetine (hash) göre ayırır: aynı belge her seferinde aynı tarafa düşer."""
    h = int.from_bytes(hashlib.md5(belge.encode("utf-8")).digest()[:4], "little")
    return (h / 2**32) < oran


def veri_hazirla(ham_klasor, islenmis_klasor, tokenizer: Tokenizer, dogrulama_orani: float = 0.01) -> dict:
    """Belgeleri tokenize edip egitim.bin / dogrulama.bin dosyalarına yazar."""
    if tokenizer.sozluk_boyutu > np.iinfo(VERI_TIPI).max:
        raise ValueError("Sözlük uint16'ya sığmıyor; VERI_TIPI'ni np.uint32 yapın.")
    islenmis_klasor = Path(islenmis_klasor)
    islenmis_klasor.mkdir(parents=True, exist_ok=True)
    sayac = {"egitim": 0, "dogrulama": 0, "belge": 0}
    with open(islenmis_klasor / "egitim.bin", "wb") as f_egt, open(islenmis_klasor / "dogrulama.bin", "wb") as f_dgr:
        for belge in temiz_belgeler(ham_klasor):
            ids = tokenizer.kodla(belge) + [EOS_ID]  # EOS: "belge burada bitti" işareti
            hedef = "dogrulama" if _dogrulamaya_mi(belge, dogrulama_orani) else "egitim"
            (f_dgr if hedef == "dogrulama" else f_egt).write(np.asarray(ids, dtype=VERI_TIPI).tobytes())
            sayac[hedef] += len(ids)
            sayac["belge"] += 1
    with open(islenmis_klasor / "bilgi.json", "w", encoding="utf-8") as f:
        json.dump({**sayac, "sozluk_boyutu": tokenizer.sozluk_boyutu}, f, ensure_ascii=False, indent=2)
    return sayac


class TokenVerisi:
    """Eğitim sırasında .bin dosyasından rastgele bloklar çeker."""

    def __init__(self, bin_yolu: str | Path, baglam_uzunlugu: int):
        self.yol = Path(bin_yolu)
        self.baglam = baglam_uzunlugu
        self.veri = np.memmap(self.yol, dtype=VERI_TIPI, mode="r")
        if len(self.veri) <= baglam_uzunlugu + 1:
            raise ValueError(
                f"{self.yol} çok küçük ({len(self.veri)} token). En az {baglam_uzunlugu + 2} token gerekli."
            )

    def __len__(self) -> int:
        return len(self.veri)

    def toplu_al(self, toplu_boyut: int, cihaz: str, uretec: torch.Generator | None = None):
        """x: girdi tokenları, y: bir sonraki tokenlar (x'in bir sağa kaydırılmışı).

        Dil modelinin tüm görevi şudur: x[t]'ye kadar her şeyi görüp y[t]=x[t+1]'i tahmin et.
        """
        baslangiclar = torch.randint(len(self.veri) - self.baglam - 1, (toplu_boyut,), generator=uretec)
        x = torch.stack([torch.from_numpy(self.veri[i : i + self.baglam].astype(np.int64)) for i in baslangiclar])
        y = torch.stack([torch.from_numpy(self.veri[i + 1 : i + 1 + self.baglam].astype(np.int64)) for i in baslangiclar])
        return x.to(cihaz), y.to(cihaz)
