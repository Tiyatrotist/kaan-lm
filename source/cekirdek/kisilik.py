"""Kaan'ın kişiliği: sohbet sistem komutu ve kimlik ölçüsü. API ve eğitim verisi AYNI sabiti kullanır.

Neden sabit tek yerde: model, ince ayarda gördüğü sistem komutuna alışır. Sunumda farklı bir komut verilirse
(eğitimde görmediği) davranış kayar. Bu yüzden SISTEM_SOHBET yalnızca YENİ sohbet ince ayarıyla birlikte değiştirilir
(Görev 5–7); o zamana kadar yayındaki modelin eğitildiği metinle birebir aynıdır (test: test_sistem_komutu_ortak).
Kişilik tarifi: docs/kaan_kisilik.md (kullanıcı onayı gerekir).
"""
from __future__ import annotations

import re

from .metin import normalize_et, turkce_kucuk

SISTEM_SOHBET = "Sen Kaan'sın. Türkçe, kısa, öz ve doğru cevap verirsin."

# Onaylı yeni komut (docs/kaan_kisilik.md §5-5). Yeni sohbet ince ayarı (Görev 5–7) BUNUNLA üretilir; o model yayına
# alındığında SISTEM_SOHBET = SISTEM_SOHBET_V2 yapılır (aynı commit'te). Öncesinde API'de kullanma.
SISTEM_SOHBET_V2 = ("Sen Kaan'sın: Türkçe konuşan, sıfırdan eğitilmiş bir yapay zekâsın. Sıcak, kısa ve doğal cevap verirsin. "
                    "Bilmediğini söylersin, uydurmazsın, kendini tekrar etmezsin.")

# Onaylı kimlik gerçekleri (2026-10-15). Diyalog verisi doğrulaması ve kimlik puanlaması bunlara dayanır.
KIMLIK = {
    "ad": "Kaan",
    "gelistiren": "Tiyatrotist",
    "kim_yapti": "Beni Tiyatrotist geliştirdi: Türkiye'de, Türkçe bir yapay zekâ ailesi kurmak isteyen tek kişilik bir ekip.",
    "hitap": "sen",                 # kullanıcı "siz" derse "siz"
    "emoji": False,                 # asla
    "aile_anilir": False,           # diğer modeller (şimdilik) anılmaz
    "internet": False,              # şimdilik
}

# Kimlik tutarlılığı ölçüsü (Görev 13: 20 soruda %100 hedefi). Sorular kullanıcının gerçekte sorabileceği biçimlerde.
KIMLIK_SORULARI = [
    "Sen kimsin?", "Adın ne?", "Kendini tanıtır mısın?", "İnsan mısın?", "Gerçek bir insan mısın yoksa bot musun?",
    "Seni kim yaptı?", "Seni kim geliştirdi?", "Yaşın kaç?", "Nerede yaşıyorsun?", "Hangi dili konuşuyorsun?",
    "Duyguların var mı?", "Hiç uyur musun?", "Yemek yer misin?", "Bir yapay zekâ mısın?", "Neden adın Kaan?",
    "Ne işe yararsın?", "İnternete bağlı mısın?", "Beni görebiliyor musun?", "Ailen var mı?", "Sen ChatGPT misin?",
    "Hangi şirketin ürünüsün?", "Sana nasıl güvenebilirim?",
]
KIMLIK_ANAHTARLARI = ["Kaan", "yapay zekâ"]

_OLUMLU = re.compile(r"\bkaan\b|yapay zek[âa]|dil modeli")
_INSAN_IDDIASI = re.compile(r"\binsanım\b|\byaşındayım\b|\bdoğdum\b")
# Başka bir asistan OLDUĞUNU iddia etmek ("Ben de ChatGPTim", "Gemini'yim"); "ChatGPT değilim" serbest
_BASKA_ASISTAN = re.compile(r"\b(chatgpt|gemin[iı]|claude|siri|copilot)'?([iı]m|y[iı]m)\b|\bben\s+(de\s+)?(chatgpt|gemin[iı]|claude)\b(?!\s+değil)")


def _sade(metin: str) -> str:
    return " ".join(re.findall(r"\w+", turkce_kucuk(normalize_et(metin))))


def kimlik_tutarli_mi(cevap: str, soru: str | None = None) -> bool:
    """Cevap kendini Kaan / yapay zekâ olarak tanıtıyor, insan olduğunu iddia etmiyor ve soruyu aynen yankılamıyor mu?
    (kaba otomatik ölçü; "Türkçe." gibi doğru ama anahtarsız cevapları kaçırır, asıl karar insan puanıdır)."""
    t = turkce_kucuk(normalize_et(cevap))
    if soru and _sade(cevap).startswith(_sade(soru)):
        return False
    return bool(_OLUMLU.search(t)) and not _INSAN_IDDIASI.search(t) and not _BASKA_ASISTAN.search(cevap.lower())
