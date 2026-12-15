"""Köprü uçlarının denetimi: kapıyı aynı süreçte geçici veritabanıyla açar, iki hesapla dener.
Çalıştırma: runtime/venv/bin/python -I products/kapi/kopru_denetim.py"""
import json, os, sys, tempfile, threading, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

T = tempfile.mkdtemp()
os.environ.update(KAAN_FIREBASE_YONETICI=f"{T}/yok.json", KAAN_EPOSTA_SAHTE=f"{T}/posta.jsonl", KAAN_KAPI_VT=f"{T}/kapi.sqlite3",
                  KAAN_GB_VT=f"{T}/gb.sqlite3", KAAN_KAPI_PORT="18758", KAAN_API_ADRESI="http://127.0.0.1:9")
sys.path.insert(0, str(Path(__file__).parent))
import uvicorn  # noqa: E402
import kapi  # noqa: E402

ADRES = "http://127.0.0.1:18758"
simdi = int(time.time())
for kid in ("k_a", "k_b"):
    kapi.vt.execute("INSERT INTO kullanicilar (id, ad, olusturma, rol) VALUES (?, ?, ?, 'kullanici')", (kid, kid, simdi))
    kapi.vt.execute("INSERT INTO oturumlar (jeton_ozet, kullanici_id, olusturma, bitis) VALUES (?, ?, ?, ?)",
                    (kapi.ozet("jet_" + kid), kid, simdi, simdi + 86400))

threading.Thread(target=uvicorn.run, args=(kapi.app,), kwargs={"host": "127.0.0.1", "port": 18758, "log_level": "warning"}, daemon=True).start()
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



s, d = istek("/v1/kopru", None, {})
kontrol("girişsiz köprü açılamaz", s == 401, d)
s, d = istek("/v1/kopru", "k_a", {})
b = d.get("belirtec", "")
kontrol("köprü açılır", s == 200 and len(b) >= 20, d)
s, d = istek(f"/v1/kopru/{b}/site", None, {"tur": "soru", "metin": "Merhaba"})
kontrol("uygulama çerezsiz soru yazar", s == 200, d)
s, d = istek(f"/v1/kopru/{b}/site", "k_b")
kontrol("başkası site kuyruğunu okuyamaz", s == 403, d)
s, d = istek(f"/v1/kopru/{b}/site", "k_a")
kontrol("sahibi soruyu okur", d["mesajlar"] == [{"tur": "soru", "metin": "Merhaba"}], d)
s, d = istek(f"/v1/kopru/{b}/uygulama", None, {"tur": "cevap", "metin": "x"})
kontrol("çerezsiz cevap yazılamaz", s == 403, d)
s, d = istek(f"/v1/kopru/{b}/uygulama", "k_a", {"tur": "soru", "metin": "x"})
kontrol("yanlış tür reddedilir", s == 400, d)
sonuc = {}
t = threading.Thread(target=lambda: sonuc.update(r=istek(f"/v1/kopru/{b}/uygulama")))
t0 = time.time(); t.start(); time.sleep(0.4)
istek(f"/v1/kopru/{b}/uygulama", "k_a", {"tur": "cevap", "metin": "Selam"})
t.join(5)
kontrol("bekleyen okuyucu cevabı hemen alır", sonuc.get("r", (0, {}))[1].get("mesajlar") == [{"tur": "cevap", "metin": "Selam"}] and time.time() - t0 < 3, sonuc)
s, d = istek("/v1/kopru/yok_boyle_bir_belirtec_000/site", None, {"tur": "soru", "metin": "x"})
kontrol("bilinmeyen belirteç 404", s == 404, d)
for _ in range(3):
    istek("/v1/kopru", "k_a", {})
s, d = istek(f"/v1/kopru/{b}/site", None, {"tur": "soru", "metin": "x"})
kontrol("kişi başı sınır: en eski köprü kapanır", s == 404, d)
print(f"{gecen}/{toplam}")
sys.exit(0 if gecen == toplam else 1)
