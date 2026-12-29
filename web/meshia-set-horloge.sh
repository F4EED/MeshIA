#!/bin/bash
# Règle l'horloge système à partir d'un epoch Unix (secondes). Appelé via sudo depuis le portail.
set -euo pipefail
epoch="${1:-}"
if [[ ! "$epoch" =~ ^[0-9]{10}$ ]]; then
  echo "Epoch invalide." >&2
  exit 2
fi
if (( epoch < 1704067200 || epoch > 4102444800 )); then
  echo "Epoch hors plage." >&2
  exit 3
fi
# timedatectl refuse set-time tant que NTP est actif.
timedatectl set-ntp false || true
date -u -s "@${epoch}" >/dev/null
if command -v hwclock >/dev/null 2>&1; then
  hwclock --systohc >/dev/null 2>&1 || true
fi
# NTP reprend si le Pi a Internet ; sinon l'heure manuelle reste.
timedatectl set-ntp true || true
date -Is
