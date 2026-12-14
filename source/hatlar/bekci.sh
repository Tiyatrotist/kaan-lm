#!/usr/bin/env bash
# Bekçi (15 dakikada bir): eğitim takıldı mı, servis düştü mü, disk doldu mu? Sorun varsa haber verir / yeniden başlatır.
KOK=/srv/apps/kaan; DAMGA=$KOK/workspaces/_hat; DURUM=$KOK/workspaces/_hat/bekci.durum
BILDIR=$KOK/source/hatlar/bildir.sh; mkdir -p "$DAMGA"
# Yalnızca hat bilerek başlatıldıysa (baslat.ISARET) ve bitmediyse çalış; aksi hâlde hiçbir şeye dokunma
[ -f "$DAMGA/baslat.ISARET" ] || exit 0
[ -f "$DAMGA/rapor.TAMAM" ] && exit 0
uyar() { # aynı uyarıyı en fazla 3 saatte bir gönder
  son=$(grep -F "$1" "$DURUM" 2>/dev/null | tail -1 | cut -d'|' -f2); simdi=$(date +%s)
  if [ -z "$son" ] || [ $((simdi - son)) -gt 10800 ]; then "$BILDIR" "$2"; echo "$1|$simdi" >> "$DURUM"; fi
}
kullanim=$(df --output=pcent / | tail -1 | tr -dc 0-9)
[ "$kullanim" -ge 90 ] && uyar disk "💽 Disk %$kullanim dolu! Eğitim yazamayabilir."
if ! systemctl --user is-active -q kaan-egitim.service; then
  if systemctl --user is-failed -q kaan-egitim.service; then
    uyar durdu "🛑 kaan-egitim servisi başarısız durumda; yeniden başlatılıyor."
    systemctl --user reset-failed kaan-egitim.service; systemctl --user start kaan-egitim.service
  else
    uyar kapali "⚠️ kaan-egitim servisi çalışmıyor; başlatılıyor."; systemctl --user start kaan-egitim.service
  fi
  exit 0
fi
# Servis "çalışıyor" ama log ilerlemiyor mu? (son 40 dakikada yeni satır yoksa takılmıştır)
for log in $KOK/logs/kaan-mini-egit.log $KOK/logs/kaan-mini-sohbet-v2-ince-ayar.log; do
  [ -f "$log" ] || continue
  [ -n "$(find "$log" -mmin -40)" ] && exit 0
done
# hiçbir log taze değil: yalnız eğitim aşamasındaysak (veri hazırlığı sırasında olabilir) müdahale et
if [ -f "$DAMGA/veri.TAMAM" ]; then
  uyar takildi "🧊 Eğitim 40 dakikadır log yazmıyor; servis yeniden başlatılıyor (son.pt'den devam eder)."
  systemctl --user restart kaan-egitim.service
fi
