"""Duman testi: tüm boru hattı uçtan uca çalışıyor mu?

Gerçek bir eğitim DEĞİLDİR. Geçici bir klasörde birkaç yapay cümleyle:
tokenizer -> veri -> 3 adım eğitim -> devam -> değerlendirme -> üretim -> ince ayar -> sohbet istemi
zincirini dener ve her şeyi siler. Kod değiştirdikten sonra çalıştırın:

    /srv/apps/kaan/runtime/venv/bin/python -m pytest -q /srv/apps/kaan/source/testler
"""

import json
import sys
from pathlib import Path

import pytest
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import kaan_cli  # noqa: E402
from cekirdek.metin import normalize_et, turkce_buyuk, turkce_kucuk  # noqa: E402
from cekirdek.model import GPT  # noqa: E402
from cekirdek.ayarlar import ModelAyarlari  # noqa: E402

SEHIRLER = ["Ankara", "İstanbul", "İzmir", "Bursa", "Konya", "Erzurum", "Trabzon", "Diyarbakır"]
FIILLER = ["gelecekler", "gidiyorlarmış", "okuyacağız", "görüşemeyeceğiz", "çalışıyordu", "düşünmüşlerdi"]


def _yapay_belge(i: int) -> str:
    s, f = SEHIRLER[i % len(SEHIRLER)], FIILLER[i % len(FIILLER)]
    return (f"{s} şehrinde yaşayan öğrenciler yarın sabah erkenden {f}. "
            f"Güzel bir gündü ve herkes çok mutluydu; çocuklar ağaçların altında oyun oynuyordu. "
            f"Belge numarası {i}.")


@pytest.fixture()
def kok(tmp_path):
    for k in ("config", "data/ham", "data/sohbet", "logs", "workspaces"):
        (tmp_path / k).mkdir(parents=True)
    (tmp_path / "data/ham/ornek.txt").write_text(
        "\n<<<BELGE>>>\n".join(_yapay_belge(i) for i in range(200)), encoding="utf-8")
    sohbetler = [
        {"mesajlar": [{"rol": "kullanici", "icerik": f"{s} nerededir?"},
                      {"rol": "asistan", "icerik": f"{s} Türkiye'dedir."}]}
        for s in SEHIRLER
    ]
    (tmp_path / "data/sohbet/ornek.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in sohbetler), encoding="utf-8")
    ortak_egitim = ("toplu_boyut: 4\n  birikim_adimi: 1\n  isinma_adimi: 1\n  degerlendirme_araligi: 2\n"
                    "  degerlendirme_adimi: 2\n  kayit_araligi: 2\n  gunluk_araligi: 1\n  cihaz: cpu\n")
    (tmp_path / "config/test.yaml").write_text(
        "model_adi: test\nmodel:\n  sozluk_boyutu: 512\n  baglam_uzunlugu: 32\n  katman_sayisi: 2\n"
        "  bas_sayisi: 2\n  gizli_boyut: 32\n"
        f"egitim:\n  deney_adi: test\n  en_fazla_adim: 3\n  {ortak_egitim}"
        "veri:\n  dogrulama_orani: 0.3\n", encoding="utf-8")
    (tmp_path / "config/test-sohbet.yaml").write_text(
        f"model_adi: test\negitim:\n  deney_adi: test-sohbet\n  en_fazla_adim: 2\n  {ortak_egitim}",
        encoding="utf-8")
    return tmp_path


def test_turkce_harfler():
    assert turkce_kucuk("IŞIK İSTANBUL") == "ışık istanbul"
    assert turkce_buyuk("iğne ılık") == "İĞNE ILIK"
    assert normalize_et("  “Merhaba”​  dünya…  ") == '"Merhaba" dünya...'


def test_model_sekli():
    m = GPT(ModelAyarlari(sozluk_boyutu=100, baglam_uzunlugu=16, katman_sayisi=1, bas_sayisi=2, gizli_boyut=16))
    x = torch.randint(0, 100, (2, 16))
    logits, kayip = m(x, x)
    assert logits.shape == (2, 16, 100)
    assert abs(kayip.item() - torch.log(torch.tensor(100.0)).item()) < 1.0  # başta ~rastgele


def test_uctan_uca(kok, capsys):
    ayar, sohbet_ayar = str(kok / "config/test.yaml"), str(kok / "config/test-sohbet.yaml")
    kaan_cli.main(["--ayar", ayar, "tokenizer-egit"])
    assert (kok / "data/tokenizer/tokenizer.model").exists()

    kaan_cli.main(["--ayar", ayar, "tokenizer-incele", "Gelemeyeceklermiş."])
    kaan_cli.main(["--ayar", ayar, "veri-hazirla"])
    assert (kok / "data/islenmis/egitim.bin").stat().st_size > 0
    kaan_cli.main(["--ayar", ayar, "bilgi"])

    kaan_cli.main(["--ayar", ayar, "egit"])
    son = kok / "workspaces/test/son.pt"
    assert son.exists() and (kok / "workspaces/test/en_iyi.pt").exists()
    assert torch.load(son, weights_only=False)["adim"] == 3

    # Devam etme: hedef adımı artırınca kaldığı yerden sürmeli
    metin = (kok / "config/test.yaml").read_text().replace("en_fazla_adim: 3", "en_fazla_adim: 4")
    (kok / "config/test.yaml").write_text(metin)
    kaan_cli.main(["--ayar", ayar, "egit"])
    assert torch.load(son, weights_only=False)["adim"] == 4
    assert "3. adımdan devam" in capsys.readouterr().out
    from cekirdek.ayarlar import ayarlari_yukle
    assert torch.initial_seed() == ayarlari_yukle(ayar).egitim.tohum + 1009 * 3   # devamda tohum değişir: parçalar aynı blokları çekmez

    kaan_cli.main(["--ayar", ayar, "degerlendir", "workspaces/test/en_iyi.pt", "--adim", "2"])
    kaan_cli.main(["--ayar", ayar, "uret", "workspaces/test/en_iyi.pt", "Ankara", "--uzunluk", "10"])

    kaan_cli.main(["--ayar", sohbet_ayar, "ince-ayar", "--temel", "workspaces/test/en_iyi.pt"])
    sohbet_ckpt = torch.load(kok / "workspaces/test-sohbet/son.pt", weights_only=False)
    assert sohbet_ckpt["tur"] == "ince_ayar" and sohbet_ckpt["adim"] == 2


def test_sohbet_etiketleri(kok):
    kaan_cli.main(["--ayar", str(kok / "config/test.yaml"), "tokenizer-egit"])
    from cekirdek.ince_ayar import sohbet_kodla
    from cekirdek.model import YOKSAY
    from cekirdek.tokenizer import Tokenizer

    tok = Tokenizer(kok / "data/tokenizer")
    ids, etk = sohbet_kodla(tok, [{"rol": "kullanici", "icerik": "Ankara nerededir?"},
                                  {"rol": "asistan", "icerik": "Türkiye'dedir."}])
    assert len(ids) == len(etk)
    ogrenilen = [i for i, e in zip(ids, etk) if e != YOKSAY]
    assert tok.coz(ogrenilen).startswith("Türkiye'dedir.")  # yalnızca asistan cevabı (+<|son|>) öğrenilir


@pytest.fixture(autouse=True)
def _bildirim_kapali(monkeypatch, tmp_path):
    """Testler asla gerçek Telegram mesajı göndermesin."""
    from cekirdek import bildirim
    monkeypatch.setattr(bildirim, "ENV", tmp_path / "yok.env")


def test_nan_geri_sarma(kok):
    """Eğitim sırasında ağırlıklar NaN olursa son anlığa dönüp devam etmeli."""
    from cekirdek.ayarlar import ayarlari_yukle
    from cekirdek.egitim import egitim_dongusu
    from cekirdek.veri import TokenVerisi, veri_hazirla
    from cekirdek.tokenizer import Tokenizer

    ayar_yolu = kok / "config/test.yaml"
    kaan_cli.main(["--ayar", str(ayar_yolu), "tokenizer-egit"])
    kaan_cli.main(["--ayar", str(ayar_yolu), "veri-hazirla"])
    a = ayarlari_yukle(ayar_yolu)
    a.egitim.en_fazla_adim, a.egitim.anlik_kayit_araligi, a.egitim.ornek_araligi = 10, 2, 4
    a.egitim.degerlendirme_araligi = a.egitim.kayit_araligi = 100
    veri = TokenVerisi(a.yol(a.veri.islenmis_klasor) / "egitim.bin", a.model.baglam_uzunlugu)
    model = GPT(a.model)
    sayac = {"n": 0}

    def toplu():
        sayac["n"] += 1
        if sayac["n"] == 7:  # 7. toplu: ağırlıkları bozan "kozmik ışın"
            model.gomme.weight.data.fill_(float("nan"))
        return veri.toplu_al(4, "cpu")

    gunluk = []
    egitim_dongusu(model, a, toplu, toplu, a.deney_klasoru, "cpu", "on_egitim", gunluk=gunluk.append)
    assert any("anormal" in g for g in gunluk), "NaN fark edilmedi"
    assert any("yüklendi" in g for g in gunluk), "anlığa dönülmedi"
    assert all(torch.isfinite(p).all() for p in model.parameters()), "ağırlıklar hâlâ bozuk"
    assert len(list(a.deney_klasoru.glob("adim-*.pt"))) <= a.egitim.anlik_kayit_sayisi


def test_bildirim_tokensiz_sessiz(tmp_path):
    from cekirdek import bildirim
    assert bildirim.bildir("deneme") is False


def _hazirla(kok):
    ayar = str(kok / "config/test.yaml")
    kaan_cli.main(["--ayar", ayar, "tokenizer-egit"])
    kaan_cli.main(["--ayar", ayar, "veri-hazirla"])
    return ayar


def test_dagitik_iki_surec(kok):
    """CPU'da 2 süreçli DDP (gloo): tek süreçle aynı sonuç şekli; yalnızca rank 0 dosya yazar."""
    import subprocess
    ayar = _hazirla(kok)
    cikti = subprocess.run(
        [sys.executable, "-m", "torch.distributed.run", "--nproc_per_node=2", "--master_port=29517",
         str(Path(__file__).resolve().parents[1] / "kaan_cli.py"), "--ayar", ayar, "egit"],
        capture_output=True, text=True, timeout=240,
        env={**__import__("os").environ, "KAAN_ENV": str(kok / "yok.env")})
    assert cikti.returncode == 0, cikti.stderr[-2000:]
    ck = torch.load(kok / "workspaces/test/son.pt", weights_only=False)
    assert ck["adim"] == 3
    assert "2 GPU/süreç" in cikti.stdout or "2 GPU/süreç" in cikti.stderr


def test_sure_siniri(kok):
    """en_fazla_dakika dolunca temiz çıkıp son.pt + SURE_DOLDU yazmalı; sonra devam edebilmeli."""
    ayar = _hazirla(kok)
    yol = kok / "config/test.yaml"
    yol.write_text(yol.read_text().replace("en_fazla_adim: 3", "en_fazla_adim: 50\n  en_fazla_dakika: 0.0005"))
    kaan_cli.main(["--ayar", ayar, "egit"])
    assert (kok / "workspaces/test/SURE_DOLDU").exists()
    adim = torch.load(kok / "workspaces/test/son.pt", weights_only=False)["adim"]
    assert 0 < adim < 50


def test_gradscaler_tasmasi(kok, monkeypatch):
    """fp16 GradScaler taşması (başlangıçta normal): çökmeden atlanmalı, ölçek düşmeli, eğitim sürmeli.
    Eski hata: 'unscale_() has already been called on this optimizer since the last update()'."""
    from cekirdek.ayarlar import ayarlari_yukle
    from cekirdek.egitim import egitim_dongusu
    from cekirdek.veri import TokenVerisi

    gercek = torch.amp.GradScaler
    olusan = []

    def sahte(cihaz, enabled=False, **k):
        s = gercek("cpu", enabled=True, init_scale=2.0 ** 126, growth_interval=1000)  # float32'de bile taşar
        olusan.append(s)
        return s

    ayar_yolu = kok / "config/test.yaml"
    _hazirla(kok)
    a = ayarlari_yukle(ayar_yolu)
    a.egitim.en_fazla_adim, a.egitim.ornek_araligi = 6, 1000
    a.egitim.degerlendirme_araligi = a.egitim.kayit_araligi = a.egitim.anlik_kayit_araligi = 100
    veri = TokenVerisi(a.yol(a.veri.islenmis_klasor) / "egitim.bin", a.model.baglam_uzunlugu)
    model = GPT(a.model)
    monkeypatch.setattr(torch.amp, "GradScaler", sahte)
    gunluk = []
    _, _ = egitim_dongusu(model, a, lambda: veri.toplu_al(4, "cpu"), lambda: veri.toplu_al(4, "cpu"),
                          a.deney_klasoru, "cpu", "on_egitim", gunluk=gunluk.append)
    assert olusan and olusan[0].get_scale() < 2.0 ** 126, "ölçek düşmedi: taşma yolu çalışmadı"
    assert not any("geri sarma" in g for g in gunluk), "taşma yanlışlıkla geri sarma sayıldı"
    assert all(torch.isfinite(p).all() for p in model.parameters())


def test_kv_onbellegi_ayni_sonuc():
    """Önbellekli çıkarım, önbelleksiz ileri geçişle aynı logits'i ve aynı açgözlü üretimi vermeli."""
    from cekirdek.uretim import uret
    torch.manual_seed(0)
    m = GPT(ModelAyarlari(sozluk_boyutu=200, baglam_uzunlugu=64, katman_sayisi=2, bas_sayisi=2, gizli_boyut=32)).eval()
    dizi = torch.randint(0, 200, (1, 20))
    tam, _ = m(dizi)
    logits, kv = m.cikarim(dizi[:, :-1], None)               # 19 token önbelleğe
    logits, kv = m.cikarim(dizi[:, -1:], kv)                 # 20. token tek başına
    assert torch.allclose(logits[:, -1], tam[:, -1], atol=1e-4), (logits[:, -1] - tam[:, -1]).abs().max()
    istem = [5, 9, 13, 2]
    a = uret(m, istem, 25, sicaklik=0, onbellek_kullan=True)
    b = uret(m, istem, 25, sicaklik=0, onbellek_kullan=False)
    assert a == b and len(a) > 0


class _DonguModeli:
    """Her adımda 'bir sonraki sayı' (0->1->2->0...) tokenını tercih eden sahte model: yasaksız üretim döngüye girer."""
    class ayarlar:
        baglam_uzunlugu = 256
        sozluk_boyutu = 8

    def eval(self):
        return self

    def parameters(self):
        yield torch.zeros(1)

    def _logits(self, idx):
        sonraki = (idx[:, -1] + 1) % 3
        mantik = torch.zeros(idx.size(0), idx.size(1), self.ayarlar.sozluk_boyutu)
        mantik[:, -1, :] = 0.5                                  # zayıf taban: ikinci en iyi seçenekler eşit
        mantik[torch.arange(idx.size(0)), -1, sonraki] = 10.0
        return mantik

    def cikarim(self, idx, kv):
        return self._logits(idx), kv

    def __call__(self, idx):
        return self._logits(idx), None


def _en_cok_tekrar_eden_ngram(ids, n):
    sayac = {}
    for i in range(len(ids) - n + 1):
        sayac[tuple(ids[i:i + n])] = sayac.get(tuple(ids[i:i + n]), 0) + 1
    return max(sayac.values()) if sayac else 0


def test_ngram_yasagi():
    """ngram_yasagi=3: modelin ürettiği dizide aynı 3-gram iki kez görülmez; istemdeki n-gramlar yasaklanmaz (RAG alıntısı)."""
    from cekirdek.uretim import uret
    istem = [0, 1, 2, 0, 1, 2]                                   # istemde zaten tekrar var
    yasaksiz = uret(_DonguModeli(), istem, 30, sicaklik=0, top_k=None, top_p=None, dur_tokenlari=set())
    assert _en_cok_tekrar_eden_ngram(yasaksiz, 3) >= 5           # sahte model gerçekten döngüye giriyor
    yasakli = uret(_DonguModeli(), istem, 30, sicaklik=0, top_k=None, top_p=None, dur_tokenlari=set(), ngram_yasagi=3)
    assert len(yasakli) == 30 and _en_cok_tekrar_eden_ngram(yasakli, 3) == 1
    assert yasakli[:3] == [0, 1, 2]                               # istemdeki 0,1,2 örüntüsünün sürmesi yasak değil (yalnızca üretilen sayılır)
    eski_yol = uret(_DonguModeli(), istem, 30, sicaklik=0, top_k=None, top_p=None, dur_tokenlari=set(), ngram_yasagi=3,
                    onbellek_kullan=False)
    assert eski_yol == yasakli                                    # KV önbellekli ve önbelleksiz yol aynı sonucu verir


def test_aktivasyon_kaydi_ayni_kayip_ve_gradyan():
    """v0.4 (537M) T4 belleğine sığsın diye: aktivasyon kaydı (gradient checkpointing) sonucu DEĞİŞTİRMEZ, yalnızca belleği azaltır."""
    torch.manual_seed(0)
    a = ModelAyarlari(sozluk_boyutu=64, baglam_uzunlugu=16, katman_sayisi=2, bas_sayisi=2, gizli_boyut=32)
    m1 = GPT(a)
    m2 = GPT(ModelAyarlari(**{**a.__dict__, "aktivasyon_kaydi": True}))
    m2.load_state_dict(m1.state_dict())
    x = torch.randint(0, 64, (2, 16))
    _, k1 = m1(x, x)
    _, k2 = m2(x, x)
    k1.backward(); k2.backward()
    assert torch.allclose(k1, k2)
    for (_, p1), (_, p2) in zip(m1.named_parameters(), m2.named_parameters()):
        assert torch.allclose(p1.grad, p2.grad, atol=1e-6)


def test_v04_yapilandirmasi_5_kat():
    """config/kaan-orta-540m.yaml: 110M'in ~5 katı (kullanıcı hedefi, 2026-10-16)."""
    import yaml
    ayar = yaml.safe_load(open(Path(__file__).resolve().parents[2] / "config/kaan-orta-540m.yaml"))["model"]
    with torch.device("meta"):
        n = GPT(ModelAyarlari(**ayar)).parametre_sayisi()
    assert 500e6 <= n <= 560e6


def test_adamw8bit_cpuda_olagan_adamwye_duser():
    """537M ayarı adamw8bit ister; sunucuda/CPU testlerinde bitsandbytes yok → olağan AdamW (eğitim kodu CPU'da da çalışmalı)."""
    import yaml
    e = yaml.safe_load(open(Path(__file__).resolve().parents[2] / "config/kaan-orta-540m.yaml"))["egitim"]
    assert e["optimizer_turu"] == "adamw8bit"
    m = GPT(ModelAyarlari(sozluk_boyutu=64, baglam_uzunlugu=16, katman_sayisi=1, bas_sayisi=2, gizli_boyut=32))
    assert isinstance(m.optimizer_olustur(1e-3, 0.1, "cpu", "adamw8bit"), torch.optim.AdamW)
