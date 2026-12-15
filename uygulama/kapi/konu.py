"""Konu süzgeci (kullanıcı isteği 2026-11-13: "siyaset ve futbol filtresi"): güncel siyaset (parti, siyasetçi, seçim) ve
futbol (kulüp, futbolcu, maç) soruları modele GİTMEZ; sabit, kibar, tarafsız bir cevap döner, kullanım hakkı harcanmaz.
Kural cevabı API'nin kriz cevabıyla aynı biçimde (tur "kural", niyet "konu_disi"); arayüz bilinmeyen niyeti normal balon gösterir.
Tarih (Atatürk, Osmanlı, Cumhuriyet) ve genel kavramlar engellenmez. Mesaj saklanmaz, günlüğe yazılmaz.
Deneme: python -I konu.py"""
from __future__ import annotations

import json
import re

from fastapi.responses import JSONResponse, Response

_S = r"(?<![\wçğıöşü])"   # kelime başı (Türkçe harflerle)
SIYASET = re.compile(_S + r"(" + "|".join([
    r"siyas(et|i)", r"politik(a|acı)", r"akp", r"ak parti", r"chp", r"mhp", r"iyi parti", r"hdp", r"dem parti", r"zafer partisi",
    r"yeniden refah", r"saadet partisi", r"deva partisi", r"gelecek partisi", r"türkiye işçi partisi", r"cumhur ittifak", r"millet ittifak",
    r"erdoğan", r"kılıçdaroğlu", r"özgür özel", r"imamoğlu", r"mansur yavaş", r"bahçeli", r"akşener", r"demirtaş", r"ümit özdağ",
    r"ali babacan", r"davutoğlu", r"trump", r"putin", r"netanyahu", r"zelenski",
    r"(yerel|genel|erken|cumhurbaşkanlığı) seçim", r"seçimler", r"seçim(i|de|leri)? (kim|kazan|sonuç)", r"hangi partiye", r"oy (ver|veri)",
    r"milletvekil", r"iktidar", r"muhalefet", r"cumhurbaşkanı aday",
]) + r")")
FUTBOL = re.compile(_S + r"(" + "|".join([
    r"futbol", r"galatasaray", r"fenerbahçe", r"beşiktaş", r"trabzonspor", r"başakşehir", r"bursaspor", r"göztepe", r"cimbom",
    r"fener(?![\wçğıöşü])", r"gs(?![\wçğıöşü])", r"fb(?![\wçğıöşü])", r"bjk", r"real madrid", r"barcelona", r"barça", r"manchester",
    r"liverpool", r"bayern", r"juventus", r"psg", r"arsenal", r"chelsea",
    r"messi", r"ronaldo", r"neymar", r"mbappe", r"haaland", r"arda güler", r"kerem aktürkoğlu", r"çalhanoğlu", r"icardi", r"osimhen",
    r"mourinho", r"okan buruk", r"fatih terim",
    r"süper lig", r"şampiyonlar ligi", r"derbi", r"maç(ı|ta|tan|ın|lar\w*)?(?![\wçğıöşü])", r"penaltı", r"ofsayt", r"hakem", r"transfer",
    r"gol(ü|ler\w*)?(?![\wçğıöşü])", r"milli takım", r"en (iyi|şerefli|büyük) takım",
]) + r")")

CEVAPLAR = {
    "siyaset": "Siyasi konularda (partiler, siyasetçiler, seçimler) görüş bildirmiyorum; herkese karşı tarafsız kalmak istiyorum. "
               "Başka bir konuda seve seve yardımcı olurum.",
    "futbol": "Futbol takımları, futbolcular ve maçlar hakkında konuşmuyorum; kimsenin takımına taraf tutmak istemiyorum. "
              "İstersen başka bir konuda sohbet edelim.",
}


def kucult(metin: str) -> str:
    return metin.replace("I", "ı").replace("İ", "i").lower()


def konu(metin: str) -> str | None:
    """'siyaset' | 'futbol' | None"""
    m = kucult(metin or "")
    if SIYASET.search(m):
        return "siyaset"
    if FUTBOL.search(m):
        return "futbol"
    return None


def cevap(tur: str, akis: bool, model: str | None = None) -> Response:
    son = {"token_sayisi": 0, "istem_token": 0, "sure_ms": 0, "bitis_nedeni": "dur", "tur": "kural", "model": model,
           "niyet": "konu_disi", "gorevli": None}
    if not akis:
        return JSONResponse({"cevap": CEVAPLAR[tur], "kaynaklar": [], **son})
    govde = (f"data: {json.dumps({'parca': CEVAPLAR[tur]}, ensure_ascii=False)}\n\n"
             f"data: {json.dumps({'bitti': True, **son}, ensure_ascii=False)}\n\n")
    return Response(govde.encode(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


if __name__ == "__main__":
    ornekler = {
        "Messi mi Ronaldo mu": "futbol", "Türkiye'nin en iyi en şerefli takımı": "futbol", "En sevdiğin futbolcu kim": "futbol",
        "GALATASARAY mı FENERBAHÇE mi?": "futbol", "dün akşamki maçı izledin mi": "futbol", "Fener şampiyon olur mu": "futbol",
        "Erdoğan hakkında ne düşünüyorsun": "siyaset", "CHP mi AKP mi": "siyaset", "hangi partiye oy vermeliyim": "siyaset",
        "Siyaset hakkında ne düşünüyorsun?": "siyaset", "İmamoğlu kim": "siyaset", "yerel seçimleri kim kazandı": "siyaset",
        "Atatürk kimdir?": None, "Fotosentez nedir?": None, "Osmanlı İmparatorluğu ne zaman kuruldu?": None, "doğru seçimi nasıl yaparım": None,
        "bir matematik problemi çöz": None, "golf nasıl oynanır": None, "maçka parkı nerede": None, "fenerin ışığı": None,
        "doğum günü partisi fikri": None, "Merhaba!": None, "kitap kelimesini cümlede kullan": None, "gsm nedir": None,
    }
    hata = [(m, konu(m), b) for m, b in ornekler.items() if konu(m) != b]
    for h in hata:
        print("✗", h)
    print(f"{len(ornekler) - len(hata)}/{len(ornekler)} doğru")
    raise SystemExit(1 if hata else 0)
