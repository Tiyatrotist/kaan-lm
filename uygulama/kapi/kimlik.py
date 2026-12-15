"""Hesapla giriş (çıkış hazırlığı, 2026-11-12): e-posta/şifre ve Google; kimlik Firebase Authentication'da (proje <FIREBASE_PROJE>).

Tarayıcı Firebase'le ya da Google API'leriyle KONUŞMAZ (ARAYUZ_KURALLARI §6 "harici ağ yok" korunur):
  - e-posta + şifre bu kapıya gelir, kapı Firebase REST'e (identitytoolkit) iletir; şifre saklanmaz, günlüğe yazılmaz;
  - Google'da tarayıcı yalnız accounts.google.com giriş sayfasına yönlenir (tam sayfa), dönen id_token kapıya gelir,
    kapı Firebase signInWithIdp ile doğrulatır (imza ve alıcı denetimi Firebase'de).
Firebase'den dönen localId (uid) hesabın anahtarıdır. Firebase'de yalnız e-posta + uid durur; kota, izin, yaş, paylaşımlar
burada (kapi.sqlite3). Bu kapıda e-posta adresi TUTULMAZ (yalnız giriş türü: "eposta" | "google").

Uç noktalar (nginx /v1/oturum/ hız sınırı altında):
  POST /v1/oturum/eposta             {eposta, parola, yeni?:bool} → yeni: Firebase hesabı + doğrulama postası {dogrulama:true};
                                     giriş: doğrulanmış e-postayla oturum çerezi
  POST /v1/oturum/eposta/dogrulama   {eposta, parola} → doğrulama postasını yeniden gönderir
  POST /v1/oturum/eposta/onayla      {jeton} → postadaki bağlantı (site /#dogrula=JETON) e-postayı doğrulanmış sayar
Doğrulama postası KENDİ adresimizden gider (eposta.py, Resend; alfabe@example.com), Firebase'in şablonundan değil
(Firebase bu projede şablon değişikliğine izin vermiyor). Doğrulandı bilgisi tablo `eposta_dogrulama`da (uid, jeton özeti,
süre); e-posta adresi yine TUTULMAZ. Günlük posta sınırı başvurularla ortak (`posta_sayaci`, basvuru.GUNLUK_POSTA_SINIRI).
Şifre sıfırlama da KENDİ postamızdan: yönetici hizmet hesabıyla (anahtar /srv/secrets/kaan/firebase-yonetici.{json,pem},
openssl ile RS256 imza → OAuth erişim jetonu) Firebase'den sıfırlama kodu alınır (returnOobLink), bağlantı {SITE}/#sifre=KOD
olarak bizden gider; site yeni şifreyi sorar → POST /v1/oturum/sifre/yeni {kod, parola} → accounts:resetPassword.
Anahtar yoksa / posta sınırı doluysa / gönderim olmazsa eskisi gibi Firebase'in kendi postasına düşer (kimse kilitli kalmaz).
  POST /v1/oturum/sifre              {eposta} → şifre sıfırlama postası (adres var/yok, cevap hep aynı)
  POST /v1/oturum/google             {id_token} → oturum çerezi
  POST /v1/oturum/sil                 hesabı KALICI siler; kimlik yeniden kanıtlanır: e-posta hesabı {eposta, parola}, Google hesabı
                                     {id_token} (yeni Google girişi), yalnız davetli hesap {onay:true}. Önce Firebase hesabı silinir
                                     (olmazsa hiçbir şey silinmez), sonra kapıdaki satır (oturum/kullanım/rıza geçmişi CASCADE) ve
                                     paylaşımlar; çerez temizlenir. Yönetici hesabı buradan silinemez.
Hesap eşleme: firebase_uid'li hesap varsa o; yoksa tarayıcıda oturum açıksa (davetle girmiş beta kullanıcısı) o hesaba BAĞLANIR;
  yoksa ayar 'acik_kayit' == '1' ise yeni hesap (günlük sınır 'yeni_hesap_gunluk'), değilse 403 kayit_kapali.
"""
from __future__ import annotations

import json
import os
import secrets
import time
from urllib.parse import parse_qs, quote, urlparse
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import aiohttp
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

import eposta as posta
from basvuru import EPOSTA_DESENI, GUNLUK_POSTA_SINIRI, _html
from geri_bildirim import kullanicinin_kayitlarini_sil

AYAR_YOLU = Path(os.environ.get("KAAN_FIREBASE_AYAR", "<kok>/products/arayuz/yapilandirma/firebase-web.json"))
SITE = os.environ.get("KAAN_SITE", "https://kaan.tiyatrotist.com.tr").rstrip("/")
FIREBASE = "https://identitytoolkit.googleapis.com/v1/"
SAAT_DILIMI = ZoneInfo("Europe/Istanbul")
YENI_HESAP_GUNLUK = 300            # açık kayıtta günde en çok yeni hesap (tek sunucu); ayar 'yeni_hesap_gunluk' ile değişir
EN_KISA_SIFRE = 8
DOGRULAMA_SURE = 48 * 3600

# Firebase hata kodu → (bizim kod, Türkçe ileti, HTTP durumu). 401 kullanılmaz: arayüzde "giriş gerekli" ekranını tetikler.
HATALAR = {
    "EMAIL_EXISTS": ("eposta_kayitli", "Bu e-postayla zaten bir hesap var. Giriş yap.", 409),
    "INVALID_LOGIN_CREDENTIALS": ("giris_hatali", "E-posta ya da şifre yanlış.", 403),
    "INVALID_PASSWORD": ("giris_hatali", "E-posta ya da şifre yanlış.", 403),
    "EMAIL_NOT_FOUND": ("giris_hatali", "E-posta ya da şifre yanlış.", 403),
    "USER_DISABLED": ("hesap_askida", "Hesabın askıya alındı. İletişim: iletisim@example.com", 403),
    "TOO_MANY_ATTEMPTS_TRY_LATER": ("cok_deneme", "Çok fazla deneme oldu. Biraz sonra yeniden dene.", 429),
    "WEAK_PASSWORD": ("zayif_sifre", f"Şifre en az {EN_KISA_SIFRE} karakter olmalı.", 422),
    "INVALID_EMAIL": ("gecersiz_eposta", "E-posta adresi geçersiz.", 422),
    "INVALID_IDP_RESPONSE": ("google_gecersiz", "Google girişi doğrulanamadı. Yeniden dene.", 403),
    "OPERATION_NOT_ALLOWED": ("giris_kapali", "Bu giriş yolu şu an kapalı.", 403),
}


class FirebaseHatasi(Exception):
    def __init__(self, kod: str):
        super().__init__(kod)
        self.kod = kod.split(" ")[0].split(":")[0].strip()   # "WEAK_PASSWORD : Password should be…" → WEAK_PASSWORD


def _ayar() -> dict:
    return json.loads(AYAR_YOLU.read_text("utf-8"))


async def firebase(yol: str, govde: dict, yetki: str | None = None) -> dict:
    """Firebase Auth REST çağrısı. Referer: API anahtarı alan adına kısıtlı (yalnız siteden gelen çağrı geçer).
    yetki: yönetici OAuth erişim jetonu (returnOobLink gibi yönetici işleri); verilirse API anahtarı kullanılmaz."""
    adres, baslik = f"{FIREBASE}{yol}?key={_ayar()['apiKey']}", {"Referer": SITE + "/"}
    if yetki:
        adres, baslik = f"{FIREBASE}{yol}", {"Authorization": f"Bearer {yetki}"}
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as s:
            async with s.post(adres, json=govde, headers=baslik) as y:
                d = await y.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError, ValueError) as h:
        raise FirebaseHatasi("BAGLANTI") from h
    if not isinstance(d, dict) or "error" in d:
        raise FirebaseHatasi(str((d or {}).get("error", {}).get("message", "BILINMEYEN")))
    return d


YONETICI_JSON = Path(os.environ.get("KAAN_FIREBASE_YONETICI", "/srv/secrets/kaan/firebase-yonetici.json"))
_yonetici = {"jeton": None, "bitis": 0}


async def yonetici_jetonu() -> str | None:
    """Hizmet hesabı → OAuth erişim jetonu (55 dk önbellek). Anahtar yoksa ya da alınamazsa None (çağıran eski yola düşer).
    İmza openssl ile (ek Python paketi yok); özel anahtar yanındaki .pem dosyasında (600)."""
    import base64
    import asyncio
    if _yonetici["jeton"] and _yonetici["bitis"] > time.time() + 60:
        return _yonetici["jeton"]
    pem = YONETICI_JSON.with_suffix(".pem")
    if not (YONETICI_JSON.exists() and pem.exists()):
        return None
    try:
        h = json.loads(YONETICI_JSON.read_text("utf-8"))
        b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()  # noqa: E731
        simdi = int(time.time())
        govde = (b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode()) + "." + b64(json.dumps({
            "iss": h["client_email"], "aud": h["token_uri"], "iat": simdi, "exp": simdi + 3600,
            "scope": "https://www.googleapis.com/auth/identitytoolkit https://www.googleapis.com/auth/cloud-platform"}).encode()))
        p = await asyncio.create_subprocess_exec("openssl", "dgst", "-sha256", "-sign", str(pem), stdin=asyncio.subprocess.PIPE,
                                                 stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        imza, _ = await p.communicate(govde.encode())
        if p.returncode != 0 or not imza:
            return None
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as s:
            async with s.post(h["token_uri"], data={"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                                                    "assertion": govde + "." + b64(imza)}) as y:
                d = await y.json(content_type=None)
        if not d.get("access_token"):
            return None
        _yonetici.update(jeton=d["access_token"], bitis=time.time() + int(d.get("expires_in", 3600)))
        return d["access_token"]
    except (OSError, ValueError, KeyError, aiohttp.ClientError, TimeoutError):
        return None


def sifre_metni(baglanti: str) -> tuple[str, str, str]:
    import html as h
    konu = "Kaan şifreni yenile"
    son = "Bağlantı 1 saat geçerlidir. Şifre yenilemeyi sen istemediysen bu postayı yok sayabilirsin; şifren değişmez."
    metin = f"Merhaba,\n\nKaan hesabın için şifre yenileme isteği aldık. Yeni şifreni belirlemek için:\n\n{baglanti}\n\n{son}\n\nKaan · alfabe — Harfi harfine Türkçe."
    return konu, metin, _html("Şifreni yenile", [h.escape("Merhaba,"), "Kaan hesabın için şifre yenileme isteği aldık. Yeni şifreni belirlemek için düğmeye dokun."],
                              ("Yeni şifre belirle", baglanti), son)


def posta_metni(baglanti: str) -> tuple[str, str, str]:
    import html as h
    konu = "Kaan hesabın için e-postanı doğrula"
    son = "Bağlantı 48 saat geçerlidir. Bu hesabı sen açmadıysan bu postayı yok sayabilirsin."
    metin = f"Merhaba,\n\nKaan hesabını açtın. Giriş yapabilmek için e-posta adresini doğrula:\n\n{baglanti}\n\n{son}\n\nKaan · alfabe — Harfi harfine Türkçe."
    return konu, metin, _html("E-postanı doğrula", [h.escape("Merhaba,"), "Kaan hesabını açtın. Giriş yapabilmek için e-posta adresini doğrula."],
                              ("Adresimi doğrula", baglanti), son)


def kur(app: FastAPI, *, vt, vt_kilidi, oturumdaki_kullanici, oturum_ac, cerez_yaz, hak_bilgisi, ayar, hata, cerez_adi, bugun) -> None:
    sutun = {r["name"] for r in vt.execute("PRAGMA table_info(kullanicilar)")}
    for ad in ("firebase_uid", "giris_turu"):
        if ad not in sutun:
            vt.execute(f"ALTER TABLE kullanicilar ADD COLUMN {ad} TEXT")
    vt.execute("CREATE UNIQUE INDEX IF NOT EXISTS kullanici_firebase ON kullanicilar(firebase_uid) WHERE firebase_uid IS NOT NULL")
    vt.execute("CREATE TABLE IF NOT EXISTS eposta_dogrulama (uid TEXT PRIMARY KEY, jeton_ozet TEXT, bitis INTEGER, dogrulandi INTEGER NOT NULL DEFAULT 0)")
    ozet = lambda j: __import__("hashlib").sha256(("dogrula:" + j).encode()).hexdigest()  # noqa: E731

    def posta_hakki_var() -> bool:
        with vt_kilidi:
            r = vt.execute("SELECT adet FROM posta_sayaci WHERE gun=?", (bugun(),)).fetchone()
        return (r["adet"] if r else 0) < GUNLUK_POSTA_SINIRI

    async def dogrulama_gonder(uid: str, adres: str):
        """Yeni jeton (eskisi geçersiz) + kendi postamız. Hata → JSONResponse, başarı → None."""
        jeton = secrets.token_urlsafe(24)
        with vt_kilidi:
            vt.execute("INSERT INTO eposta_dogrulama (uid, jeton_ozet, bitis) VALUES (?, ?, ?) ON CONFLICT(uid) DO UPDATE SET "
                       "jeton_ozet=excluded.jeton_ozet, bitis=excluded.bitis", (uid, ozet(jeton), int(time.time()) + DOGRULAMA_SURE))
            vt.execute("INSERT INTO posta_sayaci VALUES (?, 1) ON CONFLICT(gun) DO UPDATE SET adet=adet+1", (bugun(),))
        try:
            await posta.gonder(adres, *posta_metni(f"{SITE}/#dogrula={jeton}"))
        except posta.EpostaHatasi:
            return hata("posta_gonderilemedi", "Doğrulama postası şu an gönderilemedi. Biraz sonra \"Postayı yeniden gönder\"e dokun.", 502)
        return None

    def dogrulandi_mi(uid: str) -> bool:
        with vt_kilidi:
            r = vt.execute("SELECT dogrulandi FROM eposta_dogrulama WHERE uid=?", (uid,)).fetchone()
        return bool(r and r["dogrulandi"])

    posta_dolu = lambda: hata("posta_dolu", "Bugünlük doğrulama postası sınırına ulaşıldı. Google ile devam edebilir ya da yarın yeniden deneyebilirsin.", 429)  # noqa: E731

    def fhata(h: FirebaseHatasi):
        kod, mesaj, durum = HATALAR.get(h.kod, ("giris_sorunu", "Giriş şu an yapılamadı. Biraz sonra yeniden dene.", 502))
        return hata(kod, mesaj, durum)

    async def govde(istek: Request) -> dict:
        try:
            g = await istek.json()
        except ValueError:
            return {}
        return g if isinstance(g, dict) else {}

    def eposta_al(g):
        e = str(g.get("eposta", "")).strip()
        return e if EPOSTA_DESENI.match(e) else None

    def hesaba_gir(istek: Request, uid: str, ad: str | None, tur: str) -> JSONResponse:
        """uid → hesap (bul / bağla / aç), oturum çerezi."""
        with vt_kilidi:
            k = vt.execute("SELECT * FROM kullanicilar WHERE firebase_uid=?", (uid,)).fetchone()
            durum = "giris"
            if k is None:
                mevcut = oturumdaki_kullanici(istek)
                if mevcut is not None and mevcut["firebase_uid"] is None:      # beta kullanıcısı hesabını bağlıyor
                    vt.execute("UPDATE kullanicilar SET firebase_uid=?, giris_turu=?, ad=COALESCE(ad, ?) WHERE id=?",
                               (uid, tur, ad, mevcut["id"]))
                    kid, durum = mevcut["id"], "baglandi"
                elif ayar("acik_kayit", "0") != "1":
                    return hata("kayit_kapali", "Şu an yeni hesap yalnızca davetle açılabiliyor. Davet kodun varsa önce onunla gir, "
                                "sonra Ayarlar → Hesap ve güvenlik'ten hesabını bağla.", 403)
                else:
                    gun_basi = int(datetime.now(SAAT_DILIMI).replace(hour=0, minute=0, second=0, microsecond=0).timestamp())
                    bugun_acilan = vt.execute("SELECT COUNT(*) FROM kullanicilar WHERE firebase_uid IS NOT NULL AND olusturma>=?",
                                              (gun_basi,)).fetchone()[0]
                    if bugun_acilan >= int(ayar("yeni_hesap_gunluk", str(YENI_HESAP_GUNLUK))):
                        return hata("kayit_dolu", "Bugünlük yeni hesap sınırına ulaşıldı. Yarın yeniden dene.", 429)
                    simdi = int(time.time())
                    kid, durum = "k_" + secrets.token_hex(8), "yeni"
                    vt.execute("INSERT INTO kullanicilar (id, ad, olusturma, son_gorulme, rol, firebase_uid, giris_turu) "
                               "VALUES (?, ?, ?, ?, 'kullanici', ?, ?)", (kid, ad, simdi, simdi, uid, tur))
            else:
                kid = k["id"]
            k = vt.execute("SELECT * FROM kullanicilar WHERE id=?", (kid,)).fetchone()
            if k["durum"] != "etkin":
                return hata("hesap_askida", "Hesabın askıya alındı. İletişim: iletisim@example.com", 403)
            jeton, cikarildi = oturum_ac(kid, istek)
            yanit = JSONResponse({"kullanici": {"id": kid, "ad": k["ad"]}, "durum": durum, "cihaz_cikarildi": cikarildi, **hak_bilgisi(k)})
        cerez_yaz(yanit, jeton)
        return yanit

    @app.post("/v1/oturum/eposta")
    async def eposta_ile(istek: Request):
        g = await govde(istek)
        eposta, parola = eposta_al(g), g.get("parola")
        if not eposta:
            return hata("gecersiz_eposta", "E-posta adresini yaz.", 422)
        if not isinstance(parola, str) or not 1 <= len(parola) <= 128:
            return hata("gecersiz_istek", "Şifreni yaz.", 422)
        try:
            if g.get("yeni") is True:
                if len(parola) < EN_KISA_SIFRE:
                    return hata("zayif_sifre", f"Şifre en az {EN_KISA_SIFRE} karakter olmalı.", 422)
                if not posta_hakki_var():
                    return posta_dolu()
                d = await firebase("accounts:signUp", {"email": eposta, "password": parola, "returnSecureToken": True})
                return await dogrulama_gonder(d["localId"], eposta) or {"dogrulama": True}
            d = await firebase("accounts:signInWithPassword", {"email": eposta, "password": parola, "returnSecureToken": True})
            bilgi = (await firebase("accounts:lookup", {"idToken": d["idToken"]})).get("users", [{}])[0]
        except FirebaseHatasi as h:
            return fhata(h)
        if not (bilgi.get("emailVerified") or dogrulandi_mi(d["localId"])):
            return hata("eposta_dogrulanmadi", "E-postanı henüz doğrulamadın. Gelen kutundaki bağlantıya dokun, sonra yeniden gir.", 403)
        return hesaba_gir(istek, d["localId"], (bilgi.get("displayName") or "").strip()[:40] or None, "eposta")

    @app.post("/v1/oturum/eposta/dogrulama")
    async def dogrulama_yeniden(istek: Request):
        g = await govde(istek)
        eposta, parola = eposta_al(g), g.get("parola")
        if not eposta or not isinstance(parola, str) or not 1 <= len(parola) <= 128:
            return hata("gecersiz_istek", "E-posta ve şifreni yaz.", 422)
        try:
            d = await firebase("accounts:signInWithPassword", {"email": eposta, "password": parola, "returnSecureToken": True})
        except FirebaseHatasi as h:
            return fhata(h)
        if dogrulandi_mi(d["localId"]):
            return {"gonderildi": False, "zaten": True}
        if not posta_hakki_var():
            return posta_dolu()
        return await dogrulama_gonder(d["localId"], eposta) or {"gonderildi": True}

    @app.post("/v1/oturum/eposta/onayla")
    async def eposta_onayla(istek: Request):
        jeton = str((await govde(istek)).get("jeton") or "")
        if not 16 <= len(jeton) <= 100:
            return hata("gecersiz_baglanti", "Bağlantı geçersiz.", 422)
        with vt_kilidi:
            n = vt.execute("UPDATE eposta_dogrulama SET dogrulandi=1, jeton_ozet=NULL, bitis=NULL WHERE jeton_ozet=? AND bitis>?",
                           (ozet(jeton), int(time.time()))).rowcount
        if not n:
            return hata("gecersiz_baglanti", "Bu bağlantının süresi dolmuş ya da daha önce kullanılmış. Giriş yapmayı dene; "
                        "gerekirse postayı yeniden gönder.", 410)
        return {"dogrulandi": True}

    @app.post("/v1/oturum/sifre")
    async def sifre_sifirla(istek: Request):
        eposta = eposta_al(await govde(istek))
        if not eposta:
            return hata("gecersiz_eposta", "E-posta adresini yaz.", 422)
        yetki = await yonetici_jetonu() if posta_hakki_var() else None
        if yetki:
            try:
                d = await firebase("accounts:sendOobCode", {"requestType": "PASSWORD_RESET", "email": eposta, "returnOobLink": True}, yetki)
                if not d.get("oobLink"):
                    return {"gonderildi": True}   # kayıtsız adres (Firebase bağlantı vermez); belli edilmez
                kod = parse_qs(urlparse(d["oobLink"]).query)["oobCode"][0]
                with vt_kilidi:
                    vt.execute("INSERT INTO posta_sayaci VALUES (?, 1) ON CONFLICT(gun) DO UPDATE SET adet=adet+1", (bugun(),))
                await posta.gonder(eposta, *sifre_metni(f"{SITE}/#sifre={quote(kod)}"))
                return {"gonderildi": True}
            except FirebaseHatasi as h:
                if h.kod in ("EMAIL_NOT_FOUND", "USER_NOT_FOUND"):
                    return {"gonderildi": True}   # adres kayıtlı mı belli edilmez
            except (posta.EpostaHatasi, KeyError, IndexError):
                pass   # aşağıda Firebase'in kendi postasına düşer
        try:
            await firebase("accounts:sendOobCode", {"requestType": "PASSWORD_RESET", "email": eposta})
        except FirebaseHatasi as h:
            if h.kod in ("TOO_MANY_ATTEMPTS_TRY_LATER", "BAGLANTI"):
                return fhata(h)
        return {"gonderildi": True}   # adres kayıtlı mı belli edilmez

    @app.post("/v1/oturum/sifre/yeni")
    async def sifre_yeni(istek: Request):
        g = await govde(istek)
        kod, parola = g.get("kod"), g.get("parola")
        if not isinstance(kod, str) or not 10 <= len(kod) <= 400:
            return hata("gecersiz_baglanti", "Bağlantı geçersiz.", 422)
        if not isinstance(parola, str) or not EN_KISA_SIFRE <= len(parola) <= 128:
            return hata("zayif_sifre", f"Şifre en az {EN_KISA_SIFRE} karakter olmalı.", 422)
        try:
            await firebase("accounts:resetPassword", {"oobCode": kod, "newPassword": parola})
        except FirebaseHatasi as h:
            if h.kod in ("EXPIRED_OOB_CODE", "INVALID_OOB_CODE"):
                return hata("gecersiz_baglanti", "Bu bağlantının süresi dolmuş ya da daha önce kullanılmış. Yeniden şifre yenileme iste.", 410)
            return fhata(h)
        return {"yenilendi": True}

    @app.post("/v1/oturum/google")
    async def google_ile(istek: Request):
        jeton = (await govde(istek)).get("id_token")
        if not isinstance(jeton, str) or not 100 < len(jeton) < 4096:
            return hata("google_gecersiz", "Google girişi doğrulanamadı. Yeniden dene.", 422)
        try:
            d = await firebase("accounts:signInWithIdp", {"postBody": f"id_token={jeton}&providerId=google.com", "requestUri": SITE,
                                                         "returnIdpCredential": True, "returnSecureToken": True})
        except FirebaseHatasi as h:
            return fhata(h)
        ad = (d.get("firstName") or d.get("displayName") or "").strip()[:40] or None
        return hesaba_gir(istek, d["localId"], ad, "google")

    @app.post("/v1/oturum/sil")
    async def hesap_sil(istek: Request):
        k = oturumdaki_kullanici(istek)
        if k is None:
            return hata("giris_gerekli", "Önce giriş yap.", 401)
        if k["rol"] == "yonetici":
            return hata("yonetici_silinemez", "Yönetici hesabı buradan silinemez.", 403)
        g = await govde(istek)
        uid = k["firebase_uid"]
        try:
            if uid is None:
                if g.get("onay") is not True:
                    return hata("onay_gerekli", "Silmeyi onayla.", 422)
            elif k["giris_turu"] == "google":
                jeton = g.get("id_token")
                if not isinstance(jeton, str) or not 100 < len(jeton) < 4096:
                    return hata("yeniden_giris", "Silmek için Google'la yeniden giriş yap.", 422)
                d = await firebase("accounts:signInWithIdp", {"postBody": f"id_token={jeton}&providerId=google.com", "requestUri": SITE,
                                                             "returnSecureToken": True})
            else:
                eposta, parola = eposta_al(g), g.get("parola")
                if not eposta or not isinstance(parola, str) or not 1 <= len(parola) <= 128:
                    return hata("yeniden_giris", "Silmek için e-postanı ve şifreni yaz.", 422)
                d = await firebase("accounts:signInWithPassword", {"email": eposta, "password": parola, "returnSecureToken": True})
            if uid is not None:
                if d.get("localId") != uid:
                    return hata("baska_hesap", "Bu, giriş yaptığın hesap değil. Kendi hesabınla doğrula.", 403)
                await firebase("accounts:delete", {"idToken": d["idToken"]})
        except FirebaseHatasi as h:
            return fhata(h)
        with vt_kilidi:
            vt.execute("DELETE FROM kullanicilar WHERE id=?", (k["id"],))   # oturumlar, kullanım, rıza geçmişi: ON DELETE CASCADE
            if uid is not None:
                vt.execute("DELETE FROM eposta_dogrulama WHERE uid=?", (uid,))
        paylasim = kullanicinin_kayitlarini_sil(k["id"])
        yanit = JSONResponse({"silindi": True, "paylasim": paylasim})
        yanit.delete_cookie(cerez_adi, path="/")
        return yanit

