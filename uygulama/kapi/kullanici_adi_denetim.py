"""Kullanıcı adı uçlarının denetimi: kapıyı aynı süreçte geçici veritabanıyla açar, iki hesapla dener.
Çalıştırma: runtime/venv/bin/python -I products/kapi/kullanici_adi_denetim.py"""
import json, os, sys, tempfile, threading, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

T = tempfile.mkdtemp()
os.environ.update(KAAN_FIREBASE_YONETICI=f"{T}/yok.json", KAAN_EPOSTA_SAHTE=f"{T}/posta.jsonl", KAAN_KAPI_VT=f"{T}/kapi.sqlite3",
                  KAAN_GB_VT=f"{T}/gb.sqlite3", KAAN_KAPI_PORT="18757", KAAN_API_ADRESI="http://127.0.0.1:9")
sys.path.insert(0, str(Path(__file__).parent))
import uvicorn  # noqa: E402
import kapi  # noqa: E402

ADRES = "http://127.0.0.1:18757"
simdi = int(time.time())
for kid in ("k_a", "k_b"):
    kapi.vt.execute("INSERT INTO kullanicilar (id, ad, olusturma, rol) VALUES (?, ?, ?, 'kullanici')", (kid, kid, simdi))
    kapi.vt.execute("INSERT INTO oturumlar (jeton_ozet, kullanici_id, olusturma, bitis) VALUES (?, ?, ?, ?)",
                    (kapi.ozet("jet_" + kid), kid, simdi, simdi + 86400))

threading.Thread(target=uvicorn.run, args=(kapi.app,), kwargs={"host": "127.0.0.1", "port": 18757, "log_level": "warning"}, daemon=True).start()
for _ in range(50):
    try:
        urllib.request.urlopen(ADRES + "/v1/ben")
    except urllib.error.HTTPError:
        break
    except OSError:
        time.sleep(0.1)


def istek(yol, kid=None, govde=None):
    r = urllib.request.Request(ADRES + yol, data=json.dumps(govde).encode() if govde is not None else None,
                               headers={"Content-Type": "application/json", **({"Cookie": f"kaan_oturum=jet_{kid}"} if kid else {})},
                               method="POST" if govde is not None else "GET")
    try:
        with urllib.request.urlopen(r) as y:
            return y.status, json.loads(y.read())
    except urllib.error.HTTPError as h:
        return h.code, json.loads(h.read())


gecen = toplam = 0


def kontrol(ad, kosul, bilgi=None):
    global gecen, toplam
    toplam += 1
    gecen += bool(kosul)
    print(("✓ " if kosul else "✗ ") + ad + ("" if kosul else f"  → {bilgi}"))


uygun = lambda ad, kid="k_a": istek("/v1/oturum/kullanici-adi?ad=" + urllib.parse.quote(ad), kid)  # noqa: E731
s, d = uygun("x", None)
kontrol("girişsiz uygunluk sorusu 401", s == 401, d)
s, d = istek("/v1/ben", "k_a")
kontrol("/v1/ben kullanici_adi alanı boş", s == 200 and d["kullanici"]["kullanici_adi"] is None, d)
s, d = uygun("Işıl.Kaya")
kontrol("uygun ad + Türkçe küçültme", d == {"ad": "ışıl.kaya", "uygun": True, "neden": None}, d)
s, d = uygun("kaan")
kontrol("ayrılmış ad reddedilir", not d["uygun"] and "ayrılmış" in d["neden"], d)
s, d = istek("/v1/oturum/kullanici-adi", "k_a", {"ad": "ab"})
kontrol("kısa ad kaydedilmez (422)", s == 422 and d["hata"]["kod"] == "gecersiz_kullanici_adi", d)
s, d = istek("/v1/oturum/kullanici-adi", "k_a", {"ad": "@Işıl.Kaya"})
kontrol("ilk ad kaydedilir", s == 200 and d["kullanici_adi"] == "ışıl.kaya", d)
s, d = istek("/v1/ben", "k_a")
kontrol("/v1/ben yeni adı döner", d["kullanici"]["kullanici_adi"] == "ışıl.kaya", d)
s, d = uygun("ışıl.kaya", "k_b")
kontrol("başkası için alınmış görünür", not d["uygun"] and d["neden"] == "Bu ad alınmış.", d)
s, d = uygun("ışıl.kaya", "k_a")
kontrol("sahibine kendi adı uygun görünür", d["uygun"], d)
s, d = istek("/v1/oturum/kullanici-adi", "k_b", {"ad": "IŞIL.KAYA"})
kontrol("aynı ad ikinci hesaba verilmez (409)", s == 409 and d["hata"]["kod"] == "alinmis", d)
s, d = istek("/v1/oturum/kullanici-adi", "k_a", {"ad": "isil"})
kontrol("7 gün dolmadan değiştirilemez (429)", s == 429 and d["hata"]["kod"] == "cok_erken" and "7 gün" in d["hata"]["mesaj"], d)
kapi.vt.execute("UPDATE kullanicilar SET kullanici_adi_zaman=? WHERE id='k_a'", (simdi - 8 * 86400,))
s, d = istek("/v1/oturum/kullanici-adi", "k_a", {"ad": "isil"})
kontrol("7 gün sonra değiştirilebilir", s == 200 and d["kullanici_adi"] == "isil", d)
s, d = istek("/v1/oturum/kullanici-adi", "k_b", {"ad": "ışıl.kaya"})
kontrol("bırakılan ad 30 gün başkasına verilmez", s == 409, d)
kapi.vt.execute("UPDATE kullanicilar SET kullanici_adi_zaman=? WHERE id='k_a'", (simdi - 8 * 86400,))
s, d = istek("/v1/oturum/kullanici-adi", "k_a", {"ad": "ışıl.kaya"})
kontrol("sahibi eski adına dönebilir", s == 200 and d["kullanici_adi"] == "ışıl.kaya", d)
s, d = istek("/v1/oturum/kullanici-adi", "k_b", {"ad": "isil"})
kontrol("…ama az önce bıraktığı ad da 30 gün korunur", s == 409, d)
print(f"\n{gecen}/{toplam} denetim geçti")
sys.exit(0 if gecen == toplam else 1)
