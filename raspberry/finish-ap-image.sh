#!/bin/bash
# Termine le point d'acces MeshIAWifi, remet le mot de passe sur la carte, recomprime l'image.
set -euo pipefail
SRC=/mnt/c/Apps/meshia/raspberry
ROOT=/mnt/meshia-root
BOOT=/mnt/meshia-boot
IMG=/root/meshia-image/meshia-ap.img
OUT=/mnt/c/Apps/meshia/raspberry
LOOP=""

find "$SRC" -maxdepth 1 -type f -exec sed -i 's/\r$//' {} +

if ! mountpoint -q "$ROOT"; then
  LOOP="$(losetup -fP --show "$IMG")"
  mount "${LOOP}p2" "$ROOT"
  mount "${LOOP}p1" "$BOOT"
else
  LOOP="$(findmnt -n -o SOURCE "$ROOT" | sed 's/p2$//')"
fi

mountpoint -q "$ROOT/proc" || mount -t proc proc "$ROOT/proc"
mountpoint -q "$ROOT/sys" || mount -t sysfs sys "$ROOT/sys"
mountpoint -q "$ROOT/dev" || mount --bind /dev "$ROOT/dev"
mountpoint -q "$ROOT/boot/firmware" || mount --bind "$BOOT" "$ROOT/boot/firmware"
install -m 755 /usr/bin/qemu-aarch64 "$ROOT/usr/bin/qemu-aarch64-static"

bash "$SRC/setup-ap.sh" "$ROOT"

# Pays Wi-Fi dans la ligne de commande du noyau, lisible au demarrage.
sed -i -e 's/[[:space:]]*cfg80211.ieee80211_regdom=[^[:space:]]*//' "$BOOT/cmdline.txt"
sed -i -e 's/[[:space:]]*$//' -e 's/$/ cfg80211.ieee80211_regdom=FR/' "$BOOT/cmdline.txt"

install -m 644 "$SRC/CONFIGURATION.md" "$ROOT/opt/meshia/CONFIGURATION.md"
install -m 644 "$SRC/CONFIGURATION.md" "$BOOT/LISEZMOI-MESHIA.txt"
install -m 600 "$SRC/password.md" "$ROOT/opt/meshia/password.md"
install -m 600 "$SRC/password.md" "$ROOT/home/meshia/password.md"
install -m 644 "$SRC/password.md" "$BOOT/password.md"
chroot "$ROOT" chown meshia:meshia /opt/meshia/CONFIGURATION.md /opt/meshia/password.md /home/meshia/password.md
rm -f "$ROOT/usr/bin/qemu-aarch64-static"

echo "=== verification ==="
test -f "$ROOT/etc/NetworkManager/system-connections/MeshIAWifi.nmconnection"
grep -q 'ssid=MeshIAWifi' "$ROOT/etc/NetworkManager/system-connections/MeshIAWifi.nmconnection"
grep -q 'psk=MeshIAWifi' "$ROOT/etc/NetworkManager/system-connections/MeshIAWifi.nmconnection"
grep -q 'address1=192.168.4.1/24' "$ROOT/etc/NetworkManager/system-connections/MeshIAWifi.nmconnection"
grep -q 'mode=ap' "$ROOT/etc/NetworkManager/system-connections/MeshIAWifi.nmconnection"
test -f "$ROOT/etc/NetworkManager/dnsmasq-shared.d/meshia-captive.conf"
grep -q 'address=/#/192.168.4.1' "$ROOT/etc/NetworkManager/dnsmasq-shared.d/meshia-captive.conf"
grep -q 'dhcp-option=114,http://192.168.4.1/meshia' "$ROOT/etc/NetworkManager/dnsmasq-shared.d/meshia-captive.conf"
test -f "$ROOT/etc/apache2/conf-available/meshia-captive.conf"
grep -q 'meshia-captive.conf' "$ROOT/etc/apache2/sites-available/000-default.conf"
test -L "$ROOT/etc/apache2/mods-enabled/rewrite.load"
grep -q 'RewriteRule ^ /meshia' "$ROOT/etc/apache2/conf-available/meshia-captive.conf"
test -x "$ROOT/usr/local/sbin/meshia-ap-start.sh"
test -L "$ROOT/etc/systemd/system/multi-user.target.wants/meshia-ap.service"
grep -q '192.168.4.1 meshia.local meshia' "$ROOT/etc/hosts"
grep -q 'ieee80211_regdom=FR' "$ROOT/etc/modprobe.d/meshia-wifi-regdom.conf"
grep -q 'cfg80211.ieee80211_regdom=FR' "$BOOT/cmdline.txt"
grep -q 'MeshIAWifi' "$BOOT/LISEZMOI-MESHIA.txt"
grep -q 'MeshIAWifi' "$BOOT/password.md"
test -s "$BOOT/password.md"
stat -c '%a %n' "$ROOT/etc/NetworkManager/system-connections/MeshIAWifi.nmconnection"
echo VERIFY_OK

echo "=== demontage ==="
umount "$ROOT/boot/firmware" || umount -l "$ROOT/boot/firmware" || true
umount "$ROOT/dev" || umount -l "$ROOT/dev" || true
umount "$ROOT/proc" || umount -l "$ROOT/proc" || true
umount "$ROOT/sys" || umount -l "$ROOT/sys" || true
umount "$BOOT"
umount "$ROOT"
e2fsck -f -y "${LOOP}p2"
losetup -d "$LOOP"

echo "=== compression ==="
xz -T0 -6 -f -k "$IMG"
cp -f "$IMG.xz" "$OUT/meshia-raspios-lite-arm64.img.xz"
sha256sum "$OUT/meshia-raspios-lite-arm64.img.xz" | tee "$OUT/meshia-raspios-lite-arm64.img.xz.sha256"
ls -lh "$OUT/meshia-raspios-lite-arm64.img.xz"
echo FINISH_OK
