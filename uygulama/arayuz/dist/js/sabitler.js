// Ortak sabitler: API kökü, sınırlar, varsayılan ayarlar, metinler.

// Her zaman aynı kökene göreli yol (ARAYUZ_KURALLARI §1). Mutlak adres yazılmaz.
export const API_TABANI = '/v1';

export const SAGLIK_ARALIGI_MS = 10000;

// API sınırları (§3)
export const MESAJ_ENFAZLA = 20;
export const ICERIK_ENFAZLA = 2000;

// "mesgul" cevabında yeniden deneme: en fazla 3 kez, 3–5 sn arayla (§3)
export const MESGUL_DENEME = 1; // en fazla 1 kez: API sırası var, her yeniden deneme sıranın sonuna atar (§3)
export const MESGUL_BEKLEME_MS = 4000;

export const VARSAYILAN_AYAR = {
  sicaklik: null, // null = gönderilmez, modelin önerdiği kullanılır (GET /v1/model → onerilen; §3)
  top_k: 50,
  top_p: 0.95,
  tekrar_cezasi: 1.15,
  en_fazla_token: 120,
};

// Güvenli, Kaan'ın iyi yaptığı örnek sorular (§7)
export const ORNEK_SORULAR = [
  'Sen kimsin?',
  'Merhaba!',
  '‘kitap’ kelimesini bir cümlede kullanır mısın?',
  'Fotosentez nedir?',
];

// Örnek soru havuzu, ilgiye göre (tanışmada seçilen kaan.ilgi önce gelir). Hepsi canlı modelde denendi (2026-11-13). Atatürk,
// Mevlana, Yunus Emre, yer çekimi, Ay çekirdeğin RAG düzeltmesinden sonra eklendi; "Gökkuşağı" ve "Kapadokya" hâlâ dışarıda (çekirdek).
// Yeni soru eklemeden önce 8750'de dene. "Başka öneriler" düğmesi havuzda 4'er ilerler (sohbet.js).
export const ILGI_SORULARI = {
  ogren: ['Fotosentez nedir?', 'DNA nedir?', 'Su döngüsü nedir?', 'Mitoz bölünme nedir?', 'Atmosfer nedir?', 'Deprem nasıl oluşur?', 'Yer çekimi nedir?', 'Ay neden şekil değiştirir?'],
  dil: ['‘kitap’ kelimesini bir cümlede kullanır mısın?', '‘Gönül’ ne demek?', '‘deniz’ kelimesini bir cümlede kullanır mısın?',
    '‘Merak’ ne demek?', '‘Vefa’ ne demek?', '‘Sabır’ kelimesinin anlamı nedir?'],
  merak: ['İzmir’de hava nasıl?', 'Dolar kaç TL?', 'Atatürk kimdir?', 'Ankara hakkında bilgi verir misin?', 'Mevlana kimdir?', 'Van Gölü hakkında bilgi verir misin?',
    'Nasreddin Hoca kimdir?', 'Yunus Emre kimdir?', 'İstanbul hakkında bilgi verir misin?'],
  sohbet: ['Sen kimsin?', 'Merhaba!', 'Nasılsın?'],
};

export const YENI_SOHBET_BASLIGI = 'Yeni sohbet';

// Google ile giriş: tam sayfa yönlendirme (Google'ın betiği yüklenmez). İstemci kimliği gizli değildir.
// Kaynak: products/arayuz/yapilandirma/firebase-web.json; dönüş sayfası /giris/google (dist/giris/google.html).
export const GOOGLE_ISTEMCI = '<OAUTH_ISTEMCI_KIMLIGI>';
export const GOOGLE_DONUS = `${location.origin}/giris/google`;
