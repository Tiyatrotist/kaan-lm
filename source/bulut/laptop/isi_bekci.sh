#!/bin/bash
# Laptop GPU işi + 10 sn'de bir sıcaklık; 88°C'de duraklatır (80°C'ye inince sürer), 90°C'de durdurur (olc.sh deseni).
# Kullanım (~/kaan/repo içinde): isi_bekci.sh <isi.csv> <log.txt> <komut ...>
csv=$1; log=$2; shift 2
: > "$csv"
"$@" > "$log" 2>&1 &
P=$!
while kill -0 $P 2>/dev/null; do
  s=$(nvidia-smi --query-gpu=temperature.gpu,power.draw,memory.used,clocks.sm --format=csv,noheader,nounits)
  echo "$(date +%T), $s" >> "$csv"
  t=${s%%,*}; if [ "$t" -ge 90 ]; then echo "ISI $t C: durduruldu" >> "$log"; kill -CONT $P; kill $P
  elif [ "$t" -ge 88 ] && [ -z "$dur" ]; then dur=1; kill -STOP $P; echo "$(date +%T) ISI $t C: duraklatildi" >> "$log"; fi
  if [ -n "$dur" ] && [ "$t" -le 80 ]; then dur=; kill -CONT $P; echo "$(date +%T) ISI $t C: suruyor" >> "$log"; fi
  sleep 10
done
wait $P; echo "cikis $?" >> "$log"
