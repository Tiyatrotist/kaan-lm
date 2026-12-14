#!/usr/bin/env bash
# Kaan yedekleme: yerel (/srv/backups) + isteğe bağlı Google Drive (rclone remote "gdrive").
# Kopyalanan: model dosyaları (en_iyi, son, son anlıklar), tokenizer, ayarlar, kaynak kod (git bundle),
# ham veri (sıkıştırılmış). KopyalanMAYAN: /srv/secrets, çalışma ortamı (venv), geçici dosyalar.
set -uo pipefail
KOK=/srv/apps/kaan; BILDIR="$KOK/source/hatlar/bildir.sh"; RCLONE=/srv/shared/tools/rclone
GUN=$(date +%Y%m%d-%H%M); HEDEF=/srv/backups/daily/kaan-$GUN
mkdir -p "$HEDEF"; cd "$KOK"

# 1) modeller: yalnızca bitmiş/yeni dosyalar (.tmp yok)
for ws in workspaces/*/; do
  ad=$(basename "$ws"); [[ "$ad" == _* ]] && continue
  mkdir -p "$HEDEF/workspaces/$ad"
  for f in en_iyi.pt son.pt metrikler.jsonl ayarlar.json; do [ -f "$ws$f" ] && cp -p "$ws$f" "$HEDEF/workspaces/$ad/"; done
  son_anlik=$(ls -1 "$ws"adim-*.pt 2>/dev/null | tail -1); [ -n "$son_anlik" ] && cp -p "$son_anlik" "$HEDEF/workspaces/$ad/"
done
# 2) tokenizer + ayarlar + kod + log özeti
mkdir -p "$HEDEF/tokenizer" "$HEDEF/config"
cp -p data/tokenizer/tokenizer.model data/tokenizer/tokenizer.vocab "$HEDEF/tokenizer/" 2>/dev/null
cp -p config/*.yaml "$HEDEF/config/"
git -C source bundle create "$HEDEF/kaan-kaynak.bundle" --all >/dev/null 2>&1 || git -C source bundle create "$HEDEF/kaan-kaynak.bundle" HEAD >/dev/null 2>&1
# 2a) ürün kodu: API (kaan_api.py), arayüz, kapı kodu ve sözleşmeler — source/ git deposunun DIŞINDA olduğundan ayrıca alınır
tar czf "$HEDEF/products.tgz" --exclude=__pycache__ --exclude=node_modules products 2>/dev/null
# 2b) beta kapısı: kullanıcı/davet/kota veritabanı (tutarlı SQLite kopyası) + kapı kodu. Sohbet içeriği burada YOK.
if [ -f runtime/beta/kapi.sqlite3 ]; then
  mkdir -p "$HEDEF/beta"
  runtime/venv/bin/python -I -c "import sqlite3,sys; s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()" \
    runtime/beta/kapi.sqlite3 "$HEDEF/beta/kapi.sqlite3" && chmod 600 "$HEDEF/beta/kapi.sqlite3"
  cp -p products/kapi/*.py "$HEDEF/beta/" 2>/dev/null
fi
# 2b-2) geri bildirim (rızalı soru-cevap çiftleri): YALNIZCA yerel, $HEDEF DIŞINDA (Drive'a gitmez; GERI_BILDIRIM_SOZLESMESI §2).
#       Son 8 kopya tutulur (zamanlayıcı 6 saatte bir → ~2 gün).
if [ -f runtime/beta/geri_bildirim.sqlite3 ]; then
  GB_HEDEF=/srv/backups/geri-bildirim; mkdir -p "$GB_HEDEF" && chmod 700 "$GB_HEDEF"
  GB_DOSYA="$GB_HEDEF/geri_bildirim-$(date +%Y%m%d-%H%M).sqlite3"
  runtime/venv/bin/python -I -c "import sqlite3,sys; s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()" \
    runtime/beta/geri_bildirim.sqlite3 "$GB_DOSYA" && chmod 600 "$GB_DOSYA"
  ls -1t "$GB_HEDEF"/geri_bildirim-*.sqlite3 2>/dev/null | tail -n +9 | xargs -r rm -f --
fi
# 2c) kilometre taşı arşivi (v0.1–v0.3 ağırlıkları; değişmez): yerelde ikinci kopya TUTULMAZ (2026-11-22, disk %91), doğrudan
#     $KOK/arsiv → Drive yüklenir (adım 6). Eski /srv/backups/arsiv kopyası Drive'la 0 fark doğrulanıp silindi.
# 3) ham veri: değiştiyse sıkıştır (yeniden üretmek saatler sürer)
HAM_IMZA=$(find data/ham data/sohbet -type f -printf '%s %T@\n' | sha256sum | cut -c1-16)
# Drive'a yüklenip doğrulanan sürüm yerelden silinir, yerine .drivede-<ad> işareti kalır (yeniden üretilmesin diye).
if [ ! -f /srv/backups/weekly/kaan-ham-$HAM_IMZA.tar.zst ] && [ ! -f /srv/backups/weekly/.drivede-kaan-ham-$HAM_IMZA.tar.zst ]; then
  tar -C data -cf - ham sohbet | zstd -q -T2 -3 -o /srv/backups/weekly/kaan-ham-$HAM_IMZA.tar.zst 2>/dev/null \
    || tar -C data -czf /srv/backups/weekly/kaan-ham-$HAM_IMZA.tar.gz ham sohbet
  ls -1t /srv/backups/weekly/kaan-ham-* 2>/dev/null | tail -n +3 | xargs -r rm -f   # son 2 sürüm
fi
# 4) bütünlük listesi
( cd "$HEDEF" && find . -type f ! -name SHA256SUMS -print0 | xargs -0 sha256sum > SHA256SUMS )
# 5) yerelde son 5 yedeği tut
ls -1dt /srv/backups/daily/kaan-* | tail -n +6 | xargs -r rm -rf

BOYUT=$(du -sh "$HEDEF" | cut -f1); MESAJ="💾 Yerel yedek tamam: $BOYUT"
# 6) uzak yedek (yapılandırılmışsa)
# Yalnızca token'ı OLAN (yetkilendirmesi tamamlanmış) gdrive bağlantısı kullanılır; yarım config sessizce atlanır.
if [ -x "$RCLONE" ] && "$RCLONE" config show gdrive 2>/dev/null | grep -q '^token'; then
  if "$RCLONE" copy "$HEDEF" "gdrive:kaan-yedek/son" --transfers 2 --stats 0 2>/tmp/claude-1000/rclone.err \
     && "$RCLONE" copy /srv/backups/weekly "gdrive:kaan-yedek/ham-veri" --include "kaan-ham-*" --stats 0 2>>/tmp/claude-1000/rclone.err \
     && "$RCLONE" copy "$KOK/arsiv" "gdrive:kaan-yedek/arsiv" --transfers 2 --stats 0 2>>/tmp/claude-1000/rclone.err; then
    # arsiv: kilometre taşları (kaan-orta ön eğitim sonu dahil); copy yalnızca eksikleri yükler — 2026-11-16'ya dek Drive'a hiç gitmiyordu
    MESAJ="$MESAJ | ☁️ Google Drive: tamam"
    # ham veri: Drive'da MD5 ile 0 fark doğrulanan sürüm yerelden silinir (disk küçük; Drive kalıcı kopya)
    for f in /srv/backups/weekly/kaan-ham-*; do
      [ -f "$f" ] || continue; ad=$(basename "$f")
      "$RCLONE" check /srv/backups/weekly "gdrive:kaan-yedek/ham-veri" --include "$ad" --one-way 2>>/tmp/claude-1000/rclone.err \
        && touch "/srv/backups/weekly/.drivede-$ad" && rm -f "$f"
    done
  else
    MESAJ="$MESAJ | ⚠️ Google Drive yüklemesi BAŞARISIZ"
  fi
else
  MESAJ="$MESAJ | (Drive yapılandırılmamış)"
fi
echo "[$(date '+%F %T')] $MESAJ -> $HEDEF"
"$BILDIR" "$MESAJ"
