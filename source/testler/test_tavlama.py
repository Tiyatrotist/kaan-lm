"""Tavlama ayarı: öğrenme oranı ön eğitimin bittiği yerden (3e-5, 21.500) sıçramadan başlar, 23.500'de 0; yasak kaynak yok."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cekirdek.ayarlar import ayarlari_yukle  # noqa: E402
from cekirdek.egitim import ogrenme_orani_hesapla  # noqa: E402
from veri.tavlama import kaynaklar  # noqa: E402


def test_ogrenme_orani_takvimi():
    e = ayarlari_yukle("/srv/apps/kaan/config/kaan-orta-tavlama.yaml").egitim
    assert abs(ogrenme_orani_hesapla(21500, e) - 3e-5) < 1e-12
    assert ogrenme_orani_hesapla(22500, e) < ogrenme_orani_hesapla(22000, e) < 3e-5
    assert ogrenme_orani_hesapla(23500, e) == 0.0 and e.en_fazla_adim == 23500


def test_yasak_kaynak_yok():
    yollar = " ".join(y for k in kaynaklar() for y in k.yollar).lower()
    assert "belleten" not in yollar and "tdk" not in yollar
