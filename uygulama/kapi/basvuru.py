"""Beta başvurusu: form → e-posta doğrulaması → yönetici onayı → davet postası (Resend; eposta.py).

Uç noktalar:
  POST   /v1/basvuru                    {ad?, eposta, neden?, riza:true, web_sitesi:""(tuzak)} → doğrulama postası
  POST   /v1/basvuru/dogrula            {jeton} → başvuru "bekliyor" olur (yönetici görür)
  GET    /v1/yonetim/basvurular         (yönetici) liste + sayılar
  POST   /v1/yonetim/basvuru/{id}       (yönetici) {karar:"onayla"|"reddet", bildir?:bool} → onayda tek kullanımlık davet + posta
  DELETE /v1/yonetim/basvuru/{id}       (yönetici) kaydı siler

Gizlilik (gizlilik.html#basvuru): ad (isteğe bağlı), e-posta, "ne için kullanacaksın" notu ve rıza zamanı tutulur.
  Doğrulanmayan başvuru 48 saatte, karar verilen başvuru kararından 30 gün sonra KENDİLİĞİNDEN silinir.
  E-posta adresi kullanıcı hesabına bağlanmaz (hesaplar yine anonim kimlikle çalışır). Doğrulama jetonu yalnızca özetiyle saklanır.
  Aynı adresin var olup olmadığı dışarıya sızdırılmaz: form her zaman aynı cevabı verir.
"""
from __future__ import annotations

import hashlib
import html
import os
import re
import secrets
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Request

import eposta

SITE = os.environ.get("KAAN_SITE", "https://kaan.tiyatrotist.com.tr").rstrip("/")
HARFLER = "ABCDEFGHJKLMNPRSTUVYZ23456789"
DOGRULAMA_SURE = 48 * 3600
KARAR_SAKLAMA = 30 * 86400
YENIDEN_GONDER_ARA = 10 * 60
SAAT_DILIMI = ZoneInfo("Europe/Istanbul")
VARSAYILAN_KONTENJAN = 30          # beta'daki en çok kişi (etkin hesap + kullanılmamış başvuru daveti); panelden değişir
GUNLUK_POSTA_SINIRI = 80           # Resend ücretsiz: günde 100; 20'si yönetici işleri için pay
RIZA_SURUMU = "2026-10-16"
EPOSTA_DESENI = re.compile(r"^[^@\s<>\"',;]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}$")

SEMA = """
CREATE TABLE IF NOT EXISTS basvurular (
  id TEXT PRIMARY KEY, ad TEXT, eposta TEXT NOT NULL, neden TEXT, durum TEXT NOT NULL,
  dogrulama_ozet TEXT, olusturma INTEGER NOT NULL, son_gonderim INTEGER, dogrulama INTEGER, karar INTEGER,
  kod_ozet TEXT, riza_zamani INTEGER NOT NULL, riza_surumu TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS basvuru_eposta ON basvurular(eposta);
CREATE TABLE IF NOT EXISTS posta_sayaci (gun TEXT PRIMARY KEY, adet INTEGER NOT NULL DEFAULT 0);
"""

ozet = lambda m: hashlib.sha256(("basvuru:" + m).encode("utf-8")).hexdigest()  # noqa: E731


# ---------------------------------------------------------------- posta şablonları (düz metin + sade HTML)

def _html(baslik: str, paragraflar: list[str], dugme: tuple[str, str] | None = None, alt: str = "") -> str:
    """Marka şablonu: üstte taş harfli Kaan (firuze), altta bor "alfabe" + slogan. Görseller gömülü (eposta.gomulu_gorseller);
    görsel engelliyse alt metinleri okunur. Satır içi stil: e-posta istemcileri <style> ve web yazı tiplerini çoğunlukla yok sayar."""
    p = "".join(f'<p style="margin:0 0 14px;line-height:1.6;font-size:15px">{x}</p>' for x in paragraflar)
    d = (f'<p style="margin:24px 0"><a href="{html.escape(dugme[1])}" style="background:#0f766e;color:#ffffff;text-decoration:none;'
         f'padding:13px 22px;border-radius:12px;font-weight:600;font-size:15px;display:inline-block">{html.escape(dugme[0])}</a></p>') if dugme else ""
    a = f'<p style="color:#5f6e6c;font-size:13px;line-height:1.55;margin:18px 0 0">{alt}</p>' if alt else ""
    return ('<div style="background:#f3f5f4;padding:28px 12px">'
            '<div style="font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:540px;margin:0 auto;padding:28px 26px;'
            'background:#ffffff;border:1px solid #e1e6e5;border-radius:18px;color:#1d2b2a">'
            '<img src="cid:kaan-yazi" width="117" height="40" alt="Kaan" style="display:block;border:0;margin:0 0 22px;'
            'font-size:26px;font-weight:800;color:#0f766e">'
            f'<h1 style="font-size:20px;line-height:1.3;margin:0 0 14px">{html.escape(baslik)}</h1>{p}{d}{a}'
            '<p style="color:#5f6e6c;font-size:12px;line-height:1.55;border-top:1px solid #e3e8e7;padding-top:14px;margin:26px 0 0">'
            'Kaan, sıfırdan Türkçe eğitilen küçük bir yapay zekâ modelidir. Bu postaya cevap verirsen iletisim@example.com adresine ulaşır.</p>'
            '</div>'
            '<table role="presentation" cellpadding="0" cellspacing="0" style="margin:18px auto 0"><tr>'
            '<td style="vertical-align:middle;padding-right:10px"><img src="cid:alfabe-yazi" width="76" height="22" alt="alfabe" '
            'style="display:block;border:0;font-size:15px;font-weight:700;color:#7e8a92"></td>'
            '<td style="vertical-align:middle;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;font-size:13px;color:#7e8a92">'
            'Harfi harfine Türkçe.</td></tr></table></div>')


def posta_dogrulama(ad: str | None, baglanti: str) -> tuple[str, str, str]:
    selam = f"Merhaba {ad}," if ad else "Merhaba,"
    konu = "Kaan beta başvurunu doğrula"
    metin = (f"{selam}\n\nKaan beta başvurunu aldık. Başvurunun geçerli olması için e-posta adresini doğrula:\n\n{baglanti}\n\n"
             "Bağlantı 48 saat geçerlidir. Bu başvuruyu sen yapmadıysan bu postayı yok sayabilirsin; adresin 48 saat içinde silinir.\n\nKaan · alfabe — Harfi harfine Türkçe.")
    h = _html("Başvurunu doğrula", [html.escape(selam), "Kaan beta başvurunu aldık. Başvurunun geçerli olması için e-posta adresini doğrula."],
              ("Adresimi doğrula", baglanti),
              "Bağlantı 48 saat geçerlidir. Bu başvuruyu sen yapmadıysan bu postayı yok sayabilirsin; adresin 48 saat içinde silinir.")
    return konu, metin, h


def posta_davet(ad: str | None, kod: str) -> tuple[str, str, str]:
    selam = f"Merhaba {ad}," if ad else "Merhaba,"
    baglanti = f"{SITE}/?davet={kod}"
    konu = "Kaan'a davetin hazır"
    metin = (f"{selam}\n\nBeta başvurun kabul edildi. Kaan'la konuşmaya başlamak için bu bağlantıya tıkla:\n\n{baglanti}\n\n"
             f"Bağlantı çalışmazsa {SITE} adresinde şu davet kodunu yaz: {kod}\n(Bu kod hesabının anahtarıdır: aynı kodla 3 cihaza kadar giriş yapabilirsin. Sakla, kimseyle paylaşma.)\n\n"
             "Bilmen gerekenler: Kaan küçük ve yeni bir model; bazen yanılır, bazen konuyu kaçırır. Önemli bilgileri başka kaynaktan doğrula. "
             "Cevapların altındaki 👍/👎 ve Paylaş düğmeleri Kaan'ı geliştirmemize çok yardım eder.\n\nKaan · alfabe — Harfi harfine Türkçe.")
    h = _html("Davetin hazır", [html.escape(selam), "Beta başvurun kabul edildi. Kaan'la konuşmaya başlamak için aşağıdaki düğmeye tıkla."],
              ("Kaan'ı aç", baglanti),
              f"Bağlantı çalışmazsa {html.escape(SITE)} adresinde şu davet kodunu yaz: <b style=\"font-family:monospace;color:#1d2b2a\">{html.escape(kod)}</b> "
              "(bu kod hesabının anahtarıdır: aynı kodla 3 cihaza kadar giriş yapabilirsin; sakla, kimseyle paylaşma).<br><br>Kaan küçük ve yeni bir model; bazen yanılır. Önemli bilgileri başka kaynaktan doğrula. "
              "Cevapların altındaki 👍/👎 ve Paylaş düğmeleri Kaan'ı geliştirmemize çok yardım eder.")
    return konu, metin, h


def posta_ret(ad: str | None) -> tuple[str, str, str]:
    selam = f"Merhaba {ad}," if ad else "Merhaba,"
    konu = "Kaan beta başvurun hakkında"
    metin = (f"{selam}\n\nİlgin için teşekkürler. Kaan şu an tek bir ev sunucusunda çalıştığı için beta kontenjanı çok sınırlı ve "
             "başvurunu bu turda kabul edemedik. Kontenjan genişleyince yeniden başvurabilirsin.\n\nKaan · alfabe — Harfi harfine Türkçe.")
    h = _html("Başvurun hakkında", [html.escape(selam), "İlgin için teşekkürler. Kaan şu an tek bir ev sunucusunda çalıştığı için beta kontenjanı çok sınırlı "
              "ve başvurunu bu turda kabul edemedik. Kontenjan genişleyince yeniden başvurabilirsin."])
    return konu, metin, h


# ---------------------------------------------------------------- uç noktalar

def kur(app: FastAPI, *, vt, vt_kilidi, oturumdaki_kullanici, bugun, kod_ozeti, hata) -> None:
    vt.executescript(SEMA)

    def temizle() -> None:
        simdi = int(time.time())
        vt.execute("DELETE FROM basvurular WHERE durum='dogrulanmadi' AND olusturma<?", (simdi - DOGRULAMA_SURE,))
        vt.execute("DELETE FROM basvurular WHERE durum IN ('onaylandi','reddedildi') AND karar<?", (simdi - KARAR_SAKLAMA,))

    def posta_hakki_var() -> bool:
        r = vt.execute("SELECT adet FROM posta_sayaci WHERE gun=?", (bugun(),)).fetchone()
        return (r["adet"] if r else 0) < GUNLUK_POSTA_SINIRI

    def posta_say() -> None:
        vt.execute("INSERT INTO posta_sayaci VALUES (?, 1) ON CONFLICT(gun) DO UPDATE SET adet=adet+1", (bugun(),))

    def kontenjan() -> dict:
        """Beta doluluğu: etkin hesaplar + onaylanıp henüz kullanılmamış başvuru davetleri (yer ayrılmış sayılır)."""
        r = vt.execute("SELECT deger FROM ayarlar WHERE anahtar='beta_kontenjan'").fetchone()
        etkin = vt.execute("SELECT COUNT(*) FROM kullanicilar WHERE durum='etkin'").fetchone()[0]
        acik = vt.execute("SELECT COUNT(*) FROM basvurular b JOIN davetler d ON d.kod_ozet=b.kod_ozet "
                          "WHERE b.durum='onaylandi' AND d.kalan>0").fetchone()[0]
        gun_basi = int(datetime.now(SAAT_DILIMI).replace(hour=0, minute=0, second=0, microsecond=0).timestamp())
        bugun_onay = vt.execute("SELECT COUNT(*) FROM basvurular WHERE durum='onaylandi' AND karar>=?", (gun_basi,)).fetchone()[0]
        return {"sinir": int(r["deger"]) if r else VARSAYILAN_KONTENJAN, "etkin": etkin, "acik_davet": acik,
                "dolu": etkin + acik, "bugun_onay": bugun_onay}

    async def govde(istek: Request) -> dict:
        try:
            g = await istek.json()
            return g if isinstance(g, dict) else {}
        except ValueError:
            return {}

    TAMAM = {"tamam": True, "mesaj": "Başvurun alındı. E-postana bir doğrulama bağlantısı gönderdik; gelen kutunu (ve spam klasörünü) kontrol et."}

    def acik_kayit() -> bool:
        with vt_kilidi:
            r = vt.execute("SELECT deger FROM ayarlar WHERE anahtar='acik_kayit'").fetchone()
        return bool(r and r["deger"] == "1")

    @app.get("/v1/basvuru/durum")
    def basvuru_durum():
        """Herkese açık kayıt varsa başvuru sayfası "artık gerekmiyor" der (2026-11-13)."""
        return {"acik_kayit": acik_kayit()}

    @app.post("/v1/basvuru")
    async def basvur(istek: Request):
        if acik_kayit():
            return hata("basvuru_gerekmiyor", "Artık başvuru gerekmiyor: Kaan herkese açık. Hemen hesap oluşturabilirsin.", 409)
        g = await govde(istek)
        if str(g.get("web_sitesi") or "").strip():          # tuzak alan: insanlar görmez, botlar doldurur → sessizce "tamam"
            return TAMAM
        ad = re.sub(r"\s+", " ", str(g.get("ad") or "")).strip()[:40] or None
        adres = str(g.get("eposta") or "").strip().lower()
        neden = str(g.get("neden") or "").strip()[:400] or None
        if not EPOSTA_DESENI.match(adres) or len(adres) > 254:
            return hata("gecersiz_eposta", "Geçerli bir e-posta adresi yaz.", 422)
        if g.get("riza") is not True:
            return hata("riza_gerekli", "Devam etmek için aydınlatma metnini onaylaman gerekiyor.", 422)
        if not eposta.hazir_mi():
            return hata("bakimda", "Başvurular şu an kapalı. Biraz sonra tekrar dene.", 503)
        simdi = int(time.time())
        with vt_kilidi:
            temizle()
            var = vt.execute("SELECT * FROM basvurular WHERE eposta=? ORDER BY olusturma DESC LIMIT 1", (adres,)).fetchone()
            if var is not None and var["durum"] != "dogrulanmadi":
                return TAMAM                                  # zaten bekliyor / karar verilmiş: aynı cevap (adres sızdırılmaz)
            if var is not None and simdi - (var["son_gonderim"] or 0) < YENIDEN_GONDER_ARA:
                return TAMAM                                  # kısa sürede tekrar: yeni posta yok
            if not posta_hakki_var():
                return hata("cok_yogun", "Bugün çok başvuru geldi. Yarın tekrar dene.", 503)
            jeton = secrets.token_urlsafe(24)
            if var is None:
                bid = "b_" + secrets.token_hex(6)
                vt.execute("INSERT INTO basvurular (id, ad, eposta, neden, durum, dogrulama_ozet, olusturma, son_gonderim, riza_zamani, riza_surumu) "
                           "VALUES (?, ?, ?, ?, 'dogrulanmadi', ?, ?, ?, ?, ?)", (bid, ad, adres, neden, ozet(jeton), simdi, simdi, simdi, RIZA_SURUMU))
            else:
                bid = var["id"]
                vt.execute("UPDATE basvurular SET ad=?, neden=?, dogrulama_ozet=?, son_gonderim=?, riza_zamani=?, riza_surumu=? WHERE id=?",
                           (ad, neden, ozet(jeton), simdi, simdi, RIZA_SURUMU, bid))
            posta_say()
        try:
            await eposta.gonder(adres, *posta_dogrulama(ad, f"{SITE}/basvuru/?dogrula={jeton}"))
        except eposta.EpostaHatasi:
            with vt_kilidi:
                if var is None:
                    vt.execute("DELETE FROM basvurular WHERE id=?", (bid,))
            return hata("gonderilemedi", "Doğrulama postası gönderilemedi. Adresi kontrol edip biraz sonra tekrar dene.", 502)
        return TAMAM

    @app.post("/v1/basvuru/dogrula")
    async def dogrula(istek: Request):
        jeton = str((await govde(istek)).get("jeton") or "")
        if not (16 <= len(jeton) <= 100):
            return hata("gecersiz_baglanti", "Bağlantı geçersiz.", 422)
        with vt_kilidi:
            temizle()
            b = vt.execute("SELECT * FROM basvurular WHERE dogrulama_ozet=?", (ozet(jeton),)).fetchone()
            if b is None:
                return hata("gecersiz_baglanti", "Bu bağlantının süresi dolmuş ya da geçersiz. Yeniden başvurabilirsin.", 410)
            if b["durum"] == "dogrulanmadi":
                vt.execute("UPDATE basvurular SET durum='bekliyor', dogrulama=? WHERE id=?", (int(time.time()), b["id"]))
        return {"tamam": True, "durum": "bekliyor" if b["durum"] in ("dogrulanmadi", "bekliyor") else b["durum"]}

    # ------------------------------------------------------------ yönetici

    def yonetici(istek: Request):
        with vt_kilidi:
            k = oturumdaki_kullanici(istek)
        if k is None:
            return hata("giris_gerekli", "Devam etmek için giriş yap.", 401)
        if k["durum"] != "etkin" or k["rol"] != "yonetici":
            return hata("yetki_yok", "Bu sayfa yalnızca yöneticiler içindir.", 403)
        return None

    @app.get("/v1/yonetim/basvurular")
    def liste(istek: Request):
        if (red := yonetici(istek)):
            return red
        with vt_kilidi:
            temizle()
            satirlar = [dict(r) for r in vt.execute(
                "SELECT b.id, b.ad, b.eposta, b.neden, b.durum, b.olusturma, b.dogrulama, b.karar, "
                "CASE WHEN b.kod_ozet IS NULL THEN NULL WHEN d.kod_ozet IS NULL THEN 1 ELSE (d.kalan<=0) END AS davet_kullanildi "
                "FROM basvurular b LEFT JOIN davetler d ON d.kod_ozet=b.kod_ozet "
                "ORDER BY CASE b.durum WHEN 'bekliyor' THEN 0 WHEN 'dogrulanmadi' THEN 1 ELSE 2 END, b.olusturma DESC")]
            r = vt.execute("SELECT adet FROM posta_sayaci WHERE gun=?", (bugun(),)).fetchone()
            kont = kontenjan()
        sayilar = {d: sum(1 for s in satirlar if s["durum"] == d) for d in ("bekliyor", "dogrulanmadi", "onaylandi", "reddedildi")}
        return {"basvurular": satirlar, "sayilar": sayilar, "kontenjan": kont, "posta_bugun": r["adet"] if r else 0,
                "posta_siniri": GUNLUK_POSTA_SINIRI, "posta_hazir": eposta.hazir_mi()}

    @app.post("/v1/yonetim/basvuru/{bid}")
    async def karar(bid: str, istek: Request):
        if (red := yonetici(istek)):
            return red
        g = await govde(istek)
        secim = g.get("karar")
        if secim not in ("onayla", "reddet"):
            return hata("gecersiz_istek", "Karar 'onayla' ya da 'reddet' olmalı.", 422)
        with vt_kilidi:
            b = vt.execute("SELECT * FROM basvurular WHERE id=?", (bid,)).fetchone()
            if b is None:
                return hata("bulunamadi", "Başvuru bulunamadı.", 404)
            if b["durum"] not in ("bekliyor", "reddedildi") or (secim == "reddet" and b["durum"] != "bekliyor"):
                return hata("gecersiz_durum", "Bu başvuru için bu karar verilemez.", 409)
            if secim == "onayla" and (k := kontenjan())["dolu"] >= k["sinir"]:
                return hata("kontenjan_dolu", f"Beta kontenjanı dolu ({k['dolu']}/{k['sinir']}). Kontenjanı artırıp tekrar dene.", 409)
            bildir = secim == "onayla" or g.get("bildir") is True
            if bildir and not posta_hakki_var():
                return hata("cok_yogun", "Bugünkü posta sınırına ulaşıldı; yarın tekrar dene.", 503)
            kod = None
            if secim == "onayla":
                kod = "KAAN-" + "".join(secrets.choice(HARFLER) for _ in range(4)) + "-" + "".join(secrets.choice(HARFLER) for _ in range(4))
                vt.execute("INSERT INTO davetler (kod_ozet, notu, kalan, token_gunluk, olusturma, rol) VALUES (?, ?, 1, NULL, ?, NULL)",
                           (kod_ozeti(kod), (b["ad"] or "başvuru")[:60], int(time.time())))
            if bildir:
                posta_say()
        try:
            if kod:
                await eposta.gonder(b["eposta"], *posta_davet(b["ad"], kod))
            elif bildir:
                await eposta.gonder(b["eposta"], *posta_ret(b["ad"]))
        except eposta.EpostaHatasi:
            if kod:
                with vt_kilidi:
                    vt.execute("DELETE FROM davetler WHERE kod_ozet=?", (kod_ozeti(kod),))
            return hata("gonderilemedi", "Posta gönderilemedi; karar kaydedilmedi. Biraz sonra tekrar dene.", 502)
        with vt_kilidi:
            vt.execute("UPDATE basvurular SET durum=?, karar=?, kod_ozet=? WHERE id=?",
                       ("onaylandi" if kod else "reddedildi", int(time.time()), kod_ozeti(kod) if kod else None, bid))
        return {"tamam": True, "durum": "onaylandi" if kod else "reddedildi", "bildirildi": bildir}

    @app.post("/v1/yonetim/basvuru-kontenjan")
    async def kontenjan_ayarla(istek: Request):
        if (red := yonetici(istek)):
            return red
        n = (await govde(istek)).get("kontenjan")
        if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= 10_000:
            return hata("gecersiz_istek", "Kontenjan 1–10.000 kişi olmalı.", 422)
        with vt_kilidi:
            vt.execute("INSERT INTO ayarlar VALUES ('beta_kontenjan', ?) ON CONFLICT(anahtar) DO UPDATE SET deger=excluded.deger", (str(n),))
            return {"kontenjan": kontenjan()}

    @app.delete("/v1/yonetim/basvuru/{bid}")
    def sil(bid: str, istek: Request):
        if (red := yonetici(istek)):
            return red
        with vt_kilidi:
            n = vt.execute("DELETE FROM basvurular WHERE id=?", (bid,)).rowcount
        return {"silindi": bool(n)}
