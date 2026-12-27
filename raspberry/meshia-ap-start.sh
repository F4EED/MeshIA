#!/bin/bash
# Active le point d'acces MeshIAWifi au demarrage.
set -euo pipefail
rfkill unblock wifi || true
iw reg set FR || true
for _ in $(seq 1 30); do
  if [ -d /sys/class/net/wlan0 ]; then
    break
  fi
  sleep 1
done
nmcli radio wifi on || true
nmcli connection up MeshIAWifi || true
iw dev wlan0 set power_save off || true
