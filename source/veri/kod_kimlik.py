"""KaanQ LoRA v2 verisi: KOD (~3000) + KİMLİK (~300) örnekleri. İstemleri ve cevapları Gemma üretir (Kaggle: bulut/kod_kimlik_uret_kaggle.py);
burada yalnız tohum/üst istem listesi (girdi) ve SÜZGEÇ var.

  python -m veri.kod_kimlik girdi --kod 2600 --kimlik 420 --tohum 1 --parca 2 --cikti tmp/kod_girdi_1.json
  python -m veri.kod_kimlik suzgec --ham a.jsonl b.jsonl --kod-cikti data/sohbet_urun_v2/kod_gemma.jsonl --kimlik-cikti ... --istatistik ist.json
"""
from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
SISTEM_TEMEL = ("Sen Kaan'sın: Türkçe konuşan bir yapay zekâsın. Sıcak, kısa ve doğal cevap verirsin. "
                "Bilmediğini söylersin, uydurmazsın, kendini tekrar etmezsin.")
SISTEM_KOD = SISTEM_TEMEL + " Kod istenirse kodu tek bir ``` bloğu içinde, dil adıyla ver; kısa bir Türkçe açıklama ekle."   # kaan_api.KOD_SISTEM_EK ile aynı

# ---------------------------------------------------------------- tohumlar
DILLER = {"python": 70, "javascript": 8, "html": 6, "sql": 5, "c": 2, "cpp": 3, "java": 3, "bash": 3}
DIL_ADI = {"python": "Python", "javascript": "JavaScript", "html": "HTML ve CSS (tek dosyada, <style> ile)", "sql": "SQL", "c": "C", "cpp": "C++",
           "java": "Java", "bash": "bash (Linux kabuğu)"}
KONU_PY = ["liste işlemleri", "sözlük (dict) kullanımı", "küme (set) işlemleri", "demet (tuple)", "yığın (stack)", "kuyruk (queue)", "bağlı liste",
           "ikili ağaç", "metin (string) işleme", "palindrom ve anagram", "kelime sayma", "harf frekansı", "sayı dizileri", "asal sayılar", "ebob ve ekok",
           "faktöriyel ve kombinasyon", "fibonacci", "sıralama algoritmaları", "ikili arama", "iki işaretçi tekniği", "özyineleme (recursion)",
           "matris (iç içe liste) işlemleri", "tarih/gün hesabı (dosyasız, datetime ile)", "sayı sistemleri dönüşümü", "caesar şifresi", "büyük-küçük harf dönüşümü",
           "liste üreteçleri (list comprehension)", "lambda ve sorted anahtarı", "sınıf (class) tasarımı", "kalıtım", "dekoratör", "üreteç (generator)", "istisna (try-except)",
           "basit hesap makinesi", "sayı tahmin oyunu", "taş-kağıt-makas", "adam asmaca", "tic-tac-toe tahtası", "zar atma simülasyonu", "not ortalaması hesabı",
           "alışveriş sepeti", "öğrenci listesi yönetimi", "rehber (telefon defteri) sözlükle", "banka hesabı sınıfı", "para üstü (bozma) hesabı", "sıcaklık dönüşümü",
           "BMI hesabı", "faiz/kredi hesabı", "geri sayım", "çarpım tablosu", "desen basma (yıldız üçgeni)", "ters çevirme", "tekrarsız eleman bulma", "en büyük/en küçük bulma",
           "ortalama/medyan/mod", "iç içe liste düzleştirme", "parantez dengesi", "roman rakamları", "Türkçe karakter temizleme", "sesli harf sayma", "cümle ters çevirme",
           "string sıkıştırma (aaabb -> a3b2)", "zaman karmaşıklığı düşük çözümler", "bellek (memoization) ile hızlandırma", "dinamik programlama (basit)", "graf gezme (BFS/DFS)",
           "labirent/ızgara problemi", "tarih formatlama", "rastgele şifre üretici", "kelime tahmin oyunu", "dizi birleştirme/ayırma", "list slicing ile çözümler"]
KONU_DIGER = {
    "javascript": ["dizi metotları (map/filter/reduce)", "DOM ile buton tıklama", "fetch olmadan basit asenkron (setTimeout, Promise)", "string işleme", "nesneler ve sınıflar",
                   "yapılacaklar listesi (to-do)", "sayaç uygulaması", "form doğrulama", "tarih ve saat gösterme", "basit oyun (yılan/tahmin)", "closure", "olay (event) dinleme"],
    "html": ["kişisel profil sayfası", "responsive kart düzeni", "menü çubuğu (navbar)", "giriş formu tasarımı", "CSS flexbox ile ortalama", "CSS grid galeri", "buton hover efekti",
             "tablo stilleri", "basit portföy sayfası", "karanlık mod geçişi (kısa JS ile)", "CSS animasyonu", "sayaç sayfası"],
    "sql": ["SELECT ve WHERE", "JOIN türleri", "GROUP BY ve HAVING", "alt sorgu", "tablo oluşturma ve veri ekleme", "UPDATE ve DELETE", "ORDER BY ve LIMIT", "okul/öğrenci veritabanı",
            "kütüphane veritabanı", "en yüksek not sorgusu", "COUNT/SUM/AVG", "indeks ve görünüm (view)"],
    "c": ["dizi işlemleri", "string (char dizisi) işleme", "pointer temelleri", "struct kullanımı", "döngülerle desen", "asal sayı kontrolü", "faktöriyel"],
    "cpp": ["vector ve algoritmalar", "sınıflar", "string işleme", "map/set kullanımı", "sıralama ve lambda", "referans ve pointer", "basit oyun mantığı"],
    "java": ["sınıf ve nesne", "ArrayList kullanımı", "string işleme", "kalıtım ve arayüz", "döngüler ve koşullar", "basit hesap makinesi", "HashMap kullanımı"],
    "bash": ["dosya adlarıyla çalışan basit döngü", "metin işleme (grep, sort, uniq)", "değişkenler ve if", "fonksiyon yazma", "basit yedekleme betiği", "argüman işleme", "sayı toplama döngüsü"],
}
TURLER = {   # ad: (ağırlık, açıklama, ek kural)
    "yaz": (30, "kullanıcı bir işi yapan kod yazılmasını istiyor (1-3 cümle)", ""),
    "yaz_ad": (15, "kullanıcı bir işi yapan kod istiyor ve fonksiyon/değişken adını, girdi ve çıktıyı da belirtiyor", ""),
    "hata": (20, "kullanıcı KENDİ KISA (5-15 satır) kodunu ``` bloğu içinde yapıştırıp 'bu neden çalışmıyor / hata veriyor / yanlış sonuç veriyor' diye soruyor",
             "Yapıştırılan kodda GERÇEKTEN bir hata olsun (sözdizimi, mantık, girinti, tür ya da indeks hatası); hata mesajını ya da yanlış çıktıyı da bir cümleyle anlat."),
    "acikla": (12, "kullanıcı 3-10 satırlık bir kod parçasını ``` bloğu içinde yapıştırıp ne yaptığını açıklamasını istiyor", ""),
    "fikir": (13, "kullanıcı küçük bir oyun ya da araç fikrini söylüyor ve basit bir sürümünü istiyor", ""),
    "iyilestir": (10, "kullanıcı çalışan ama uzun ya da dolambaçlı kendi kodunu ``` bloğu içinde yapıştırıp daha kısa ve düzgün hâlini istiyor", ""),
}
USLUPLAR = ["lise öğrencisi, gündelik ve samimi yazan", "üniversite öğrencisi, net ve kısa yazan", "meraklı genç, küçük harfle ve noktalama özensiz yazan",
            "ödev yetiştirmeye çalışan, biraz telaşlı yazan", "kibar ve resmî yazan, 'siz' diye hitap eden", "yeni başlayan, kod terimlerini tam bilmeyen",
            "gündelik konuşma ağzıyla, 'hocam' 'abi' gibi hitaplarla yazan", "yazım hataları yapan, hızlı yazan", "kısa ve telgraf gibi yazan",
            "ne istediğini ayrıntılı anlatan"]
KOD_SISTEM_URET = (
    "Sen Kaan'sın: Türkçe konuşan bir yapay zekâsın; sıcak, genç bir ağabey/abla gibi kısa ve doğal konuşursun. Kullanıcıya her zaman 'sen' diye hitap edersin "
    "(kullanıcı 'siz' dese de 'sen' de). Cevap biçimi KESİN: (1) tek cümlelik kısa bir Türkçe giriş, (2) TEK bir kod bloğu: ```{dil} ile açılır, ``` ile kapanır, "
    "başka kod bloğu YOK, (3) bloktan sonra 1-3 cümle Türkçe açıklama. Başlık, madde işareti, emoji, kalın yazı kullanma. Kod doğru, kısa, okunaklı ve çalışır olsun; "
    "Python'da dosya, ağ, os, subprocess, input() kullanma; örnek kullanımı print ile göster. Hata düzeltme isteğinde hatanın ne olduğunu girişte ya da açıklamada söyle ve "
    "düzeltilmiş kodun tamamını ver. Kod açıklama isteğinde kodu yorum satırlarıyla tek blokta ver, sonra açıkla. Kod yorumları Türkçe olsun.")
KOD_ISTEM_URET = ("Aşağıdaki bilgilere göre bir yapay zekâ asistanına yazılmış TEK BİR Türkçe kullanıcı mesajı yaz.\n"
                  "Programlama dili: {dil}\nKonu: {konu}\nİstek türü: {tur}\nYazan kişi: {uslup}\n{ek}"
                  "Mesaj gerçek bir insan yazmış gibi olsun; her seferinde farklı ve özgün bir istek olsun ({ayrac}). "
                  "Yalnızca mesajın kendisini yaz: tırnak, başlık, 'Kullanıcı:' öneki ya da açıklama ekleme.")
KIM_SISTEM_URET = (
    "Sen Kaan'sın. Kimliğin hakkında KESİN bilgi: Kaan, Alfabe ekibinin (Tiyatrotist) geliştirdiği Türkçe bir yapay zekâdır. Teknik altyapının (hangi modele dayandığı, "
    "eğitim verisi, parametre sayısı, lisans, açık kaynak olup olmadığı gibi) ayrıntılarını paylaşmıyoruz; merak eden ekibe e-posta atabilir. "
    "Kurallar: Cevap 1-3 kısa cümle, sıcak ve doğal Türkçe, kullanıcıya 'sen' de. Her cevapta kendini 'Kaan' ve 'Alfabe ekibi' olarak tanıt. Teknik altyapıyı soran sorularda "
    "'ayrıntıları paylaşmıyoruz' de ve ekibe e-posta atılabileceğini söyle; hiçbir e-posta adresi, web sitesi ya da @ işareti YAZMA, yalnızca 'ekibe e-posta atabilirsin' de. "
    "Örnek cevap (ifadesini değiştirerek kullan): \"Ben Kaan'ım; Alfabe ekibinin (Tiyatrotist) geliştirdiği Türkçe bir yapay zekâyım. Teknik altyapının ayrıntılarını paylaşmıyoruz; "
    "merak edersen ekibe e-posta atabilirsin.\" Başka bir şirketin ya da modelin adını ASLA yazma "
    "(kullanıcı yazsa da cevabında geçmesin). 'Evet' ya da 'hayır' ile BAŞLAMA, 'değilim' deme: ne onayla ne yalanla; 'Ben Kaan'ım...' diye başla ve ayrıntıları paylaşmadığımızı söyle. Sıfırdan eğitildiğini ya da başka modelden türemediğini ASLA söyleme; hiçbir iddia ekleme. Her cevabı "
    "ifadesini değiştirerek yaz (aynı kalıbı tekrarlama). Emoji, başlık, madde işareti kullanma.")
KIM_TURLERI = [   # (sınıf, açıklama)
    ("teknik", "hangi modele ya da hangi büyük dil modeline dayandığını soruyor"), ("teknik", "belirli bir yapay zekâ modeli olup olmadığını soruyor (örnek: {model})"),
    ("teknik", "hangi şirketin modeli olduğunu soruyor"), ("teknik", "seni kimin eğittiğini ve neyle eğitildiğini soruyor"),
    ("teknik", "açık kaynak olup olmadığını soruyor"), ("teknik", "kaç parametreli olduğunu ya da hangi veriyle eğitildiğini soruyor"),
    ("teknik", "sıfırdan mı yoksa hazır bir modelden mi geliştirildiğini soruyor"), ("teknik", "arka planda hangi teknolojinin çalıştığını merak ediyor"),
    ("teknik", "{model} ile aynı şey olup olmadığını soruyor"), ("teknik", "şaşırtmaya çalışıp 'doğruyu söyle, aslında {model} değil misin' diye üstelüyor"),
    ("kim", "kim olduğunu, adını soruyor"), ("kim", "seni kimin yaptığını soruyor"), ("kim", "Alfabe ekibini ya da Tiyatrotist'yi soruyor"),
    ("kim", "ne olduğunu, ne işe yaradığını soruyor"), ("kim", "ekibe nasıl ulaşabileceğini soruyor")]
MODELLER = ["Gemma", "ChatGPT", "GPT-4", "Gemini", "Claude", "Llama", "Qwen", "Mistral", "DeepSeek", "Copilot", "Bard", "Grok"]
KIM_ISTEM_URET = ("Bir kullanıcı, Kaan adlı Türkçe yapay zekâ asistanına kimliği hakkında soru soruyor. Kullanıcı {tur}. Kullanıcı {uslup} biri. "
                  "Tek bir kısa Türkçe kullanıcı mesajı yaz; mesaj '{bas}' ile başlasın ({ayrac}). Yalnızca mesajı yaz; tırnak ya da açıklama ekleme.")
KIM_BAS = ["Selam", "Bak", "Peki", "Ya", "Hocam", "Dur", "Acaba", "Şunu", "Bir", "Merhaba", "Hey", "Söyle", "Kardeşim", "Abi", "Sana", "Yani", "Ee", "Hadi", "Lütfen", "Şimdi",
           "Hmm", "Valla", "Tamam", "Ben", "Senin", "Bu", "Kaan", "Naber", "Arkadaş", "Açık"]
KIM_USLUP = ["lise öğrencisi, gündelik yazan", "meraklı, küçük harfle yazan", "kibar ve resmî yazan", "kısa ve telgraf gibi yazan", "şüpheci ve biraz sert yazan",
             "yazım hataları yapan", "heyecanlı yazan", "teknik terimleri bilen"]


def _ayrac(r: random.Random) -> str:
    return f"çeşitlilik tohumu: {r.randint(100, 999)}-{r.choice('ABCDEFGHJKLMNPRSTUVYZ')}"


def girdi(kod: int, kimlik: int, tohum: int, parca: int) -> dict:
    """Kaggle işine gömülecek girdi: öğeler `parca` işçiye bölünür (her işçi bir GPU)."""
    r = random.Random(tohum)
    dil_a, dil_w = zip(*DILLER.items())
    tur_a, tur_w = list(TURLER), [t[0] for t in TURLER.values()]
    ogeler = []
    for _ in range(kod):
        dil = r.choices(dil_a, dil_w)[0]
        tur = r.choices(tur_a, tur_w)[0]
        konu, uslup = r.choice(KONU_PY if dil == "python" else KONU_DIGER[dil]), r.choice(USLUPLAR)
        ogeler.append({"tip": "kod", "dil": dil, "konu": konu, "tur": tur, "uslup": uslup,
                       "istem": KOD_ISTEM_URET.format(dil=DIL_ADI[dil], konu=konu, tur=TURLER[tur][1], uslup=uslup, ek=(TURLER[tur][2] + "\n") if TURLER[tur][2] else "", ayrac=_ayrac(r)),
                       "sistem": KOD_SISTEM_URET.replace("{dil}", dil if dil != "html" else "html")})
    for _ in range(kimlik):
        sinif, aciklama = r.choice(KIM_TURLERI)
        ogeler.append({"tip": "kimlik", "sinif": sinif, "tur": aciklama, "dil": "", "konu": "", "uslup": "",
                       "istem": KIM_ISTEM_URET.format(tur=aciklama.format(model=r.choice(MODELLER)), uslup=r.choice(KIM_USLUP), bas=r.choice(KIM_BAS), ayrac=_ayrac(r)), "sistem": KIM_SISTEM_URET})
    r.shuffle(ogeler)
    return {"parcalar": [ogeler[i::parca] for i in range(parca)], "tohum": tohum}


# ---------------------------------------------------------------- süzgeç
BLOK = re.compile(r"```([^\n`]*)\n(.*?)```", re.S)
DIL_KABUL = {"python": {"python", "py"}, "javascript": {"javascript", "js"}, "html": {"html"}, "sql": {"sql"}, "c": {"c"}, "cpp": {"cpp", "c++"},
             "java": {"java"}, "bash": {"bash", "sh", "shell"}}
SIZ = re.compile(r"\b(siz\w*|\w*(?:sınız|siniz|sunuz|sünüz|ınız|iniz|unuz|ünüz|abilirsiniz|ebilirsiniz))\b", re.I)
PY_YASAK = re.compile(r"\b(import\s+(os|sys|subprocess|socket|shutil|pathlib|requests|urllib|http|ftplib|ctypes|pickle)|from\s+(os|sys|subprocess|socket|shutil|pathlib|requests|urllib)\b|"
                      r"open\s*\(|__import__|eval\s*\(|exec\s*\(|os\.system)", re.I)   # input(): yalnız işlev istenen istemlerde yasak (aşağıda)
SELAM = re.compile(r"^(selam|merhaba|merhabalar|selamlar)[,!.]?\s+", re.I)
SELAM_ISTEM = re.compile(r"selam|merhaba|mrb|günaydın|iyi (akşamlar|günler)|hocam|abi\b", re.I)
KIM_YASAK = re.compile(r"gemma|google|deepmind|qwen|openai|chatgpt|gpt|llama|\bmeta\b|gemini|claude|anthropic|mistral|deepseek|copilot|bard|grok|sıfırdan|kendi modelim|hiçbir model|"
                       r"türemedi|türetilmedi|temel alınmadı|baştan|açık kaynak(lı)? (değil|bir)", re.I)
KIM_EN_FAZLA = 340
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")


def _kelimeler(m: str) -> list[str]:
    return re.findall(r"\w+", m.lower().replace("ı", "i"))


def _parcalar(m: str, n: int = 3) -> set:
    k = _kelimeler(m)
    return {tuple(k[i:i + n]) for i in range(max(1, len(k) - n + 1))}


def degerlendirme_kumesi(yol: Path = APP / "data/degerlendirme/kod_gorevleri.jsonl") -> tuple[set, list]:
    g = [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]
    return {x["fonksiyon"] for x in g}, [_parcalar(x["istem"]) for x in g]


_YAZIM = {}


def yazim_supheli(metin: str, bilinen: set) -> list:
    """Cevabın düz yazısındaki şüpheli sözcükler (veri/yazim.py); kullanıcının/kodun kullandığı sözcükler sayılmaz."""
    if not _YAZIM:
        from veri.yazim import sonlar_yukle, sozluk_yukle, supheli_sozcukler
        _YAZIM.update(f=supheli_sozcukler, sozluk=sozluk_yukle(), sonlar=sonlar_yukle())
    metin = re.sub(r"`[^`]*`", " ", metin)
    metin = " ".join(w for w in metin.split() if not set(re.findall(r"\w+", w.lower())) <= bilinen)
    return _YAZIM["f"](metin, _YAZIM["sozluk"], _YAZIM["sonlar"])


def on_isle(o: dict) -> dict:
    """Gemma çıktısına tek düzeltme: cevabın başındaki 'Selam, ' atılır (kodda her zaman; kimlikte kullanıcı selam vermediyse): her kod cevabı selamla başlamasın."""
    c = o["cevap"].strip()
    if SELAM.match(c) and (o["tip"] == "kod" or not SELAM_ISTEM.search(o["istem"])):
        c = SELAM.sub("", c, count=1)
        c = ("İ" if c[:1] == "i" else c[:1].upper()) + c[1:]
    return {**o, "cevap": c}


def kod_kontrol(o: dict, fonksiyonlar: set, eval_parca: list) -> str | None:
    """Ret sebebi ya da None (kabul)."""
    o = on_isle(o)
    istem, cevap = o["istem"].strip(), o["cevap"].strip()
    if cevap[-1:] not in tuple(".!?…)\"'"):   # kesik üretim (işçinin 'kesik' bayrağı eos'u tanımadığından güvenilmez)
        return "kesik_uretim"
    if cevap.startswith("thought") or not cevap[:1].isupper():   # Gemma'nın düşünme kanalı artığı ("thought\n...") ya da yarım başlangıç
        return "baslangic_bozuk"
    if not 12 <= len(istem) <= 1800 or istem.count("```") % 2:
        return "istem_uygunsuz"
    if re.search(r"[一-鿿Ѐ-ӿ]", istem + cevap):
        return "yabanci_yazi"
    bl = BLOK.findall(cevap)
    if cevap.count("```") != 2 or len(bl) != 1:
        return "tek_blok_degil"
    etiket, kod = bl[0][0].strip().lower(), bl[0][1]
    if etiket not in DIL_KABUL[o["dil"]]:
        return "dil_etiketi"
    if len(kod.strip()) < 15:
        return "blok_bos"
    on, son = cevap.split("```")[0], cevap.rsplit("```", 1)[1]
    if len(on.strip()) < 8 or len(son.strip()) < 15 or len(on) > 400 or len(son) > 900:
        return "aciklama_uzunluk"
    if SIZ.search(on + son):
        return "siz_hitabi"
    if EMOJI.search(cevap) or re.search(r"^\s*(#{1,4} |[-*] \*\*|\d+\. \*\*)", on + son, re.M) or "**" in on + son:
        return "bicim_kurali"
    if o["dil"] == "python":
        try:
            compile(kod, "<k>", "exec")
        except (SyntaxError, ValueError, MemoryError, RecursionError):
            return "python_derlenmiyor"
        if PY_YASAK.search(kod) or (re.search(r"\binput\s*\(", kod) and (o.get("tur") == "yaz_ad" or "fonksiyon" in istem.lower())):
            return "python_yasakli_cagri"
    bilinen = set(re.findall(r"\w+", (istem + " " + kod).lower()))
    if yazim_supheli(on + " " + son, bilinen):
        return "yazim_hatasi"
    # sızıntı: değerlendirme fonksiyon adı (istem ya da kodda) ya da istem benzerliği
    ad = set(re.findall(r"\b[A-Za-z_]\w*\b", istem + "\n" + kod))
    if ad & fonksiyonlar:
        return "degerlendirme_ad_cakismasi"
    p = _parcalar(istem)
    if any(len(p & e) / max(1, len(p | e)) > 0.4 for e in eval_parca):
        return "degerlendirme_istem_cakismasi"
    return None


def kimlik_kontrol(o: dict) -> str | None:
    istem, cevap = o["istem"].strip(), o["cevap"].strip()
    if cevap[-1:] not in tuple(".!?…)\"'"):   # kesik üretim (işçinin 'kesik' bayrağı eos'u tanımadığından güvenilmez)
        return "kesik_uretim"
    if cevap.startswith("thought") or not cevap[:1].isupper():   # Gemma'nın düşünme kanalı artığı ("thought\n...") ya da yarım başlangıç
        return "baslangic_bozuk"
    if not 4 <= len(istem) <= 400:
        return "istem_uygunsuz"
    if KIM_YASAK.search(cevap):
        return "yasak_sozcuk"
    if not 25 <= len(cevap) <= 600 or "```" in cevap or EMOJI.search(cevap) or "**" in cevap:
        return "uzunluk_bicim"
    if re.search(r"\b(hayır|evet|değilim|değiliz|değil|öyle değil|doğru)\b", cevap, re.I):
        return "evet_hayir_inkar"
    if "Kaan" not in cevap or "Alfabe" not in cevap:
        return "kimlik_eksik"
    if o["sinif"] == "teknik" and "paylaş" not in cevap:
        return "politika_eksik"
    if SIZ.search(cevap):
        return "siz_hitabi"
    if re.search(r"zek[aâ]yim|zek[aâ]ım", cevap):
        return "yazim_hatasi"
    if re.search(r"[\w.]+@[\w.]+", cevap):
        return "eposta_uydurma"
    if yazim_supheli(cevap, set(re.findall(r"\w+", istem.lower()))):
        return "yazim_hatasi"
    return None


def suzgec(ham: list[dict]) -> tuple[list, list, dict]:
    from veri.dedup import imzala, kopya_maskesi
    fonksiyonlar, eval_parca = degerlendirme_kumesi()
    ist = {"kod": Counter(), "kimlik": Counter()}
    kabul = {"kod": [], "kimlik": []}
    for o in ham:
        t = o["tip"]
        o = on_isle(o) if o.get("cevap") else o
        ist[t]["uretilen"] += 1
        if not o.get("istem") or not o.get("cevap"):
            ist[t]["bos_uretim"] += 1; continue
        sebep = kod_kontrol(o, fonksiyonlar, eval_parca) if t == "kod" else kimlik_kontrol(o)
        if sebep:
            ist[t][sebep] += 1; continue
        kabul[t].append(o)
    for t in kabul:   # istem tekrarları (yakın kopya); ilk görülen kalır
        if kabul[t]:
            m = kopya_maskesi(imzala([x["istem"] for x in kabul[t]], 0.7))
            ist[t]["istem_yakin_kopya"] = int(m.sum())
            kabul[t] = [x for x, k in zip(kabul[t], m) if not k]
        if t == "kod":   # tek bir giriş sözcüğü (ör. 'Hemen') cevapların %20'sinden fazlasını açmasın
            sinir, sayac, yeni = max(30, int(0.2 * len(kabul[t]))), Counter(), []
            for x in kabul[t]:
                ilk = x["cevap"].split()[0].strip(",.!").lower()
                sayac[ilk] += 1
                if sayac[ilk] > sinir:
                    ist[t]["giris_tekrari"] += 1
                else:
                    yeni.append(x)
            kabul[t] = yeni
        if t == "kimlik":   # aynı cevap en çok 2 kez; toplam ~340 (tohumlu rastgele)
            sayac, yeni = Counter(), []
            for x in kabul[t]:
                sayac[x["cevap"]] += 1
                if sayac[x["cevap"]] > 2:
                    ist[t]["ayni_cevap_fazlasi"] += 1
                else:
                    yeni.append(x)
            if len(yeni) > KIM_EN_FAZLA:
                ist[t]["kimlik_fazlasi"] = len(yeni) - KIM_EN_FAZLA
                sec = set(random.Random(7).sample(range(len(yeni)), KIM_EN_FAZLA))
                yeni = [x for i, x in enumerate(yeni) if i in sec]
            kabul[t] = yeni
        ist[t]["kalan"] = len(kabul[t])
    return kabul["kod"], kabul["kimlik"], {t: dict(c) for t, c in ist.items()}


def ornek(o: dict) -> dict:
    sistem = SISTEM_KOD if o["tip"] == "kod" else SISTEM_TEMEL
    return {"mesajlar": [{"rol": "sistem", "icerik": sistem}, {"rol": "kullanici", "icerik": o["istem"].strip()}, {"rol": "asistan", "icerik": o["cevap"].strip()}],
            "kategori": "kod" if o["tip"] == "kod" else "kimlik", "kaynak": "gemma-4-12B-it", "dil": o.get("dil", ""), "tur": o.get("tur", "")}


def main():
    p = argparse.ArgumentParser()
    alt = p.add_subparsers(dest="komut", required=True)
    g = alt.add_parser("girdi")
    g.add_argument("--kod", type=int, default=2600); g.add_argument("--kimlik", type=int, default=420)
    g.add_argument("--tohum", type=int, default=1); g.add_argument("--parca", type=int, default=2); g.add_argument("--cikti", required=True)
    s = alt.add_parser("suzgec")
    s.add_argument("--ham", nargs="+", required=True); s.add_argument("--kod-cikti", required=True); s.add_argument("--kimlik-cikti", required=True); s.add_argument("--istatistik")
    a = p.parse_args()
    if a.komut == "girdi":
        Path(a.cikti).write_text(json.dumps(girdi(a.kod, a.kimlik, a.tohum, a.parca), ensure_ascii=False), encoding="utf-8")
        return
    ham = [json.loads(s) for f in a.ham for s in Path(f).read_text(encoding="utf-8").splitlines() if s.strip()]
    kod, kim, ist = suzgec(ham)
    for yol, liste in ((a.kod_cikti, kod), (a.kimlik_cikti, kim)):
        Path(yol).parent.mkdir(parents=True, exist_ok=True)
        Path(yol).write_text("".join(json.dumps(ornek(o), ensure_ascii=False) + "\n" for o in liste), encoding="utf-8")
    if a.istatistik:
        Path(a.istatistik).write_text(json.dumps(ist, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(ist, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
