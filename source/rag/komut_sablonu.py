"""RAG komut (prompt) şablonu — API ve eğitim verisi AYNI fonksiyonu kullanmalı (aksi hâlde model biçimi tanımaz)."""
from __future__ import annotations

SISTEM_RAG = ("Sen Kaan'sın. Yalnızca verilen kaynak metinlere dayanarak Türkçe, kısa ve öz cevap verirsin. "
              "Cevap kaynaklarda yoksa \"Verilen kaynaklarda bu bilgi yok.\" dersin.")
BILMIYOR = "Verilen kaynaklarda bu bilgi yok."
KAYNAK_KARAKTER = 420      # her kaynak pasajından en fazla bu kadar karakter (cümle sınırında kesilir)


def kes(metin: str, n: int = KAYNAK_KARAKTER) -> str:
    if len(metin) <= n:
        return metin
    nokta = metin.rfind(". ", 0, n)
    return metin[: nokta + 1] if nokta > n // 2 else metin[:n].rsplit(" ", 1)[0] + "…"


def kullanici_mesaji(soru: str, kaynaklar: list[dict]) -> str:
    """kaynaklar: [{"baslik","govde"}, ...] -> modele giden kullanıcı mesajı."""
    parcalar = [f"Kaynak {i} ({k['baslik']}): {kes(k['govde'])}" for i, k in enumerate(kaynaklar, 1)]
    return "\n".join(parcalar) + f"\n\nSoru: {soru}"
