# MeshIA sur Raspberry Pi

Notice du 27 décembre 2026. Image prête à graver : Raspberry Pi OS Lite 64 bits (Debian 13, 11 décembre 2026), compatible Raspberry Pi 3 et Raspberry Pi 4. MeshIA est installé et démarre avec le système. Il n'y a pas d'Ollama : la radio renvoie la fiche telle qu'elle est indexée.

Cette notice est aussi copiée sur la carte, sous le nom `LISEZMOI-MESHIA.txt`. Le mot de passe initial n'est écrit que sur la carte, à la fin de ce fichier. Il n'est pas dans le dépôt git.

## Graver

Utiliser Raspberry Pi Imager ou balenaEtcher avec le fichier `meshia-raspios-lite-arm64.img.xz`.

Dans Raspberry Pi Imager, choisir « Utiliser une image personnalisée ». Ne pas redéfinir l'utilisateur, le mot de passe, le nom de machine ni le Wi-Fi dans l'assistant : ils sont déjà dans l'image. Une carte de 16 Go suffit. 32 Go laisse de la marge.

Contrôle du fichier, depuis le dossier `raspberry` :

```bash
sha256sum -c meshia-raspios-lite-arm64.img.xz.sha256
```

Sous Windows, comparer l'empreinte du fichier `.sha256` avec :

```powershell
Get-FileHash .\meshia-raspios-lite-arm64.img.xz -Algorithm SHA256
```

## Branchements

- Alimentation officielle du Pi 3 ou du Pi 4.
- Nœud compagnon MeshCore en USB (firmware Companion Radio USB, pas BLE et pas Repeater). Il apparaît en `/dev/ttyACM0`.
- Le câble Ethernet reste possible. Le Wi-Fi du Pi est un point d'accès : il ne se connecte pas à la box.

## Premier démarrage

Attendre une à deux minutes. Le système agrandit la partition à la taille de la carte et crée les clés SSH. Le réseau **MeshIAWifi** apparaît ensuite.

Connexion SSH, une fois relié au Pi :

```bash
ssh meshia@meshia.local
```

Mot de passe initial : celui écrit à la fin de `LISEZMOI-MESHIA.txt`, à la racine de la carte.

Le changer tout de suite :

```bash
passwd
```

Sur le point d'accès Wi-Fi, l'adresse de secours est `192.168.4.1` :

```bash
ssh meshia@192.168.4.1
```

Si le Pi est aussi branché en Ethernet et que `meshia.local` ne répond pas, prendre l'adresse indiquée par la box, puis `ssh meshia@cette-adresse`.

## Wi-Fi

Le Wi-Fi du Raspberry est un point d'accès. Il ne rejoint pas le réseau de la box.

| | |
|---|---|
| Nom du réseau | `MeshIAWifi` |
| Mot de passe | `MeshIAWifi` |
| Adresse du Pi | `192.168.4.1` |
| Bande | 2,4 GHz, canal 6 |
| Sécurité | WPA2 |

Sur le téléphone ou le PC, rejoindre **MeshIAWifi**. La page **http://meshia.local/meshia** s'ouvre toute seule. Le téléphone peut d'abord afficher « Se connecter au réseau » ou une fenêtre de portail captif : c'est cette page.

Si la page ne s'ouvre pas, la saisir dans le navigateur. L'adresse de secours est **http://192.168.4.1/meshia**. Certains téléphones ne résolvent pas `meshia.local` : utiliser alors l'adresse IP.

Le Pi n'offre pas Internet sur ce réseau. Rester connecté à **MeshIAWifi** pour utiliser le portail. Pour retrouver Internet, se reconnecter au réseau habituel.

Le clavier de la console est en AZERTY.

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

## Fiches

Les fiches livrées avec le dépôt sont déjà indexées. Pour en ajouter : déposer un fichier `.md` dans `/opt/meshia/fiches`, puis :

```bash
cd /opt/meshia && sudo -u meshia .venv/bin/python ingest.py fiches
```

Le minuteur `meshia-sync.timer` récupère chaque heure les fiches de crise, de vigilance et FR-Alert depuis GitHub, puis réindexe. Il lui faut un accès Internet, donc en pratique le câble Ethernet.

## Services

- `meshia` : réponses radio
- `meshia-web` : portail sur 127.0.0.1:8765
- `apache2` : publie http://meshia.local/meshia
- `meshia-ap` : point d'accès Wi-Fi `MeshIAWifi`
- `meshia-sync.timer` : mise à jour des fiches du jour

Vérifier le point d'accès :

```bash
sudo systemctl status meshia-ap
nmcli connection show MeshIAWifi
```

Pas d'accès Internet à ouvrir pour le portail. Il reste sur le réseau local du Pi.

## Si ça ne marche pas

- **MeshIAWifi n'apparaît pas** : attendre encore une minute après le démarrage. Vérifier l'alimentation. Sur le Pi : `nmcli radio wifi`, puis `sudo systemctl restart meshia-ap`.
- **Le téléphone refuse le mot de passe** : le mot de passe Wi-Fi est `MeshIAWifi`, avec les mêmes majuscules.
- **La page ne s'ouvre pas toute seule** : ouvrir le navigateur et saisir http://192.168.4.1/meshia.
- **`meshia.local` ne répond pas** : utiliser `192.168.4.1`.
- **SSH refusé** : le mot de passe est celui de `LISEZMOI-MESHIA.txt`, pas `MeshIAWifi`.
