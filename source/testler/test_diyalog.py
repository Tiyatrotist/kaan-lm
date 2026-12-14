"""Diyalog doğrulayıcı ve karıştırıcı (Görev 5)."""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from veri.diyalog import dogrula, karistir  # noqa: E402


def _d(*mesajlar, sistem=None):
    m = [{"rol": "sistem", "icerik": sistem}] if sistem else []
    roller = ["kullanici", "asistan"]
    return {"mesajlar": m + [{"rol": roller[i % 2], "icerik": t} for i, t in enumerate(mesajlar)]}


def test_iyi_ornek_kabul():
    assert dogrula(_d("selam naber", "Selam! İyiyim, senden naber?")) == (True, "")
    assert dogrula(_d("canım sıkıldı", "Anlıyorum, öyle günler oluyor. Biraz konuşmak ister misin?",
                      "olur", "Tamam, anlat bakalım; neler oldu bugün?"), )[0]
    assert dogrula(_d("sen kimsin", "Ben Kaan, Türkçe eğitilmiş bir yapay zekâyım.", sistem="Sen Kaan'sın."))[0]


def test_ret_nedenleri():
    assert dogrula(_d("selam"))[1] == "kisa"                                            # cevap yok
    assert dogrula({"mesajlar": [{"rol": "asistan", "icerik": "Merhaba"}, {"rol": "kullanici", "icerik": "selam"}]})[1] == "sema"
    assert dogrula(_d("selam", ""))[1] == "kisa"                                        # boş mesaj
    assert dogrula(_d("selam", "a" * 601))[1] == "uzun"
    assert dogrula(_d("selam", "Привет, как дела?"))[1] == "yabanci_alfabe"
    assert dogrula(_d("naber", "bir şeyin, bir şeyin, bir şeyin, bir şeyin"))[1] == "dongu"
    assert dogrula(_d("bugün hava çok güzel", "Bugün hava çok güzel"))[1] == "kopya"     # yankı
    assert dogrula(_d("numaram 0532 123 45 67", "Tamam, kaydettim."))[1] == "kisisel_veri"
    # ç/ğ/ş ve işlev sözcüğü içermeyen düz Türkçe cümle yanlışlıkla "Türkçe değil" sayılmamalı (gerçek veride görüldü)
    assert dogrula(_d("yelken iğnesi ne demek", "Yelkenleri birbirine tutturmaya yarayan alet."))[0]
    assert dogrula(_d("selam", "Selam! Nasılsın? 😊"))[1] == "emoji"                   # onaylı kişilik: emoji asla
    assert dogrula(_d("selam", "Siktir git."))[1] == "yasakli_kelime"
    assert dogrula(_d("hello there", "This is a fully English answer with no Turkish words at all, sadly."))[1] == "turkce_degil"


def test_karistir_deterministik_ve_agirlikli(tmp_path):
    def yaz(ad, n):
        p = tmp_path / f"{ad}.jsonl"
        p.write_text("".join(json.dumps(_d(f"{ad} {i}", f"Cevap {ad} {i}."), ensure_ascii=False) + "\n" for i in range(n)),
                     encoding="utf-8")
        return p
    kaynaklar = {"insan": (yaz("insan", 300), 0.5), "vikipedi": (yaz("vikipedi", 5000), 0.3), "kimlik": (yaz("kimlik", 40), 0.2)}
    a = karistir(kaynaklar, 2000, tohum=7)
    assert a == karistir(kaynaklar, 2000, tohum=7) and a != karistir(kaynaklar, 2000, tohum=8)
    assert len(a) == 2000
    sayi = Counter(o["_kaynak"] for o in a)
    for ad, (_, w) in kaynaklar.items():
        assert abs(sayi[ad] / 2000 - w) <= 0.02                                         # ağırlıklara ±%2 uyar
    assert len({json.dumps(o["mesajlar"]) for o in a if o["_kaynak"] == "vikipedi"}) == sayi["vikipedi"]   # büyük kaynak tekrarsız


def test_karistir_yasak_kaynaklari_reddeder(tmp_path):
    """Kullanıcı kararı (2026-10-15): Belleten ve TDK v0.4'ten itibaren eğitim verisine girmez."""
    import pytest
    p = tmp_path / "tdk_tanimlar.jsonl"
    p.write_text(json.dumps(_d("göz ne demek", "Görme organı.")) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="yasak"):
        karistir({"sozluk": (p, 1.0)}, 10)
    with pytest.raises(ValueError, match="yasak"):
        karistir({"belleten": (tmp_path / "x.jsonl", 1.0)}, 10)


def test_karisim_oranlari(tmp_path):
    """Görev 7: SFT v5 karışımı — oranlar ±%2, tanım verisi yeni sohbet komutuna (V2) çevrilir, RAG kendi komutunu korur."""
    from collections import Counter
    from cekirdek.kisilik import SISTEM_SOHBET, SISTEM_SOHBET_V2
    from rag.komut_sablonu import SISTEM_RAG
    from veri.sft_karisim import karisim_uret

    def yaz(ad, n, sistem):
        p = tmp_path / f"{ad}.jsonl"
        p.write_text("".join(json.dumps(_d(f"{ad} soru {i}", f"{ad} cevap {i}.", sistem=sistem), ensure_ascii=False) + "\n"
                             for i in range(n)), encoding="utf-8")
        return p
    kaynaklar = {"diyalog": ([yaz("sentetik", 900, SISTEM_SOHBET_V2)], 0.60),
                 "rag": ([yaz("rag", 2000, SISTEM_RAG)], 0.25),
                 "tanim": ([yaz("vikipedi", 3000, SISTEM_SOHBET)], 0.15)}
    cikti = tmp_path / "sohbet5.jsonl"
    ornekler = karisim_uret(kaynaklar, 3000, cikti, tohum=1)
    assert len(ornekler) == 3000 and cikti.exists()
    sayi = Counter(o["_kaynak"] for o in ornekler)
    for ad, (_, w) in kaynaklar.items():
        assert abs(sayi[ad] / 3000 - w) <= 0.02
    sistemler = {o["_kaynak"]: o["mesajlar"][0]["icerik"] for o in ornekler}
    assert sistemler["tanim"] == SISTEM_SOHBET_V2 and sistemler["diyalog"] == SISTEM_SOHBET_V2 and sistemler["rag"] == SISTEM_RAG


def test_kalip_sinirla():
    """Öğretmenin aşırı kullandığı Kaan kalıpları ("seninle sohbet etmek için buradayım") karışımda sınırlanır; kimlik muaf."""
    from veri.sft_karisim import kalip_sinirla
    kalipli = [{"kategori": "gunluk", "mesajlar": [{"rol": "kullanici", "icerik": f"soru {i}"},
               {"rol": "asistan", "icerik": f"Cevap {i}, seninle sohbet etmek için buradayım."}]} for i in range(500)]
    temiz = [{"kategori": "gunluk", "mesajlar": [{"rol": "kullanici", "icerik": f"başka {i}"},
              {"rol": "asistan", "icerik": f"Farklı{i} yanıt{i} sözcük{i} öbeği{i}."}]} for i in range(500)]
    kimlik = [{"kategori": "kimlik", "mesajlar": [{"rol": "kullanici", "icerik": f"kimsin {i}"},
               {"rol": "asistan", "icerik": "Ben Kaan, seninle sohbet etmek için buradayım."}]} for i in range(100)]
    kalan = kalip_sinirla(kalipli + temiz + kimlik, oran=0.02, tohum=1)
    kalipli_kalan = [o for o in kalan if o["kategori"] == "gunluk" and "buradayım" in o["mesajlar"][1]["icerik"]]
    assert len(kalipli_kalan) <= 0.02 * 1100 + 1                        # kalıp en çok %2'de kalır
    assert sum(o["kategori"] == "gunluk" and "Farklı" in o["mesajlar"][1]["icerik"] for o in kalan) == 500   # temizler korunur
    assert sum(o["kategori"] == "kimlik" for o in kalan) == 100         # kimlik muaf
    assert kalan == kalip_sinirla(kalipli + temiz + kimlik, oran=0.02, tohum=1)   # deterministik


def test_uzun_sinir_kategoriye_gore():
    assert dogrula(_d("bir hikaye anlat", "a " * 400), en_fazla=1100)[1] != "uzun"
    assert dogrula(_d("bir hikaye anlat", "a " * 400))[1] == "uzun"
