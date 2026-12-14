"""hat_1b: belge süzgeç zinciri, işçi (tokenize+EOS+doğrulama ayrımı), devam konumu — ağ yok."""
import numpy as np

from cekirdek.tokenizer import EOS_ID, Tokenizer
from cekirdek import veri as cveri
from veri import hat_1b as h

GOVDE = ("Türkiye'nin güzel şehirlerinden biri olan İzmir, Ege kıyısında yer alır ve her yıl çok sayıda turist ağırlar. "
         "Şehrin tarihi çok eskiye dayanır; limanı yüzyıllardır önemli bir ticaret merkezi olmuştur. "
         "Yaz aylarında deniz kenarındaki kafeler akşamları oldukça kalabalık olur ve insanlar sahilde yürüyüş yapar.")
SIZINTI = "Atatürk'ün annesi Zübeyde Hanım'ın doğum yeri hakkında okul kitaplarında ne yazdığını bilmek isteyen öğrenciler"


def test_suzgec_zinciri():
    kume = {" ".join(h.kelimele(SIZINTI)[:8])}
    assert h.belge_suz(GOVDE, "", kume) == (GOVDE, None)
    assert h.belge_suz("kısa", "", kume) == (None, "temizle")
    assert h.belge_suz(GOVDE + " Bize ulaşın: ali@ornek.com adresinden.", "", kume)[1] == "kisisel"
    assert h.belge_suz(GOVDE + " " + SIZINTI + ".", "", kume)[1] == "sizinti"


def test_kelimele_turkce():
    assert h.kelimele("İSTANBUL, ISPARTA!") == ["istanbul", "ısparta"]


def test_isci_tokenize_eos_dogrulama():
    tok = Tokenizer(h.APP / "data/tokenizer_v2")
    metinler = [GOVDE + f" Belge numarası {i} burada biter." for i in range(300)] + ["kısa"]
    egt, dgr, s = h.isle((metinler, [""] * len(metinler)), tok, set(), set())
    e, d = np.frombuffer(egt, np.uint16), np.frombuffer(dgr, np.uint16)
    assert s["belge"] == 301 and s["temizle"] == 1 and s["kalan"] == 300
    assert len(e) == s["egitim_token"] and len(d) == s["dogrulama_token"]
    assert (e == EOS_ID).sum() + (d == EOS_ID).sum() == 300
    beklenen = sum(cveri._dogrulamaya_mi(h.temizle(m, ""), h.DOGRULAMA_ORANI) for m in metinler[:-1])
    assert (d == EOS_ID).sum() == beklenen


def test_devam_konumu(tmp_path):
    yol = tmp_path / "manifest.jsonl"
    assert h.devam_konumu(h.manifest_oku(yol)) == (0, 0, 0, 0)
    sat = [{"parca": 0, "bas": [0, 0], "son": [0, 40], "egitim_token": 100, "uzakta": True},
           {"parca": 1, "bas": [0, 40], "son": [1, 7], "egitim_token": 50, "uzakta": False}]
    h.manifest_yaz(yol, sat)
    assert h.manifest_oku(yol) == sat
    assert h.devam_konumu(h.manifest_oku(yol)) == (2, 1, 7, 150)
