"""Geri bildirim ve cevap değerlendirme (products/GERI_BILDIRIM_SOZLESMESI.md). Kapının parçası; model API'sine dokunmaz.

İzinler (kullanıcı kararı, 2026-10-15): iki izin de VARSAYILAN AÇIK gelir; isteyen kapatır. Ama ilk girişte bilgilendirme
penceresi gösterilir ve kullanıcı "Devam et" diyene (riza_zamani dolana) kadar HİÇBİR ŞEY saklanmaz. Onaydan sonra arayüz
soru-cevap çiftlerini buraya gönderir; izin kapalıysa yalnızca kullanıcının tek tek onayladığı cevaplar (acik_onay) gelir. Veri AYRI dosyada (runtime/beta/geri_bildirim.sqlite3, 600); kullanıcı yalnızca tuzlu özetle tanınır.
Uç noktalar (hepsi oturum ister):
  POST   /v1/riza                    {degerlendirme: bool, egitim: bool}
  POST   /v1/paylas                  çift gönder / aynı istemci_id ile tekrar gönderilirse puanı günceller
  GET    /v1/paylas                  kendi kayıtların (kısa)
  DELETE /v1/paylas/{id} | /v1/paylas    kendi kaydını / tüm kayıtlarını sil
  GET    /v1/yonetim/liste           (yönetici) ?durum=yeni|degerlendirildi|atlandi|hepsi&surum=&tur=&once=<id>&sinir=
  POST   /v1/yonetim/degerlendir/{id} (yönetici) puanlama + ideal cevap
  GET    /v1/yonetim/ozet            (yönetici) sürüm × tür doğruluk özeti
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

GB_YOLU = Path(os.environ.get("KAAN_GB_VT", "<kok>/runtime/beta/geri_bildirim.sqlite3"))
TUZ_YOLU = Path(os.environ.get("KAAN_GB_TUZ", "/srv/secrets/kaan/geri_bildirim_tuz"))
SAAT_DILIMI = ZoneInfo("Europe/Istanbul")
RIZA_METNI_SURUMU = "2026-10-26"  # aydınlatma metni değişince artır (rıza geçmişinde saklanır); 2026-10-15b = varsayılan açık, 2026-10-26 = kapalı gelir

HATA_ETIKETLERI = ("uydurma", "alakasiz", "tekrar", "anlamsiz", "kimlik_hatasi", "dilbilgisi", "guvensiz", "cok_uzun",
                   "kaynak_yok_ama_cevapladi")
DURUMLAR = ("yeni", "degerlendirildi", "atlandi")
DOGRULUK = (0, 1, 2, 9)            # 0 yanlış, 1 kısmen, 2 doğru, 9 değerlendirilemez

SEMA = """
CREATE TABLE IF NOT EXISTS degerlendirme (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  zaman TEXT NOT NULL,
  kullanici_ozeti TEXT NOT NULL,
  istemci_id TEXT,
  model_surum TEXT,
  ayar TEXT,
  baglam TEXT,
  soru TEXT NOT NULL,
  cevap TEXT NOT NULL,
  tur TEXT,
  kaynaklar TEXT,
  kullanici_puani INTEGER,
  egitim_izni INTEGER NOT NULL DEFAULT 0,
  durum TEXT NOT NULL DEFAULT 'yeni',
  dogruluk INTEGER,
  dogallik INTEGER,
  hata_etiketleri TEXT,
  ideal_cevap TEXT,
  "not" TEXT,
  degerlendiren TEXT,
  degerlendirme_zamani TEXT,
  UNIQUE (kullanici_ozeti, istemci_id));
CREATE INDEX IF NOT EXISTS degerlendirme_durum ON degerlendirme (durum, id);
CREATE INDEX IF NOT EXISTS degerlendirme_kullanici ON degerlendirme (kullanici_ozeti);
"""


def _tuz() -> bytes:
    """Kullanıcı özetinin tuzu: ilk çalışmada üretilir, gizli klasörde durur (600)."""
    if not TUZ_YOLU.exists():
        TUZ_YOLU.write_text(secrets.token_hex(32))
        os.chmod(TUZ_YOLU, 0o600)
    return TUZ_YOLU.read_text().strip().encode()


def _baglan() -> sqlite3.Connection:
    GB_YOLU.parent.mkdir(parents=True, exist_ok=True)
    gb = sqlite3.connect(GB_YOLU, check_same_thread=False, isolation_level=None)
    gb.row_factory = sqlite3.Row
    gb.execute("PRAGMA journal_mode=WAL")
    gb.executescript(SEMA)
    os.chmod(GB_YOLU, 0o600)
    return gb


gb = _baglan()
gb_kilidi = threading.Lock()
TUZ = _tuz()
# Senaryo adayı (Kaan-Konuşma-Test'e aday gerçek konuşma; YALNIZCA ölçüm, eğitime girmez) — §3 alanlarına ek
for _ad in ("senaryo_kategori", "senaryo_notu"):
    if _ad not in {r["name"] for r in gb.execute("PRAGMA table_info(degerlendirme)")}:
        gb.execute(f"ALTER TABLE degerlendirme ADD COLUMN {_ad} TEXT")
SENARYO_KATEGORILERI = ("selamlasma", "duygu", "gunluk", "espri", "vedalasma", "anlamsiz", "tekrar_eden", "kimlik", "cok_tur", "bilmeme")
CEKIRDEK_KAYNAK = Path("<kok>/source")


def konusma_modulu():
    """Çekirdeğin Kaan-Konuşma-Test ölçü modülü (source/degerlendirme/konusma.py) — salt-okunur kullanılır. Yoksa None."""
    if str(CEKIRDEK_KAYNAK) not in sys.path:
        sys.path.append(str(CEKIRDEK_KAYNAK))
    try:
        from degerlendirme import konusma  # noqa: PLC0415
        return konusma
    except Exception:  # noqa: BLE001
        return None


def otomatik_olcu(cevap: str) -> dict:
    """Tek cevap için çekirdeğin ölçüleri: döngü var mı, 3'lü tekrar oranı."""
    k = konusma_modulu()
    if not k or not cevap:
        return {}
    try:
        return {"dongu": bool(k.dongu_var_mi(cevap)), "tekrar_3gram": round(k.tekrar_ngram_orani(cevap, 3), 3)}
    except Exception:  # noqa: BLE001
        return {}


def kullanici_ozeti(kullanici_id: str) -> str:
    return hmac.new(TUZ, kullanici_id.encode(), hashlib.sha256).hexdigest()[:32]


def simdi_iso() -> str:
    return datetime.now(SAAT_DILIMI).isoformat(timespec="seconds")


def kullanicinin_kayitlarini_sil(kullanici_id: str) -> int:
    """Hesap silinince çağrılır (kapi_yonet sil)."""
    with gb_kilidi:
        return gb.execute("DELETE FROM degerlendirme WHERE kullanici_ozeti=?", (kullanici_ozeti(kullanici_id),)).rowcount


def riza_durumu(k) -> dict:
    """Kullanıcı henüz bilgilendirme penceresini onaylamadıysa ikisi de kapalı gösterilir (rıza kutuları boş gelir, 2026-10-26);
    onaylandi=False iken sunucu hiçbir paylaşımı otomatik kabul etmez."""
    if k["riza_zamani"] is None:
        return {"degerlendirme": False, "egitim": False, "onaylandi": False}
    return {"degerlendirme": bool(k["riza_degerlendirme"]), "egitim": bool(k["riza_egitim"]), "onaylandi": True}


def paylasim_sayisi(kullanici_id: str) -> int:
    return gb.execute("SELECT COUNT(*) FROM degerlendirme WHERE kullanici_ozeti=?",
                      (kullanici_ozeti(kullanici_id),)).fetchone()[0]


# ---------------------------------------------------------------- doğrulama yardımcıları

class Gecersiz(ValueError):
    pass


def _metin(d, alan, en_fazla, zorunlu=False) -> str | None:
    v = d.get(alan)
    if v is None or v == "":
        if zorunlu:
            raise Gecersiz(f"'{alan}' boş olamaz.")
        return None
    if not isinstance(v, str):
        raise Gecersiz(f"'{alan}' metin olmalı.")
    v = v.strip()
    if zorunlu and not v:
        raise Gecersiz(f"'{alan}' boş olamaz.")
    return v[:en_fazla]


def _mesajlar(v) -> list:
    if v is None:
        return []
    if not isinstance(v, list):
        raise Gecersiz("'baglam' liste olmalı.")
    cikti = []
    for m in v[-6:]:                                  # sözleşme: cevaptan önceki en çok 6 mesaj
        if not isinstance(m, dict) or m.get("rol") not in ("kullanici", "asistan") or not isinstance(m.get("icerik"), str):
            raise Gecersiz("'baglam' öğeleri {rol, icerik} olmalı.")
        cikti.append({"rol": m["rol"], "icerik": m["icerik"][:2000]})
    return cikti


def _kaynaklar(v) -> list:
    if not isinstance(v, list):
        return []
    cikti = []
    for k in v[:8]:
        if isinstance(k, dict) and isinstance(k.get("baslik"), str):
            cikti.append({"baslik": k["baslik"][:200], "kaynak": str(k.get("kaynak") or "")[:40]})
    return cikti


def _ayar(v) -> dict:
    if not isinstance(v, dict):
        return {}
    cikti = {}
    for anahtar in ("sicaklik", "top_k", "top_p", "tekrar_cezasi", "en_fazla_token", "tekrar_yasagi"):
        x = v.get(anahtar)
        if isinstance(x, (int, float)) and not isinstance(x, bool):
            cikti[anahtar] = x
    if isinstance(v.get("kaynakli"), bool):
        cikti["kaynakli"] = v["kaynakli"]
    return cikti


def _puan(v):
    if v in (None, 0):
        return None
    if v in (1, -1):
        return v
    raise Gecersiz("'kullanici_puani' +1, -1 ya da boş olmalı.")


def kur(app: FastAPI, *, oturumdaki_kullanici, vt, vt_kilidi, hata) -> None:
    """Uç noktaları kapı uygulamasına ekler. vt = kapi.sqlite3 (rıza ve rol orada, kullanıcıya bağlı)."""

    # kapi.sqlite3'e rol ve rıza alanları (bir kez; eski veritabanını bozmadan)
    sutunlar = {r["name"] for r in vt.execute("PRAGMA table_info(kullanicilar)")}
    for ad, tanim in (("rol", "TEXT NOT NULL DEFAULT 'kullanici'"), ("riza_degerlendirme", "INTEGER NOT NULL DEFAULT 0"),
                      ("riza_egitim", "INTEGER NOT NULL DEFAULT 0"), ("riza_zamani", "INTEGER")):
        if ad not in sutunlar:
            vt.execute(f"ALTER TABLE kullanicilar ADD COLUMN {ad} {tanim}")
    if "rol" not in {r["name"] for r in vt.execute("PRAGMA table_info(davetler)")}:
        vt.execute("ALTER TABLE davetler ADD COLUMN rol TEXT")
    vt.execute("""CREATE TABLE IF NOT EXISTS riza_gecmisi (
        kullanici_id TEXT NOT NULL REFERENCES kullanicilar(id) ON DELETE CASCADE, zaman INTEGER NOT NULL,
        degerlendirme INTEGER NOT NULL, egitim INTEGER NOT NULL, metin_surumu TEXT NOT NULL)""")

    def etkin_kullanici(istek: Request):
        with vt_kilidi:
            k = oturumdaki_kullanici(istek)
        if k is None:
            return None, hata("giris_gerekli", "Devam etmek için giriş yap.", 401)
        if k["durum"] != "etkin":
            return None, hata("hesap_askida", "Hesabın askıya alındı.", 403)
        return k, None

    def yonetici(istek: Request):
        k, red = etkin_kullanici(istek)
        if red is None and k["rol"] != "yonetici":
            red = hata("yetki_yok", "Bu sayfa yalnızca yöneticiler içindir.", 403)
        return k, red

    async def govde_oku(istek: Request) -> dict:
        try:
            g = await istek.json()
        except (ValueError, json.JSONDecodeError):
            raise Gecersiz("Gövde JSON olmalı.") from None
        if not isinstance(g, dict):
            raise Gecersiz("Gövde nesne olmalı.")
        return g

    # ------------------------------------------------------------ kullanıcı

    @app.post("/v1/riza")
    async def riza(istek: Request):
        k, red = etkin_kullanici(istek)
        if red:
            return red
        if k["yas_durumu"] == "gerekli":            # süzgeç 18 altı ifadesi gördü: doğrulanana kadar paylaşım yok (yas.py)
            return hata("yas_dogrulama", "Devam etmeden önce kısa bir yaş doğrulaması gerekiyor.", 403)
        try:
            g = await govde_oku(istek)
        except Gecersiz as e:
            return hata("gecersiz_istek", str(e), 422)
        if not isinstance(g.get("degerlendirme"), bool) or not isinstance(g.get("egitim"), bool):
            return hata("gecersiz_istek", "'degerlendirme' ve 'egitim' doğru/yanlış olmalı.", 422)
        d, e = int(g["degerlendirme"]), int(g["egitim"])
        simdi = int(time.time())
        with vt_kilidi:
            vt.execute("UPDATE kullanicilar SET riza_degerlendirme=?, riza_egitim=?, riza_zamani=? WHERE id=?", (d, e, simdi, k["id"]))
            vt.execute("INSERT INTO riza_gecmisi VALUES (?, ?, ?, ?, ?)", (k["id"], simdi, d, e, RIZA_METNI_SURUMU))
        with gb_kilidi:   # eğitim izni paylaşılmış TÜM kayıtlara uygulanır; geri alınınca hepsinden kalkar
            gb.execute("UPDATE degerlendirme SET egitim_izni=? WHERE kullanici_ozeti=?", (e, kullanici_ozeti(k["id"])))
        return {"riza": {"degerlendirme": bool(d), "egitim": bool(e), "onaylandi": True}}

    @app.post("/v1/paylas")
    async def paylas(istek: Request):
        k, red = etkin_kullanici(istek)
        if red:
            return red
        if k["yas_durumu"] == "gerekli":            # süzgeç 18 altı ifadesi gördü: doğrulanana kadar paylaşım yok (yas.py)
            return hata("yas_dogrulama", "Devam etmeden önce kısa bir yaş doğrulaması gerekiyor.", 403)
        try:
            g = await govde_oku(istek)
            istemci_id = _metin(g, "istemci_id", 64, zorunlu=True)
            if not re.fullmatch(r"[A-Za-z0-9_-]{4,64}", istemci_id):
                raise Gecersiz("'istemci_id' geçersiz.")
            puan = _puan(g.get("kullanici_puani"))
            soru = _metin(g, "soru", 2000, zorunlu=True)
            cevap = _metin(g, "cevap", 4000, zorunlu=True)
            tur = _metin(g, "tur", 40)
            if tur and not re.fullmatch(r"[a-z_]{1,40}", tur):
                tur = None
            satir = {
                "model_surum": _metin(g, "model_surum", 40),
                "ayar": json.dumps(_ayar(g.get("ayar")), ensure_ascii=False),
                "baglam": json.dumps(_mesajlar(g.get("baglam")), ensure_ascii=False),
                "kaynaklar": json.dumps(_kaynaklar(g.get("kaynaklar")), ensure_ascii=False),
            }
        except Gecersiz as e:
            return hata("gecersiz_istek", str(e), 422)
        ko = kullanici_ozeti(k["id"])
        with gb_kilidi:
            var = gb.execute("SELECT id FROM degerlendirme WHERE kullanici_ozeti=? AND istemci_id=?", (ko, istemci_id)).fetchone()
            # Yeni kayıt için rıza (a) ya da bu cevaba özel açık onay şart; zaten paylaşılmış kaydın puanı güncellenebilir
            onayli_riza = k["riza_zamani"] is not None and k["riza_degerlendirme"]
            if not var and not onayli_riza and g.get("acik_onay") is not True:
                return hata("riza_yok", "Paylaşım için önce izin vermelisin.", 403)
            if var:   # aynı cevap: yalnızca puan güncellenir (içerik değişmez)
                gb.execute("UPDATE degerlendirme SET kullanici_puani=? WHERE id=?", (puan, var["id"]))
                kid = var["id"]
            else:
                kid = gb.execute(
                    "INSERT INTO degerlendirme (zaman, kullanici_ozeti, istemci_id, model_surum, ayar, baglam, soru, cevap, tur, "
                    "kaynaklar, kullanici_puani, egitim_izni) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (simdi_iso(), ko, istemci_id, satir["model_surum"], satir["ayar"], satir["baglam"], soru, cevap, tur,
                     satir["kaynaklar"], puan, int(k["riza_egitim"]))).lastrowid
        return {"id": kid, "kullanici_puani": puan, "egitim_izni": bool(k["riza_egitim"])}

    @app.get("/v1/paylas")
    def paylasimlarim(istek: Request):
        k, red = etkin_kullanici(istek)
        if red:
            return red
        satirlar = gb.execute("SELECT id, zaman, istemci_id, soru, kullanici_puani, egitim_izni FROM degerlendirme "
                              "WHERE kullanici_ozeti=? ORDER BY id DESC LIMIT 300", (kullanici_ozeti(k["id"]),)).fetchall()
        return {"kayitlar": [{**dict(r), "soru": r["soru"][:140], "egitim_izni": bool(r["egitim_izni"])} for r in satirlar]}

    @app.delete("/v1/paylas/{kayit_id}")
    def paylasim_sil(kayit_id: int, istek: Request):
        k, red = etkin_kullanici(istek)
        if red:
            return red
        with gb_kilidi:
            n = gb.execute("DELETE FROM degerlendirme WHERE id=? AND kullanici_ozeti=?", (kayit_id, kullanici_ozeti(k["id"]))).rowcount
        return {"silinen": n}

    @app.delete("/v1/paylas")
    def paylasimlari_sil(istek: Request):
        k, red = etkin_kullanici(istek)
        if red:
            return red
        return {"silinen": kullanicinin_kayitlarini_sil(k["id"])}

    # ------------------------------------------------------------ yönetici

    def kimlik_haritasi() -> dict:
        """Yönetici paneli için: kayıttaki tek yönlü özet → (kullanıcı kimliği, ad). Kayıtlar yine yalnız özeti saklar;
        eşleme yalnızca yöneticiye cevap üretilirken bellekte yapılır (Kullanıcılar sekmesiyle aynı kimlik görünsün)."""
        with vt_kilidi:
            return {kullanici_ozeti(k["id"]): (k["id"], k["ad"]) for k in vt.execute("SELECT id, ad FROM kullanicilar")}

    def kayit_disari(r, harita=None) -> dict:
        d = dict(r)
        kimlik = (harita or {}).get(d["kullanici_ozeti"])
        d["kullanici_id"], d["kullanici_ad"] = kimlik if kimlik else (None, None)
        for alan in ("ayar", "baglam", "kaynaklar", "hata_etiketleri"):
            try:
                d[alan] = json.loads(d[alan]) if d[alan] else ([] if alan != "ayar" else {})
            except (TypeError, ValueError):
                d[alan] = [] if alan != "ayar" else {}
        d["kullanici_ozeti"] = d["kullanici_ozeti"][:6]       # panelde ayırt etmeye yeter; tam özet gerekmez
        d["egitim_izni"] = bool(d["egitim_izni"])
        d["otomatik"] = otomatik_olcu(d["cevap"])
        return d

    @app.get("/v1/yonetim/liste")
    def yonetim_liste(istek: Request, durum: str = "yeni", surum: str = "", tur: str = "", once: int = 0, sinir: int = 30):
        _, red = yonetici(istek)
        if red:
            return red
        kosul, deger = [], []
        if durum in DURUMLAR:
            kosul.append("durum=?"); deger.append(durum)  # noqa: E702
        if surum:
            kosul.append("model_surum=?"); deger.append(surum[:40])  # noqa: E702
        if tur:
            kosul.append("COALESCE(tur,'')=?"); deger.append("" if tur == "-" else tur[:40])  # noqa: E702
        nerede_sayim = ("WHERE " + " AND ".join(kosul)) if kosul else ""
        sayi = gb.execute(f"SELECT COUNT(*) FROM degerlendirme {nerede_sayim}", tuple(deger)).fetchone()[0]
        if once > 0:
            kosul.append("id<?"); deger.append(once)  # noqa: E702
        nerede = ("WHERE " + " AND ".join(kosul)) if kosul else ""
        sinir = max(1, min(100, sinir))
        satirlar = gb.execute(f"SELECT * FROM degerlendirme {nerede} ORDER BY id DESC LIMIT ?", (*deger, sinir)).fetchall()
        secenek = {
            "surumler": [r[0] for r in gb.execute("SELECT DISTINCT model_surum FROM degerlendirme WHERE model_surum IS NOT NULL ORDER BY 1 DESC")],
            "turler": [r[0] or "-" for r in gb.execute("SELECT DISTINCT tur FROM degerlendirme ORDER BY 1")],
            "etiketler": list(HATA_ETIKETLERI),
            "senaryo_kategorileri": list(SENARYO_KATEGORILERI),
        }
        harita = kimlik_haritasi()
        return {"kayitlar": [kayit_disari(r, harita) for r in satirlar], "toplam": sayi, "secenekler": secenek}

    @app.post("/v1/yonetim/degerlendir/{kayit_id}")
    async def yonetim_degerlendir(kayit_id: int, istek: Request):
        k, red = yonetici(istek)
        if red:
            return red
        try:
            g = await govde_oku(istek)
            durum = g.get("durum", "degerlendirildi")
            if durum not in DURUMLAR:
                raise Gecersiz("'durum' geçersiz.")
            dogruluk = g.get("dogruluk")
            if dogruluk is not None and dogruluk not in DOGRULUK:
                raise Gecersiz("'dogruluk' 0, 1, 2 ya da 9 olmalı.")
            dogallik = g.get("dogallik")
            if dogallik is not None and dogallik not in (1, 2, 3, 4, 5):
                raise Gecersiz("'dogallik' 1–5 olmalı.")
            etiketler = g.get("hata_etiketleri") or []
            if not isinstance(etiketler, list) or any(e not in HATA_ETIKETLERI for e in etiketler):
                raise Gecersiz("'hata_etiketleri' bilinmeyen etiket içeriyor.")
            if durum == "degerlendirildi" and dogruluk is None:
                raise Gecersiz("Doğruluk seçilmeden değerlendirildi sayılamaz.")
            ideal = _metin(g, "ideal_cevap", 4000)
            notu = _metin(g, "not", 1000)
            senaryo = g.get("senaryo_kategori") or None
            if senaryo is not None and senaryo not in SENARYO_KATEGORILERI:
                raise Gecersiz("'senaryo_kategori' Kaan-Konuşma-Test kategorilerinden biri olmalı.")
            senaryo_notu = _metin(g, "senaryo_notu", 300)
        except Gecersiz as e:
            return hata("gecersiz_istek", str(e), 422)
        with gb_kilidi:
            n = gb.execute(
                'UPDATE degerlendirme SET durum=?, dogruluk=?, dogallik=?, hata_etiketleri=?, ideal_cevap=?, "not"=?, '
                "degerlendiren=?, degerlendirme_zamani=?, senaryo_kategori=?, senaryo_notu=? WHERE id=?",
                (durum, dogruluk, dogallik, json.dumps(sorted(set(etiketler))), ideal, notu, k["ad"] or k["id"], simdi_iso(),
                 senaryo, senaryo_notu if senaryo else None, kayit_id)).rowcount
            if not n:
                return hata("bulunamadi", "Kayıt bulunamadı (kullanıcı silmiş olabilir).", 404)
            r = gb.execute("SELECT * FROM degerlendirme WHERE id=?", (kayit_id,)).fetchone()
        return {"kayit": kayit_disari(r, kimlik_haritasi())}

    @app.get("/v1/yonetim/ozet")
    def yonetim_ozet(istek: Request):
        _, red = yonetici(istek)
        if red:
            return red
        sorgu = """SELECT {grup} AS anahtar, COUNT(*) toplam,
            SUM(durum='degerlendirildi') degerlendirilen, SUM(durum='yeni') bekleyen,
            SUM(dogruluk=2) dogru, SUM(dogruluk=1) kismen, SUM(dogruluk=0) yanlis, SUM(dogruluk=9) degerlendirilemez,
            AVG(dogallik) dogallik_ort, SUM(kullanici_puani=1) begeni, SUM(kullanici_puani=-1) begenmeme,
            SUM(ideal_cevap IS NOT NULL AND ideal_cevap<>'') ideal, SUM(egitim_izni) egitim_izinli
            FROM degerlendirme {nerede} GROUP BY 1 ORDER BY 1 DESC"""

        def satir(r) -> dict:
            d = {k: (r[k] or 0) for k in r.keys() if k != "anahtar"}
            payda = d["dogru"] + d["kismen"] + d["yanlis"]
            d["oran"] = round((d["dogru"] + 0.5 * d["kismen"]) / payda, 4) if payda else None
            d["dogallik_ort"] = round(r["dogallik_ort"], 2) if r["dogallik_ort"] is not None else None
            return d

        surumler = []
        for r in gb.execute(sorgu.format(grup="COALESCE(model_surum,'?')", nerede="")):
            s = {"surum": r["anahtar"], **satir(r), "turler": []}
            for t in gb.execute(sorgu.format(grup="COALESCE(tur,'-')", nerede="WHERE COALESCE(model_surum,'?')=?"), (r["anahtar"],)):
                s["turler"].append({"tur": t["anahtar"], **satir(t)})
            surumler.append(s)
        etiket_sayilari = {e: 0 for e in HATA_ETIKETLERI}
        for (et,) in gb.execute("SELECT hata_etiketleri FROM degerlendirme WHERE hata_etiketleri IS NOT NULL"):
            for e in json.loads(et or "[]"):
                if e in etiket_sayilari:
                    etiket_sayilari[e] += 1
        return {"surumler": surumler, "etiketler": etiket_sayilari, "formul": "(doğru + 0,5 × kısmen) / (doğru + kısmen + yanlış); 9 hariç"}
