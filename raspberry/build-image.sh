#!/bin/bash
# Assemble une image Raspberry Pi OS Lite arm64 avec MeshIA, sans LLM.
set -euo pipefail

WORK=/root/meshia-image
SRC=/mnt/c/Apps/meshia
OUT=/mnt/c/Apps/meshia/raspberry
ROOT=/mnt/meshia-root
BOOT=/mnt/meshia-boot
IMG="$WORK/base.img"
LOG="$OUT/build.log"

mkdir -p "$OUT"
exec > >(tee -a "$LOG") 2>&1

echo "=== debut $(date -Is) ==="

# Les secrets restent hors git, dans raspberry/password.md.
PASS="$(awk -F'`' '/^\| Mot de passe \|/ {print $2; exit}' "$SRC/raspberry/password.md")"
PORTAL_PASS="$(awk -F'`' '/^\| Mot de passe \|/ {n++; if (n==2) {print $2; exit}}' "$SRC/raspberry/password.md")"
if [ -z "$PASS" ] || [ -z "$PORTAL_PASS" ]; then
  echo "password.md incomplet" >&2
  exit 1
fi
HASH="$(openssl passwd -6 "$PASS")"
rm -f "$WORK/password.txt"

LOOP=""
nettoyer() {
  for m in "$ROOT/dev/pts" "$ROOT/dev" "$ROOT/proc" "$ROOT/sys" "$BOOT" "$ROOT"; do
    if mountpoint -q "$m"; then umount "$m" || umount -l "$m" || true; fi
  done
  if [ -n "$LOOP" ]; then losetup -d "$LOOP" 2>/dev/null || true; fi
}
trap nettoyer EXIT
nettoyer

# On travaille sur une copie : base.img n'est jamais modifiee.
IMG="$WORK/meshia.img"
cp -f "$WORK/base.img" "$IMG"
echo "=== agrandissement de l'image ==="
truncate -s +2G "$IMG"
LOOP="$(losetup -fP --show "$IMG")"
parted -s "$LOOP" resizepart 2 100%
losetup -d "$LOOP"
LOOP="$(losetup -fP --show "$IMG")"
e2fsck -f -y "${LOOP}p2"
resize2fs "${LOOP}p2"
losetup -d "$LOOP"

LOOP="$(losetup -fP --show "$IMG")"
mkdir -p "$ROOT" "$BOOT"
mount "${LOOP}p2" "$ROOT"
mount "${LOOP}p1" "$BOOT"
echo "espace libre :"
df -h "$ROOT"

echo "=== copie de MeshIA ==="
mkdir -p "$ROOT/opt/meshia"
rsync -a --delete \
  --exclude '.git/' \
  --exclude '.venv/' \
  --exclude 'raspberry/' \
  --exclude '__pycache__/' \
  --exclude 'web/uploads/' \
  --exclude 'web/users.json' \
  --exclude 'web/secret.key' \
  --exclude '*.db' \
  --exclude '*.db-wal' \
  --exclude '*.db-shm' \
  --exclude 'serial.lock' \
  "$SRC/" "$ROOT/opt/meshia/"

cat > "$ROOT/etc/systemd/system/meshia.service" << 'EOF'
[Unit]
Description=MeshIA MeshCore private reply service
After=network.target
StartLimitIntervalSec=10min
StartLimitBurst=3

[Service]
Type=simple
User=meshia
Group=dialout
SupplementaryGroups=dialout
WorkingDirectory=/opt/meshia
ExecStart=/opt/meshia/.venv/bin/python /opt/meshia/meshia.py
Environment=MESHIA_SERIAL=auto
Environment=MESHIA_SERIAL_ATTENTE=45
Environment=MESHIA_DB=/opt/meshia/meshia.db
Environment=MESHIA_LLM=0
Environment=MESHIA_ADVERT_LOCAL=3600
Environment=MESHIA_ADVERT_FLOOD=7200
Environment=MESHIA_FLOOD_REGION=fr-42
Environment=MESHIA_SERIAL_PAUSE=20
Environment=MESHIA_SERIAL_ESSAIS=2
Environment=MESHIA_NOEUDS=/opt/meshia/noeuds.db
Environment=MESHIA_DEMANDES=/opt/meshia/demandes.db
Environment=MESHIA_COMMANDES=/opt/meshia/commandes.db
Restart=on-failure
RestartSec=30
StandardOutput=journal
StandardError=journal
DeviceAllow=/dev/ttyACM0 rw
DeviceAllow=/dev/ttyACM1 rw
DeviceAllow=/dev/ttyUSB3 rw
DeviceAllow=/dev/ttyUSB2 rw
DeviceAllow=/dev/ttyUSB1 rw
DeviceAllow=/dev/ttyUSB0 rw
DeviceAllow=/dev/ttyACM3 rw
DeviceAllow=/dev/ttyACM2 rw

[Install]
WantedBy=multi-user.target
EOF

cp "$SRC/web/meshia-web.service" "$ROOT/etc/systemd/system/meshia-web.service"
install -m 755 "$SRC/web/meshia-set-horloge.sh" "$ROOT/usr/local/sbin/meshia-set-horloge"
install -m 440 "$SRC/web/meshia-horloge.sudoers" "$ROOT/etc/sudoers.d/meshia-horloge"
sed -i 's/\r$//' "$ROOT/usr/local/sbin/meshia-set-horloge" "$ROOT/etc/sudoers.d/meshia-horloge"

# DNS du PC le temps de la construction, l'original est remis a la fin.
mv "$ROOT/etc/resolv.conf" "$ROOT/etc/resolv.conf.origine" 2>/dev/null || true
cp /etc/resolv.conf "$ROOT/etc/resolv.conf"

mount --bind /dev "$ROOT/dev"
mount --bind /dev/pts "$ROOT/dev/pts"
mount --bind /proc "$ROOT/proc"
mount --bind /sys "$ROOT/sys"

echo "=== paquets dans l'image ==="
chroot "$ROOT" env DEBIAN_FRONTEND=noninteractive apt-get update
chroot "$ROOT" env DEBIAN_FRONTEND=noninteractive apt-get install -y \
  apache2 git poppler-utils python3-venv python3-pip sqlite3
chroot "$ROOT" env DEBIAN_FRONTEND=noninteractive apt-get install -y catdoc || echo "catdoc absent, import .doc ignore"

echo "=== utilisateur, langue, nom ==="
if ! chroot "$ROOT" getent passwd meshia >/dev/null; then
  chroot "$ROOT" /usr/lib/userconf-pi/userconf meshia "$HASH"
fi
echo "meshia:${HASH}" | chroot "$ROOT" chpasswd -e
chroot "$ROOT" bash -lc 'for g in adm dialout cdrom audio users sudo video plugdev input gpio spi i2c netdev; do getent group "$g" >/dev/null && usermod -aG "$g" meshia || true; done'
echo meshia > "$ROOT/etc/hostname"
if grep -q raspberrypi "$ROOT/etc/hosts"; then
  sed -i 's/raspberrypi/meshia/g' "$ROOT/etc/hosts"
fi
grep -q '127.0.1.1' "$ROOT/etc/hosts" || echo '127.0.1.1 meshia' >> "$ROOT/etc/hosts"
ln -sfn /usr/share/zoneinfo/Europe/Paris "$ROOT/etc/localtime"
echo Europe/Paris > "$ROOT/etc/timezone"
sed -i 's/^# *\(fr_FR.UTF-8 UTF-8\)/\1/' "$ROOT/etc/locale.gen"
grep -q '^fr_FR.UTF-8 UTF-8' "$ROOT/etc/locale.gen" || echo 'fr_FR.UTF-8 UTF-8' >> "$ROOT/etc/locale.gen"
chroot "$ROOT" locale-gen fr_FR.UTF-8
echo 'LANG=fr_FR.UTF-8' > "$ROOT/etc/default/locale"
cat > "$ROOT/etc/default/keyboard" << 'EOF'
XKBMODEL=pc105
XKBLAYOUT=fr
XKBVARIANT=
XKBOPTIONS=
BACKSPACE=guess
EOF
rm -f "$ROOT/etc/ssh/sshd_config.d/rename_user.conf"
cat > "$ROOT/etc/ssh/sshd_config.d/meshia.conf" << 'EOF'
PasswordAuthentication yes
KbdInteractiveAuthentication yes
EOF
: > "$BOOT/ssh"

python3 - << PY
from pathlib import Path
hash_ = """$HASH"""
text = """#cloud-config
hostname: meshia
manage_etc_hosts: true
timezone: Europe/Paris
locale: fr_FR.UTF-8
keyboard:
  model: pc105
  layout: fr
ssh_pwauth: true
package_update: false
users:
  - name: meshia
    gecos: MeshIA
    groups: [adm, dialout, cdrom, audio, users, sudo, video, plugdev, input, gpio, spi, i2c, netdev]
    sudo: ["ALL=(ALL) ALL"]
    shell: /bin/bash
    lock_passwd: false
    passwd: '__HASH__'
"""
Path("/mnt/meshia-boot/user-data").write_text(text.replace("__HASH__", hash_), encoding="utf-8")
PY

echo "=== venv et index ==="
chroot "$ROOT" bash -lc 'python3 -m venv /opt/meshia/.venv && /opt/meshia/.venv/bin/pip install --upgrade pip && /opt/meshia/.venv/bin/pip install -r /opt/meshia/web/requirements.txt meshcore==2.3.17 pyserial'
# Aucun secret ni journal herite d'une construction precedente.
rm -f "$ROOT/opt/meshia/web/users.json" "$ROOT/opt/meshia/web/secret.key" "$ROOT"/opt/meshia/*.db*
chroot "$ROOT" chown -R meshia:meshia /opt/meshia
chroot "$ROOT" bash -lc 'cd /opt/meshia && sudo -u meshia .venv/bin/python ingest.py /opt/meshia/fiches'
echo "$PORTAL_PASS" | chroot "$ROOT" bash -lc 'sudo -u meshia /opt/meshia/.venv/bin/python /opt/meshia/web/init_users.py meshia'

echo "=== services ==="
cp "$SRC/tools/meshia-sync.service" "$SRC/tools/meshia-sync.timer" "$ROOT/etc/systemd/system/"
sed -i 's/\r$//' "$ROOT/opt/meshia/tools/sync-fiches.sh"
cp "$SRC/web/apache-meshia.conf" "$ROOT/etc/apache2/conf-available/meshia.conf"
chroot "$ROOT" bash -lc 'a2enmod proxy proxy_http headers && a2enconf meshia'
bash "$SRC/raspberry/setup-ap.sh" "$ROOT"
systemctl --root="$ROOT" disable userconfig.service || true
rm -f "$ROOT/etc/systemd/system/multi-user.target.wants/userconfig.service"
systemctl --root="$ROOT" enable ssh.service apache2.service meshia.service meshia-web.service meshia-sync.timer meshia-ap.service

# La notice vient du depot. Les mots de passe sont seulement sur la carte.
DOC="$ROOT/opt/meshia/CONFIGURATION.md"
cp "$SRC/raspberry/CONFIGURATION.md" "$DOC"
cp "$SRC/raspberry/CONFIGURATION.md" "$BOOT/LISEZMOI-MESHIA.txt"
install -m 600 "$SRC/raspberry/password.md" "$ROOT/opt/meshia/password.md"
install -m 600 "$SRC/raspberry/password.md" "$ROOT/home/meshia/password.md"
install -m 644 "$SRC/raspberry/password.md" "$BOOT/password.md"
chroot "$ROOT" chown meshia:meshia /opt/meshia/CONFIGURATION.md /opt/meshia/password.md /home/meshia/password.md
chmod 644 "$DOC"
rm -f "$ROOT/etc/resolv.conf"
mv "$ROOT/etc/resolv.conf.origine" "$ROOT/etc/resolv.conf" 2>/dev/null || true

echo "=== nettoyage des montages ==="
umount "$ROOT/dev/pts" "$ROOT/dev" "$ROOT/proc" "$ROOT/sys" "$BOOT" "$ROOT"
e2fsck -f -y "${LOOP}p2"
losetup -d "$LOOP"
LOOP=""

echo "=== compression ==="
xz -T0 -6 -f -k "$IMG"
cp -f "$IMG.xz" "$OUT/meshia-raspios-lite-arm64.img.xz"
sha256sum "$OUT/meshia-raspios-lite-arm64.img.xz" | tee "$OUT/meshia-raspios-lite-arm64.img.xz.sha256"
ls -lh "$OUT/meshia-raspios-lite-arm64.img.xz"
echo "=== fini $(date -Is) ==="
