"""Premium uçlarının denetimi: kapıyı aynı süreçte GEÇİCİ veritabanlarıyla açar (canlı kapı/abonelik veritabanına yazmaz).
Sahte bir API sunucusu X-Kaan-Plan başlığını yakalar. Çalıştırma: runtime/venv/bin/python -I products/kapi/premium_denetim.py"""
import json, math, os, re, sys, tempfile, threading, time, urllib.error, urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

T = tempfile.mkdtemp()
os.environ.update(KAAN_FIREBASE_YONETICI=f"{T}/yok.json", KAAN_EPOSTA_SAHTE=f"{T}/posta.jsonl", KAAN_KAPI_VT=f"{T}/kapi.sqlite3",
                  KAAN_GB_VT=f"{T}/gb.sqlite3", KAAN_PREMIUM_DB=f"{T}/abonelik.sqlite3", KAAN_KAPI_PORT="18759",
                  KAAN_API_ADRESI="http://127.0.0.1:18760", KAAN_ARTI_API_ADRESI="http://127.0.0.1:18761", KAAN_KAANQ_API_ADRESI="http://127.0.0.1:18762")
os.environ.pop("KAAN_PREMIUM_TEST", None)
sys.path.insert(0, str(Path(__file__).parent))
import uvicorn  # noqa: E402
import kapi  # noqa: E402

SAHTE = {"cikis": 50, "istem": 900}   # sahte API'nin döndüğü token_sayisi / istem_token (testler değiştirir)
gelen = []   # sahte API'nin gördüğü başlıklar
govdeler = []   # ... ve gövdeler


class Sahte(BaseHTTPRequestHandler):
    def do_POST(self):
        govde = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        gelen.append({**{k.lower(): v for k, v in self.headers.items()}, "_port": self.server.server_port})
        govdeler.append(govde)
        bitti = {"bitti": True, "token_sayisi": SAHTE["cikis"], "istem_token": SAHTE["istem"]}
        if govde.get("akis"):
            g = (f"data: {json.dumps({'parca': 'tamam metin'})}\n\n" + ("" if govde.get("bitti_yok") else f"data: {json.dumps(bitti)}\n\n")).encode()
            tur = "text/event-stream"
        else:
            g = json.dumps({"cevap": "tamam", **({} if govde.get("bitti_yok") else {k: v for k, v in bitti.items() if k != "bitti"})}).encode()
            tur = "application/json"
        self.send_response(200); self.send_header("Content-Type", tur); self.send_header("Content-Length", str(len(g))); self.end_headers()
        self.wfile.write(g)

    def log_message(self, *a):
        pass


for _p in (18760, 18761, 18762):   # 18760 ana API (v0.3), 18761 Artı API (v0.4), 18762 KaanQ API
    threading.Thread(target=HTTPServer(("127.0.0.1", _p), Sahte).serve_forever, daemon=True).start()
ADRES = "http://127.0.0.1:18759"
simdi = int(time.time())
for kid, rol, ozel in (("k_y", "yonetici", None), ("k_u", "kullanici", None), ("k_o", "yonetici", 5000)):
    kapi.vt.execute("INSERT INTO kullanicilar (id, ad, olusturma, rol, token_gunluk) VALUES (?, ?, ?, ?, ?)", (kid, kid, simdi, rol, ozel))
    kapi.vt.execute("INSERT INTO oturumlar (jeton_ozet, kullanici_id, olusturma, bitis) VALUES (?, ?, ?, ?)",
                    (kapi.ozet("jet_" + kid), kid, simdi, simdi + 86400))
threading.Thread(target=uvicorn.run, args=(kapi.app,), kwargs={"host": "127.0.0.1", "port": 18759, "log_level": "warning"}, daemon=True).start()
for _ in range(50):
    try:
        urllib.request.urlopen(ADRES + "/v1/ben")
    except urllib.error.HTTPError:
        break
    except OSError:
        time.sleep(0.1)


def istek(yol, kid=None, govde=None, basliklar=None):
    r = urllib.request.Request(ADRES + yol, data=json.dumps(govde).encode() if govde is not None else None,
                               headers={"Content-Type": "application/json", **({"Cookie": f"kaan_oturum=jet_{kid}"} if kid else {}), **(basliklar or {})},
                               method="POST" if govde is not None else "GET")
    try:
        with urllib.request.urlopen(r) as y:
            ham = y.read()
            return y.status, (json.loads(ham) if y.headers.get_content_type() == "application/json" else {})
    except urllib.error.HTTPError as h:
        return h.code, json.loads(h.read())


gecen = toplam = 0


def kontrol(ad, kosul, bilgi=None):
    global gecen, toplam
    toplam += 1
    gecen += bool(kosul)
    print(("✓ " if kosul else "✗ ") + ad + ("" if kosul else f"  → {bilgi}"))


kod = lambda d: d.get("hata", {}).get("kod")  # noqa: E731

s, d = istek("/v1/abonelik/durum")
kontrol("durum: oturumsuz 401", s == 401, d)
s, d = istek("/v1/abonelik/durum", "k_u")
kontrol("durum: ücretsiz, kayıt yok", s == 200 and d["plan"] == "ucretsiz" and d["durum"] is None and d["bitis"] is None
        and d["saglayici"] is None and {"alan": "pencere_sinir", "deger": 8000, "hazir": True} in d["ozellikler"] and {"alan": "hafta_sinir", "deger": 40000, "hazir": True} in d["ozellikler"] and not {"gunluk_token", "kaanq_gunluk_mesaj"} & {o["alan"] for o in d["ozellikler"]} and d["gorunen_ad"] == "Ücretsiz" and d["odeme_acik"] is False
        and d["urun_id"] is None and d["test_modu"] is False, d)
s, d = istek("/v1/abonelik/test-satin-al", "k_u", {})
kontrol("yönetici değil → 403", s == 403 and kod(d) == "yetki_yok", d)
s, d = istek("/v1/abonelik/test-satin-al", None, {})
kontrol("oturumsuz test-satin-al 401", s == 401, d)
s, d = istek("/v1/abonelik/test-satin-al", "k_y", {})
kontrol("yönetici ama test modu kapalı → 403", s == 403 and kod(d) == "test_modu_kapali", d)
s, d = istek("/v1/abonelik/durum", "k_y")
kontrol("test modu kapalıyken abonelik oluşmadı", d["plan"] == "ucretsiz", d)

os.environ["KAAN_PREMIUM_TEST"] = "1"
s, d = istek("/v1/abonelik/test-satin-al", "k_u", {})
kontrol("test modu açık ama yönetici değil → 403", s == 403, d)
s, d = istek("/v1/abonelik/test-satin-al", "k_y", {"plan": "altin"})
kontrol("geçersiz plan → 400 gecersiz_plan", s == 400 and kod(d) == "gecersiz_plan", d)
s, d = istek("/v1/abonelik/test-satin-al", "k_y", {"plan": "baslangic"})
kontrol("baslangic test aboneliği → 200", s == 200 and d["plan"] == "baslangic" and d["gorunen_ad"] == "Kaan Başlangıç"
        and d["saglayici"] == "test" and d["durum"] == "aktif" and d["test_modu"] is True, d)
s, d = istek("/v1/ben", "k_y")
kontrol("/v1/ben kota toplamı 24000 (Başlangıç pencere)", s == 200 and d["token_toplam"] == 24000 and d["kullanim"]["hafta"]["sinir"] == 120000, d)
gelen.clear()
istek("/v1/sohbet", "k_y", {"mesajlar": [{"rol": "kullanici", "icerik": "Merhaba"}]}, {"X-Kaan-Plan": "arti"})
kontrol("X-Kaan-Plan baslangic geçer (sahte arti yok sayıldı)", gelen and gelen[-1].get("x-kaan-plan") == "baslangic", gelen)
s, d = istek("/v1/abonelik/test-satin-al", "k_y", {})
kontrol("gövdesiz/boş → arti", s == 200 and d["plan"] == "arti" and d["gorunen_ad"] == "Kaan Artı", d)
s, d = istek("/v1/ben", "k_y")
kontrol("ikisi de varsa arti kazanır: 60000", d["token_toplam"] == 60000 and d["kullanim"]["hafta"]["sinir"] == 300000, d)
s, d = istek("/v1/abonelik/durum", "k_y")
kontrol("durum biçimi: planlar sırası ve ürün kimlikleri", [p["ad"] for p in d["planlar"]] == ["ucretsiz", "baslangic", "arti"]
        and [p["urun_id"] for p in d["planlar"]] == [None, "kaan_baslangic_aylik", "kaan_arti_aylik"]
        and d["ozellikler"] and {"alan", "deger", "hazir"} <= set(d["ozellikler"][0]) and d["odeme_acik"] is False, d)
kontrol("cevapta jeton/özet yok", "jeton" not in json.dumps(d) and "ozet" not in json.dumps(d), d)
gelen.clear()
istek("/v1/sohbet", "k_y", {"mesajlar": [{"rol": "kullanici", "icerik": "Merhaba"}]})
kontrol("X-Kaan-Plan arti geçer", gelen and gelen[-1].get("x-kaan-plan") == "arti", gelen)
s, d = istek("/v1/ben", "k_u")
kontrol("başka kullanıcı etkilenmez (8000)", d["token_toplam"] == 8000, d)
istek("/v1/abonelik/test-satin-al", "k_o", {})
s, d = istek("/v1/ben", "k_o")
kontrol("kişiye özel düşük hak ücretli planı düşürmez (Artı, token_gunluk 5000 → çarpan 1)", d["token_toplam"] == 60000 and d["kullanim"]["hafta"]["sinir"] == 300000, d)
kapi.vt.execute("UPDATE ayarlar SET deger='9000' WHERE anahtar='varsayilan_token'")
s, d = istek("/v1/ben", "k_u")
kontrol("ücretsizde panel ayarı çarpan olur (9000 / 45000)", d["token_toplam"] == 9000 and d["kullanim"]["pencere"]["sinir"] == 9000 and d["kullanim"]["hafta"]["sinir"] == 45000, d)
s, d = istek("/v1/ben", "k_y")
kontrol("panel ayarı ücretli planı etkilemez (Artı 60000)", d["token_toplam"] == 60000, d)
kapi.vt.execute("UPDATE ayarlar SET deger='8000' WHERE anahtar='varsayilan_token'")
# eski "premium" kaydı (kaan_premium_aylik) arti gibi davranır, kimlik hiçbir cevapta görünmez
from premium import abonelik  # noqa: E402
abonelik.kaydet("k_e", "test", "kaan_premium_aylik", "eski", "aktif", "2099-01-01T00:00:00+00:00", True)
kapi.vt.execute("INSERT INTO kullanicilar (id, ad, olusturma, rol) VALUES ('k_e','k_e',?, 'kullanici')", (simdi,))
kapi.vt.execute("INSERT INTO oturumlar (jeton_ozet, kullanici_id, olusturma, bitis) VALUES (?, 'k_e', ?, ?)", (kapi.ozet("jet_k_e"), simdi, simdi + 86400))
s, d = istek("/v1/ben", "k_e")
kontrol("eski premium kaydı arti gibi: 60000", d["token_toplam"] == 60000, d)
s, d = istek("/v1/abonelik/durum", "k_e")
kontrol("eski premium: plan arti, kaan_premium_aylik görünmez", d["plan"] == "arti" and "kaan_premium_aylik" not in json.dumps(d) and d["urun_id"] == "kaan_arti_aylik", d)

for yol in ("dogrula", "bildirim"):
    s, d = istek(f"/v1/abonelik/{yol}", "k_y", {"urun_id": "x", "jeton": "y"})
    kontrol(f"{yol}: 503 odeme_kapali", s == 503 and kod(d) == "odeme_kapali" and d["hata"]["mesaj"] == "Ödeme henüz açık değil.", d)
s, d = istek("/v1/abonelik/durum", "k_u")
kontrol("dogrula/bildirim hiçbir şey kaydetmedi", d["plan"] == "ucretsiz" and d["durum"] is None, d)

from premium import durum_endeksi  # noqa: E402
GERCEK = durum_endeksi.VERI_YOLU
durum_endeksi.VERI_YOLU = Path(T) / "yok.json"
s, d = istek("/v1/abonelik/durum-endeksi")
kontrol("durum-endeksi: veri dosyası yok → bekleniyor", s == 200 and d["durum"] == "bekleniyor" and "5 dükkânın" in d["mesaj"], d)
s, d = istek("/v1/abonelik/durum", "k_u")
kontrol("endeks yokken durum 200, ücretli fiyat_tl null, ücretsiz 0",
        s == 200 and [p["fiyat_tl"] for p in d["planlar"]] == [0, None, None], d)
durum_endeksi.VERI_YOLU = Path(T) / "bozuk.json"
Path(T, "bozuk.json").write_text("{bozuk")
s, d = istek("/v1/abonelik/durum-endeksi")
kontrol("bozuk veri → bekleniyor", s == 200 and d["durum"] == "bekleniyor", d)
s, d = istek("/v1/abonelik/durum", "k_u")
kontrol("bozuk veride durum 200, fiyat_tl null", s == 200 and [p["fiyat_tl"] for p in d["planlar"]] == [0, None, None], d)
temiz = {"baslangic_ayi": "2026-11", "dayanak": "deneme dayanağı",
         "fiyatlar": {"baslangic": {"referans": "tavuk dürüm", "tl": 249.99}, "arti": {"referans": "et dürüm", "tl": 449.99}},
         "tufe_aylik_degisim": [], "olcumler": [], "ayar": {"fiyat_donemi_ay": 3}}
Path(T, "temiz.json").write_text(json.dumps(temiz))
durum_endeksi.VERI_YOLU = Path(T) / "temiz.json"
s, d = istek("/v1/abonelik/durum-endeksi")
kontrol("durum-endeksi hazir: planlar, dayanak, gecmis", s == 200 and d["durum"] == "hazir" and d["dayanak"] and "yontem" in d
        and d["planlar"]["baslangic"]["guncel_fiyat"] == 249.99 and d["planlar"]["arti"]["guncel_fiyat"] == 449.99 and d["gecmis"], d)
s, d = istek("/v1/abonelik/durum", "k_u")
kontrol("fiyat_tl: 0 / 249.99 / 449.99", s == 200 and [p["fiyat_tl"] for p in d["planlar"]] == [0, 249.99, 449.99], d)
durum_endeksi.VERI_YOLU = GERCEK
s, d = istek("/v1/abonelik/durum-endeksi")
kontrol("gerçek veri dosyası hazir döner", s == 200 and d["durum"] == "hazir" and "planlar" in d and "dayanak" in d, d)

# sohbet: sahte başlık API'ye geçmemeli, kapının kendi plan başlığı konmalı
sohbet = {"mesajlar": [{"rol": "kullanici", "icerik": "Merhaba"}]}
gelen.clear()
s, _ = istek("/v1/sohbet", "k_u", sohbet, {"X-Kaan-Plan": "premium"})
kontrol("sohbet ücretsiz: sahte X-Kaan-Plan yok sayıldı", s == 200 and gelen and gelen[-1].get("x-kaan-plan") == "ucretsiz", gelen)
gelen.clear()
s, _ = istek("/v1/sohbet", "k_y", sohbet, {"x-kaan-plan": "ucretsiz"})
kontrol("sohbet arti: kapı kendi başlığını koyar", s == 200 and gelen and gelen[-1].get("x-kaan-plan") == "arti", gelen)
kontrol("sohbet arti → Kaan 0.4 (18761)", gelen and gelen[-1]["_port"] == 18761, gelen)
gelen.clear()
istek("/v1/sohbet", "k_u", sohbet)
kontrol("sohbet ücretsiz de Kaan 0.4 (18761): erken_erisim yönlendirmeyi etkilemez", gelen and gelen[-1]["_port"] == 18761, gelen)
kapi.vt.execute("INSERT INTO kullanicilar (id, ad, olusturma, rol) VALUES ('k_b', 'k_b', ?, 'kullanici')", (simdi,))
kapi.vt.execute("INSERT INTO oturumlar (jeton_ozet, kullanici_id, olusturma, bitis) VALUES (?, ?, ?, ?)", (kapi.ozet("jet_k_b"), "k_b", simdi, simdi + 86400))
abonelik.kaydet("k_b", "test", "test_baslangic", "jeton-k_b", "aktif", "2099-01-01T00:00:00+00:00", True)
gelen.clear()
istek("/v1/sohbet", "k_b", sohbet)
kontrol("sohbet baslangic → Kaan 0.4 (erken erişim yok ama yönlendirme aynı)", gelen and gelen[-1]["_port"] == 18761 and gelen[-1].get("x-kaan-plan") == "baslangic", gelen)
import hak as _hak  # noqa: E402
_hak.ARTI_API_ADRESI = "http://127.0.0.1:18763"   # kapalı port: Artı API düştü
gelen.clear()
s, _ = istek("/v1/sohbet", "k_y", sohbet)
kontrol("Kaan 0.4 kapalı → sessizce 0.3.3 (18760)", s == 200 and gelen and gelen[-1]["_port"] == 18760, (s, gelen))
_hak.ARTI_API_ADRESI = "http://127.0.0.1:18761"

# belge analizi + birim: akışlı/akışsız, bitti olayı var/yok; birim = ceil((cevap + istem/4) × 3) (kaan → 8756)
import hak  # noqa: E402
giris = hak.tok.say("Merhaba")
birim = lambda cikis, istem, carpan: math.ceil((cikis + istem / 4) * carpan)  # noqa: E731
yedek_akissiz = birim(hak.tok.say("tamam"), giris, 3)         # bitti yoksa: tokenizer ile cevap metni + son kullanıcı mesajı
yedek_akisli = birim(hak.tok.say("tamam metin"), giris, 3)


def kullanici_ac(kid, ozel=None):
    kapi.vt.execute("INSERT INTO kullanicilar (id, ad, olusturma, rol, token_gunluk) VALUES (?, ?, ?, 'kullanici', ?)", (kid, kid, simdi, ozel))
    kapi.vt.execute("INSERT INTO oturumlar (jeton_ozet, kullanici_id, olusturma, bitis) VALUES (?, ?, ?, ?)", (kapi.ozet("jet_" + kid), kid, simdi, simdi + 86400))


def harcanan(kid, **ek):
    kullanici_ac(kid)
    s, _ = istek("/v1/sohbet", kid, {"mesajlar": [{"rol": "kullanici", "icerik": "Merhaba"}], **ek})
    time.sleep(0.3)   # akışta düşüm akış kapanınca yapılır
    return s, istek("/v1/ben", kid)[1]["token_kullanilan"]


for ad, ek, beklenen in (
        ("akışsız belgesiz: (50 + 900/4) × 3", {}, 825),
        ("akışsız belgeli: aynı birim", {"belge_id": "b1"}, 825),
        ("akışsız belgeli, bitti yok: yedek sayım", {"belge_id": "b1", "bitti_yok": True}, yedek_akissiz),
        ("akışsız boş belge_id: belgesiz sayılır", {"belge_id": "  "}, 825),
        ("akışlı belgesiz: (50 + 900/4) × 3", {"akis": True}, 825),
        ("akışlı belgeli: aynı birim", {"akis": True, "belge_id": "b1"}, 825),
        ("akışlı belgeli, bitti yok: yedek sayım", {"akis": True, "belge_id": "b1", "bitti_yok": True}, yedek_akisli)):
    govdeler.clear()
    s, n = harcanan("k_b" + str(abs(hash(ad)) % 10**8), **ek)
    kontrol(ad, s == 200 and n == beklenen, (s, n, beklenen))
govdeler.clear()
harcanan("k_bx", belge_id="b9")
kontrol("belge_id API'ye ulaşıyor", govdeler and govdeler[-1].get("belge_id") == "b9", govdeler)

# ---- model seçici
def kirpildi_basligi(kid, govde):
    r = urllib.request.Request(ADRES + "/v1/sohbet", data=json.dumps(govde).encode(), method="POST",
                               headers={"Content-Type": "application/json", "Cookie": f"kaan_oturum=jet_{kid}"})
    with urllib.request.urlopen(r) as y:
        return y.headers.get("X-Kapi-Kirpildi")


def olaylar(kid):
    return [tuple(r) for r in kapi.vt.execute("SELECT model, birim FROM kullanim_olay WHERE kullanici_id=? ORDER BY zaman, rowid", (kid,))]


mesaj = [{"rol": "kullanici", "icerik": "Merhaba"}]
kullanici_ac("q_u")
for ad, ek, port in (("kaanq-1", {"model": "kaanq-1"}, 18762), ("kaan", {"model": "kaan"}, 18761), ("kaan-0.3.3", {"model": "kaan-0.3.3"}, 18760),
                     ("model alanı hiç yok", {}, 18761), ("bilinmeyen model", {"model": "gpt"}, 18761), ("model liste (geçersiz tür)", {"model": ["kaanq-1"]}, 18761)):
    gelen.clear(); govdeler.clear()
    s, _ = istek("/v1/sohbet", "q_u", {"mesajlar": mesaj, **ek})
    kontrol(f"yönlendirme: {ad} → {port}, gövdede model yok", s == 200 and gelen and gelen[-1]["_port"] == port and "model" not in govdeler[-1], (s, gelen, govdeler))
gelen.clear()
istek("/v1/sohbet", "k_b", {"mesajlar": mesaj, "model": "kaan-0.3.3"})
kontrol("yönlendirme: Başlangıç da 0.3.3'ü seçebilir (18760), Artı ile aynı kural", gelen[-1]["_port"] == 18760, gelen)
# birim: çarpanlar (her biri taze kullanıcı; sahte API 50 cevap / 900 istem)
for ad, ek, beklenen in (("×1 (Kaan 0.3.3)", {"model": "kaan-0.3.3"}, 275), ("×3 (Kaan 0.4)", {"model": "kaan"}, 825), ("×10 (KaanQ)", {"model": "kaanq-1"}, 2750),
                         ("×10 KaanQ akışlı", {"model": "kaanq-1", "akis": True}, 2750)):
    s, n = harcanan("b_" + ad[:2] + str(abs(hash(ad)) % 10**6), **ek)
    kontrol(f"birim {ad}: {beklenen}", s == 200 and n == beklenen, (s, n))
SAHTE.update(cikis=10, istem=1001)
s, n = harcanan("b_ceil", model="kaan")
kontrol("birim: istem/4 ve yukarı yuvarlama: ceil((10 + 250,25) × 3) = 781", n == 781, n)
SAHTE.update(cikis=0, istem=0)
s, n = harcanan("b_sifir", model="kaan")
kontrol("API 0/0 döndürürse birim 0, pencere başlamaz", n == 0 and olaylar("b_sifir") == []
        and istek("/v1/ben", "b_sifir")[1]["kullanim"]["pencere"]["yenilenme"] is None, n)
SAHTE.update(cikis=50, istem=900)
_hak.ARTI_API_ADRESI = "http://127.0.0.1:18763"
gelen.clear()
s, n = harcanan("b_dus", model="kaan")
kontrol("Kaan 0.4 kapalıyken 0.3.3'e düşüş ×1: 275", s == 200 and gelen[-1]["_port"] == 18760 and n == 275, (s, n, gelen))
_hak.ARTI_API_ADRESI = "http://127.0.0.1:18761"
# konu süzgeci: birim 0, olay yok, pencere başlamaz
kullanici_ac("b_konu")
gelen.clear()
s, d = istek("/v1/sohbet", "b_konu", {"mesajlar": [{"rol": "kullanici", "icerik": "Erdoğan hakkında ne düşünüyorsun"}]})
kontrol("konu süzgeci cevabı: API'ye gitmez, birim 0, pencere başlamaz", s == 200 and not gelen and olaylar("b_konu") == []
        and istek("/v1/ben", "b_konu")[1]["kullanim"]["pencere"]["yenilenme"] is None, (s, gelen))
# olaylar: model + birim yazılır, metin yok
kontrol("kullanim_olay: (model, birim) yazılır", olaylar("b_dus") == [("kaan", 275)], olaylar("b_dus"))
kontrol("kullanim_olay'da metin sütunu yok", [r["name"] for r in kapi.vt.execute("PRAGMA table_info(kullanim_olay)")] == ["kullanici_id", "zaman", "model", "birim"])
kontrol("eski günlük kullanim tablosu yazılmaya devam ediyor", kapi.vt.execute("SELECT mesaj FROM kullanim WHERE kullanici_id='b_dus'").fetchone()[0] == 1)
kontrol("kaanq_kullanim artık yazılmıyor", kapi.vt.execute("SELECT COUNT(*) FROM kaanq_kullanim").fetchone()[0] == 0)

# ---- /v1/ben ve /v1/abonelik/modeller
s, d = istek("/v1/ben", "q_u")
ku = d["kullanim"]
kontrol("/v1/ben: kullanim ve eski alanlar birlikte", s == 200 and {"token_toplam", "token_kalan", "token_kullanilan", "tahmini_cevap", "yenilenme", "mesaj_bugun"} <= set(d)
        and set(ku) == {"pencere", "hafta"} and set(ku["pencere"]) == {"kullanilan", "sinir", "yuzde", "yenilenme"}
        and d["token_toplam"] == ku["pencere"]["sinir"] == 8000 and d["token_kullanilan"] == ku["pencere"]["kullanilan"]
        and d["token_kalan"] == 8000 - ku["pencere"]["kullanilan"] and d["yenilenme"] == ku["pencere"]["yenilenme"] and d["mesaj_bugun"] == 6
        and ku["hafta"]["sinir"] == 40000 and ku["pencere"]["yuzde"] == ku["pencere"]["kullanilan"] * 100 // 8000, d)
kontrol("kullanim saatleri İstanbul ISO (+03:00), pencere ≈ şimdi + 5 sa", ku["pencere"]["yenilenme"].endswith("+03:00") and ku["hafta"]["yenilenme"].endswith("+03:00")
        and abs(datetime.fromisoformat(ku["pencere"]["yenilenme"]).timestamp() - (simdi + 5 * 3600)) < 120
        and abs(datetime.fromisoformat(ku["hafta"]["yenilenme"]).timestamp() - (simdi + 7 * 86400)) < 120, ku)
kullanici_ac("b_bos")
s, d = istek("/v1/ben", "b_bos")
kontrol("pencere etkin değilken kullanilan 0, yenilenme null; eski yenilenme şimdi + 5 sa",
        d["kullanim"]["pencere"] == {"kullanilan": 0, "sinir": 8000, "yuzde": 0, "yenilenme": None}
        and abs(datetime.fromisoformat(d["yenilenme"]).timestamp() - (simdi + 5 * 3600)) < 120, d)
s, d = istek("/v1/abonelik/modeller")
kontrol("modeller: girişsiz 401", s == 401 and kod(d) == "giris_gerekli", d)
s, d = istek("/v1/abonelik/modeller", "q_u")
q = {m["kimlik"]: m for m in d.get("modeller", [])}
kontrol("modeller: 3 model, sıra, hepsi açık, çarpanlar 3/1/10", s == 200 and [m["kimlik"] for m in d["modeller"]] == ["kaan", "kaan-0.3.3", "kaanq-1"]
        and all(m["acik"] is True for m in d["modeller"]) and [m["carpan"] for m in d["modeller"]] == [3, 1, 10]
        and [m["ad"] for m in d["modeller"]] == ["Kaan 0.4", "Kaan 0.3.3", "KaanQ"] and set(d["kullanim"]) == {"pencere", "hafta"}, d)
kontrol("modeller: efor ve plan sınırları aynen", d["plan"] == "ucretsiz" and d["efor"]["en_fazla"] == 2 and d["efor"]["varsayilan"] == 2 and len(d["efor"]["duraklar"]) == 4
        and d["efor"]["plan_sinirlari"][1] == {"plan": "arti", "gorunen_ad": "Kaan Artı", "efor": 4}, d)
kontrol("modeller: gunluk/kalan null (eski istemci uyumu)", all(m["gunluk"] is None and m["kalan"] is None for m in d["modeller"]), d)
kontrol("kartlarda 'sıfırdan' yalnız Kaan'da, taban model adı yok", "sıfırdan" in q["kaan"]["aciklama"].lower() and "sıfırdan" not in q["kaanq-1"]["aciklama"].lower()
        and "sıfırdan" not in q["kaan-0.3.3"]["aciklama"].lower() and "llama" not in json.dumps(d).lower() and "qwen" not in json.dumps(d).lower(), d)
s, d = istek("/v1/abonelik/modeller", "k_y")
kontrol("modeller Artı: en_fazla 4, kullanim sınırı 60000", d["plan"] == "arti" and d["efor"]["en_fazla"] == 4 and d["kullanim"]["pencere"]["sinir"] == 60000, d)
s, d = istek("/v1/abonelik/durum", "k_b")
kontrol("durum ozellikler: baslangic pencere/hafta 24000/120000, eski alanlar yok", {"alan": "pencere_sinir", "deger": 24000, "hazir": True} in d["ozellikler"]
        and {"alan": "hafta_sinir", "deger": 120000, "hazir": True} in d["ozellikler"] and "gunluk_token" not in json.dumps(d) and "kaanq_gunluk_mesaj" not in json.dumps(d)
        and [p["ozellikler"][1]["alan"] for p in d["planlar"]] == ["hafta_sinir"] * 3, d)

# ---- kişi çarpanı
kullanici_ac("c_kisi", 20100)
s, d = istek("/v1/ben", "c_kisi")
kontrol("kisi_carpani: token_gunluk 20100 → ×2,5125 (pencere 20100, hafta 100500)", d["kullanim"]["pencere"]["sinir"] == 20100 and d["kullanim"]["hafta"]["sinir"] == 100500, d)

# ---- istek öncesi: kırpma ve 403
kullanici_ac("s_kirp", 100)   # kişi çarpanı 0,0125 → ücretsiz pencere 100
istem = hak.tok.say("Merhaba")
govdeler.clear()
bas = kirpildi_basligi("s_kirp", {"mesajlar": mesaj, "model": "kaan-0.3.3", "en_fazla_token": 300})
kontrol("sınıra yakın: en_fazla_token kırpılır, X-Kapi-Kirpildi", bas == "1" and govdeler[-1]["en_fazla_token"] == math.floor(100 - istem / 4), (bas, govdeler[-1]))
kullanici_ac("s_kirp3", 1000)
govdeler.clear()
kirpildi_basligi("s_kirp3", {"mesajlar": mesaj, "model": "kaan", "en_fazla_token": 500})
kontrol("kırpma çarpanı bölünür: ×3 → floor(1000/3 − istem/4)", govdeler[-1]["en_fazla_token"] == math.floor(1000 / 3 - istem / 4), govdeler[-1])
kullanici_ac("s_uzun", 1000)
govdeler.clear()
bas = kirpildi_basligi("s_uzun", {"mesajlar": [{"rol": "kullanici", "icerik": "Merhaba"}, {"rol": "kaan", "icerik": "tamam " * 3000}, {"rol": "kullanici", "icerik": "Merhaba"}],
                                 "model": "kaan-0.3.3", "en_fazla_token": 300})
uzun = hak.tok.say("Merhaba") * 2 + hak.tok.say("tamam " * 3000)
kontrol("tahmini istem TÜM mesajlardan (geçmiş dahil)", bas == "1" and govdeler[-1]["en_fazla_token"] == math.floor(1000 - uzun / 4) and 20 <= govdeler[-1]["en_fazla_token"] < 300, (govdeler[-1], uzun))


def pencere_ayarla(kid, pencere=None, hafta=None, birim_pencere=0, birim_hafta=0):
    """DB'de pencere başlangıcını ve olayı kur: (şimdiden kaç sn önce başladı, o penceredeki birim)."""
    t = int(hak.simdi())
    for tur, ne, b in (("pencere", pencere, birim_pencere), ("hafta", hafta, birim_hafta)):
        if ne is not None:
            kapi.vt.execute("INSERT OR REPLACE INTO kullanim_pencere VALUES (?, ?, ?)", (kid, tur, t - ne))
            if b:
                kapi.vt.execute("INSERT INTO kullanim_olay VALUES (?, ?, 'kaan', ?)", (kid, t - ne + 1, b))


kullanici_ac("s_dolu")
pencere_ayarla("s_dolu", pencere=3600, hafta=3600, birim_pencere=7990)
gelen.clear()
s, d = istek("/v1/sohbet", "s_dolu", {"mesajlar": mesaj, "model": "kaan-0.3.3"})
h = d.get("hata", {})
kontrol("sınırda: 403 kota_doldu, tur pencere, mesaj 'X sa [Y dk] sonra yenilenir', yenilenme ISO, API'ye gitmedi",
        s == 403 and h.get("kod") == "kota_doldu" and h["tur"] == "pencere" and h["plan"] == "ucretsiz"
        and re.fullmatch(r"Kullanım sınırına ulaştın; \d+ sa( \d+ dk)? sonra yenilenir\.", h["mesaj"]) and " 0 dk" not in h["mesaj"] and h["yenilenme"].endswith("+03:00") and not gelen, (s, d, gelen))
kontrol("403 sonrası birim harcanmadı", olaylar("s_dolu") == [("kaan", 7990)], olaylar("s_dolu"))
kullanici_ac("s_dk")
pencere_ayarla("s_dk", pencere=5 * 3600 - 25 * 60, hafta=5 * 3600, birim_pencere=8000)
s, d = istek("/v1/sohbet", "s_dk", {"mesajlar": mesaj})
kontrol("1 saatten az kaldıysa 'Y dk' (sa yok)", s == 403 and "25 dk sonra" in d["hata"]["mesaj"] and " sa " not in d["hata"]["mesaj"], d)
kullanici_ac("s_hafta")
pencere_ayarla("s_hafta", pencere=6 * 3600, hafta=86400, birim_hafta=40000)   # pencere 6 sa önce bitti (boş); hafta dolu
gelen.clear()
s, d = istek("/v1/sohbet", "s_hafta", {"mesajlar": mesaj})
h = d.get("hata", {})
ben = istek("/v1/ben", "s_hafta")[1]["kullanim"]
kontrol("hafta tavanı ayrı: pencere boş, hafta dolu → 403 tur hafta, '6 gün'", s == 403 and h.get("tur") == "hafta" and "6 gün sonra yenilenir" in h["mesaj"] and not gelen
        and ben["pencere"]["kullanilan"] == 0 and ben["pencere"]["yenilenme"] is None and ben["hafta"]["kullanilan"] == 40000 and ben["hafta"]["yuzde"] == 100, (d, ben))
kullanici_ac("s_ikisi")
pencere_ayarla("s_ikisi", pencere=3600, hafta=86400, birim_pencere=8000, birim_hafta=0)
kapi.vt.execute("INSERT INTO kullanim_olay VALUES ('s_ikisi', ?, 'kaan', 32000)", (int(hak.simdi()) - 86400 + 5,))
s, d = istek("/v1/sohbet", "s_ikisi", {"mesajlar": mesaj})
kontrol("ikisi de dolu → daha geç yenilenen (hafta) bildirilir", s == 403 and d["hata"]["tur"] == "hafta", d)
kullanici_ac("s_pdolu_hbos")
pencere_ayarla("s_pdolu_hbos", pencere=3600, hafta=3600, birim_pencere=8000)
s, d = istek("/v1/sohbet", "s_pdolu_hbos", {"mesajlar": mesaj})
kontrol("pencere dolu, hafta boş → tur pencere", s == 403 and d["hata"]["tur"] == "pencere", d)

# ---- zaman: pencere ilk istekte başlar, 5 saat sonra sıfırlanır
kullanici_ac("z_u")
ben = istek("/v1/ben", "z_u")[1]["kullanim"]
kontrol("pencere başlamadan: yenilenme null", ben["pencere"]["yenilenme"] is None and ben["hafta"]["yenilenme"] is None, ben)
istek("/v1/sohbet", "z_u", {"mesajlar": mesaj, "model": "kaan-0.3.3"})
b1 = istek("/v1/ben", "z_u")[1]["kullanim"]
bas1 = kapi.vt.execute("SELECT baslangic FROM kullanim_pencere WHERE kullanici_id='z_u' AND tur='pencere'").fetchone()[0]
kontrol("ilk istekte başladı: kullanilan 275, yenilenme = başlangıç + 5 sa", b1["pencere"]["kullanilan"] == 275
        and datetime.fromisoformat(b1["pencere"]["yenilenme"]).timestamp() == bas1 + 5 * 3600, b1)
SAAT = [0]
_hak.simdi = lambda: time.time() + SAAT[0]
SAAT[0] = 5 * 3600 - 60
istek("/v1/sohbet", "z_u", {"mesajlar": mesaj, "model": "kaan-0.3.3"})
b2 = istek("/v1/ben", "z_u")[1]["kullanim"]["pencere"]
kontrol("5 saatten önce: aynı pencere, toplam 550", b2["kullanilan"] == 550 and b2["yenilenme"] == b1["pencere"]["yenilenme"], b2)
SAAT[0] = 5 * 3600 + 120
b3 = istek("/v1/ben", "z_u")[1]["kullanim"]
kontrol("5 saat sonra: pencere sıfırlanır (0, yenilenme null), hafta sürer (550)", b3["pencere"]["kullanilan"] == 0 and b3["pencere"]["yenilenme"] is None and b3["hafta"]["kullanilan"] == 550, b3)
istek("/v1/sohbet", "z_u", {"mesajlar": mesaj, "model": "kaan-0.3.3"})
b4 = istek("/v1/ben", "z_u")[1]["kullanim"]
kontrol("yeni istek yeni pencere başlatır (275), hafta birikir (825)", b4["pencere"]["kullanilan"] == 275 and b4["hafta"]["kullanilan"] == 825
        and datetime.fromisoformat(b4["pencere"]["yenilenme"]).timestamp() > datetime.fromisoformat(b1["pencere"]["yenilenme"]).timestamp(), b4)
kapi.vt.execute("UPDATE kullanim_olay SET zaman=? WHERE kullanici_id='z_u'", (int(hak.simdi()) - 9 * 86400,))
istek("/v1/sohbet", "z_u", {"mesajlar": mesaj, "model": "kaan-0.3.3"})
kontrol("8 günden eski olaylar silinir", kapi.vt.execute("SELECT COUNT(*) FROM kullanim_olay WHERE zaman<?", (int(hak.simdi()) - 8 * 86400,)).fetchone()[0] == 0)

# efor
kullanici_ac("e_u")
for ad, ek, var, deger in (("efor=4, en_fazla_token yok → gövdede en_fazla_token YOK", {"efor": 4}, False, None),
                           ("efor yok → bugünkü gibi en_fazla_token=120", {}, True, 120),
                           ("efor geçersiz (true) → yok sayılır, en_fazla_token=120, efor silinmez", {"efor": True}, True, 120),
                           ("efor=3 ama istemci en_fazla_token=50 → 50", {"efor": 3, "en_fazla_token": 50}, True, 50)):
    govdeler.clear()
    istek("/v1/sohbet", "e_u", {"mesajlar": mesaj, **ek})
    g = govdeler[-1]
    kontrol(ad, ("en_fazla_token" in g) == var and g.get("en_fazla_token") == deger and g.get("efor") == ek.get("efor"), g)
kullanici_ac("e_az", 100)
govdeler.clear()
bas = kirpildi_basligi("e_az", {"mesajlar": mesaj, "efor": 4})
g = govdeler[-1]
kontrol("hak az, efor=4 → en_fazla_token=floor(kalan/3 − istem/4) + X-Kapi-Kirpildi", bas == "1" and g["en_fazla_token"] == math.floor(100 / 3 - giris / 4), (bas, g))
kullanici_ac("e_bol")
kontrol("hak bol → X-Kapi-Kirpildi yok", kirpildi_basligi("e_bol", {"mesajlar": mesaj, "efor": 4}) is None)
print(f"{gecen}/{toplam}")
sys.exit(0 if gecen == toplam else 1)
