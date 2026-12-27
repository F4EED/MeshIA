# MeshIA sur Raspberry Pi

Image prête à graver : Raspberry Pi OS Lite 64 bits (Debian 13, 11 décembre 2026), compatible Raspberry Pi 3 et Raspberry Pi 4. MeshIA est installé et démarre avec le système. Il n'y a pas d'Ollama : la radio renvoie la fiche telle qu'elle est indexée.

## Graver

Utiliser Raspberry Pi Imager ou balenaEtcher avec le fichier `meshia-raspios-lite-arm64.img.xz`.

Dans Raspberry Pi Imager, choisir « Utiliser une image personnalisée ». Ne pas redéfinir l'utilisateur, le mot de passe, le nom de machine ni le Wi-Fi dans l'assistant : ils sont déjà dans l'image. Une carte de 16 Go suffit. 32 Go laisse de la marge.

## Branchements

- Alimentation officielle du Pi 3 ou du Pi 4.
- Câble Ethernet pour le premier démarrage.
- Nœud compagnon MeshCore en USB (firmware Companion Radio USB, pas BLE et pas Repeater). Il apparaît en `/dev/ttyACM0`.

## Premier démarrage

Attendre une à deux minutes. Le système agrandit la partition à la taille de la carte et crée les clés SSH.

Connexion :

```bash
ssh meshia@meshia.local
```

Mot de passe initial : celui écrit dans `LISEZMOI-MESHIA.txt`, à la racine de la carte. Il n'est pas dans le dépôt git.

Le changer tout de suite :

```bash
passwd
```

Si `meshia.local` ne répond pas, prendre l'adresse indiquée par la box, puis `ssh meshia@cette-adresse`.

## Portail

Adresse : http://meshia.local/meshia

Compte : `meshia`
Mot de passe initial : le même que SSH, profil administrateur.

Le changer dans la page Utilisateurs une fois connecté.

## Radio

Le service `meshia` est actif. `MESHIA_LLM=0`. Le port série par défaut est `/dev/ttyACM0`.

Journal :

```bash
journalctl -u meshia -f
```

Si le compagnon est sur un autre port, modifier `MESHIA_SERIAL` dans `/etc/systemd/system/meshia.service`, puis :

```bash
sudo systemctl daemon-reload
sudo systemctl restart meshia
```

Un message doit être un message privé au contact `FR-42-Meshia`. Le nœud qui interroge doit être autorisé dans la page Nœuds du portail. Tant qu'il est inconnu, MeshIA répond « Inscription en attente. »

Hors de portée directe du nœud, effacer le chemin du contact dans l'application (menu Chemin, Flood / reset) pour que l'envoi passe par les répéteurs. L'accusé qui compte est celui de `FR-42-Meshia`. « Entendu par des répéteurs » décrit seulement le départ du message.

## Wi-Fi

```bash
sudo nmtui
```

Choisir « Activer une connexion », puis le réseau. Le clavier de la console est en AZERTY.

## Fiches

Les fiches livrées avec le dépôt sont déjà indexées. Pour en ajouter : déposer un fichier `.md` dans `/opt/meshia/fiches`, puis :

```bash
cd /opt/meshia && sudo -u meshia .venv/bin/python ingest.py fiches
sudo systemctl restart meshia
```

## Services

- `meshia` : réponses radio
- `meshia-web` : portail sur 127.0.0.1:8765
- `apache2` : publie http://<adresse>/meshia sur le réseau local

Pas d'accès Internet à ouvrir. Le portail reste sur le LAN.
