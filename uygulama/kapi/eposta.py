"""E-posta gönderimi (Resend, AB bölgesi): başvuru doğrulaması ve davet postaları.

Neden Resend? Ev sunucusundan doğrudan posta gönderilemez (25. port kapalı, CGNAT, ev IP'leri kara listede);
hosting'e de erişim yok. Resend ücretsiz planı (ayda 3.000 / günde 100) beta için yeter; alan adı doğrulandığı için
(DKIM `resend._domainkey`, dönüş yolu `send.`) postalar spam'e düşmez. Gelen posta Cloudflare Email Routing → Gmail.

Anahtar: /srv/secrets/kaan/eposta_anahtari (yalnız "Sending access"; dosya her gönderimde okunur, değişince yeniden
başlatma gerekmez). Anahtar ve alıcı adresi günlüğe YAZILMAZ.

Deneme:  python -I eposta.py dene <alici@ornek.com>
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import sys
from pathlib import Path

import aiohttp

ANAHTAR_YOLU = Path(os.environ.get("KAAN_EPOSTA_ANAHTARI", "/srv/secrets/kaan/eposta_anahtari"))
GONDEREN = os.environ.get("KAAN_EPOSTA_GONDEREN", "Alfabe · Kaan <alfabe@example.com>")
CEVAP_ADRESI = os.environ.get("KAAN_EPOSTA_CEVAP", "iletisim@example.com")
API = "https://api.resend.com/emails"
MARKA = Path(__file__).resolve().parent / "marka"   # gömülü görseller: HTML'de cid:<ad> → marka/<ad>.png
SAHTE = os.environ.get("KAAN_EPOSTA_SAHTE")   # yalnız test: postalar gönderilmez, bu dosyaya JSON satırı olarak yazılır


class EpostaHatasi(Exception):
    """Gönderilemedi; `kod` kullanıcıya gösterilmez, yalnızca kapı karar verir (yeniden dene / yöneticiye bildir)."""

    def __init__(self, kod: str, ayrinti: str = ""):
        super().__init__(f"{kod}: {ayrinti}")
        self.kod = kod


def _anahtar() -> str:
    try:
        a = ANAHTAR_YOLU.read_text(encoding="utf-8").strip()
    except OSError:
        a = ""
    if not a.startswith("re_"):
        raise EpostaHatasi("anahtar_yok", f"{ANAHTAR_YOLU} boş ya da geçersiz")
    return a


def hazir_mi() -> bool:
    """Gönderim yapılandırılmış mı (anahtar dosyası dolu mu)? Panel ve başvuru akışı bunu sorar."""
    if SAHTE:
        return True
    try:
        _anahtar()
        return True
    except EpostaHatasi:
        return False


def gomulu_gorseller(html: str) -> list[dict]:
    """HTML'deki cid:<ad> başvurularını marka/<ad>.png ekine çevirir (Resend `content_id`).
    Görseller postanın içinde gider: Gmail'in görsel vekili Cloudflare bot denetimine takılmaz, dış bağlantı gerekmez."""
    ekler = []
    for ad in dict.fromkeys(re.findall(r'src="cid:([a-z0-9-]{1,60})"', html)):
        yol = MARKA / f"{ad}.png"
        if yol.is_file():
            ekler.append({"filename": f"{ad}.png", "content_type": "image/png", "content_id": ad,
                          "content": base64.b64encode(yol.read_bytes()).decode("ascii")})
    return ekler


async def gonder(alici: str, konu: str, metin: str, html: str | None = None) -> str:
    """Tek alıcıya posta gönderir; Resend kimliğini döndürür. Düz metin her zaman vardır (HTML'siz okuyucular için)."""
    govde = {"from": GONDEREN, "to": [alici], "subject": konu, "text": metin, "reply_to": CEVAP_ADRESI}
    if html:
        govde["html"] = html
        if (ekler := gomulu_gorseller(html)):
            govde["attachments"] = ekler
    if SAHTE:
        kayit = dict(govde, attachments=[e["filename"] for e in govde.get("attachments", [])])
        with open(SAHTE, "a", encoding="utf-8") as f:
            f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
        return "sahte"
    baslik = {"Authorization": f"Bearer {_anahtar()}", "Content-Type": "application/json", "User-Agent": "kaan-kapi/1"}
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as s:
            async with s.post(API, headers=baslik, data=json.dumps(govde)) as y:
                cevap = await y.json(content_type=None)
                if y.status >= 300:
                    raise EpostaHatasi(f"resend_{y.status}", str(cevap.get("message", ""))[:200])
                return str(cevap.get("id", ""))
    except aiohttp.ClientError as h:
        raise EpostaHatasi("baglanti", type(h).__name__) from None


def _deneme_postasi() -> tuple[str, str, str]:
    from basvuru import _html  # marka şablonu (başvuru postalarıyla aynı görünüm)
    konu = "Alfabe deneme postası"
    metin = ("Merhaba,\n\nBu, Kaan'ın sunucusundan gönderilen bir deneme postasıdır. Bunu okuyorsan e-posta gönderimi çalışıyor.\n\n"
             "Bu postaya cevap verirsen cevabın iletisim@example.com adresine gider.\n\nalfabe — Harfi harfine Türkçe.")
    html = _html("Deneme postası", ["Merhaba,", "Bu, Kaan'ın sunucusundan gönderilen bir deneme postasıdır. Bunu okuyorsan e-posta gönderimi çalışıyor.",
                                    "Üstte taş harfli <b>Kaan</b>, altta <b>alfabe</b> görünüyorsa gömülü görseller de çalışıyor."])
    return konu, metin, html


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I ile çalışınca kapı modülleri (basvuru) bulunsun
    if len(sys.argv) == 3 and sys.argv[1] == "dene":
        try:
            kimlik = asyncio.run(gonder(sys.argv[2], *_deneme_postasi()))
            print("gönderildi, kimlik:", kimlik)
        except EpostaHatasi as h:
            print("GÖNDERİLEMEDİ:", h)
            sys.exit(1)
    else:
        print("kullanım: python -I eposta.py dene <alici>")
