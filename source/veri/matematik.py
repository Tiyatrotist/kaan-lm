"""Görev 9c: güvenli hesap aracı + program üretimi adım adım matematik soruları.

  hesapla("12*37") -> "444"          ast ile; yalnız sayı, + - * / // % **, parantez; eval YOK. Kesin (Fraction) hesap.
                                     Çıktı: tam sayı "444", sonlu ondalık "3,5" (Türkçe virgül), değilse kesir "1/3".
                                     Girdide × x ÷ : ve virgüllü ondalık ("3,5") kabul edilir.
  soru_uret(tur, zorluk, tohum) -> {"soru", "cozum_adimlari", "cevap", "ifade"}
                                     cevap = hesapla(ifade) (Python'la kesin); son adım cevabı içerir.

Hesap aracı tokenları (Görev 10): modelin yazdığı <|hesap|>12*37<|/hesap|> araya `hesapla` sonucu konur.
"""
from __future__ import annotations

import ast
import math
import operator
import random
import re
from fractions import Fraction

TURLER = ("toplama", "cikarma", "carpma", "bolme", "kesir", "yuzde", "denklem", "problem")
EN_FAZLA_BASAMAK = 60          # ara/son sonuçta sınır (2**100000 gibi saldırıları keser)
ISLEC = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
         ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow}


def _sinirla(x: Fraction) -> Fraction:
    if max(abs(x.numerator), x.denominator).bit_length() > EN_FAZLA_BASAMAK * 3.33:
        raise ValueError("Sonuç çok büyük.")
    return x


def _deger(d: ast.AST) -> Fraction:
    if isinstance(d, ast.Constant) and type(d.value) in (int, float):
        return Fraction(str(d.value))                      # 0.1 → 1/10 (ikili kayan nokta hatası yok)
    if isinstance(d, ast.UnaryOp) and isinstance(d.op, (ast.UAdd, ast.USub)):
        v = _deger(d.operand)
        return -v if isinstance(d.op, ast.USub) else v
    if isinstance(d, ast.BinOp) and type(d.op) in ISLEC:
        a, b = _deger(d.left), _deger(d.right)
        if isinstance(d.op, (ast.Div, ast.FloorDiv, ast.Mod)) and b == 0:
            raise ValueError("Sıfıra bölme tanımsızdır.")
        if isinstance(d.op, ast.Pow):
            if b.denominator != 1 or abs(b) > 256 or abs(a) > 10 ** 6:
                raise ValueError("Üs yalnızca 256'ya kadar tam sayı olabilir.")
            if a == 0 and b < 0:
                raise ValueError("Sıfıra bölme tanımsızdır.")
        return _sinirla(Fraction(ISLEC[type(d.op)](a, b)))
    raise ValueError("Yalnızca sayılar, + - × ÷ işlemleri ve parantez kullanılabilir.")


def bicimle(x: Fraction) -> str:
    """Tam sayı → "444"; sonlu ondalık → "3,5"; değilse sadeleşmiş kesir → "1/3"."""
    if x.denominator == 1:
        return str(x.numerator)
    q = x.denominator
    for p in (2, 5):
        while q % p == 0:
            q //= p
    if q != 1:
        return f"{x.numerator}/{x.denominator}"
    isaret, x = ("-" if x < 0 else ""), abs(x)
    tam, kalan, basamak = x.numerator // x.denominator, x - x.numerator // x.denominator, ""
    while kalan:
        kalan *= 10
        basamak += str(kalan.numerator // kalan.denominator)
        kalan -= kalan.numerator // kalan.denominator
    return f"{isaret}{tam},{basamak}"


def hesapla(ifade: str) -> str:
    m = (ifade or "").strip()
    m = re.sub(r"(\d),(\d)", r"\1.\2", m)                              # 3,5 → 3.5
    m = m.replace("×", "*").replace("÷", "/").replace(":", "/").replace("−", "-")
    m = re.sub(r"(?<=[\d)\s])[xX](?=[\s\d(])", "*", m)                 # 12x37
    if not m or len(m) > 200:
        raise ValueError("Boş ya da çok uzun ifade.")
    try:
        agac = ast.parse(m, mode="eval")
    except SyntaxError:
        raise ValueError("İfade anlaşılamadı.") from None
    return bicimle(_deger(agac.body))


# --------------------------------------------------------------------------- soru üretimi
ADLAR = ("Ayşe", "Mehmet", "Zeynep", "Emre", "Elif", "Can", "Deniz", "Burak", "Selin", "Mert", "Ece", "Kerem")
NESNE = ("elma", "kalem", "kitap", "bilye", "ceviz", "defter", "çikolata", "kart", "fidan", "balon")


# sayının okunuşunun son hecesi: (son ünlü, ünlüyle mi bitiyor) — ek uyumu için ("30'u", "20'si", "40'ı", "100'ü")
_BIRLER = {1: ("i", False), 2: ("i", True), 3: ("ü", False), 4: ("ü", False), 5: ("e", False), 6: ("ı", True),
           7: ("i", True), 8: ("i", False), 9: ("u", False)}
_ONLAR = {1: ("o", False), 2: ("i", True), 3: ("u", False), 4: ("ı", False), 5: ("i", True), 6: ("ı", False),
          7: ("i", False), 8: ("e", False), 9: ("a", False)}
_DAR = {"a": "ı", "ı": "ı", "e": "i", "i": "i", "o": "u", "u": "u", "ö": "ü", "ü": "ü"}


def _son_hece(n: int) -> tuple[str, bool]:
    n = abs(n)
    if n % 10:
        return _BIRLER[n % 10]
    if n % 100:
        return _ONLAR[n // 10 % 10]
    if n % 1000:
        return ("ü", False)                                   # yüz
    if n % 10 ** 6:
        return ("i", False)                                   # bin
    return ("o", False)                                       # milyon


def iyelik(n: int, belirtme: bool = False) -> str:
    """30 → "30'u" (belirtme: "30'unu"); 20 → "20'si" ("20'sini"); 40 → "40'ı"."""
    unlu, unluyle = _son_hece(n)
    d = _DAR[unlu]
    ek = ("s" if unluyle else "") + d + (("n" + d) if belirtme else "")
    return f"{n}'{ek}"


def _sayi(r: random.Random, zorluk: int, en_az: int = 2) -> int:
    return r.randint(en_az, (12, 99, 999)[zorluk - 1] if zorluk <= 3 else 9999)


def _basamaklar(n: int) -> str:
    """345 → "300 + 40 + 5" (basamak değerlerine ayırma)."""
    s = str(n)
    parca = [str(int(c) * 10 ** (len(s) - i - 1)) for i, c in enumerate(s) if c != "0"]
    return " + ".join(parca) or "0"


def _toplama(r, z):
    a, b = _sayi(r, z), _sayi(r, z)
    ad = [f"{a} + {b} işlemini basamak değerlerine ayırarak yapalım.",
          f"{a} = {_basamaklar(a)} ve {b} = {_basamaklar(b)}."]
    for kat, isim in ((100, "Yüzlükler"), (10, "Onluklar"), (1, "Birlikler")):
        x, y = a // kat % 10 * kat, b // kat % 10 * kat
        if (x or y) and (kat < 1000):
            ad.append(f"{isim}: {x} + {y} = {x + y}.")
    ad.append(f"Hepsini toplarız: {a} + {b} = {a + b}.")
    return f"{a} + {b} kaçtır?", ad, str(a + b), f"{a} + {b}"


def _cikarma(r, z):
    a, b = sorted((_sayi(r, z), _sayi(r, z)), reverse=True)
    ad = [f"{a} sayısından {b} çıkaracağız.",
          f"Önce {b} sayısını onluk ve birlik olarak ayıralım: {_basamaklar(b)}."]
    kalan = a
    for parca in [int(p) for p in _basamaklar(b).split(" + ") if p != "0"]:
        ad.append(f"{kalan} - {parca} = {kalan - parca}.")
        kalan -= parca
    ad.append(f"Sonuç: {a} - {b} = {a - b}.")
    return f"{a} - {b} işleminin sonucu nedir?", ad, str(a - b), f"{a} - {b}"


def _carpma(r, z):
    a, b = _sayi(r, z), r.randint(2, (9, 19, 99)[min(z, 3) - 1])
    onlar, birler = b // 10 * 10, b % 10
    if onlar and birler:
        ad = [f"{a} × {b} işleminde {b} sayısını parçalayalım: {_basamaklar(b)}.",
              f"{a} × {onlar} = {a * onlar}.", f"{a} × {birler} = {a * birler}.",
              f"İki sonucu toplarız: {a * onlar} + {a * birler} = {a * b}."]
    else:
        ad = [f"{a} sayısını {b} kez toplamak, {a} × {b} demektir.", f"{a} × {b} = {a * b}."]
    ad.append(f"Cevap: {a} × {b} = {a * b}.")
    return f"{a} ile {b} sayısının çarpımı kaçtır?", ad, str(a * b), f"{a} * {b}"


def _bolme(r, z):
    b, bolum = r.randint(2, (9, 12, 25)[min(z, 3) - 1]), _sayi(r, z)
    a = b * bolum
    ad = [f"{a} sayısını {b} sayısına bölmek, {b} ile çarpınca {a} eden sayıyı bulmaktır.",
          f"Deneme: {b} × {bolum} = {a}.", f"O hâlde {a} : {b} = {bolum}."]
    return f"{a} : {b} kaçtır?", ad, str(bolum), f"{a} / {b}"


def _kesir(r, z):
    pay_sinir = (5, 9, 15)[min(z, 3) - 1]
    b, d = r.randint(2, pay_sinir), r.randint(2, pay_sinir)
    a, c = r.randint(1, b - 1), r.randint(1, d - 1)                    # basit kesirler
    islem = r.choice("+-") if z > 1 else "+"
    if islem == "-" and Fraction(a, b) < Fraction(c, d):
        a, b, c, d = c, d, a, b
    ortak = b * d // math.gcd(b, d)
    a2, c2 = a * ortak // b, c * ortak // d
    ham = a2 + c2 if islem == "+" else a2 - c2
    sonuc = Fraction(ham, ortak)
    cevap = f"{sonuc.numerator}/{sonuc.denominator}" if sonuc.denominator != 1 else str(sonuc.numerator)
    ad = ([f"Paydalar zaten eşit: {ortak}."] if b == d else
          [f"Paydaları eşitleyelim: {b} ve {d} için ortak payda {ortak}.", f"{a}/{b} = {a2}/{ortak} ve {c}/{d} = {c2}/{ortak}."])
    ad += [
           f"Payları {'toplarız' if islem == '+' else 'çıkarırız'}: {a2} {islem} {c2} = {ham}, yani {ham}/{ortak}."]
    if sonuc != Fraction(ham, ortak) or (sonuc.numerator, sonuc.denominator) != (ham, ortak):
        ad.append(f"Sadeleştiririz: {ham}/{ortak} = {cevap}.")
    ad.append(f"Cevap: {cevap}.")
    return f"{a}/{b} {islem} {c}/{d} işleminin sonucu nedir?", ad, cevap, f"{a}/{b} {islem} {c}/{d}"


def _yuzde(r, z):
    p = r.choice((10, 20, 25, 50, 5, 15, 30, 40, 75, 12, 35))
    x = r.randint(1, (10, 50, 200)[min(z, 3) - 1]) * 20
    sonuc = hesapla(f"{x} * {p} / 100")
    ad = [f"Bir sayının yüzde {iyelik(p, belirtme=True)} bulmak için sayıyı {p} ile çarpıp 100'e böleriz.",
          f"{x} × {p} = {x * p}.", f"{x * p} : 100 = {sonuc}.", f"Cevap: {x} sayısının yüzde {iyelik(p)} {sonuc}."]
    return f"{x} sayısının %{iyelik(p)} kaçtır?", ad, sonuc, f"{x} * {p} / 100"


def _denklem(r, z):
    a, x = r.randint(2, (5, 9, 15)[min(z, 3) - 1]), r.randint(-5 if z > 2 else 1, (10, 20, 50)[min(z, 3) - 1])
    b = r.randint(1, (10, 30, 99)[min(z, 3) - 1]) * r.choice((1, -1) if z > 1 else (1,))
    c = a * x + b
    isaretli = f"+ {b}" if b >= 0 else f"- {-b}"
    ad = [f"Denklem: {a}x {isaretli} = {c}.",
          f"{'Her iki taraftan ' + str(b) + ' çıkarırız' if b >= 0 else 'Her iki tarafa ' + str(-b) + ' ekleriz'}: {a}x = {c - b}.",
          f"Her iki tarafı {a} sayısına böleriz: x = {c - b} : {a} = {x}.",
          f"Kontrol: {a} × {x} {isaretli} = {c}. Cevap: x = {x}."]
    return f"{a}x {isaretli} = {c} denkleminde x kaçtır?", ad, str(x), f"({c} - ({b})) / {a}"


def _problem(r, z):
    ad, nesne = r.choice(ADLAR), r.choice(NESNE)
    tur = r.randrange(5)
    if tur == 0:
        a, b = _sayi(r, z), _sayi(r, z)
        return (f"{ad}, pazardan {a} tane {nesne} aldı. Eve dönerken {b} tane daha aldı. {ad} toplam kaç tane {nesne} aldı?",
                [f"İlk alınan: {a}, sonra alınan: {b}.", "Toplamı bulmak için toplarız.", f"{a} + {b} = {a + b}. Cevap: {a + b}."],
                str(a + b), f"{a} + {b}")
    if tur == 1:
        a, b = sorted((_sayi(r, z, 5), _sayi(r, z)), reverse=True)
        return (f"Bir sınıfta {a} öğrenci var. Bunlardan {b} tanesi geziye gitti. Sınıfta kaç öğrenci kaldı?",
                [f"Toplam öğrenci: {a}, giden: {b}.", "Kalanı bulmak için çıkarırız.", f"{a} - {b} = {a - b}. Cevap: {a - b}."],
                str(a - b), f"{a} - {b}")
    if tur == 2:
        a, b = _sayi(r, z), r.randint(2, 12)
        return (f"Bir kutuda {a} {nesne} var. {b} kutuda toplam kaç {nesne} vardır?",
                [f"Her kutuda {a}, kutu sayısı {b}.", "Toplam için kutu sayısıyla çarparız.", f"{a} × {b} = {a * b}. Cevap: {a * b}."],
                str(a * b), f"{a} * {b}")
    if tur == 3:
        b, k = r.randint(2, 9), _sayi(r, z)
        return (f"{b * k} {nesne} {b} arkadaş arasında eşit paylaştırılıyor. Her birine kaç {nesne} düşer?",
                [f"Toplam {b * k}, kişi sayısı {b}.", "Eşit paylaştırmak bölmedir.", f"{b * k} : {b} = {k}. Cevap: {k}."],
                str(k), f"{b * k} / {b}")
    para = r.randint(5, (10, 50, 200)[min(z, 3) - 1]) * 10
    e, s = r.randint(1, para // 20) * 5, r.randint(1, para // 20) * 5
    return (f"{ad} {para} TL ile markete gitti. {e} TL'ye ekmek, {s} TL'ye süt aldı. Geriye kaç TL'si kaldı?",
            [f"Harcanan: {e} + {s} = {e + s} TL.", f"Kalan: {para} - {e + s} = {para - e - s} TL.", f"Cevap: {para - e - s}."],
            str(para - e - s), f"{para} - {e} - {s}")


_URETICI = {"toplama": _toplama, "cikarma": _cikarma, "carpma": _carpma, "bolme": _bolme, "kesir": _kesir,
            "yuzde": _yuzde, "denklem": _denklem, "problem": _problem}


def soru_uret(tur: str, zorluk: int, tohum) -> dict:
    """Aynı (tur, zorluk, tohum) → aynı soru. Cevap ifadeden bağımsız olarak doğrulanır."""
    r = random.Random(f"{tur}|{zorluk}|{tohum}")
    soru, adimlar, cevap, ifade = _URETICI[tur](r, zorluk)
    if hesapla(ifade) != hesapla(cevap):                    # üretici hatası: asla yanlış cevaplı örnek çıkmaz
        raise AssertionError(f"tutarsız soru: {soru} → {cevap} ≠ {ifade}")
    return {"tur": tur, "zorluk": zorluk, "soru": soru, "cozum_adimlari": adimlar, "cevap": cevap, "ifade": ifade}
