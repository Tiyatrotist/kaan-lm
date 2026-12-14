"""oyalama: fıkra isteğine anlatmadan oyalayan cevap atılır; gerçek fıkra ve fıkra dışı sohbet kalır."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from veri.oyalama import oyalama_mi  # noqa: E402


def _d(k, a):
    return [{"rol": "kullanici", "icerik": k}, {"rol": "asistan", "icerik": a}]


def test_oyalama():
    assert oyalama_mi(_d("kaan bi fıkra anlatsana", "Tabii, hemen anlatayım."))
    assert oyalama_mi(_d("bana hikaye anlat", "Tabii, seni dinliyorum."))
    assert not oyalama_mi(_d("bi fıkra anlat", "Temel bir gün denize girmiş, çıkınca 'deniz ne kadar ıslakmış' demiş."))
    assert not oyalama_mi(_d("bugün çok yorgunum", "Anlıyorum, biraz dinlenmek ister misin?"))
