#!/bin/bash
set -uo pipefail
ROOT=/mnt/meshia-root
BOOT=/mnt/meshia-boot
echo "=== packages ==="
chroot "$ROOT" dpkg -l network-manager hostapd dnsmasq dnsmasq-base avahi-daemon apache2 rfkill iw wpasupplicant 2>/dev/null | awk '/^ii/{print $2, $3}'
echo "=== nm connections ==="
ls -la "$ROOT/etc/NetworkManager/system-connections" 2>/dev/null || echo none
echo "=== nm conf.d ==="
ls -la "$ROOT/etc/NetworkManager/conf.d" 2>/dev/null || echo none
echo "=== dnsmasq-shared ==="
ls -la "$ROOT/etc/NetworkManager/dnsmasq-shared.d" 2>/dev/null || echo none
echo "=== apache sites ==="
ls "$ROOT/etc/apache2/sites-enabled"
echo "=== apache conf ==="
ls "$ROOT/etc/apache2/conf-enabled"
echo "=== rewrite ==="
ls "$ROOT/etc/apache2/mods-enabled" | grep -E 'rewrite|proxy' || true
echo "=== hostname ==="
cat "$ROOT/etc/hostname"
echo "=== hosts ==="
cat "$ROOT/etc/hosts"
echo "=== boot config wifi ==="
grep -n -i wifi "$BOOT/config.txt" || true
echo "=== resolv ==="
ls -l "$ROOT/etc/resolv.conf"
echo "=== free ==="
df -h "$ROOT"
echo INSPECT_OK
