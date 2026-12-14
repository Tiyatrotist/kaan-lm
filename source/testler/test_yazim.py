"""Yazım hatası şüphesi: sıklık sözlüğünde hiç görülmemiş sözcükler (sentetik Kaan cevapları için)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from veri.yazim import bilinmeyen_sozcukler  # noqa: E402

SOZLUK = {"seni", "anlıyorum", "umarım", "en", "kısa", "sürede", "yolun", "açılır", "ve", "sakinleşebilirsin", "masalsı",
          "bir", "hava", "gerçekten", "tadını", "çıkarmak", "lazım"}


def test_bilinmeyen_sozcukler():
    assert bilinmeyen_sozcukler("Umarım en kısa sürede yolun açılır ve sakinleşebilirsin.", SOZLUK) == []
    assert bilinmeyen_sozcukler("Umarım en kısa sürede yolun açılır ve sakinleşebirsin.", SOZLUK) == ["sakinleşebirsin"]
    assert bilinmeyen_sozcukler("Masalsı bir hava gerçektenin tadını çıkarmak lazım.", SOZLUK) == ["gerçektenin"]
    assert bilinmeyen_sozcukler("Seni anlıyorum, Kaan ve Mert.", SOZLUK) == []          # özel adlar (büyük harfle) ve kısa sözcükler sayılmaz
    assert bilinmeyen_sozcukler("Seni 2 kez anlıyorum", SOZLUK) == []                   # sayı/kısa sözcük yok sayılır


def test_ek_cozumlemesi_ve_bozulma_kalibi():
    from veri.yazim import supheli_sozcukler
    sozluk = {"dinlenebil", "dertleş", "zihni", "kahve", "teknoloji", "yapay", "zeka", "evin", "gidebileceğin", "konuşabiliriz",
              "zekayla", "bizim", "tadı", "hızı"}
    sonlar = {"eceğin", "ebiliriz", "yım", "in", "nin"}
    # nadir ama doğru biçimler kök + bilinen ek sonuyla açıklanır
    assert supheli_sozcukler("Dinlenebileceğin bir yer bul, dertleşebiliriz.", sozluk, sonlar) == []
    assert supheli_sozcukler("Ben yapay zekayım.", sozluk, sonlar) == []
    # modelin sistemli bozulması: ünlüden sonra gelen -in/-ın ("kahvenin" yerine "kahvein")
    assert supheli_sozcukler("Zihniin ve kahvein tadı.", sozluk, sonlar) == ["zihniin", "kahvein"]
    assert supheli_sozcukler("Teknolojiin hızı.", sozluk, sonlar) == ["teknolojiin"]


def test_cift_unlu_bozulmasi_kurtarilmaz():
    from veri.yazim import supheli_sozcukler
    sozluk = {"yanındaki", "olması", "saat", "şiir", "kafa", "omzuna"}
    sonlar = {"inin", "ın", "ler"}
    # kök + bilinen ek sonuyla "açıklansa" bile çift ünlülü bilinmeyen sözcük şüphelidir (öğretmenin bozulması)
    assert supheli_sozcukler("Yanındakiinin omzuna kafa", sozluk, sonlar) == ["yanındakiinin"]
    assert "olmasıın" in supheli_sozcukler("Bunun olmasıın sebebi", sozluk | {"bunun", "sebebi"}, sonlar)
    assert supheli_sozcukler("Saat geç oldu, şiir okuyalım.", sozluk | {"geç", "oldu", "okuyalım"}, sonlar) == []   # sözlükteki çift ünlüler serbest


def test_ek_bozuk_gemma_bozulmalari():
    from veri.yazim import ek_bozuk
    sozluk = {"insan", "çadır", "köpek", "günü", "gerçek", "ağacı", "gülümse", "fısılda", "kadınının"}
    for k in ("insanler", "çadırin", "köpekin", "gününin", "gerçektenin", "ağacınının"):
        assert ek_bozuk(k, sozluk), k
    for k in ("gülümsermiş", "fısıldarmış", "insanlar", "köpeğin"):
        assert not ek_bozuk(k, sozluk), k
