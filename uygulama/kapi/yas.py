"""Yaş doğrulaması (kullanıcı tasarımı + avukat görüşü, 2026-10-27).

Akış:
  1. Süzgeç: kapı sohbet mesajını API'ye iletmeden önce `kucuk_ifadesi_var_mi()` ile bakar. Kullanıcı kendisi hakkında 18 yaşından
     küçük olduğunu gösteren bir şey yazarsa ("15 yaşındayım", "lise 2'deyim", "LGS'ye hazırlanıyorum") hesap `yas_durumu='gerekli'`
     olur ve sohbet 403 `yas_dogrulama` döner. Mesaj saklanmaz; yalnızca işaret tutulur.
  2. Doğrulama: kullanıcı açık rıza verir, kamera açılır. Sunucu rastgele sıralı hareketler ister (düz bak, sola, sağa, yukarı);
     tarayıcı küçük JPEG kareler gönderir. Her kare BELLEKTE işlenir (YuNet yüz + 5 nokta → baş yönü; ViT → yaş tahmini) ve atılır:
     görüntü, yaş sayısı, yüz verisi diske/günlüğe YAZILMAZ.
  3. Sonuç: düz bakılan karelerin yaş tahmini ortancası ≥ ESIK_YAS → `yas_durumu='dogrulandi'` (18+ etiketi). Değilse günde
     GUNLUK_DENEME hak; hak bitince ertesi gün.
  Yönetici hesabı (veri sorumlusu, işletmeci) süzgeçten muaftır. Doğrulanmamış herkes (yönetici dahil) isterse kendiliğinden
  doğrulayıp 18+ etiketi alabilir (Ayarlar → Hesap); sonuç her zaman hesaba yazılır, deneme modu yoktur (kullanıcı kararı, 2026-11-08).

Modeller (runtime/modeller/yas/): yunet.onnx (OpenCV Zoo, MIT), model.onnx (onnx-community/age-gender-prediction-ONNX, Apache-2.0;
UTKFace ile eğitilmiş, verisi ticari olmayan kullanım şartlı: Kaan ücretli olursa model değişmeli). Model ilk doğrulamada yüklenir,
BOSALT_SN boşta kalınca bellekten atılır (sunucu belleği dar).

Uç noktalar:
  POST /v1/yas/baslat           {riza:true} → {oturum, adimlar}
  POST /v1/yas/kare?o=OTURUM    gövde = image/jpeg (≤ KARE_SINIRI) → {adim, yuz, ipucu, bitti, sonuc?, kalan_deneme?}
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import secrets
import statistics
import threading
import time
from pathlib import Path

from fastapi import FastAPI, Request

import geri_bildirim

MODEL_KLASORU = Path(os.environ.get("KAAN_YAS_MODEL", "<kok>/runtime/modeller/yas"))
ESIK_YAS = 18                   # kullanıcı kararı (2026-10-27): 18+ görünen geçer
GUNLUK_DENEME = 3
OTURUM_SURE = 120               # sn: bir doğrulama denemesinin en uzun süresi
KARE_SINIRI = 400 * 1024
YAS_ORNEGI = 3                  # düz bakılan kaç karede yaş tahmini alınır (ortanca)
YON_ESIGI = 0.18                # baş çevirme: burnun göz ortasından sapması / göz arası uzaklık (düz bakışa göre)
YUKARI_ESIGI = 0.08              # yukarı bakınca burun gözlere yaklaşır; etki yana dönmekten küçük
EN_KUCUK_YUZ = 0.12              # yüz genişliği / kare genişliği (masaüstü kamerada uzak oturanlar için düşük tutuldu)
BOSALT_SN = 600
ADIM_METNI = {"duz": "Kameraya düz bak", "sol": "Başını yavaşça sola çevir", "sag": "Başını yavaşça sağa çevir",
              "yukari": "Başını yavaşça yukarı kaldır"}

# ---------------------------------------------------------------- 1) süzgeç

_TR = str.maketrans("İIÂÎÛ", "iıaiu")
_DESENLER = [re.compile(d) for d in (
    r"\b(?:[5-9]|1[0-7])\s*yaş[ıi]nday[ıi]m",                    # 15 yaşındayım
    r"\b(?:[5-9]|1[0-7])\s*yaş[ıi]m(?:da|\b)",                  # 16 yaşımdayım / 16 yaşım
    r"\byaş[ıi]m\s*(?:[5-9]|1[0-7])\b",                          # yaşım 15
    r"\b(?:[5-9]|1[0-2])\s*['’.]?\s*sınıf(?:tay[ıi]m|ay[ıi]m|a gidiyorum|ım\b)",   # 10. sınıftayım
    r"\blise\s*(?:[1-4]|bir|iki|üç|dört)\s*['’]?\s*(?:[dt][ea]y[ıi]m|[ey]e gidiyorum)",   # lise 2'deyim
    r"\b(?:lisedeyim|ortaokuldayım|ilkokuldayım|liseye gidiyorum|ortaokula gidiyorum|lise öğrencisiyim|ortaokul öğrencisiyim)",
    r"\blgs\s*['’]?\s*(?:ye|e)\s*(?:hazırlanıyorum|gireceğim|girecem|çalışıyorum)",
    r"\b(?:annem|babam)\s+(?:telefonumu|bilgisayarımı)\s+(?:aldı|alacak|kısıtladı)",
)]


def kucuk_ifadesi_var_mi(metin: str) -> bool:
    """Kullanıcının KENDİSİ hakkında 18 yaşından küçük olduğunu gösteren birinci tekil şahıs ifadesi var mı (yüksek kesinlik,
    düşük duyarlılık: "15 yaşında bir çocuk hakkında hikâye yaz" eşleşmez)."""
    m = (metin or "")[:4000].translate(_TR).lower()
    return any(d.search(m) for d in _DESENLER)


def _suzgec_oz_denetimi() -> None:
    evet = ["15 yaşındayım", "Ben 16 yaşımdayım", "yaşım 14", "10. sınıftayım", "8. sınıfa gidiyorum", "lise 2'deyim",
            "Lisedeyim ve ödevim var", "LGS'ye hazırlanıyorum", "lise öğrencisiyim", "İlkokuldayım", "annem telefonumu aldı"]
    hayir = ["15 yaşında bir çocuk hakkında hikâye yaz", "18 yaşındayım", "25 yaşındayım", "lise yıllarımda çok okurdum",
             "10. sınıf matematik konuları neler?", "kızım lise 2'de", "LGS nedir?", "1915 yılında", "yaşım 30"]
    for x in evet:
        assert kucuk_ifadesi_var_mi(x), x
    for x in hayir:
        assert not kucuk_ifadesi_var_mi(x), x


_suzgec_oz_denetimi()

# ---------------------------------------------------------------- 2) görüntü (bellekte)

_model_kilidi = threading.Lock()
_model: dict = {}


def _modeller():
    with _model_kilidi:
        if "yas" not in _model:
            import cv2
            import onnxruntime as ort
            se = ort.SessionOptions()
            se.intra_op_num_threads = 2
            _model["yuz"] = cv2.FaceDetectorYN.create(str(MODEL_KLASORU / "yunet.onnx"), "", (320, 240), 0.6, 0.3, 50)  # yana dönünce güven düşer
            _model["yas"] = ort.InferenceSession(str(MODEL_KLASORU / "model.onnx"), se, providers=["CPUExecutionProvider"])
        _model["son"] = time.time()
        return _model


def _bosalt_bosta_ise() -> None:
    with _model_kilidi:
        if "yas" in _model and time.time() - _model.get("son", 0) >= BOSALT_SN:
            _model.clear()


def kare_coz(veri: bytes) -> dict:
    """Tek kare → {yuz_sayisi, yon:(yatay, dikey), genislik, img, yuz}. Görüntü yalnızca bu çağrının belleğinde yaşar."""
    import cv2
    import numpy as np
    m = _modeller()
    img = cv2.imdecode(np.frombuffer(veri, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return {"yuz_sayisi": 0}
    h, w = img.shape[:2]
    with _model_kilidi:                                      # FaceDetectorYN iş parçacığı güvenli değil
        m["yuz"].setInputSize((w, h))
        _, yuzler = m["yuz"].detect(img)
    if yuzler is not None and len(yuzler) > 1:               # arkadaki silik ikinci yüzü say(ma): en büyüğün yarısından küçükse at
        yuzler = yuzler[yuzler[:, 2] >= yuzler[:, 2].max() / 2]
    if yuzler is None or len(yuzler) != 1:
        return {"yuz_sayisi": 0 if yuzler is None else len(yuzler)}
    f = yuzler[0]
    sag_goz, sol_goz, burun = f[4:6], f[6:8], f[8:10]           # YuNet: sağ göz, sol göz, burun, ağız köşeleri
    goz_orta = (sag_goz + sol_goz) / 2
    goz_arasi = float(np.linalg.norm(sol_goz - sag_goz)) or 1.0
    yon = (float((burun[0] - goz_orta[0]) / goz_arasi), float((burun[1] - goz_orta[1]) / goz_arasi))
    return {"yuz_sayisi": 1, "yon": yon, "img": img, "yuz": f[:4], "genislik": float(f[2]) / w}


def yas_tahmini(img, kutu) -> float:
    """Yüz kutusunu %25 payla kırp, 224×224, ImageNet normalleştirme → ViT; çıktının ilk değeri yaş (ikincisi kullanılmaz)."""
    import cv2
    import numpy as np
    x, y, w, h = [float(v) for v in kutu]
    p = 0.25
    x0, y0 = int(max(0, x - p * w)), int(max(0, y - p * h))
    x1, y1 = int(min(img.shape[1], x + w * (1 + p))), int(min(img.shape[0], y + h * (1 + p)))
    yuz = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2RGB)
    yuz = cv2.resize(yuz, (224, 224), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    yuz = (yuz - np.array([0.485, 0.456, 0.406], np.float32)) / np.array([0.229, 0.224, 0.225], np.float32)
    cikti = _modeller()["yas"].run(None, {"pixel_values": yuz.transpose(2, 0, 1)[None]})[0]
    return float(cikti[0][0])


# ---------------------------------------------------------------- 3) kapıyla bağ ve uç noktalar

def engel(k, hata):
    if k["rol"] != "yonetici" and k["yas_durumu"] == "gerekli":
        return hata("yas_dogrulama", "Devam etmeden önce kısa bir yaş doğrulaması gerekiyor.", 403)
    return None


def denetle(vt, vt_kilidi, k, metin: str, hata):
    """Sohbet mesajı API'ye gitmeden: daha önce işaretliyse ya da bu mesaj küçük ifadesi taşıyorsa doğrulama ister."""
    if k["rol"] == "yonetici" or k["yas_durumu"] == "dogrulandi":
        return None
    if k["yas_durumu"] != "gerekli" and kucuk_ifadesi_var_mi(metin):
        with vt_kilidi:
            vt.execute("UPDATE kullanicilar SET yas_durumu='gerekli' WHERE id=?", (k["id"],))
        return hata("yas_dogrulama", "Devam etmeden önce kısa bir yaş doğrulaması gerekiyor.", 403)
    return engel(k, hata)


def durum(k) -> dict:
    return {"durum": k["yas_durumu"], "gerekli": k["rol"] != "yonetici" and k["yas_durumu"] == "gerekli",
            "dogrulandi": k["yas_durumu"] == "dogrulandi"}


def kur(app: FastAPI, *, vt, vt_kilidi, oturumdaki_kullanici, hata, bugun) -> None:
    sutun = {r["name"] for r in vt.execute("PRAGMA table_info(kullanicilar)")}
    for ad, tur in (("yas_durumu", "TEXT"), ("yas_zamani", "INTEGER"), ("yas_deneme_gun", "TEXT"), ("yas_deneme", "INTEGER")):
        if ad not in sutun:
            vt.execute(f"ALTER TABLE kullanicilar ADD COLUMN {ad} {tur}")
    # 2026-10-26'daki veli onayı denemesi kaldırıldı (kullanıcı kararı, 2026-10-27): kalan sütun/tablo silinir (veri en azda)
    for ad in ("yas_beyani", "veli_durumu"):
        if ad in sutun:
            vt.execute(f"ALTER TABLE kullanicilar DROP COLUMN {ad}")
    vt.execute("DROP TABLE IF EXISTS veli_onaylari")
    # Bir kez: avukat "mevcut kullanıcılarda da tespit" dedi. Sunucuda saklanan tek konuşma metni, kullanıcının kendi isteğiyle
    # paylaştığı cevaplar: onlardaki kullanıcı mesajları süzgeçten geçirilir (sayı ayarlar'a yazılır, metin hiçbir yere yazılmaz).
    if vt.execute("SELECT 1 FROM ayarlar WHERE anahtar='yas_tarama_1'").fetchone() is None:
        ozetler = {geri_bildirim.kullanici_ozeti(r["id"]): r["id"] for r in vt.execute("SELECT id FROM kullanicilar WHERE rol!='yonetici'")}
        isaretli = set()
        with geri_bildirim.gb_kilidi:
            for r in geri_bildirim.gb.execute("SELECT kullanici_ozeti, soru, baglam FROM degerlendirme").fetchall():
                kid = ozetler.get(r["kullanici_ozeti"])
                if kid is None or kid in isaretli:
                    continue
                try:
                    onceki = [m.get("icerik", "") for m in json.loads(r["baglam"] or "[]") if isinstance(m, dict) and m.get("rol") == "kullanici"]
                except ValueError:
                    onceki = []
                if any(kucuk_ifadesi_var_mi(x) for x in [r["soru"], *onceki] if isinstance(x, str)):
                    isaretli.add(kid)
        for kid in isaretli:
            vt.execute("UPDATE kullanicilar SET yas_durumu='gerekli' WHERE id=? AND yas_durumu IS NULL", (kid,))
        vt.execute("INSERT INTO ayarlar VALUES ('yas_tarama_1', ?)", (str(len(isaretli)),))

    oturumlar: dict[str, dict] = {}

    def kullanici(istek: Request):
        with vt_kilidi:
            k = oturumdaki_kullanici(istek)
        if k is None:
            return None, hata("giris_gerekli", "Devam etmek için giriş yap.", 401)
        if k["durum"] != "etkin":
            return None, hata("hesap_askida", "Hesabın askıya alındı.", 403)
        return k, None

    def kalan_deneme(k) -> int:
        return GUNLUK_DENEME - ((k["yas_deneme"] or 0) if k["yas_deneme_gun"] == bugun() else 0)

    @app.post("/v1/yas/baslat")
    async def baslat(istek: Request):
        k, red = kullanici(istek)
        if red:
            return red
        try:
            g = await istek.json()
        except ValueError:
            g = {}
        if not isinstance(g, dict) or g.get("riza") is not True:
            return hata("riza_gerekli", "Devam etmek için onay kutusunu işaretlemelisin.", 422)
        if k["yas_durumu"] == "dogrulandi":
            return hata("gecersiz_durum", "Yaşın zaten doğrulandı.", 409)
        if kalan_deneme(k) <= 0:
            return hata("deneme_bitti", "Bugünkü doğrulama hakkın doldu. Yarın yeniden deneyebilirsin.", 429)
        simdi = time.time()
        for o in [o for o, s in oturumlar.items() if simdi - s["baslangic"] > OTURUM_SURE or s["kid"] == k["id"]]:
            oturumlar.pop(o, None)
        hareketler = ["sol", "sag", "yukari"]
        secrets.SystemRandom().shuffle(hareketler)
        adimlar = ["duz", *hareketler, "duz"]
        oid = secrets.token_urlsafe(16)
        oturumlar[oid] = {"kid": k["id"], "adimlar": adimlar, "adim": 0, "baslangic": simdi, "taban": [], "yaslar": [], "genislik": None}
        await asyncio.to_thread(_modeller)                       # ilk kare beklemesin
        return {"oturum": oid, "adimlar": [{"kod": a, "metin": ADIM_METNI[a]} for a in adimlar], "sure": OTURUM_SURE,
                "kalan_deneme": kalan_deneme(k)}

    def bitir(s, basarili: bool) -> dict:
        asyncio.get_running_loop().call_later(BOSALT_SN + 5, _bosalt_bosta_ise)
        with vt_kilidi:
            if basarili:
                vt.execute("UPDATE kullanicilar SET yas_durumu='dogrulandi', yas_zamani=? WHERE id=?", (int(time.time()), s["kid"]))
                kalan = None
            else:
                gun = bugun()
                vt.execute("UPDATE kullanicilar SET yas_deneme = CASE WHEN yas_deneme_gun=? THEN COALESCE(yas_deneme,0)+1 ELSE 1 END, "
                           "yas_deneme_gun=? WHERE id=?", (gun, gun, s["kid"]))
                r = vt.execute("SELECT yas_deneme FROM kullanicilar WHERE id=?", (s["kid"],)).fetchone()
                kalan = max(0, GUNLUK_DENEME - r["yas_deneme"])
        return {"bitti": True, "sonuc": "dogrulandi" if basarili else "basarisiz", "kalan_deneme": kalan}

    @app.post("/v1/yas/kare")
    async def kare(istek: Request):
        k, red = kullanici(istek)
        if red:
            return red
        oid = istek.query_params.get("o", "")
        s = oturumlar.get(oid)
        if s is None or s["kid"] != k["id"]:
            return hata("oturum_yok", "Doğrulama süresi doldu. Yeniden başlat.", 410)
        if time.time() - s["baslangic"] > OTURUM_SURE:
            oturumlar.pop(oid, None)
            return {**bitir(s, False), "adim": s["adim"], "ipucu": "Süre doldu."}
        veri = await istek.body()
        if not (1000 < len(veri) <= KARE_SINIRI) or not istek.headers.get("content-type", "").startswith("image/jpeg"):
            return hata("gecersiz_kare", "Kare okunamadı.", 422)
        try:
            c = await asyncio.to_thread(kare_coz, veri)
        except Exception:  # noqa: BLE001 — bozuk kare/model sorunu tek kareyi atlatır, doğrulamayı düşürmez
            c = {"yuz_sayisi": 0}
        del veri
        adim = s["adimlar"][s["adim"]]
        cevap = {"adim": s["adim"], "yuz": c["yuz_sayisi"] == 1, "bitti": False, "oran": 0.0}
        if c["yuz_sayisi"] != 1:
            cevap["ipucu"] = "Yüzünü çerçeveye al." if c["yuz_sayisi"] == 0 else "Çerçevede yalnızca sen ol."
            return cevap
        if c["genislik"] < EN_KUCUK_YUZ:
            cevap["ipucu"] = "Kameraya biraz yaklaş."
            return cevap
        # Aynı kişi: yüz boyutu adımlar arasında çok değişmemeli (fotoğraf/ekran değiştirmeye karşı kaba bir denetim)
        if s["genislik"] and not (0.6 < c["genislik"] / s["genislik"] < 1.6):
            cevap["ipucu"] = "Kameraya aynı uzaklıkta kal."
            return cevap
        yatay, dikey = c["yon"]
        if adim == "duz":
            if s["taban"] and abs(yatay - statistics.median(t[0] for t in s["taban"])) > YON_ESIGI / 2:
                cevap["ipucu"] = ADIM_METNI["duz"]
                return cevap
            s["taban"].append((yatay, dikey))
            s["genislik"] = s["genislik"] or c["genislik"]
            if len(s["yaslar"]) < YAS_ORNEGI:
                s["yaslar"].append(await asyncio.to_thread(yas_tahmini, c["img"], c["yuz"]))
            tamam = len(s["yaslar"]) >= YAS_ORNEGI
            cevap["oran"] = 1.0 if s["adim"] else len(s["yaslar"]) / YAS_ORNEGI
        else:
            ty = statistics.median(t[0] for t in s["taban"])
            td = statistics.median(t[1] for t in s["taban"])
            if adim == "yukari":
                fark, esik = td - dikey, YUKARI_ESIGI
            else:
                # Ön kamera bazı cihazlarda aynalı gelir: sol/sağın görüntüdeki işareti sabitlenmez; ilk yana dönüşün yönü kaydedilir,
                # ikincisi onun TERSİ olmak zorundadır (canlılık için asıl olan iki yöne de dönmek)
                isaret = s.get("yan_isaret")
                fark = (yatay - ty) * (isaret if isaret else 1)
                if isaret is None:
                    fark = abs(yatay - ty)
                elif adim != s["ilk_yan"]:
                    fark = -fark
                esik = YON_ESIGI
            cevap["oran"] = round(max(0.0, min(1.0, fark / esik)), 2)
            tamam = fark > esik
            if tamam and adim in ("sol", "sag") and s.get("yan_isaret") is None:
                s["yan_isaret"], s["ilk_yan"] = (1 if yatay > ty else -1), adim
        del c
        if not tamam:
            cevap["ipucu"] = ADIM_METNI[adim]
            return cevap
        s["adim"] += 1
        cevap["adim"] = s["adim"]
        if s["adim"] < len(s["adimlar"]):
            return cevap
        oturumlar.pop(oid, None)
        return {**cevap, **bitir(s, statistics.median(s["yaslar"]) >= ESIK_YAS)}
