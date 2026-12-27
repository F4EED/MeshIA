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

if [ ! -f "$WORK/password.txt" ]; then
  python3 -c "import secrets,string; a=string.ascii_letters+string.digits; print(''.join(secrets.choice(a) for _ in range(16)))" > "$WORK/password.txt"
fi
PASS="$(cat "$WORK/password.txt")"
HASH="$(openssl passwd -6 "$PASS")"

umount "$ROOT" 2>/dev/null || true
umount "$BOOT" 2>/dev/null || true
if losetup -a | grep -q "$IMG"; then
  losetup -d "$(losetup -j "$IMG" | cut -d: -f1)" || true
fi

if [ ! -f "$WORK/grown" ]; then
  echo "=== agrandissement de l'image ==="
  truncate -s +2G "$IMG"
  LOOP="$(losetup -fP --show "$IMG")"
  parted -s "$LOOP" resizepart 2 100%
  losetup -d "$LOOP"
  LOOP="$(losetup -fP --show "$IMG")"
  e2fsck -f -y "${LOOP}p2"
  resize2fs "${LOOP}p2"
  touch "$WORK/grown"
  losetup -d "$LOOP"
fi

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
Environment=MESHIA_SERIAL=/dev/ttyACM0
Environment=MESHIA_DB=/opt/meshia/meshia.db
Environment=MESHIA_LLM=0
Environment=MESHIA_ADVERT_LOCAL=3600
Environment=MESHIA_ADVERT_FLOOD=7200
Environment=MESHIA_FLOOD_REGION=fr-42
Environment=MESHIA_SERIAL_PAUSE=20
Environment=MESHIA_SERIAL_ESSAIS=2
Environment=MESHIA_NOEUDS=/opt/meshia/noeuds.db
Environment=MESHIA_DEMANDES=/opt/meshia/demandes.db
Restart=on-failure
RestartSec=30
StandardOutput=journal
StandardError=journal
DeviceAllow=/dev/ttyACM0 rw
DeviceAllow=/dev/ttyACM1 rw

[Install]
WantedBy=multi-user.target
EOF

cp "$SRC/web/meshia-web.service" "$ROOT/etc/systemd/system/meshia-web.service"

if [ -L "$ROOT/etc/resolv.conf" ] || [ ! -s "$ROOT/etc/resolv.conf" ]; then
  rm -f "$ROOT/etc/resolv.conf"
  cp /etc/resolv.conf "$ROOT/etc/resolv.conf"
fi

mount --bind /dev "$ROOT/dev"
mount --bind /dev/pts "$ROOT/dev/pts"
mount --bind /proc "$ROOT/proc"
mount --bind /sys "$ROOT/sys"

echo "=== paquets dans l'image ==="
chroot "$ROOT" env DEBIAN_FRONTEND=noninteractive apt-get update
chroot "$ROOT" env DEBIAN_FRONTEND=noninteractive apt-get install -y \
  apache2 poppler-utils python3-venv python3-pip sqlite3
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
chroot "$ROOT" bash -lc 'python3 -m venv /opt/meshia/.venv && /opt/meshia/.venv/bin/pip install --upgrade pip && /opt/meshia/.venv/bin/pip install -r /opt/meshia/web/requirements.txt meshcore pyserial'
chroot "$ROOT" chown -R meshia:meshia /opt/meshia
chroot "$ROOT" bash -lc 'sudo -u meshia /opt/meshia/.venv/bin/python /opt/meshia/ingest.py fiches'
echo "$PASS" | chroot "$ROOT" bash -lc 'sudo -u meshia /opt/meshia/.venv/bin/python /opt/meshia/web/init_users.py meshia'

echo "=== services ==="
cp "$SRC/web/apache-meshia.conf" "$ROOT/etc/apache2/conf-available/meshia.conf"
chroot "$ROOT" bash -lc 'a2enmod proxy proxy_http headers && a2enconf meshia'
systemctl --root="$ROOT" disable userconfig.service || true
rm -f "$ROOT/etc/systemd/system/multi-user.target.wants/userconfig.service"
systemctl --root="$ROOT" enable ssh.service apache2.service meshia.service meshia-web.service

DOC="$ROOT/opt/meshia/CONFIGURATION.md"
cat > "$DOC" << EOF
# MeshIA sur Raspberry Pi

Image prete a graver : Raspberry Pi OS Lite 64 bits (Debian 13, 11 decembre 2026), compatible Raspberry Pi 3 et Raspberry Pi 4. MeshIA est installe et demarre avec le systeme. Il n'y a pas d'Ollama : la radio renvoie la fiche telle qu'elle est indexee.

## Graver

Utiliser Raspberry Pi Imager ou balenaEtcher avec le fichier \`meshia-raspios-lite-arm64.img.xz\`.

Dans Raspberry Pi Imager, choisir « Utiliser une image personnalisee ». Ne pas redefinir l'utilisateur, le mot de passe, le nom de machine ni le Wi-Fi dans l'assistant : ils sont deja dans l'image. Une carte de 16 Go suffit. 32 Go laisse de la marge.

## Branchements

- Alimentation officielle du Pi 3 ou du Pi 4.
- Cable Ethernet pour le premier demarrage.
- Noeud compagnon MeshCore en USB (firmware Companion Radio USB, pas BLE et pas Repeater). Il apparait en \`/dev/ttyACM0\`.

## Premier demarrage

Attendre une a deux minutes. Le systeme agrandit la partition a la taille de la carte et cree les cles SSH.

Connexion :

\`\`\`bash
ssh meshia@meshia.local
\`\`\`

Mot de passe initial : \`$PASS\`

Le changer tout de suite :

\`\`\`bash
passwd
\`\`\`

Si \`meshia.local\` ne repond pas, prendre l'adresse indiquee par la box, puis \`ssh meshia@cette-adresse\`.

## Portail

Adresse : http://meshia.local/meshia

Compte : \`meshia\`
Mot de passe initial : le meme que SSH, profil administrateur.

Le changer dans la page Utilisateurs une fois connecte.

## Radio

Le service \`meshia\` est actif. \`MESHIA_LLM=0\`. Le port serie par defaut est \`/dev/ttyACM0\`.

Journal :

\`\`\`bash
journalctl -u meshia -f
\`\`\`

Si le compagnon est sur un autre port, modifier \`MESHIA_SERIAL\` dans \`/etc/systemd/system/meshia.service\`, puis :

\`\`\`bash
sudo systemctl daemon-reload
sudo systemctl restart meshia
\`\`\`

Un message doit etre un message prive au contact \`FR-42-Meshia\`. Le noeud qui interroge doit etre autorise dans la page Noeuds du portail. Tant qu'il est inconnu, MeshIA repond « Inscription en attente. »

Hors de portee directe du noeud, effacer le chemin du contact dans l'application (menu Chemin, Flood / reset) pour que l'envoi passe par les repeteurs. L'accuse qui compte est celui de \`FR-42-Meshia\`. « Entendu par des repeteurs » decrit seulement le depart du message.

## Wi-Fi

\`\`\`bash
sudo nmtui
\`\`\`

Choisir « Activer une connexion », puis le reseau. Le clavier de la console est en AZERTY.

## Fiches

Les fiches livrees avec le depot sont deja indexees. Pour en ajouter : deposer un fichier \`.md\` dans \`/opt/meshia/fiches\`, puis :

\`\`\`bash
cd /opt/meshia && sudo -u meshia .venv/bin/python ingest.py fiches
sudo systemctl restart meshia
\`\`\`

## Services

- \`meshia\` : reponses radio
- \`meshia-web\` : portail sur 127.0.0.1:8765
- \`apache2\` : publie http://<adresse>/meshia sur le reseau local

Pas d'acces Internet a ouvrir. Le portail reste sur le LAN.
EOF
cp "$DOC" "$OUT/CONFIGURATION.md"
cp "$DOC" "$BOOT/LISEZMOI-MESHIA.txt"
chroot "$ROOT" chown meshia:meshia /opt/meshia/CONFIGURATION.md
chmod 644 "$DOC" "$BOOT/LISEZMOI-MESHIA.txt" "$OUT/CONFIGURATION.md"

echo "=== nettoyage des montages ==="
umount "$ROOT/dev/pts" || true
umount "$ROOT/dev" || true
umount "$ROOT/proc" || true
umount "$ROOT/sys" || true
umount "$BOOT"
umount "$ROOT"
e2fsck -f -y "${LOOP}p2"
losetup -d "$LOOP"

echo "=== compression ==="
xz -T0 -6 -f -k "$IMG"
cp -f "$IMG.xz" "$OUT/meshia-raspios-lite-arm64.img.xz"
sha256sum "$OUT/meshia-raspios-lite-arm64.img.xz" | tee "$OUT/meshia-raspios-lite-arm64.img.xz.sha256"
ls -lh "$OUT/meshia-raspios-lite-arm64.img.xz" "$OUT/CONFIGURATION.md"
echo "=== fini $(date -Is) ==="
