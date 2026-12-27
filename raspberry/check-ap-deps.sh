#!/bin/bash
set -uo pipefail
ROOT=/mnt/meshia-root
BOOT=/mnt/meshia-boot
ls "$ROOT/etc/apache2/mods-available/rewrite.load"
ls "$ROOT/usr/bin/nmcli" "$ROOT/usr/sbin/rfkill" "$ROOT/usr/sbin/iw" 2>/dev/null || ls "$ROOT/usr/bin/nmcli" "$ROOT/usr/sbin/rfkill"
if [ -x "$ROOT/usr/bin/raspi-config" ]; then echo RASPI_CONFIG; else echo NO_RASPI_CONFIG; fi
ls -l "$BOOT/LISEZMOI-MESHIA.txt"
if grep -q "Mot de passe" "$BOOT/LISEZMOI-MESHIA.txt"; then echo PASSWORD_LINE_PRESENT; else echo PASSWORD_LINE_ABSENT; fi
echo CHECK_OK
