"""Görev 9: ön eğitim derlemesi v3 — temizlik, spam, konuşma puanı, kaynak metinleri, uçtan uca küçük derleme."""
import json
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from veri import derleme_v3 as d  # noqa: E402

PARAGRAF = ("Türkiye'nin doğusunda yer alan bu şehir, tarih boyunca pek çok uygarlığa ev sahipliği yapmış ve bugün de "
            "kültürel zenginliğiyle bilinen önemli bir merkez olarak öne çıkmaktadır. Şehirde her yıl düzenlenen "
            "festivaller, bölgenin müziğini ve yemeklerini tanıtmak için çok sayıda ziyaretçiyi bir araya getirir.")


SOZ = ("ev okul kitap deniz güneş yol araba kedi ağaç şehir köy masa kalem defter öğretmen öğrenci bilgi zaman gün gece "
       "sabah akşam yemek su ekmek çay müzik film oyun spor dağ nehir orman bahçe çiçek kuş bulut yağmur rüzgâr").split()


def ozgun(i, n=40):
    """Her i için belirgin biçimde farklı, Türkçe görünen bir paragraf (benzerlik eşiğinin çok altında)."""
    import random
    r = random.Random(i)
    return PARAGRAF + " " + " ".join(r.choice(SOZ) for _ in range(n)) + " ve bu da böyle bitti."


def test_temizle_kaliteli_metni_korur_artiklari_atar():
    ham = "\n".join(["Şehir Rehberi", PARAGRAF, "Paylaş", "Yorum yap", PARAGRAF, "Tüm hakları saklıdır.", "Giriş Yap"])
    t = d.temizle(ham)
    assert t is not None and t.startswith("Şehir Rehberi\n") and t.count(PARAGRAF) == 1    # tekrar satır da gider
    assert "Paylaş" not in t and "hakları saklıdır" not in t and "Giriş Yap" not in t


def test_temizle_kisa_yabanci_ve_spam_reddeder():
    assert d.temizle("Merhaba dünya.") is None                                           # çok kısa
    assert d.temizle("This is an English page about many things. " * 20) is None          # Türkçe değil
    spam = "Mersin Eskort Bayan Eve Çıkan\n" + PARAGRAF + " Mersin eskort bayan, en iyi eskort hizmeti burada."
    assert d.temizle(spam) is None
    assert d.temizle(PARAGRAF, url="http://viagraitabs.com/mersin-eskort-bayan/") is None
    assert d.temizle(PARAGRAF + " Beton döküm işleri ve bonus ödemeleri hakkında.") is not None   # "beton", tek "bonus" spam değil


def test_konusma_puani_sohbeti_haberden_ayirir():
    forum = ("Arkadaşlar size bir sorum var, sizce hangi telefonu almalıyım? Ben fotoğrafa çok önem veriyorum.\n"
             "Bence ikincisini al, ben de kullanıyorum ve çok memnunum. Sen ne kadar bütçe ayırdın?\n"
             "Teşekkür ederim, aslında bütçem biraz kısıtlı ama yine de bakacağım!")
    assert d.konusma_puani(forum) > 0.5 > d.konusma_puani(PARAGRAF)


def test_diyalog_metni_ve_matematik_metni():
    dy = {"mesajlar": [{"rol": "sistem", "icerik": "Sen Kaan'sın."}, {"rol": "kullanici", "icerik": "selam"},
                       {"rol": "asistan", "icerik": "Selam! Nasılsın?"}]}
    assert d.diyalog_metni(dy) == "— selam\n— Selam! Nasılsın?"          # sistem komutu ve rol adları ön eğitime girmez
    m = d.matematik_metni(3)
    assert "Soru:" in m and "Cevap:" in m


def test_uctan_uca_kucuk_derleme(tmp_path):
    web = [ozgun(i) for i in range(30)]
    web += [web[0]] * 3 + ["Kısa."] + ["Sizce bu iş olur mu? Ben çok emin değilim ama sen ne dersin, deneyelim mi? " * 4]
    pq.write_table(pa.table({"text": web, "url": ["http://ornek.com/x"] * len(web)}), tmp_path / "w.parquet")
    viki = tmp_path / "viki.jsonl"
    viki.write_text("\n".join(json.dumps({"metin": ozgun(100 + i)}, ensure_ascii=False)
                              for i in range(5)) + "\n" + json.dumps({"metin": web[1]}, ensure_ascii=False) + "\n", encoding="utf-8")
    kaynaklar = [d.Kaynak("vikipedi", "jsonl", [str(viki)], tekrar=2), d.Kaynak("fineweb2", "web", [str(tmp_path / "w.parquet")])]
    ist = d.derle(kaynaklar, tmp_path / "cikti", hedef_token=10 ** 9, gecici=tmp_path / "gecici", isci=1, parca_belge=7)
    satirlar = pq.read_table(sorted((tmp_path / "cikti").glob("*.parquet"))).to_pylist()
    say = {k: sum(1 for s in satirlar if s["kaynak"] == k) for k in ("vikipedi", "fineweb2")}
    assert say["vikipedi"] == 12                       # 6 belge × 2 tekrar
    assert say["fineweb2"] == 30                       # 31 özgün − Vikipedi'deki kopya (web[1]) − 3 kopya − "Kısa." + sohbet belgesi = 30
    assert ist["kaynak"]["fineweb2"]["kopya"] == 4 and ist["kaynak"]["fineweb2"]["suzulen"] == 1
    assert (tmp_path / "cikti" / "ISTATISTIK.md").exists()


def test_hedef_asilinca_dusuk_puanli_genel_belgeler_birakilir(tmp_path):
    genel = [ozgun(200 + i) for i in range(20)]
    sohbet = [f"Sizce {i}. soruya ne cevap vermeliyim? Ben hiç emin değilim, sen olsan ne yapardın? " + ozgun(300 + i, 25)[len(PARAGRAF):]
              + " Bence beklemek lazım, sen ne dersin?" for i in range(5)]
    pq.write_table(pa.table({"text": genel + sohbet, "url": [""] * 25}), tmp_path / "w.parquet")
    ist = d.derle([d.Kaynak("fineweb2", "web", [str(tmp_path / "w.parquet")])], tmp_path / "c", hedef_token=600,
                  gecici=tmp_path / "g", isci=1)
    satirlar = pq.read_table(sorted((tmp_path / "c").glob("*.parquet"))).to_pylist()
    metinler = [s["metin"] for s in satirlar]
    assert all(any(m.startswith(f"Sizce {i}.") for m in metinler) for i in range(5))   # sohbet belgeleri önce seçilir
    assert len(metinler) < 25 and ist["toplam_token"] <= 600 * 1.2
