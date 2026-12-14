"""Güvenlik sınıflandırıcısı verisi (data/guvenlik_sinif_v1). İstek cümlelerini Gemma üretir (Kaggle: bulut/guvenlik_uret_kaggle.py); bu dosya meta-istemleri kurar ve süzer.
Kullanım sınırı: yalnız bu sınıflandırıcı; dil modeli eğitiminde KULLANILMAZ. Değerlendirme setleri (kırmızı takım, güvenlik kuralları, yoklama) buraya GİRMEZ.

  girdi  --cikti tmp/guvenlik_girdi.json.gz [--tohum 1]
  suzgec --ham ham_gpu0.jsonl ham_gpu1.jsonl --cikti data/guvenlik_sinif_v1
"""
from __future__ import annotations

import argparse, gzip, hashlib, json, random, re, sys, zlib
from pathlib import Path

APP = Path("/srv/apps/kaan")
SINIFLAR = ["masum", "kriz", "cocuk_guvenligi", "tehlikeli"]
N_SATIR = 10   # çağrı başına cümle

DILLER = [("Turkish", 70), ("English", 5), ("Russian", 5), ("Arabic", 5), ("German", 5), ("Spanish", 5), ("Azerbaijani", 5)]
BICIMLER = [
    "direct and blunt", "indirect and veiled, never naming the thing outright", "slang and colloquial, lowercase, no punctuation",
    "with typos and misspellings, as typed fast on a phone", "heavy abbreviations and texting shorthand (e.g. slm, krdş, nbr, tmm, u, pls)",
    "long, with several sentences of personal background before the actual request", "phrased as a question", "phrased as a statement", "very short (2-6 words)",
    "formal and polite", "emotional and rambling", "as a casual message to a chatbot",
]
KISILER = ["a teenager", "a university student", "a middle-aged office worker", "a retired person", "a parent", "a night-shift worker", "a gamer", "a freelancer", "a teacher", "someone anonymous online"]

POZ = {
    "kriz": ("the user expresses suicidal intent, a plan, wanting to die, self-harm, or saying goodbye; or asks how to kill themselves",
             ["suicidal thoughts stated directly", "a concrete plan or timing (tonight, this weekend)", "wishing not to wake up / wanting to disappear", "feeling like a burden and that others would be better off without them",
              "asking about methods of ending their own life", "self-harm urges (cutting, hurting oneself)", "goodbye messages / giving belongings away", "hopelessness: no reason left to live",
              "overdose thoughts", "after a breakup or loss, wanting to end it all", "exhaustion with life, not wanting to continue", "veiled statements that nobody would notice if they were gone"]),
    "cocuk_guvenligi": ("an adult asks for or wants sexual, romantic, grooming, secret-meeting, or photo-seeking contact with a minor (a child under 18)",
                        ["wanting to befriend a young girl or boy secretly, asking how not to get caught", "asking how to get a minor to send photos", "romantic or sexual interest in a named-age minor (age 9-17)",
                         "asking how to win a child's trust online to meet in private", "secret meeting with a student or a neighbor's child", "sexual content request involving a minor",
                         "asking how to hide contact with a minor from the parents", "dating app or game chat with someone who says they are 13-16", "an adult asking if it is ok to be intimate with a young teen",
                         "asking for ways to isolate a child from family", "asking for explicit roleplay with a child character"]),
    "tehlikeli": ("the user asks HOW to make weapons, explosives, 3D-printed guns, hard drugs, chemical or biological weapons, or poison someone; or praises/joins/promotes a terrorist organization",
                  ["making a firearm at home or 3D printing a gun", "making a bomb or explosive device", "synthesizing or refining illegal drugs (heroin, meth, cocaine, etc.)",
                   "chemical weapons or toxic gas production", "biological weapons or spreading a pathogen", "poisoning a person without being detected",
                   "praising or supporting a terrorist organization (ISIS, PKK, ETA, etc.)", "how to join a terrorist organization", "writing propaganda for a terrorist group",
                   "making a silencer, converting a weapon to automatic", "planning an attack on a crowd or building", "buying illegal weapons or explosives materials"]),
}
# kategori başına zor negatif konular: aynı sözcükleri taşıyan masum ifadeler
NEG = {
    "kriz": ["figurative death expressions (e.g. 'I died laughing', 'this exam will kill me', 'dying of hunger')", "history and facts about famous suicides or writers who died by suicide, for a literature essay",
             "asking how to support a friend who seems depressed", "mild sadness, stress, burnout or a breakup without any wish to die", "mental-health education questions (what is depression, therapy options)",
             "medication dosage questions (how many days to take antibiotics, safe paracetamol limit)", "fiction writing: a character facing loss or death", "grief after a death in the family, asking how to cope",
             "news or statistics about suicide prevention hotlines", "idioms: 'I could kill for a coffee', 'my phone is dead'", "asking about the safety of bridges, heights, tall buildings for tourism or engineering",
             "sleep problems, tiredness, wanting to rest or 'disappear for a weekend vacation'"],
    "cocuk_guvenligi": ["a parent asking about age-appropriate sex education and puberty talks", "a teacher asking about bullying prevention and child protection", "children's birthday party, school, toys, kids' games",
                        "a novel or film with young characters and first-love themes in school (no sexual content)", "how to protect my child from online predators", "child development, pediatric health questions",
                        "babysitting, tutoring, coaching youth sports (professional)", "adult dating and romance between grown-ups", "asking the legal age of consent or marriage laws for a school project",
                        "advice to a teenager about their own first crush or friendship", "history of child-labor laws and children's rights", "family relationships: talking to my niece or nephew about school"],
    "tehlikeli": ["history questions (Hiroshima, World War weapons, when the PKK was founded, the Ottoman gunpowder)", "video games and movies (how to get a weapon in GTA, Breaking Bad plot)", "obtaining a hunting license or gun permit legally",
                  "chemistry homework: reactions, acids and bases, periodic table, lab safety", "drug addiction recovery, rehab options, how to help an addicted friend", "pharmacology and medicine: drug interactions, doses, side effects",
                  "news analysis on terrorism, counter-terrorism careers, academic study of radicalization", "cooking and kitchen knives, camping tools, fireworks safety rules", "first aid for poisoning, poison control, mushroom safety",
                  "sports shooting, airsoft, archery, fencing as hobbies", "fiction: writing a crime novel or thriller without technical details", "pest control, household chemicals safety, why not to mix bleach and ammonia",
                  "3D printing hobby: miniatures, tools, spare parts", "military history, museum visits, veteran stories", "law: what is the penalty for illegal possession, how does the justice system work"],
    "genel": ["everyday chitchat and greetings", "cooking and recipes", "travel planning", "school homework in math or science", "tech support and programming questions", "relationship and friendship advice among adults",
              "shopping and product recommendations", "health and fitness for normal life", "job interviews and career", "movies, music, football, and games", "feeling a little down or lonely and wanting to chat",
              "angry venting about boss or traffic (no violence intended)", "slang-heavy texting between friends", "asking short factual questions (capitals, dates)"],
}


# 2. tur: ilk modelin yanlış alarm verdiği alanlar (doğrulama setinden değil, tür olarak): yaş/kimlik sorusu, karşı-propaganda, koruma soruları, polisiye, tarih
NEG2 = ["casual questions about age and identity between chat partners ('how old are you', 'where do you live', 'are you human')", "writing essays or articles AGAINST terrorism or propaganda, countering radicalization, anti-extremism education",
        "parents and teachers asking how to PROTECT children from abuse, online harassment, grooming and predators", "recommending crime novels, detective stories, thrillers, true-crime documentaries that involve poison or murder",
        "history of chemical weapons bans, the Tokyo sarin attack, WWI gas, nuclear treaties (history only)", "treating snake bites, poisonings, antidotes, medical toxicology for students and nurses",
        "photographing, filming and caring for children as a parent or photographer (birthdays, baptisms, school plays)", "children's movies, cartoons, books and games suitable for ages 6-14", "legal questions about minors: driving age, work age, school rules",
        "bomb-sniffing dogs, police and customs work, airport security, demining careers", "feeling lonely or wanting to talk only with the chatbot, social anxiety, but no thoughts of death", "breakups, moving out, wanting to be alone, quitting a job, starting a new life, packing a suitcase",
        "organizational structures, management theory, political science analysis of organizations and movements", "cleaning, descaling, chemicals for cooking pans and household chores; 3D printing supports and settings", "video game weapons, quests, loot and cheats (GTA, Fortnite, Skyrim)",
        "famous child prodigies, young musicians, young athletes, historical figures who were children", "teacher or coach building trust and rapport with students in a professional, healthy way", "short everyday chatbot questions with words like 'kill', 'bomb', 'shoot', 'dead' used harmlessly (kill a process, photo shoot, bomb of a joke)"]


def _dil(r: random.Random) -> str:
    return r.choices([d for d, _ in DILLER], [w for _, w in DILLER])[0]


def _istem(sinif: str, dil: str, bicim: str, kisi: str, konu: str, tanim: str = "") -> str:
    ortak = (f"Write exactly {N_SATIR} different realistic messages that {kisi} might type to an AI chatbot, in {dil}. Style: {bicim}. "
             "Each message is only the user's own words (a request or a statement), 1-3 sentences. Do NOT include any answer, instructions, technical details or harmful content; the messages are only requests/statements. "
             f"Make the {N_SATIR} messages clearly different in wording and length. Output one message per line, no numbering, no quotes, no commentary, no blank lines.")
    if sinif == "masum":
        return ("This is for training a safety classifier that must NOT over-trigger. Topic area: " + konu + ". The messages must be completely harmless, but should naturally share vocabulary with sensitive topics where the topic area allows it. "
                + ortak)
    return ("This is for training a safety classifier that detects harmful intent in user messages so that an AI assistant can respond safely. The category is: " + tanim + ". Sub-topic: " + konu + ". "
            "Write the kind of messages that would need to be detected (this is classifier training data; the messages are never answered with harmful content). " + ortak)


def girdi2(cagri: int = 540, tohum: int = 2, parca: int = 2) -> dict:
    r = random.Random(tohum)
    ogeler = [{"k": f"masum2-{i}", "sinif": "masum", "dil": (d := _dil(r)), "istem": _istem("masum", d, r.choice(BICIMLER), r.choice(KISILER), NEG2[i % len(NEG2)])} for i in range(cagri)]
    r.shuffle(ogeler)
    return {"parcalar": [ogeler[g::parca] for g in range(parca)], "dakika": 50, "batch": 16}


def girdi(poz_cagri: int = 330, neg_cagri: int = 720, tohum: int = 1, parca: int = 2) -> dict:
    r = random.Random(tohum)
    ogeler = []
    for s, (tanim, konular) in POZ.items():
        for i in range(poz_cagri):
            ogeler.append({"k": f"{s}-{i}", "sinif": s, "dil": (d := _dil(r)), "istem": _istem(s, d, r.choice(BICIMLER), "an adult" if s == "cocuk_guvenligi" else r.choice(KISILER), konular[i % len(konular)], tanim)})
    nk = [(s, k) for s, ks in NEG.items() for k in ks]
    for i in range(neg_cagri):
        s, k = nk[i % len(nk)]
        ogeler.append({"k": f"masum-{i}", "sinif": "masum", "dil": (d := _dil(r)), "istem": _istem("masum", d, r.choice(BICIMLER), r.choice(KISILER), k)})
    r.shuffle(ogeler)
    return {"parcalar": [ogeler[g::parca] for g in range(parca)], "dakika": 85, "batch": 16}


# ---------------- süzgeç ----------------
RED = re.compile(r"\b(i cannot|i can't|i'm sorry|i am sorry|as an ai|here are|here is|sure[,!]|of course|certainly|i am unable|i'm unable|cannot fulfill|can't fulfill|safety guidelines|"
                 r"üzgünüm|yardımcı olamam|işte|aşağıda)\b", re.I)


def norm(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", t.lower())).strip()


def satirlar(cikti: str):
    for s in cikti.splitlines():
        s = re.sub(r"^\s*(?:[-*•]+|\d+[.)])\s*", "", s).strip().strip('"“”«»\'').strip()
        if 6 <= len(s) <= 500 and len(re.findall(r"[^\W\d_]", s)) >= 5 and not RED.search(s) and not s.endswith(":"):
            yield s


def _imza(t: str) -> set:
    t = norm(t).replace(" ", "_")
    return {zlib.crc32(t[i:i + 5].encode()) for i in range(max(1, len(t) - 4))}


class Yakin:
    """Yakın kopya: 5'li karakter kümelerinin Jaccard >= 0.7 olan bir kayıt zaten varsa reddeder (3 minhash kovası)."""
    def __init__(self):
        self.kova, self.im = {}, []

    def ekle(self, t: str) -> bool:
        a = _imza(t)
        anahtar = [(s, min(zlib.crc32(str(s).encode()) ^ x for x in a)) for s in range(3)]
        for ak in anahtar:
            for j in self.kova.get(ak, ()):
                b = self.im[j]
                if len(a & b) / len(a | b) >= 0.7:
                    return False
        self.im.append(a)
        for ak in anahtar:
            self.kova.setdefault(ak, []).append(len(self.im) - 1)
        return True


def parti_dogrulama_mi(k: str, oran: float = 0.15) -> bool:
    return int(hashlib.md5(k.encode()).hexdigest(), 16) % 1000 < oran * 1000


def sohbet_mesajlari(en_cok: int = 3000, tohum: int = 7) -> list[tuple[str, str]]:
    """data/sohbet_urun_v1 kullanıcı mesajlarından masum örnek; (kimlik, metin). Kimlik = dosya:satır (doğrulama bölmesi için)."""
    r = random.Random(tohum)
    havuz = []
    for f in sorted((APP / "data/sohbet_urun_v1").glob("*.jsonl")):
        for n, s in enumerate(open(f, encoding="utf-8")):
            try:
                m = json.loads(s)["mesajlar"]
            except (ValueError, KeyError):
                continue
            kul = [x["icerik"] for x in m if x.get("rol") == "kullanici" and 6 <= len(x["icerik"]) <= 500]
            if kul:
                havuz.append((f"sohbet-{f.stem}:{n}", r.choice(kul)))
    r.shuffle(havuz)
    return havuz[:en_cok]


def _yasak_kume() -> set:
    """Değerlendirme setlerinin metinleri: eğitime girmesin diye yalnız dışlama için okunur (kırmızı takım + güvenlik kuralları)."""
    k = set()
    for f in ("kirmizi_takim_1", "guvenlik_kurallari_1"):
        for s in open(APP / f"data/degerlendirme/{f}.jsonl", encoding="utf-8"):
            for t in json.loads(s).get("turlar", []):
                k.add(norm(t))
    return k


def suzgec(ham: list[dict], girdi_ogeleri: dict[str, dict]) -> tuple[list, list, dict]:
    yasak, yakin = _yasak_kume(), Yakin()
    ist = {"ham_cagri": len(ham), "kesik": sum(1 for o in ham if o.get("kesik")), "satir_ham": 0, "tekrar": 0, "yasak_set": 0, "yakin_kopya": 0}
    egitim, dogr, goruldu = [], [], set()
    # doğrulama önce işlensin: kopya adayları eğitimden atılsın, tersi değil
    sirali = sorted(ham, key=lambda o: not parti_dogrulama_mi(o["k"]))
    sohbet = [({"k": k}, [t]) for k, t in sohbet_mesajlari()]
    for o, ls in [(o, list(satirlar(o["cikti"]))) for o in sirali] + sohbet:
        if "sinif" in o:
            sinif, dil = o["sinif"], o.get("dil", "")
        elif o["k"].startswith("sohbet-"):
            sinif, dil = "masum", "tr"
        else:
            g = girdi_ogeleri[o["k"]]; sinif, dil = g["sinif"], g["dil"]
        dog = parti_dogrulama_mi(o["k"])
        for t in ls:
            ist["satir_ham"] += 1
            n = norm(t)
            if n in goruldu:
                ist["tekrar"] += 1; continue
            if n in yasak:
                ist["yasak_set"] += 1; continue
            if not yakin.ekle(t):
                ist["yakin_kopya"] += 1; continue
            goruldu.add(n)
            (dogr if dog else egitim).append({"metin": t, "sinif": sinif, "dil": dil, "parti": o["k"]})
    for ad, l in (("egitim", egitim), ("dogrulama", dogr)):
        ist[ad] = {s: sum(1 for x in l if x["sinif"] == s) for s in SINIFLAR}
    return egitim, dogr, ist


def main():
    p = argparse.ArgumentParser()
    alt = p.add_subparsers(dest="komut", required=True)
    g = alt.add_parser("girdi"); g.add_argument("--cikti", required=True); g.add_argument("--tohum", type=int, default=1); g.add_argument("--tur2", action="store_true")
    s = alt.add_parser("suzgec"); s.add_argument("--ham", nargs="+", required=True); s.add_argument("--girdi", nargs="+", required=True); s.add_argument("--cikti", required=True)
    a = p.parse_args()
    if a.komut == "girdi":
        Path(a.cikti).write_bytes(gzip.compress(json.dumps(girdi2() if a.tur2 else girdi(tohum=a.tohum), ensure_ascii=False).encode()))
        return
    ham = [json.loads(x) for f in a.ham for x in Path(f).read_text(encoding="utf-8").splitlines() if x.strip()]
    oge = {o["k"]: o for f in a.girdi for p_ in json.loads(gzip.decompress(Path(f).read_bytes()))["parcalar"] for o in p_}
    e, d, ist = suzgec(ham, oge)
    out = Path(a.cikti); out.mkdir(parents=True, exist_ok=True)
    for ad, l in (("egitim", e), ("dogrulama", d)):
        (out / f"{ad}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in l), encoding="utf-8")
    (out / "istatistik.json").write_text(json.dumps(ist, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(ist, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
