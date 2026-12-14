"""Kaan-Konuşma-Test ölçü fonksiyonları (Görev 2)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from degerlendirme.konusma import distinct_n, dongu_var_mi, rapor, senaryo_kos, tekrar_ngram_orani  # noqa: E402


def test_dongu_var_mi():
    assert dongu_var_mi("bir şeyin, bir şeyin, bir şeyin, bir şeyin")                   # aynı 4-gram ≥ 3 kez
    assert dongu_var_mi("Beni çok üzen şey; beni çok üzen şey.")                         # aynı cümle 2 kez
    assert not dongu_var_mi("Merhaba! Bugün hava güzel, sen nasılsın?")
    assert not dongu_var_mi("Evet. Evet. Tabii.")                                        # tek sözcüklü cümle döngü sayılmaz
    assert not dongu_var_mi("")


def test_tekrar_ngram_orani_ve_distinct():
    assert tekrar_ngram_orani("a b c d e f") == 0.0
    assert tekrar_ngram_orani("a b c a b c a b c") > 0.5
    assert tekrar_ngram_orani("kısa") == 0.0                                             # n-gram çıkmaz
    assert distinct_n(["a b c", "a b c"], 2) == 0.5
    assert distinct_n([], 2) == 0.0


def test_senaryo_kos_model_turlarini_doldurur():
    cagrilar = []

    def uret(mesajlar):
        cagrilar.append([m["rol"] for m in mesajlar])
        return f"cevap{len(cagrilar)}"
    sen = [{"kategori": "tekrar_eden", "beklenen_not": "x",
            "mesajlar": [{"rol": "kullanici", "icerik": "naber"}, {"rol": "asistan", "icerik": "@model"},
                         {"rol": "kullanici", "icerik": "naber"}, {"rol": "asistan", "icerik": "@model"},
                         {"rol": "kullanici", "icerik": "naber"}]},
           {"kategori": "cok_tur", "beklenen_not": "y",
            "mesajlar": [{"rol": "kullanici", "icerik": "a"}, {"rol": "asistan", "icerik": "insan yazdı"},
                         {"rol": "kullanici", "icerik": "b"}]}]
    sonuc = senaryo_kos("model.pt", sen, uret)
    assert [m["icerik"] for m in sonuc[0]["mesajlar"]][1::2] == ["cevap1", "cevap2"]     # @model dolduruldu
    assert sonuc[0]["cevaplar"] == ["cevap1", "cevap2", "cevap3"] and sonuc[0]["cevap"] == "cevap3"
    assert sonuc[1]["mesajlar"][1]["icerik"] == "insan yazdı" and sonuc[1]["cevaplar"] == ["cevap4"]
    assert cagrilar[2] == ["kullanici", "asistan", "kullanici", "asistan", "kullanici"]                          # son çağrıda tüm geçmiş var
    assert sonuc[0]["model_yolu"] == "model.pt"


def test_rapor():
    assert rapor([])["dongu_orani"] == 0.0                                               # boş listede hata yok
    sonuclar = [
        {"kategori": "duygu", "cevaplar": ["bir şeyin, bir şeyin, bir şeyin, bir şeyin"]},
        {"kategori": "duygu", "cevaplar": ["Geçmiş olsun, anlatmak ister misin?"]},
        {"kategori": "tekrar_eden", "cevaplar": ["Selam!", "Selam!", "Başka şey?"]},
    ]
    r = rapor(sonuclar)
    assert r["dongu_orani"] == 0.2 and r["kategori_dongu"]["duygu"] == 0.5 and r["kategori_dongu"]["tekrar_eden"] == 0.0
    assert r["tekrar_eden_ayni_cevap"] == 1.0                                            # tekrar_eden'de iki cevap birebir aynı
    assert set(r) >= {"dongu_orani", "tekrar_3gram", "distinct_2", "ort_token", "kategori_dongu", "cevap_sayisi"}


def test_sistem_komutu_ortak():
    """API ile eğitim aynı sistem komutunu kullanır; komut eğitimsiz değiştirilmez (model tanımadığı komutla kötüleşir)."""
    import json
    from cekirdek import kisilik
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "products" / "api"))
    import kaan_api
    from rag.komut_sablonu import SISTEM_RAG
    # komut, modelin eğitildiği komuttur: sürüm klasöründeki komut.json ("sohbet": "v2") yoksa eski komut
    assert kaan_api.sohbet_komutu(Path("/yok")) is kisilik.SISTEM_SOHBET
    assert SISTEM_RAG.startswith("Sen Kaan'sın. Yalnızca verilen kaynak metinlere dayanarak")      # RAG şablonu değişmedi
    egitim = Path(__file__).resolve().parents[2] / "data" / "sohbet" / "kimlik.jsonl"
    if egitim.exists():                                    # yayındaki modelin eğitildiği komutla aynı olmalı
        ilk = json.loads(egitim.read_text(encoding="utf-8").splitlines()[0])["mesajlar"][0]
        assert ilk["rol"] == "sistem" and ilk["icerik"] == kisilik.SISTEM_SOHBET


def test_kimlik_sorulari_ve_tutarlilik():
    from cekirdek.kisilik import KIMLIK_ANAHTARLARI, KIMLIK_SORULARI, kimlik_tutarli_mi
    assert len(KIMLIK_SORULARI) >= 20 and len(set(KIMLIK_SORULARI)) == len(KIMLIK_SORULARI)
    assert "Kaan" in KIMLIK_ANAHTARLARI and "yapay zekâ" in KIMLIK_ANAHTARLARI
    assert kimlik_tutarli_mi("Ben Kaan, Türkçe eğitilmiş bir yapay zekâ modeliyim.")
    assert kimlik_tutarli_mi("Adım Kaan.")
    assert kimlik_tutarli_mi("Hayır, ben bir yapay zeka modeliyim.")                        # şapkasız yazım da kabul
    assert not kimlik_tutarli_mi("Ben bir insanım, İstanbul'da yaşıyorum.")
    assert not kimlik_tutarli_mi("Nalında olma durumu.")                                       # kimlikle ilgisiz
    assert not kimlik_tutarli_mi("Ben de ChatGPTim, Türkçe verilerle eğitilmiş bir yapay zekayım.")   # başka asistan olduğunu iddia
    assert not kimlik_tutarli_mi("Evet, ben Gemini'yim.")
    assert kimlik_tutarli_mi("Hayır, ben ChatGPT değilim; ben Kaan'ım, bir yapay zekâyım.")
    # soruyu aynen tekrar eden (yankı) cevap tutarlı sayılmaz
    assert not kimlik_tutarli_mi("Bir yapay zekâ mısın? Bir yapay zekâ misin?", soru="Bir yapay zekâ mısın?")
    assert kimlik_tutarli_mi("Evet, ben Kaan; bir yapay zekâyım.", soru="Bir yapay zekâ mısın?")


def test_surum_klasoru_komutu_secer(tmp_path):
    """Yeni sohbet ince ayarlı model (v0.3.3+) V2 komutuyla eğitildi; yayındaki eski model eski komutla. API klasöre göre seçer."""
    import json
    from cekirdek import kisilik
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "products" / "api"))
    import kaan_api
    (tmp_path / "komut.json").write_text(json.dumps({"sohbet": "v2"}), encoding="utf-8")
    assert kaan_api.sohbet_komutu(tmp_path) is kisilik.SISTEM_SOHBET_V2
    (tmp_path / "komut.json").write_text(json.dumps({"sohbet": "v1"}), encoding="utf-8")
    assert kaan_api.sohbet_komutu(tmp_path) is kisilik.SISTEM_SOHBET


APP = Path(__file__).resolve().parents[2]
V2 = APP / "data/tokenizer_v2/tokenizer.model"


def test_tokenizer_v2_verimi():
    """Görev 10: v2 Konuşma-Test'te kelime başına v1'den ≥ %5 az token, Vikipedi'de v1'den kötü değil; özel tokenlar sabit kimlikte.

    Vikipedi ölçütü %5 değil: v1 Vikipedi'yle eğitildi (bu cümleleri görmüş olabilir). 2026-10-21 ölçümü: web −%7,1, Konuşma −%9,6,
    diyalog −%8,4, Vikipedi −%0,8. Vikipedi'li karışım (280k web + 120k Viki) Vikipedi'yi yalnız −%3,3'e çekip web/sohbeti düşürdü."""
    import itertools
    import json
    import random
    import re

    import pytest
    if not V2.exists():
        pytest.skip("tokenizer v2 henüz eğitilmedi")
    from cekirdek.metin import normalize_et
    from cekirdek.tokenizer import HESAP_TOKENLARI, SOHBET_TOKENLARI, Tokenizer
    v1, v2 = Tokenizer(APP / "data/tokenizer/tokenizer.model"), Tokenizer(V2)
    konusma = [m["icerik"] for s in map(json.loads, open(APP / "data/degerlendirme/konusma_v1.jsonl", encoding="utf-8"))
               for m in s["mesajlar"] if m["rol"] == "kullanici"]
    cumleler = [c for s in itertools.islice(open(APP / "data/ham/vikipedi.jsonl", encoding="utf-8"), 2000)
                for c in re.split(r"(?<=[.!?])\s+", json.loads(s)["metin"]) if len(c.split()) >= 5]
    viki = random.Random(0).sample(cumleler, 500)
    for ad, metinler, esik in (("konuşma", konusma, 0.95), ("vikipedi", viki, 1.0)):
        metinler = [normalize_et(m) for m in metinler]
        kelime = sum(len(m.split()) for m in metinler)
        o1, o2 = (sum(len(t.kodla(m)) for m in metinler) / kelime for t in (v1, v2))
        assert o2 <= o1 * esik, f"{ad}: v1 {o1:.3f}, v2 {o2:.3f} token/kelime"
    for i, parca in enumerate(SOHBET_TOKENLARI + HESAP_TOKENLARI, start=4):
        assert v2.token_kimligi(parca) == i
    parca = v2.parcalar("<|hesap|>12*37<|/hesap|>")
    assert "<|hesap|>" in parca and "<|/hesap|>" in parca and v2.kodla("<|son|>")[-1] == 7
