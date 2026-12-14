"""taban_olc: yalnız hiçbir eğitimde olmayan (özet < 0,005) belgeler seçilir, kopyalar bir kez sayılır, bütçe aşılmaz."""
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cekirdek.metin import kaliteli_mi, normalize_et  # noqa: E402
from cekirdek.veri import _dogrulamaya_mi  # noqa: E402
from degerlendirme.taban_olc import gorulmemis_tokenler  # noqa: E402


class SahteTok:
    def kodla(self, metin):
        return [10] * len(metin.split())


def test_gorulmemis_secimi(tmp_path):
    belgeler = [f"Bu {i}. deneme belgesidir ve Türkçe sözcükler içerir; yeterince uzun olsun diye bir cümle daha var." for i in range(3000)]
    gorulmemis = [b for b in belgeler if kaliteli_mi(normalize_et(b)) and _dogrulamaya_mi(normalize_et(b), 0.005)]
    assert gorulmemis, "deneme verisinde en az bir görülmemiş belge olmalı"
    pq.write_table(pa.table({"metin": belgeler + gorulmemis[:1], "kaynak": ["web"] * (len(belgeler) + 1)}), tmp_path / "parca_00000.parquet")
    setler = gorulmemis_tokenler(tmp_path, SahteTok(), butce=10_000)
    beklenen = sum(len(normalize_et(b).split()) + 1 for b in gorulmemis)   # kopya bir kez
    assert len(setler["web"]) == beklenen
    assert len(gorulmemis_tokenler(tmp_path, SahteTok(), butce=5)["web"]) == 5
