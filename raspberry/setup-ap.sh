#!/bin/bash
# Installe le point d'acces MeshIAWifi et le portail captif dans une racine Raspberry.
set -euo pipefail
ROOT="${1:-/}"
SRC="$(cd "$(dirname "$0")" && pwd)"

install -d -m 755 "$ROOT/etc/NetworkManager/system-connections"
install -d -m 755 "$ROOT/etc/NetworkManager/dnsmasq-shared.d"
install -d -m 755 "$ROOT/usr/local/sbin"
install -d -m 755 "$ROOT/etc/apache2/conf-available"
install -d -m 755 "$ROOT/etc/systemd/system"

install -m 600 "$SRC/MeshIAWifi.nmconnection" "$ROOT/etc/NetworkManager/system-connections/MeshIAWifi.nmconnection"
install -m 644 "$SRC/dnsmasq-captive.conf" "$ROOT/etc/NetworkManager/dnsmasq-shared.d/meshia-captive.conf"
install -m 644 "$SRC/apache-captive.conf" "$ROOT/etc/apache2/conf-available/meshia-captive.conf"
install -m 755 "$SRC/meshia-ap-start.sh" "$ROOT/usr/local/sbin/meshia-ap-start.sh"
install -m 644 "$SRC/meshia-ap.service" "$ROOT/etc/systemd/system/meshia-ap.service"

if ! grep -q 'meshia.local' "$ROOT/etc/hosts"; then
  echo '192.168.4.1 meshia.local meshia' >> "$ROOT/etc/hosts"
fi

if [ "$ROOT" = "/" ]; then
  a2enmod rewrite
  a2disconf meshia-captive >/dev/null 2>&1 || true
  systemctl enable meshia-ap.service
else
  chroot "$ROOT" a2enmod rewrite
  chroot "$ROOT" a2disconf meshia-captive >/dev/null 2>&1 || true
  systemctl --root="$ROOT" enable meshia-ap.service
fi

# RewriteEngine n'est pris en compte que dans le VirtualHost.
VHOST="$ROOT/etc/apache2/sites-available/000-default.conf"
if [ -f "$VHOST" ] && ! grep -q 'meshia-captive.conf' "$VHOST"; then
  sed -i 's#</VirtualHost>#\tInclude /etc/apache2/conf-available/meshia-captive.conf\n</VirtualHost>#' "$VHOST"
fi

install -d -m 755 "$ROOT/etc/modprobe.d"
printf '%s\n' 'options cfg80211 ieee80211_regdom=FR' > "$ROOT/etc/modprobe.d/meshia-wifi-regdom.conf"

if [ -f "$ROOT/var/lib/NetworkManager/NetworkManager.state" ]; then
  sed -i 's/^WirelessEnabled=.*/WirelessEnabled=true/' "$ROOT/var/lib/NetworkManager/NetworkManager.state"
fi

if [ -x "$ROOT/usr/bin/raspi-config" ]; then
  if [ "$ROOT" = "/" ]; then
    raspi-config nonint do_wifi_country FR || true
  else
    chroot "$ROOT" raspi-config nonint do_wifi_country FR || true
  fi
fi
