"""Telegram bildirimi (isteğe bağlı).

/srv/secrets/kaan/.env içinde TELEGRAM_TOKEN varsa mesaj gönderir; yoksa sessizce hiçbir şey yapmaz.
Chat kimliği TELEGRAM_CHAT_ID yoksa bota yazılmış son mesajdan bulunur ve .env'ye kaydedilir.
Eğitimi ASLA bozmaz: ağ hatası olursa yalnızca yutulur.

Gönderilen içerik: adım, kayıp, örnek cümle, hata özeti. Kişisel/gizli veri yok.
"""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

ENV = Path(os.environ.get("KAAN_ENV", "/srv/secrets/kaan/.env"))


def _env_oku() -> dict[str, str]:
    degerler: dict[str, str] = {}
    if ENV.exists():
        for satir in ENV.read_text(encoding="utf-8").splitlines():
            satir = satir.strip()
            if satir and not satir.startswith("#") and "=" in satir:
                k, v = satir.split("=", 1)
                degerler[k.strip()] = v.strip().strip("'\"")
    return degerler


def _api(token: str, metot: str, **parametreler):
    url = f"https://api.telegram.org/bot{token}/{metot}"
    veri = urllib.parse.urlencode(parametreler).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=veri), timeout=15) as yanit:
        return json.loads(yanit.read())


def sohbet_kimligi_bul() -> str | None:
    """Bota yazılmış son mesajdan chat id'yi bulup .env'ye yazar."""
    d = _env_oku()
    if d.get("TELEGRAM_CHAT_ID"):
        return d["TELEGRAM_CHAT_ID"]
    if not d.get("TELEGRAM_TOKEN"):
        return None
    sonuc = _api(d["TELEGRAM_TOKEN"], "getUpdates")["result"]
    for guncelleme in reversed(sonuc):
        mesaj = guncelleme.get("message") or {}
        if "chat" in mesaj:
            kimlik = str(mesaj["chat"]["id"])
            with open(ENV, "a", encoding="utf-8") as f:
                f.write(f"\nTELEGRAM_CHAT_ID={kimlik}\n")
            return kimlik
    return None


def bildir(mesaj: str) -> bool:
    """Mesaj gönderir; başarılıysa True. Hiçbir koşulda istisna fırlatmaz."""
    try:
        d = _env_oku()
        if not d.get("TELEGRAM_TOKEN"):
            return False
        kimlik = sohbet_kimligi_bul()
        if not kimlik:
            return False
        _api(d["TELEGRAM_TOKEN"], "sendMessage", chat_id=kimlik, text=mesaj[:3900])
        return True
    except Exception:
        return False


if __name__ == "__main__":
    import sys

    print("gönderildi" if bildir(" ".join(sys.argv[1:]) or "Kaan bildirim testi") else "gönderilemedi (token/chat yok?)")
