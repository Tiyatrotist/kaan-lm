#!/usr/bin/env bash
# Veri toplayıcıların bitmesini bekler (en fazla 2 saat), sonra eğitim hattını başlatır ve açılışta
# otomatik başlayacak şekilde etkinleştirir. Elle iptal: systemctl --user stop kaan-baslat
BILDIR=/srv/apps/kaan/source/hatlar/bildir.sh
for ((i = 0; i < 240; i++)); do
  calisiyor=0
  for u in kaan-veri-vikipedi kaan-veri-web kaan-veri-belleten; do
    systemctl --user is-active -q "$u.service" && calisiyor=1
  done
  [ $calisiyor -eq 0 ] && break
  sleep 30
done
mkdir -p /srv/apps/kaan/workspaces/_hat
touch /srv/apps/kaan/workspaces/_hat/baslat.ISARET
systemctl --user enable kaan-egitim.service >/dev/null 2>&1
systemctl --user start kaan-egitim.service
"$BILDIR" "🚀 Kaan eğitim hattı başlatıldı ($(date '+%F %T'))."
echo "[$(date '+%F %T')] hat başlatıldı"
