#!/usr/bin/env bash
# Google Drive (drive.file izniyle) yedek bağlantısını kurar. Windows/Mac bilgisayarınızdaki bir terminalden:
#   ssh -L 53682:127.0.0.1:53682 tserver@192.168.1.105 /srv/apps/kaan/source/hatlar/drive_baglan.sh
# Çıkan "http://127.0.0.1:53682/auth?state=..." bağlantısını BİLGİSAYARINIZIN tarayıcısında açıp izin verin.
# (Tünel sayesinde Google'ın yönlendirmesi sunucudaki rclone'a ulaşır.) Ad tam olarak "gdrive" olmalı.
set -e
/srv/shared/tools/rclone config create gdrive drive scope drive.file
/srv/shared/tools/rclone lsd gdrive: >/dev/null && echo "Drive bağlantısı çalışıyor ✔"
