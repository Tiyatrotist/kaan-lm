"""OGM Materyal etkileşimli kitap paketleri (etki_*.zip): künye, derse göre ayırma, hazır metin (etkileşimli öğeler)."""
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from veri.ogm_paket import ders_bul, html_metin, paket_bilgisi, uygulama_metinleri  # noqa: E402


def _paket(yol, baslik="Fen Lisesi Fizik Ders Kitabı"):
    manifest = {"book": {"id": "abc-123", "title": baslik}, "pageRange": {"start": 1, "end": 3},
                "ogeler": [{"sayfano": "12", "baslik": "SORU ÇÖZÜMÜ", "offlineUrl": "apps/x1/index.html",
                            "uygulama": {"sinifid": "s9", "dersid": "d1"}},
                           {"sayfano": "40", "baslik": "Bilgi Kartı", "offlineUrl": "apps/x2/index.html",
                            "uygulama": {"sinifid": "s9", "dersid": "d1"}},
                           {"sayfano": "41", "baslik": "Video Çözüm", "offlineUrl": "apps/x3/index.html"}]}
    with zipfile.ZipFile(yol, "w") as z:
        z.writestr("files/offline-manifest.json", json.dumps(manifest, ensure_ascii=False))
        z.writestr("files/apps/x1/index.html", "<html><head><style>p{}</style><script>var a=1</script></head>"
                   "<body><h1>Kuvvet</h1><p>Net kuvvet sıfırsa cisim &amp; hızını korur.</p></body></html>")
        z.writestr("files/apps/x2/index.html", "<html><body>  </body></html>")   # boş öğe atlanır
        z.writestr("files/apps/x3/index.html", b"\x00\x00\x00 ftypmp42 is a test box" + bytes(range(256)) * 50)   # ikili
        for i in (1, 2, 3):
            z.writestr(f"files/pages/{i}.webp", b"RIFF")
    return yol


def test_html_metin_betik_ve_stili_atar():
    assert html_metin("<style>x{}</style><p>Elma &amp; armut</p><script>k()</script>") == "Elma & armut"


def test_ders_bul():
    assert ders_bul("Fen Lisesi Matematik Ders Kitabı") == ("matematik", True)
    assert ders_bul("Matematik Temel Düzey Ders Kitabı") == ("matematik", False)
    assert ders_bul("Coğrafya Ders Kitabı") == ("cografya", False)
    assert ders_bul("Bilinmeyen Kitap") == ("diger", False)


def test_paket_bilgisi_ve_uygulama_metinleri(tmp_path):
    p = _paket(tmp_path / "etki_abc.zip")
    b = paket_bilgisi(p)
    assert b["baslik"] == "Fen Lisesi Fizik Ders Kitabı" and b["ders"] == "fizik" and b["fen_lisesi"]
    assert b["sayfa_sayisi"] == 3 and b["sayfa_resmi"] == 3 and b["sinif_kimlikleri"] == ["s9"]
    m = uygulama_metinleri(p)
    assert m == [{"sayfa": 12, "tur": "SORU ÇÖZÜMÜ", "metin": "Kuvvet Net kuvvet sıfırsa cisim & hızını korur."}]


def test_gomulu_base64_metin_sayilmaz():
    assert html_metin('<img src="data:image/png;base64,' + "A" * 5000 + '"><p>Soru 1</p>') == "Soru 1"


def test_pdf_metni_bozuk_pdf_paketi_durdurmaz():
    from veri.ogm_paket import pdf_metni
    sayfa, metin, hata = pdf_metni(b"bu bir pdf degil")
    assert sayfa == 0 and metin == "" and hata


def test_satirlara_bolunmus_base64_atilir():
    b64 = "\n".join(["QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVphYmNkZWZnaGlqa2xtbm9wcXJzdHV2"] * 50)
    assert html_metin("<div>" + b64 + "</div><p>Serbest düşme</p>") == "Serbest düşme"
