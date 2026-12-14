"""Kaan Telegram botu, 1. aşama: yalnız sahibine, salt okuma komutları + kendiliğinden uyarı.

Uzun yoklama (getUpdates); port açmaz, webhook yok. Sunucuda hiçbir şeyi değiştiren komut yok.
Yalnız özel sohbetteki ve TELEGRAM_CHAT_ID'ye eşit kimlik işlenir; ötekilere cevap verilmez.
Kabuk yok: subprocess hep liste argümanla, servis adı kaan-* birim dosyalarıyla sınırlı.
"""

from __future__ import annotations

import datetime as dt
import ipaddress
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

APP = Path(os.environ.get("KAAN_APP", "/srv/apps/kaan"))
for _y in (APP / "source", APP / "source/bulut", APP / "source/hatlar"):
    sys.path.insert(0, str(_y))
from cekirdek.bildirim import _env_oku  # noqa: E402

DURUM = APP / "runtime/telegram/durum.json"
BIRIMLER = Path(os.environ.get("KAAN_BIRIMLER", str(Path.home() / ".config/systemd/user")))
GIZLI = Path("/srv/secrets/kaan")
KAPI_VT = APP / "runtime/beta/kapi.sqlite3"
ABONELIK_VT = APP / "runtime/premium/abonelik.sqlite3"
ISTANBUL = ZoneInfo("Europe/Istanbul")
SUREKLI = ["kaan-api", "kaan-api-arti", "kaan-api-kaanq", "kaan-llama-kaanq", "kaan-kapi", "kaan-arayuz", "kaan-cloudflared"]
TEK_SEFERLIK = ["kaan-bekci", "kaan-dinlenme", "kaan-yedek", "kaan-egitim"]
BITTI = {"COMPLETE": "bitti", "ERROR": "hata", "CANCEL": "iptal"}
YARDIM = ("Komutlar:\n/durum - servisler, sıcaklık, yük, bellek, disk\n/isler - Kaggle işleri ve kota\n"
          "/servis <ad> - bir kaan-* servisinin özeti ve son hata satırları\n/gunluk - geliştirme günlüğünün son 5 başlığı\n/kullanici - haftalık kullanıcı sayıları (Pazartesi 09:00'da kendiliğinden gelir)\n/yardim - bu liste")


def oku_durum() -> dict:
    try:
        return json.loads(DURUM.read_text())
    except (OSError, ValueError):
        return {}


def yaz_durum(d: dict) -> None:
    DURUM.parent.mkdir(parents=True, exist_ok=True)
    gecici = DURUM.with_suffix(".tmp")
    gecici.write_text(json.dumps(d))
    gecici.replace(DURUM)


# ---------- Telegram ----------
def api(token: str, metot: str, zaman: int = 15, **p):
    url = f"https://api.telegram.org/bot{token}/{metot}"
    with urllib.request.urlopen(urllib.request.Request(url, data=urllib.parse.urlencode(p).encode()), timeout=zaman) as y:
        return json.loads(y.read())


def gonder(env: dict, metin: str) -> bool:
    try:
        api(env["TELEGRAM_TOKEN"], "sendMessage", chat_id=env["TELEGRAM_CHAT_ID"], text=metin[:3900])
        return True
    except Exception:
        return False  # Telegram'a ulaşılamazsa sessizce yut


# ---------- maskeleme ----------
_IPV4 = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
_IPV6 = re.compile(r"[0-9a-fA-F:]*:[0-9a-fA-F:]*:[0-9a-fA-F:.]*")
_EPOSTA = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_UZUN = re.compile(r"(?=[A-Za-z0-9+/_=-]*\d)(?=[A-Za-z0-9+/_=-]*[A-Za-z])[A-Za-z0-9+/_=-]{20,}")
_GIZLI = re.compile(r"(?i)((?:token|key|anahtar|secret|password)\s*[=:]\s*)\S+")


def _ipv6(m: re.Match) -> str:
    try:
        ipaddress.IPv6Address(m.group(0))
        return "[IP]"
    except ValueError:
        return m.group(0)


def maskele(s: str) -> str:
    s = _GIZLI.sub(r"\1[GİZLİ]", s)
    s = _EPOSTA.sub("[eposta]", s)
    s = _IPV6.sub(_ipv6, s)
    s = _IPV4.sub("[IP]", s)
    return _UZUN.sub("[gizli]", s)


# ---------- sistem okuma ----------
def calistir(arg: list[str], zaman: int = 20) -> str:
    try:
        r = subprocess.run(arg, capture_output=True, text=True, timeout=zaman)
        return r.stdout
    except Exception:
        return ""


def ozellikler(ad: str, *alanlar: str) -> dict:
    cikti = calistir(["systemctl", "--user", "show", f"{ad}.service", *[f"-p{a}" for a in alanlar]])
    return dict(s.split("=", 1) for s in cikti.splitlines() if "=" in s)


def aktif(ad: str) -> bool:
    return ozellikler(ad, "ActiveState").get("ActiveState") == "active"


def sicaklik() -> float | None:
    try:
        import dinlenme
        return dinlenme.islemci_sicakligi()
    except Exception:
        return None


def bellek() -> str:
    try:
        m = {s.split(":")[0]: int(s.split()[1]) for s in Path("/proc/meminfo").read_text().splitlines()}
        return f"{(m['MemTotal'] - m['MemAvailable']) / 1048576:.1f}/{m['MemTotal'] / 1048576:.1f} GB"
    except Exception:
        return "okunamadı"


def disk_yuzde(yol: str) -> float | None:
    try:
        u = shutil.disk_usage(yol)
        return 100 * u.used / u.total
    except OSError:
        return None


def gun_sure(sn: float) -> str:
    g, k = divmod(int(sn), 86400)
    return f"{g} gün {k // 3600} sa" if g else f"{k // 3600} sa {k % 3600 // 60} dk"


def durum_metni() -> str:
    sat = ["Servisler:"] + [f"{'✓' if aktif(a) else '✗'} {a}" for a in SUREKLI]
    s = sicaklik()
    sat.append(f"Sıcaklık: {f'{s:.0f}°C' if s is not None else 'okunamadı'}")
    try:
        sat.append("Yük: " + " ".join(f"{x:.2f}" for x in os.getloadavg()))
    except OSError:
        pass
    sat.append(f"Bellek: {bellek()}")
    for yol in ("/", "/srv"):
        d = disk_yuzde(yol)
        sat.append(f"Disk {yol}: {f'%{d:.0f}' if d is not None else 'okunamadı'}")
    try:
        sat.append("Açık kalma: " + gun_sure(float(Path("/proc/uptime").read_text().split()[0])))
    except (OSError, ValueError):
        pass
    return "\n".join(sat + ["", kullanici_metni()])


# ---------- kullanıcı sayıları (salt okuma, yalnız sayı) ----------
def _salt_okur(yol: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{yol}?mode=ro", uri=True)


def kullanici_sayilari(simdi: dt.datetime | None = None) -> dict:
    """Yönetici olmayan hesaplar; hafta = son 7 takvim günü (bugün dahil), önceki = ondan önceki 7 gün."""
    simdi = simdi or dt.datetime.now(ISTANBUL)
    an, bugun = simdi.timestamp(), simdi.date()
    gun = lambda n: str(bugun - dt.timedelta(days=n))  # noqa: E731
    with _salt_okur(KAPI_VT) as vt:
        hesap = dict(vt.execute("SELECT id, olusturma FROM kullanicilar WHERE rol != 'yonetici'").fetchall())
        satir = vt.execute("SELECT kullanici_id, gun, mesaj FROM kullanim WHERE gun >= ? AND mesaj > 0", (gun(13),)).fetchall()
    satir = [r for r in satir if r[0] in hesap]
    bu = {k for k, g, _ in satir if g >= gun(6)}
    onceki = {k for k, g, _ in satir if g < gun(6)}
    try:
        with _salt_okur(ABONELIK_VT) as ab:
            bitis = ab.execute("SELECT kullanici_id, bitis FROM abonelikler WHERE saglayici='play' AND durum IN ('aktif','odeme_sorunu','iptal')").fetchall()
        ucretli = len({k for k, b in bitis if k in hesap and dt.datetime.fromisoformat(b).timestamp() > an})
    except (sqlite3.Error, ValueError):
        ucretli = 0
    return {"toplam": len(hesap), "ucretli": ucretli,
            "yeni": sum(an - 7 * 86400 < o <= an for o in hesap.values()),
            "yeni_onceki": sum(an - 14 * 86400 < o <= an - 7 * 86400 for o in hesap.values()),
            "aktif": len(bu), "aktif_onceki": len(onceki), "donen": sum(hesap[k] <= an - 7 * 86400 for k in bu),
            "mesaj": sum(m for _, g, m in satir if g >= gun(6))}


def kullanici_metni(simdi: dt.datetime | None = None) -> str:
    try:
        s = kullanici_sayilari(simdi)
    except (sqlite3.Error, OSError):
        return "Kullanıcı sayıları okunamadı."
    return (f"Kullanıcılar (son 7 gün):\nKayıtlı: {s['toplam']} (ücretli {s['ucretli']}), yeni: {s['yeni']} (önceki hafta {s['yeni_onceki']})\n"
            f"Haftalık aktif: {s['aktif']} (önceki hafta {s['aktif_onceki']}), geri dönen: {s['donen']}\nMesaj: {s['mesaj']}")


def haftalik_rapor(env: dict, d: dict, simdi: dt.datetime | None = None) -> None:
    """Pazartesi 09:00'dan sonra, ISO haftası başına bir kez."""
    simdi = simdi or dt.datetime.now(ISTANBUL)
    hafta = "%d-W%02d" % simdi.isocalendar()[:2]
    if simdi.weekday() == 0 and simdi.hour >= 9 and d.get("haftalik") != hafta:
        if gonder(env, kullanici_metni(simdi)):  # ulaşamazsa bir sonraki turda yeniden dener
            d["haftalik"] = hafta


# ---------- Kaggle ----------
def hesaplar() -> dict[str, int]:
    """kullanıcı adı -> hesap no (anahtarlara dokunmaz; yalnız KAGGLE_USERNAME satırı okunur)."""
    h = {"buradere": 1}
    for no in (2, 3, 4):
        try:
            for s in (GIZLI / f".env.kaggle{no}").read_text().splitlines():
                if s.startswith("KAGGLE_USERNAME="):
                    h[s.split("=", 1)[1].strip().strip("'\"")] = no
        except OSError:
            pass
    return h


def kaggle_durum(is_id: str, hesap: int) -> str:
    try:
        r = subprocess.run(["/srv/apps/kaan/source/bulut/kaggle.sh", "kernels", "status", is_id], capture_output=True, text=True,
                           timeout=60, env={**os.environ, "KAAN_KAGGLE_HESAP": str(hesap)})
        cikti = r.stdout + r.stderr
    except Exception:
        return "BILINMIYOR"
    return next((a for a in ("COMPLETE", "ERROR", "CANCEL", "RUNNING", "QUEUED") if a in cikti), "BILINMIYOR")


def son_isler(gun: int = 3) -> list[tuple[str, int]]:
    """Son `gun` günde değişmiş tmp/kaggle_is_* işleri: (kernel kimliği, hesap no)."""
    h, bulunan = hesaplar(), []
    for k in sorted((APP / "tmp").glob("kaggle_is_*")):
        meta = k / "kernel-metadata.json"
        try:
            if time.time() - meta.stat().st_mtime > gun * 86400:
                continue
            kimlik = json.loads(meta.read_text())["id"]
        except (OSError, ValueError, KeyError):
            continue
        bulunan.append((kimlik, h.get(kimlik.split("/")[0], 1)))
    return bulunan


def isler_metni() -> str:
    sat = []
    for kimlik, hesap in son_isler():
        d = kaggle_durum(kimlik, hesap)
        sat.append(f"{'…' if d in ('RUNNING', 'QUEUED') else '✓' if d == 'COMPLETE' else '!' if d in BITTI else '?'} "
                   f"{kimlik} (h{hesap}): {'sürüyor' if d in ('RUNNING', 'QUEUED') else BITTI.get(d, 'okunamadı')}")
    sat = sat or ["Son 3 günde iş yok."]
    try:
        import yonetici
        for no in (3, 4):
            try:
                yonetici.K.hesap_sec(no)
                kalan, yenile = yonetici.gpu_kota()
                sat.append(f"Hesap {no} GPU kotası: {kalan:.1f} sa" + (f", yenilenme {yenile:%d.%m}" if yenile else ""))
            except (Exception, SystemExit):
                sat.append(f"Hesap {no} kotası okunamadı")
    except Exception:
        sat.append("Kota okunamadı")
    return "\n".join(sat)


# ---------- komutlar ----------
def servis_metni(arg: str) -> str:
    ad = arg.strip().removesuffix(".service")
    izinli = {p.stem for p in BIRIMLER.glob("kaan-*.service")}
    if not re.fullmatch(r"kaan-[a-z0-9-]+", ad) or ad not in izinli:
        return "Yalnız kaan-* servisleri: /servis kaan-api"
    o = ozellikler(ad, "ActiveState", "SubState", "ActiveEnterTimestamp", "NRestarts", "MemoryCurrent", "Result")
    mem = o.get("MemoryCurrent", "")
    bel = f"{int(mem) / 1048576:.0f} MB" if mem.isdigit() else "-"
    sat = [f"{ad}: {o.get('ActiveState', '?')} ({o.get('SubState', '?')}), sonuç {o.get('Result', '?')}",
           f"Başlangıç: {o.get('ActiveEnterTimestamp') or '-'}", f"Yeniden başlama: {o.get('NRestarts', '?')}, bellek: {bel}"]
    gunluk = calistir(["journalctl", "--user", "-u", f"{ad}.service", "-n", "50", "--no-pager", "-o", "cat"])
    hata = [maskele(s)[:300] for s in gunluk.splitlines() if re.search(r"(?i)error|hata|warn|traceback|exception|failed", s)]
    return "\n".join(sat + (["Son hata/uyarılar:"] + hata[-10:] if hata else ["Günlükte hata/uyarı satırı yok."]))


def gunluk_metni() -> str:
    try:
        t = (APP / "products/GELISTIRME_GUNLUGU.md").read_text(encoding="utf-8")
    except OSError:
        return "Günlük okunamadı."
    return "\n".join(re.findall(r"^\*\*\d+\..*$", t, re.M)[-5:]) or "Günlükte madde yok."


def cevapla(metin: str) -> str:
    komut, _, arg = metin.strip().partition(" ")
    komut = komut.split("@")[0].lower()
    if komut in ("/yardim", "/start"):
        return YARDIM
    if komut == "/durum":
        return durum_metni()
    if komut == "/isler":
        return isler_metni()
    if komut == "/servis":
        return servis_metni(arg)
    if komut == "/kullanici":
        return kullanici_metni()
    if komut == "/gunluk":
        return gunluk_metni()
    return "Bilinmiyor, /yardim"


def guncelleme_isle(env: dict, g: dict, d: dict) -> None:
    m = g.get("message")
    if not m:                      # düzenleme, engelleme vb. mesaj olmayan güncellemeler: yok say (yabancı sayma)
        return
    sohbet = m.get("chat") or {}
    if sohbet.get("type") != "private" or str(sohbet.get("id")) != env["TELEGRAM_CHAT_ID"]:
        d["yabanci"] = {**d.get("yabanci", {}), "sayi": d.get("yabanci", {}).get("sayi", 0) + 1}
        return
    if isinstance(m.get("text"), str):
        gonder(env, cevapla(m["text"]))


# ---------- kendiliğinden uyarılar ----------
def degisim(d: dict, anahtar: str, ad: str, kotu: bool) -> bool | None:
    """Durum değiştiyse yeni kötü-değeri döndürür (ilk görüşte yalnız kaydeder: None)."""
    k = d.setdefault(anahtar, {})
    onceki = k.get(ad)
    k[ad] = kotu
    return kotu if onceki is not None and onceki != kotu else None


def uyarilar(d: dict, kaggle_de: bool) -> list[str]:
    m = []
    for a in SUREKLI:
        c = degisim(d, "servis", a, not aktif(a))
        if c is not None:
            m.append(f"! {a} durdu" if c else f"✓ {a} düzeldi")
    for a in TEK_SEFERLIK:
        if degisim(d, "tek", a, ozellikler(a, "Result").get("Result") == "failed"):
            m.append(f"! {a} başarısız oldu")
    try:
        boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        if d.get("boot") and d["boot"] != boot:
            m.append(f"! Sunucu yeniden başladı, {dt.datetime.now():%H:%M}")
        d["boot"] = boot
    except OSError:
        pass
    s = sicaklik()
    if s is not None:
        esik = d.get("sicak", {}).get("islemci", False)
        c = degisim(d, "sicak", "islemci", s >= 80 or (esik and s >= 75))
        if c is not None:
            m.append(f"! Sıcaklık {s:.0f}°C" if c else f"✓ Sıcaklık düzeldi ({s:.0f}°C)")
    for yol in ("/", "/srv"):
        y = disk_yuzde(yol)
        if y is not None:
            c = degisim(d, "disk", yol, y >= 90 or (d.get("disk", {}).get(yol, False) and y >= 85))
            if c is not None:
                m.append(f"! Disk {yol} %{y:.0f}" if c else f"✓ Disk {yol} düzeldi (%{y:.0f})")
    if kaggle_de:
        k = d.setdefault("kaggle", {})
        for kimlik, hesap in son_isler():
            onceki = k.get(kimlik)
            if onceki in BITTI.values():
                continue
            yeni = kaggle_durum(kimlik, hesap)
            if yeni == "BILINMIYOR":
                continue
            ad = BITTI.get(yeni, "sürüyor")
            k[kimlik] = ad
            if onceki == "sürüyor" and ad != "sürüyor":
                m.append(f"{'✓' if yeni == 'COMPLETE' else '!'} Kaggle işi {kimlik}: {ad}")
    return m


def yabanci_uyari(env: dict, d: dict) -> None:
    y = d.get("yabanci", {})
    bugun = f"{dt.date.today()}"
    if y.get("sayi") and y.get("gun") != bugun:
        gonder(env, f"! Tanımadığım biri bota yazdı ({y['sayi']} mesaj). Cevap verilmedi.")
        d["yabanci"] = {"sayi": 0, "gun": bugun}


def main() -> None:
    env = _env_oku()
    if not env.get("TELEGRAM_TOKEN") or not env.get("TELEGRAM_CHAT_ID"):
        sys.exit("TELEGRAM_TOKEN ve TELEGRAM_CHAT_ID .env içinde olmalı; bot çalışmayı reddetti.")
    d = oku_durum()
    son, son_kaggle = 0.0, 0.0
    if not d.get("acildi"):
        gonder(env, "Kaan botu açıldı, /yardim")
        d["acildi"] = True
        yaz_durum(d)
    while True:
        try:
            for g in api(env["TELEGRAM_TOKEN"], "getUpdates", 60, timeout=50, offset=d.get("offset", 0)).get("result", []):
                d["offset"] = g["update_id"] + 1
                try:
                    guncelleme_isle(env, g, d)
                except Exception as e:
                    print("güncelleme hatası:", type(e).__name__, flush=True)
                yaz_durum(d)
        except Exception as e:
            print("yoklama hatası:", type(e).__name__, flush=True)
            time.sleep(5)
        if time.time() - son >= 60:
            kg = time.time() - son_kaggle >= 600
            try:
                for t in uyarilar(d, kg):
                    gonder(env, t)
                yabanci_uyari(env, d)
                haftalik_rapor(env, d)
            except Exception as e:
                print("uyarı hatası:", type(e).__name__, flush=True)
            son, son_kaggle = time.time(), (time.time() if kg else son_kaggle)
            yaz_durum(d)


if __name__ == "__main__":
    main()
