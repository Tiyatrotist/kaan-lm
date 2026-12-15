"""Hesapla giriş (kimlik.py) denetimi: Firebase REST'i TAKLİT eder (gerçek projede hesap açılmaz), kapıyı aynı süreçte geçici
veritabanıyla açar. Çalıştırma: runtime/venv/bin/python products/kapi/kimlik_denetim.py"""
import json, os, re, sys, tempfile, threading, time, urllib.error, urllib.request
from pathlib import Path

T = tempfile.mkdtemp()
os.environ.update(KAAN_FIREBASE_YONETICI=f"{T}/yok.json", KAAN_EPOSTA_SAHTE=f"{T}/posta.jsonl", KAAN_KAPI_VT=f"{T}/kapi.sqlite3", KAAN_GB_VT=f"{T}/gb.sqlite3", KAAN_KAPI_PORT="18756", KAAN_API_ADRESI="http://127.0.0.1:9")
sys.path.insert(0, str(Path(__file__).parent))
import uvicorn  # noqa: E402
import kapi  # noqa: E402
import kimlik  # noqa: E402

# Taklit Firebase: e-posta → {uid, parola, dogrulandi}
hesaplar = {}
cagrilar = []
silinen = []


async def sahte(yol, g, yetki=None):
    cagrilar.append(yol)
    if yol == "accounts:signUp":
        if g["email"] in hesaplar:
            raise kimlik.FirebaseHatasi("EMAIL_EXISTS")
        hesaplar[g["email"]] = {"uid": "fb_" + str(len(hesaplar)), "parola": g["password"], "dogrulandi": False}
        return {"idToken": "jet:" + g["email"], "localId": hesaplar[g["email"]]["uid"]}
    if yol == "accounts:signInWithPassword":
        h = hesaplar.get(g["email"])
        if not h or h["parola"] != g["password"]:
            raise kimlik.FirebaseHatasi("INVALID_LOGIN_CREDENTIALS")
        return {"idToken": "jet:" + g["email"], "localId": h["uid"]}
    if yol == "accounts:lookup":
        return {"users": [{"emailVerified": hesaplar[g["idToken"][4:]]["dogrulandi"]}]}
    if yol == "accounts:sendOobCode":
        if yetki:
            assert yetki == "yon" and g.get("returnOobLink")
            if g["email"] not in hesaplar:
                return {"kind": "x", "email": g["email"]}   # gerçek Firebase: kayıtsız adreste bağlantı yok
            return {"oobLink": "https://<FIREBASE_PROJE>.firebaseapp.com/__/auth/action?mode=resetPassword&oobCode=KOD_abc-123_XYZ&apiKey=x"}
        return {}
    if yol == "accounts:resetPassword":
        if g["oobCode"] != "KOD_abc-123_XYZ":
            raise kimlik.FirebaseHatasi("INVALID_OOB_CODE")
        return {"email": "x"}
    if yol == "accounts:signInWithIdp":
        if "id_token=gecersiz" in g["postBody"]:
            raise kimlik.FirebaseHatasi("INVALID_IDP_RESPONSE : bad")
        return {"localId": "g_1", "firstName": "Ayşe", "email": "a@ornek.com", "idToken": "jet:google"}
    if yol == "accounts:delete":
        silinen.append(g["idToken"])
        return {}
    raise AssertionError(yol)


kimlik.firebase = sahte
sunucu = uvicorn.Server(uvicorn.Config(kapi.app, host="127.0.0.1", port=18756, log_level="error"))
threading.Thread(target=sunucu.run, daemon=True).start()
while not sunucu.started:
    time.sleep(0.05)
U = "http://127.0.0.1:18756"


def istek(yol, govde=None, cerez=None, yontem="POST"):
    r = urllib.request.Request(U + yol, data=None if govde is None else json.dumps(govde).encode(), method=yontem)
    r.add_header("Content-Type", "application/json")
    if cerez:
        r.add_header("Cookie", "kaan_oturum=" + cerez)
    try:
        with urllib.request.urlopen(r) as y:
            return y.status, json.loads(y.read()), y.headers
    except urllib.error.HTTPError as h:
        return h.code, json.loads(h.read() or b"{}"), h.headers


cerez = lambda h: (re.search(r"kaan_oturum=([^;]+)", h.get("set-cookie") or "") or [None, None])[1]  # noqa: E731
hata = 0


def kontrol(ad, kosul, ek=""):
    global hata
    print(("✓ " if kosul else "✗ ") + ad, "" if kosul else ek)
    hata += not kosul


# 1) kayıt kapalıyken
s, d, _ = istek("/v1/oturum/eposta", {"eposta": "ali@ornek.com", "parola": "uzunsifre1", "yeni": True})
kontrol("kayıt: doğrulama postası istenir", s == 200 and d == {"dogrulama": True}, (s, d))
s, d, _ = istek("/v1/oturum/eposta", {"eposta": "ali@ornek.com", "parola": "uzunsifre1"})
kontrol("doğrulanmamış e-postayla giriş olmaz", s == 403 and d["hata"]["kod"] == "eposta_dogrulanmadi", d)
hesaplar["ali@ornek.com"]["dogrulandi"] = True
s, d, _ = istek("/v1/oturum/eposta", {"eposta": "ali@ornek.com", "parola": "uzunsifre1"})
kontrol("açık kayıt kapalı → kayit_kapali", s == 403 and d["hata"]["kod"] == "kayit_kapali", d)
s, d, _ = istek("/v1/oturum/eposta", {"eposta": "ali@ornek.com", "parola": "yanlis"})
kontrol("yanlış şifre → giris_hatali (403)", s == 403 and d["hata"]["kod"] == "giris_hatali", d)
s, d, _ = istek("/v1/oturum/eposta", {"eposta": "x@ornek.com", "parola": "kisa", "yeni": True})
kontrol("kısa şifre reddedilir", s == 422 and d["hata"]["kod"] == "zayif_sifre", d)
s, d, _ = istek("/v1/oturum/eposta", {"eposta": "bozuk", "parola": "uzunsifre1"})
kontrol("bozuk e-posta reddedilir", s == 422, d)

# 1b) doğrulama postası KENDİ postamızdan; bağlantı → onayla → giriş
postalar = lambda: [json.loads(x) for x in Path(f"{T}/posta.jsonl").read_text().splitlines()]  # noqa: E731
kontrol("doğrulama postası bizden gitti (Firebase'e VERIFY_EMAIL istenmedi)", len(postalar()) == 1 and postalar()[0]["to"] == ["ali@ornek.com"]
        and "accounts:sendOobCode" not in cagrilar, (postalar(), cagrilar))
s, d, _ = istek("/v1/oturum/eposta", {"eposta": "can@ornek.com", "parola": "uzunsifre1", "yeni": True})
s, d, _ = istek("/v1/oturum/eposta/dogrulama", {"eposta": "can@ornek.com", "parola": "uzunsifre1"})
kontrol("yeniden gönder: yeni posta", s == 200 and d == {"gonderildi": True} and len(postalar()) == 3, (s, d))
eski = re.search(r"#dogrula=([\w-]+)", postalar()[1]["text"])[1]
jeton = re.search(r"#dogrula=([\w-]+)", postalar()[2]["text"])[1]
s, d, _ = istek("/v1/oturum/eposta/onayla", {"jeton": eski})
kontrol("eski bağlantı geçersiz", s == 410, (s, d))
s, d, _ = istek("/v1/oturum/eposta/onayla", {"jeton": jeton})
kontrol("bağlantı e-postayı doğrular", s == 200 and d == {"dogrulandi": True}, (s, d))
s, d, _ = istek("/v1/oturum/eposta/onayla", {"jeton": jeton})
kontrol("bağlantı ikinci kez kullanılamaz", s == 410, (s, d))
s, d, _ = istek("/v1/oturum/eposta", {"eposta": "can@ornek.com", "parola": "uzunsifre1"})
kontrol("bizim doğrulamamızla giriş (Firebase emailVerified yok) → kayıt kapalı aşamasına gelir", s == 403 and d["hata"]["kod"] == "kayit_kapali", d)
kontrol("postada e-posta adresi kapıda saklanmadı", "can@ornek.com" not in Path(f"{T}/kapi.sqlite3").read_bytes().decode("latin-1"))

# 2) davetle girmiş beta kullanıcısı hesabını bağlar
from kapi_yonet import yeni_kod  # noqa: E402
kod = yeni_kod()
with kapi.vt_kilidi:
    kapi.vt.execute("INSERT INTO davetler (kod_ozet, notu, kalan, olusturma) VALUES (?, 'Beta', 1, ?)", (kapi.kod_ozeti(kod), int(time.time())))
_, d, h = istek("/v1/oturum/davet", {"kod": kod})
beta_c, beta_id = cerez(h), d["kullanici"]["id"]
s, d, h = istek("/v1/oturum/eposta", {"eposta": "ali@ornek.com", "parola": "uzunsifre1"}, cerez=beta_c)
kontrol("beta hesabı e-postaya bağlanır (aynı kimlik)", s == 200 and d["durum"] == "baglandi" and d["kullanici"]["id"] == beta_id, d)
s, d, h = istek("/v1/oturum/eposta", {"eposta": "ali@ornek.com", "parola": "uzunsifre1"})
kontrol("sonra çerezsiz e-postayla aynı hesaba girilir", s == 200 and d["durum"] == "giris" and d["kullanici"]["id"] == beta_id, d)
s, d, _ = istek("/v1/ben", cerez=cerez(h), yontem="GET")
kontrol("/v1/ben giriş türü: eposta", d.get("giris") == {"tur": "eposta"}, d.get("giris"))

# 3) açık kayıt: Google ile yeni hesap
with kapi.vt_kilidi:
    kapi.vt.execute("INSERT OR REPLACE INTO ayarlar VALUES ('acik_kayit', '1')")
s, d, h = istek("/v1/oturum/google", {"id_token": "a" * 200})
google_c = cerez(h)
kontrol("açık kayıtta Google ile yeni hesap (ad Google'dan)", s == 200 and d["durum"] == "yeni" and d["kullanici"]["ad"] == "Ayşe", d)
g_id = d["kullanici"]["id"]
s, d, _ = istek("/v1/oturum/google", {"id_token": "a" * 200})
kontrol("ikinci Google girişi aynı hesap", s == 200 and d["kullanici"]["id"] == g_id and d["durum"] == "giris", d)
s, d, _ = istek("/v1/oturum/google", {"id_token": "id_token=gecersiz" + "b" * 200})
kontrol("geçersiz Google jetonu → google_gecersiz", s == 403 and d["hata"]["kod"] == "google_gecersiz", d)
s, d, _ = istek("/v1/oturum/google", {"id_token": "kisa"})
kontrol("kısa jeton reddedilir", s == 422, d)
with kapi.vt_kilidi:
    kapi.vt.execute("INSERT OR REPLACE INTO ayarlar VALUES ('yeni_hesap_gunluk', '1')")
hesaplar["veli@ornek.com"] = {"uid": "fb_9", "parola": "uzunsifre1", "dogrulandi": True}
s, d, _ = istek("/v1/oturum/eposta", {"eposta": "veli@ornek.com", "parola": "uzunsifre1"})
kontrol("günlük yeni hesap sınırı → kayit_dolu", s == 429 and d["hata"]["kod"] == "kayit_dolu", d)

# 4) şifre sıfırlama
s, d, _ = istek("/v1/oturum/sifre", {"eposta": "yok@ornek.com"})
kontrol("şifre sıfırlama hep aynı cevap", s == 200 and d == {"gonderildi": True}, d)
kontrol("şifre hiçbir yerde saklanmadı", "uzunsifre1" not in Path(f"{T}/kapi.sqlite3").read_bytes().decode("latin-1"))

# 5) hesap silme (yeniden kimlik kanıtı ister)
_, d, h = istek("/v1/oturum/eposta", {"eposta": "ali@ornek.com", "parola": "uzunsifre1"})
ali_c = cerez(h)
hesaplar["oya@ornek.com"] = {"uid": "fb_oya", "parola": "uzunsifre1", "dogrulandi": True}
s, d, _ = istek("/v1/oturum/sil", {})
kontrol("silme: girişsiz → 401", s == 401, (s, d))
s, d, _ = istek("/v1/oturum/sil", {"eposta": "ali@ornek.com"}, cerez=ali_c)
kontrol("silme: şifresiz → yeniden_giris", s == 422 and d["hata"]["kod"] == "yeniden_giris", d)
s, d, _ = istek("/v1/oturum/sil", {"eposta": "ali@ornek.com", "parola": "yanlis"}, cerez=ali_c)
kontrol("silme: yanlış şifre → giris_hatali, hesap durur", s == 403 and d["hata"]["kod"] == "giris_hatali" and not silinen, d)
s, d, _ = istek("/v1/oturum/sil", {"eposta": "oya@ornek.com", "parola": "uzunsifre1"}, cerez=ali_c)
kontrol("silme: başka hesabın şifresi → baska_hesap", s == 403 and d["hata"]["kod"] == "baska_hesap" and not silinen, d)
s, d, h = istek("/v1/oturum/sil", {"eposta": "ali@ornek.com", "parola": "uzunsifre1"}, cerez=ali_c)
kontrol("silme: e-posta hesabı silinir, Firebase'den de", s == 200 and d["silindi"] and silinen == ["jet:ali@ornek.com"], (s, d, silinen))
kontrol("silme: çerez temizlenir", 'kaan_oturum=""' in (h.get("set-cookie") or "") or "Max-Age=0" in (h.get("set-cookie") or ""), h.get("set-cookie"))
s, d, _ = istek("/v1/ben", cerez=ali_c, yontem="GET")
kontrol("silme: eski çerez artık geçmez", s == 401, s)
with kapi.vt_kilidi:
    kontrol("silme: satır ve oturumlar gitti", kapi.vt.execute("SELECT COUNT(*) FROM kullanicilar WHERE id=?", (beta_id,)).fetchone()[0] == 0
            and kapi.vt.execute("SELECT COUNT(*) FROM oturumlar WHERE kullanici_id=?", (beta_id,)).fetchone()[0] == 0)
s, d, _ = istek("/v1/oturum/sil", {}, cerez=google_c)
kontrol("silme: Google hesabı yeni jetonsuz silinmez", s == 422 and d["hata"]["kod"] == "yeniden_giris", d)
s, d, _ = istek("/v1/oturum/sil", {"id_token": "a" * 200}, cerez=google_c)
kontrol("silme: Google hesabı yeniden girişle silinir", s == 200 and silinen[-1] == "jet:google", (s, d))
kod2 = yeni_kod()
with kapi.vt_kilidi:
    kapi.vt.execute("INSERT INTO davetler (kod_ozet, notu, kalan, olusturma) VALUES (?, 'Beta', 1, ?)", (kapi.kod_ozeti(kod2), int(time.time())))
_, d, h = istek("/v1/oturum/davet", {"kod": kod2})
d_c = cerez(h)
s, d, _ = istek("/v1/oturum/sil", {}, cerez=d_c)
kontrol("silme: davetli hesap onaysız silinmez", s == 422 and d["hata"]["kod"] == "onay_gerekli", d)
s, d, _ = istek("/v1/oturum/sil", {"onay": True}, cerez=d_c)
kontrol("silme: davetli hesap onayla silinir", s == 200 and d["silindi"], d)

# 6) şifre sıfırlama kendi postamızdan (yönetici jetonu varken)
async def _yon():
    return "yon"
kimlik._yonetici_jetonu_ozgun = kimlik.yonetici_jetonu
kimlik.yonetici_jetonu = _yon
n0 = len(postalar())
hesaplar["sema@ornek.com"] = {"uid": "fb_sema", "parola": "eskisifre1", "dogrulandi": True}
s, d, _ = istek("/v1/oturum/sifre", {"eposta": "sema@ornek.com"})
kontrol("sıfırlama postası bizden, bağlantı /#sifre=KOD", s == 200 and len(postalar()) == n0 + 1
        and "/#sifre=KOD_abc-123_XYZ" in postalar()[-1]["text"] and postalar()[-1]["to"] == ["sema@ornek.com"], (s, d, postalar()[-1:]))
s, d, _ = istek("/v1/oturum/sifre", {"eposta": "kimseyok@ornek.com"})
kontrol("kayıtsız adres: aynı cevap, posta yok", s == 200 and d == {"gonderildi": True} and len(postalar()) == n0 + 1, d)
s, d, _ = istek("/v1/oturum/sifre/yeni", {"kod": "KOD_abc-123_XYZ", "parola": "kisa"})
kontrol("yeni şifre: kısa reddedilir", s == 422 and d["hata"]["kod"] == "zayif_sifre", d)
s, d, _ = istek("/v1/oturum/sifre/yeni", {"kod": "YANLIS_kod_12345", "parola": "yenisifre12"})
kontrol("yeni şifre: geçersiz kod → 410", s == 410, d)
s, d, _ = istek("/v1/oturum/sifre/yeni", {"kod": "KOD_abc-123_XYZ", "parola": "yenisifre12"})
kontrol("yeni şifre kaydedilir", s == 200 and d == {"yenilendi": True}, d)

# 7) yönetici jetonu: gerçek openssl imzası, sahte jeton sunucusu
import asyncio, base64, http.server, subprocess  # noqa: E401,E402
subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048", "-out", f"{T}/y.pem"], check=True, capture_output=True)
subprocess.run(["openssl", "pkey", "-in", f"{T}/y.pem", "-pubout", "-out", f"{T}/y.pub"], check=True, capture_output=True)
gelen = {}
class J(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        gelen["govde"] = self.rfile.read(int(self.headers["Content-Length"])).decode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(b'{"access_token": "erisim", "expires_in": 3600}')
    def log_message(self, *a): pass
js = http.server.HTTPServer(("127.0.0.1", 18757), J)
threading.Thread(target=js.serve_forever, daemon=True).start()
Path(f"{T}/y.json").write_text(json.dumps({"client_email": "x@kaan.iam", "token_uri": "http://127.0.0.1:18757/token"}))
import kimlik as km  # noqa: E402
km.YONETICI_JSON = Path(f"{T}/y.json")
jet = asyncio.run(km.__dict__["_yonetici_jetonu_ozgun"]()) if "_yonetici_jetonu_ozgun" in km.__dict__ else None
kontrol("yönetici jetonu alındı", jet == "erisim", jet)
from urllib.parse import parse_qs  # noqa: E402
jwt = parse_qs(gelen.get("govde", ""))["assertion"][0]
bas, govde_, imza = jwt.split(".")
Path(f"{T}/imza").write_bytes(base64.urlsafe_b64decode(imza + "=" * (-len(imza) % 4)))
Path(f"{T}/veri").write_bytes(f"{bas}.{govde_}".encode())
r = subprocess.run(["openssl", "dgst", "-sha256", "-verify", f"{T}/y.pub", "-signature", f"{T}/imza", f"{T}/veri"], capture_output=True)
kontrol("JWT imzası geçerli (RS256)", r.returncode == 0, r.stdout)
iddia = json.loads(base64.urlsafe_b64decode(govde_ + "=" * (-len(govde_) % 4)))
kontrol("JWT içeriği doğru", iddia["iss"] == "x@kaan.iam" and "identitytoolkit" in iddia["scope"], iddia)
print("HATA SAYISI:", hata)
sys.exit(1 if hata else 0)
