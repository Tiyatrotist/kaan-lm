#!/usr/bin/env bash
# Eğitim sonrası otomatik test: sabit sorular -> logs/kaan-rapor.txt (+ kısa özet Telegram'a)
KOK=/srv/apps/kaan; K="$KOK/source/kaan.sh"; cd "$KOK"
S="Sen Kaan'sın. Türkçe, kısa, öz ve doğru cevap verirsin."
CK=workspaces/kaan-mini-sohbet-v2/en_iyi.pt
[ -f "$CK" ] || CK=workspaces/kaan-mini-sohbet/en_iyi.pt
{
  echo "== Rapor $(date '+%F %T') =="
  echo "-- ön eğitim doğrulama --"
  "$K" degerlendir workspaces/kaan-mini/en_iyi.pt --adim 100 2>&1 | grep -E "checkpoint|perplexity"
  echo "-- metin devam ettirme --"
  for m in "Türkiye'nin başkenti" "Bir varmış bir yokmuş" "Mustafa Kemal Atatürk"; do
    "$K" uret workspaces/kaan-mini/en_iyi.pt "$m" --uzunluk 50 --sicaklik 0.7 2>&1 | grep -v -E "Warning|^---|^$" | head -3
  done
  echo "-- sohbet ($CK) --"
  for q in "Sen kimsin?" "Merhaba!" "göz ne demek?" "ekmek nedir?" "Türkiye'nin başkenti neresidir?" "Bir cümlede kitap kelimesini kullanır mısın?"; do
    echo "S: $q"
    echo "$q" | "$K" --ayar config/kaan-mini-sohbet.yaml sohbet "$CK" --sistem "$S" --sicaklik 0.4 --uzunluk 60 2>&1 | grep -oE "Kaan *: .*" | head -1
  done
} > logs/kaan-rapor.txt 2>&1
"$KOK/source/hatlar/bildir.sh" "$(head -c 3500 logs/kaan-rapor.txt)"
