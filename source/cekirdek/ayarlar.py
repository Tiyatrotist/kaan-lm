"""YAML ayar dosyasını Python nesnelerine çevirir.

Neden YAML? Kod ile deneyi ayırmak için. Aynı kod; Kaan-mini, Kaan-küçük ya da ileride
Her model için farklı YAML dosyalarıyla çalışır. Ders: dersler/04-egitim.md

Yol kuralı: YAML içindeki göreli yollar UYGULAMA KÖKÜNE göredir.
Ayar dosyası /srv/apps/kaan/config/kaan-mini.yaml ise kök /srv/apps/kaan olur.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from pathlib import Path

import yaml


@dataclass
class ModelAyarlari:
    sozluk_boyutu: int = 16000      # tokenizer'daki parça sayısı
    baglam_uzunlugu: int = 512      # modelin aynı anda gördüğü en fazla token
    katman_sayisi: int = 6          # üst üste kaç transformer bloğu
    bas_sayisi: int = 6             # dikkat (attention) başı sayısı
    gizli_boyut: int = 384          # her tokenın vektör boyutu (bas_sayisi'na bölünmeli)
    ara_boyut: int | None = None    # SwiGLU ara katman boyutu; boşsa otomatik hesaplanır
    dropout: float = 0.0
    rope_tabani: float = 10000.0
    aktivasyon_kaydi: bool = False  # eğitimde blok ara çıktıları saklanmaz, geri yayılımda yeniden hesaplanır (GPU belleği ↓, hız ~%25 ↓)


@dataclass
class EgitimAyarlari:
    deney_adi: str = "deneme"
    toplu_boyut: int = 8            # bir ileri geçişteki örnek sayısı (batch)
    birikim_adimi: int = 4          # gradyan birikimi: etkin batch = toplu_boyut * birikim_adimi
    en_fazla_adim: int = 2000
    ogrenme_orani: float = 6e-4
    en_dusuk_ogrenme_orani: float = 6e-5
    isinma_adimi: int = 100         # warmup: öğrenme oranı 0'dan yavaşça yükselir
    agirlik_azaltma: float = 0.1    # weight decay
    gradyan_kirpma: float = 1.0     # gradient clipping
    degerlendirme_araligi: int = 200
    degerlendirme_adimi: int = 20
    kayit_araligi: int = 500
    gunluk_araligi: int = 10
    cihaz: str = "otomatik"         # otomatik | cpu | cuda
    tohum: int = 1337               # rastgelelik tohumu (tekrarlanabilirlik)
    cpu_is_parcacigi: int = 4       # i5-6500 => 4 çekirdek
    # --- gözetimsiz eğitim güvenlik ağı ---
    anlik_kayit_araligi: int = 500  # model-only anlık görüntü (adim-XXXXXX.pt); kayıt_araligi'ndan bağımsız
    anlik_kayit_sayisi: int = 6     # en son kaç anlık görüntü tutulsun
    ornek_araligi: int = 500        # kaç adımda bir örnek metin üretilip log + bildirimle paylaşılsın
    ornek_istemleri: list[str] = field(default_factory=lambda: [
        "Türkiye'nin başkenti", "Bir varmış bir yokmuş", "Göz, görme organıdır."])
    kayip_patlama_orani: float = 3.0   # kayıp, son ortalamanın bu katını aşarsa geri sar
    en_fazla_geri_sarma: int = 5       # bu kadar geri sarmadan sonra eğitim durur ve haber verir
    devam_isinma_adimi: int = 50       # kaldığı yerden devam ederken öğrenme oranı bu kadar adımda yavaşça yükselir
    optimizer_turu: str = "adamw"     # "adamw8bit": Adam durumları 8 bitte (bitsandbytes, yalnız CUDA; 537M T4'e böyle sığar)
    dpo_nll: float = 0.0               # DPO: seçilen cevabın token başına NLL'sinin ağırlığı α (RPO); 0 = saf DPO
    dpo_epoch: int = 1                 # DPO: veri üzerinden kaç tur
    dpo_beta: float = 0.1              # DPO: tercih kaybının sıcaklığı (cekirdek/dpo.py)
    en_fazla_dakika: int = 0           # >0: bu süre dolunca checkpoint kaydedip temiz çık (bulut oturumları için)


@dataclass
class VeriAyarlari:
    ham_klasor: str = "data/ham"
    islenmis_klasor: str = "data/islenmis"
    tokenizer_klasor: str = "data/tokenizer"
    sohbet_klasor: str = "data/sohbet"
    dogrulama_orani: float = 0.01   # verinin %1'i doğrulama için ayrılır
    dpo_klasor: str = "data/dpo"     # DPO çiftleri: egitim.jsonl, dogrulama.jsonl (veri/dpo_cift.py)


@dataclass
class Ayarlar:
    model_adi: str = "kaan"
    model: ModelAyarlari = field(default_factory=ModelAyarlari)
    egitim: EgitimAyarlari = field(default_factory=EgitimAyarlari)
    veri: VeriAyarlari = field(default_factory=VeriAyarlari)
    kok: Path = Path(".")           # uygulama kökü (yüklenirken doldurulur)

    def yol(self, goreli: str) -> Path:
        """YAML'daki göreli yolu uygulama köküne göre mutlak yola çevirir."""
        p = Path(goreli)
        return p if p.is_absolute() else (self.kok / p)

    @property
    def deney_klasoru(self) -> Path:
        return self.kok / "workspaces" / self.egitim.deney_adi


def _doldur(sinif, sozluk: dict | None):
    """Sözlükten dataclass üretir; bilinmeyen anahtarda hata verir (yazım hatası yakalamak için)."""
    sozluk = sozluk or {}
    gecerli = {f.name for f in fields(sinif)}
    bilinmeyen = set(sozluk) - gecerli
    if bilinmeyen:
        raise ValueError(f"{sinif.__name__} içinde bilinmeyen ayar(lar): {sorted(bilinmeyen)}")
    return sinif(**sozluk)


def ayarlari_yukle(yol: str | Path, kok: str | Path | None = None) -> Ayarlar:
    yol = Path(yol).resolve()
    with open(yol, encoding="utf-8") as f:
        ham = yaml.safe_load(f) or {}
    return Ayarlar(
        model_adi=ham.get("model_adi", "kaan"),
        model=_doldur(ModelAyarlari, ham.get("model")),
        egitim=_doldur(EgitimAyarlari, ham.get("egitim")),
        veri=_doldur(VeriAyarlari, ham.get("veri")),
        kok=Path(kok).resolve() if kok else yol.parent.parent,
    )
