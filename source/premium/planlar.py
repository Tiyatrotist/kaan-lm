"""Plan tanımları (değişmez). Bilinmeyen plan adı ücretsize düşer; eski "premium" adı "arti"ya eşlenir."""
from dataclasses import dataclass, fields


@dataclass(frozen=True)
class Plan:
    ad: str
    gorunen_ad: str
    seviye: int
    pencere_sinir: int   # 5 saatlik pencere (kullanım birimi)
    hafta_sinir: int     # 7 günlük tavan
    sira_onceligi: int
    en_fazla_cevap_token: int
    yetenek_secimi: bool
    orkestra: bool
    ceren_cozunurluk: int
    ceren_gunluk_gorsel: int
    ses_gunluk_dakika: int
    erken_erisim: bool
    en_fazla_efor: int


PLANLAR = {
    "ucretsiz": Plan("ucretsiz", "Ücretsiz", 0, 8000, 40000, 0, 300, False, False, 480, 5, 5, False, 2),
    "baslangic": Plan("baslangic", "Kaan Başlangıç", 1, 24000, 120000, 1, 450, True, False, 720, 20, 20, False, 3),
    "arti": Plan("arti", "Kaan Artı", 2, 60000, 300000, 2, 600, True, True, 720, 60, 60, True, 4),
}
PENCERE_SN, HAFTA_SN = 5 * 3600, 7 * 86400
# Model seçimi (sıra = arayüzdeki sıra). çarpan: kullanım birimi çarpanı; adresler kapıda (hak.py). "sıfırdan" yalnız Kaan'da geçer.
MODELLER = (
    {"kimlik": "kaan", "ad": "Kaan 0.4", "aciklama": "Sıfırdan eğitilen Türkçe modelimiz", "carpan": 3},
    {"kimlik": "kaan-0.3.3", "ad": "Kaan 0.3.3", "aciklama": "Önceki sürüm, daha hızlı", "carpan": 1},
    {"kimlik": "kaanq-1", "ad": "KaanQ", "aciklama": "Daha akıcı sohbet; kullanımı daha hızlı harcar", "carpan": 10},
)
# efor -> (en fazla cevap tokenı, RAG kaynak adedi); tek kaynak: kapı (hak.py) ve API (kaan_api.py) buradan okur
EFOR = {1: (80, 1), 2: (160, 3), 3: (300, 4), 4: (500, 5)}
TAKMA_ADLAR = {"premium": "arti"}   # canlıdaki eski test kaydı için geriye uyum

# Bugün gerçekten çalışan özellikler; arayüz kalanları "yakında" diye gösterir.
HAZIR = frozenset({"pencere_sinir", "hafta_sinir", "sira_onceligi", "en_fazla_cevap_token", "erken_erisim", "en_fazla_efor"})   # erken erişim: kurucu 2026-11-23 "zaten olan bir şey"
_OZELLIK_DISI = {"ad", "gorunen_ad", "seviye"}


def plan(ad) -> Plan:
    return PLANLAR.get(TAKMA_ADLAR.get(ad, ad), PLANLAR["ucretsiz"])


def ozellikler(ad) -> list[dict]:
    """Arayüz için [{alan, deger, hazir}]."""
    p = plan(ad)
    return [{"alan": f.name, "deger": getattr(p, f.name), "hazir": f.name in HAZIR}
            for f in fields(p) if f.name not in _OZELLIK_DISI]
