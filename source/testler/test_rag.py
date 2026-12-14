"""RAG dizini: kaynak etiketli yönlendirme ve hız (Görev 1, v0.3.1)."""
import sqlite3
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag.ara import Arayici, DB as GERCEK_DB  # noqa: E402
from rag.indeks_kur import kur  # noqa: E402


def _vikipedi():
    yield "Galatasaray SK", ["Galatasaray Spor Kulübü, 1905 yılında kurulan, İstanbul merkezli bir spor kulübüdür."], 90000
    yield "Göz", ["Göz, göz çukurunda bulunan, görmeyi sağlayan küremsi bir organdır."], 20000
    # 2026-11-13: başlığı tam olmayan adlar (Vikipedi yönlendirmeleri dizinde yok) ve 2 harfli başlık
    yield "Mustafa Kemal Atatürk", ["Mustafa Kemal Atatürk (1881-1938), Türk asker ve devlet adamıdır. Türkiye'nin kurucusudur."], 400000
    yield "Atatürk Üniversitesi", ["Atatürk Üniversitesi, 1957 yılında Erzurum'da kurulmuş üniversitedir."], 8000
    yield "Mevlânâ Celâleddîn-i Rûmî", ["Mevlânâ Celâleddîn-i Rûmî (Farsça: ), 13. yüzyılda yaşamış mutasavvıf ve şairdir."], 150000
    yield "Mevlana Üniversitesi", ["Mevlana Üniversitesi, Konya'da kurulmuş bir vakıf üniversitesiydi."], 5000
    yield "Ay", ["Ay, Dünya'nın tek doğal uydusudur. Ay'ın evreleri, Güneş'in aydınlattığı yüzünün görünen kısmının değişmesidir."], 90000
    yield "Şekil", ["Şekil bir nesnenin dış özelliklerine bağlı genel bir tanımdır."], 10000


def _sozluk():
    yield "göz", ["göz\n1. (ad) (organlar) Görme organı.\n   Örnek: \"Gözü iki numara miyop.\""], 1500


def _vikikaynak():
    yield "Sokak Başı Meyhane", ["Sokak başı meyhane\nAsmadandır kapısı\nBen gözüme aldırdım"], 500


@pytest.fixture(scope="module")
def sahte_dizin(tmp_path_factory):
    db = tmp_path_factory.mktemp("rag") / "sahte.db"
    kur([("Vikipedi", _vikipedi), ("Vikisözlük", _sozluk), ("Vikikaynak", _vikikaynak)], db)
    return Arayici(db)


def test_kaynak_yonlendirme(sahte_dizin):
    sozluk = sahte_dizin.ara("göz ne demek?")
    assert sozluk[0]["kaynak"] == "Vikisözlük"           # "ne demek" -> önce sözlük
    genel = sahte_dizin.ara("Galatasaray ne zaman kuruldu?")
    assert genel and {r["kaynak"] for r in genel} == {"Vikipedi"}   # sözlük/eser karışmaz
    assert genel[0]["baslik"] == "Galatasaray SK"
    eser = sahte_dizin.ara("Sokak başı meyhane türküsünün sözleri")
    assert eser[0]["kaynak"] == "Vikikaynak"            # "türkü" -> önce Vikikaynak


def test_dizin_etiket_sutunu(sahte_dizin):
    sutunlar = [r[1] for r in sahte_dizin.c.execute("PRAGMA table_info(pasaj)")]
    assert "kaynak" in sutunlar
    # FTS'te etiket sütunu var ve JOIN'siz süzgeç çalışır
    satir = sahte_dizin.c.execute(
        "SELECT rowid FROM ara WHERE ara MATCH 'etiket : (kvikisozluk) AND (\"göz\")'").fetchall()
    assert len(satir) == 1


def test_arama_hizli():
    """Gerçek dizin: JOIN'li sürüm 200 sn sürüyordu; etiketli sürüm < 0.5 sn olmalı."""
    if not GERCEK_DB.exists():
        pytest.skip("gerçek dizin yok")
    c = sqlite3.connect(f"file:{GERCEK_DB}?mode=ro", uri=True)
    sutunlar = [r[1] for r in c.execute("PRAGMA table_info(ara)")] if False else None
    try:
        c.execute("SELECT rowid FROM ara WHERE ara MATCH 'etiket : (kvikipedi) AND (\"galat\")' LIMIT 1").fetchall()
    except sqlite3.OperationalError:
        pytest.skip("gerçek dizin henüz etiketli değil (yeniden kurulmadı)")
    a = Arayici()
    a.ara("Galatasaray ne zaman kuruldu?")                # ısınma
    t = time.time()
    a.ara("Galatasaray ne zaman kuruldu?")
    assert time.time() - t < 0.5


def test_dogrudan_cevap_sozluk_ve_eser(sahte_dizin):
    """Sözlük girdisi ve eser metni, model çağrılmadan kaynaktan doğrudan verilir (model bu biçimleri görmedi)."""
    from rag.dogrudan import dogrudan_cevap
    metin, tur = dogrudan_cevap("göz ne demek?", sahte_dizin.ara("göz ne demek?"))
    assert tur == "sozluk" and "Görme organı" in metin and metin.startswith("göz")
    assert "(ad)" not in metin and "Örnek" not in metin           # tür/örnek satırları cevaba girmez
    soru = "Sokak başı meyhane türküsünün sözleri"
    metin, tur = dogrudan_cevap(soru, sahte_dizin.ara(soru))
    assert tur == "metin" and "Asmadandır kapısı" in metin
    # alakasız/genel sorular modele kalır
    assert dogrudan_cevap("Galatasaray ne zaman kuruldu?", sahte_dizin.ara("Galatasaray ne zaman kuruldu?")) is None
    assert dogrudan_cevap("x", []) is None


def test_baslik_yedegi_ve_tanim(sahte_dizin):
    """2026-11-13 tasarım bildirimi: "Atatürk kimdir?" → Atatürk Üniversitesi, "Ay neden..." → Şekil maddesi dönüyordu."""
    from rag.dogrudan import dogrudan_cevap
    assert sahte_dizin.ara("Atatürk kimdir?")[0]["baslik"] == "Mustafa Kemal Atatürk"      # sözcük geçen en önemli madde
    assert sahte_dizin.ara("Mevlana kimdir?")[0]["baslik"] == "Mevlânâ Celâleddîn-i Rûmî"  # şapkasız yazım
    assert sahte_dizin.ara("Ay neden şekil değiştirir?")[0]["baslik"] == "Ay"              # 2 harfli başlık
    metin, tur = dogrudan_cevap("Atatürk kimdir?", sahte_dizin.ara("Atatürk kimdir?"))
    assert tur == "kaynak_cumlesi" and metin.startswith("Kaynaklara göre: Mustafa Kemal Atatürk (1881-1938), Türk asker")
    assert metin.endswith("kurucusudur.")                                                  # ilk cümle kısaysa ikincisi eklenir
    metin, _ = dogrudan_cevap("Mevlana kimdir?", sahte_dizin.ara("Mevlana kimdir?"))
    assert "(Farsça" not in metin                                                            # boş ayraç temizlenir
