# MeshIA sur Raspberry Pi

Notice du 29 décembre 2026. Image prête à graver : Raspberry Pi OS Lite 64 bits (Debian 13, 11 décembre 2026), compatible Raspberry Pi 3 et Raspberry Pi 4. MeshIA est installé et démarre avec le système. Il n'y a pas d'Ollama : la radio renvoie la fiche telle qu'elle est indexée.

Cette notice est aussi copiée sur la carte, sous le nom `LISEZMOI-MESHIA.txt`. Les mots de passe sont dans `password.md`, sur la carte et sur le Pi. Ils ne sont pas dans le dépôt git.

## Installation

Graver l’image `meshia-raspios-lite-arm64.img.xz` sur une carte microSD, brancher le Raspberry Pi, le compagnon MeshCore USB et éventuellement l’Ethernet, puis attendre le premier démarrage. MeshIA, le portail, Apache et le point d’accès `MeshIAWifi` sont déjà installés. Il reste à autoriser les nœuds personnels dans le portail et à leur faire poser des questions en message privé à `FR42-Meshia`.

Pour une lecture pas à pas, sans jargon : [guide utilisateur](../docs/GUIDE-UTILISATEUR.html) ([PDF](../docs/GUIDE-UTILISATEUR.pdf)).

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
- Nœud compagnon MeshCore en USB (firmware Companion Radio USB, pas BLE et pas Repeater). Au démarrage, MeshIA cherche ce modem sur les ports USB série.
- Le câble Ethernet reste possible. Le Wi-Fi du Pi est un point d'accès : il ne se connecte pas à la box.

## Premier démarrage

Attendre une à deux minutes. Le système agrandit la partition à la taille de la carte et crée les clés SSH. Le réseau **MeshIAWifi** apparaît ensuite.

Connexion SSH, une fois relié au Pi :

```bash
ssh meshia@meshia.local
```

Compte système : `meshia`. Mot de passe : celui de `password.md`. L'utilisateur a sudo et l'accès USB/COM.

Sur le réseau local, l'adresse Ethernet actuelle est `192.168.1.61` :

```bash
ssh meshia@192.168.1.61
```

Sur le point d'accès Wi-Fi, l'adresse de secours est `192.168.4.1` :

```bash
ssh meshia@192.168.4.1
```

Si le Pi est aussi branché en Ethernet et que `meshia.local` ne répond pas, prendre l'adresse indiquée par la box, puis `ssh meshia@cette-adresse`.

## Wi-Fi

Le Wi-Fi du Raspberry est un point d'accès. Il ne rejoint pas le réseau de la box. Le SSID et le mot de passe Wi-Fi sont dans `password.md`.

| | |
|---|---|
| Nom du réseau | `MeshIAWifi` |
| Adresse du Pi | `192.168.4.1` |
| Bande | 2,4 GHz, canal 6 |
| Sécurité | WPA2 |

Sur le téléphone ou le PC, rejoindre **MeshIAWifi**. Le portail est **http://192.168.4.1/meshia**. Le téléphone peut d'abord afficher « Se connecter au réseau » ou une fenêtre de portail captif.

Si la page ne s'ouvre pas, la saisir dans le navigateur. `http://meshia.local/meshia` fonctionne seulement si le nom est résolu. L'adresse Ethernet est **http://192.168.1.61/meshia**.

Le Pi n'offre pas Internet sur le Wi-Fi **MeshIAWifi**. Rester connecté à ce réseau pour utiliser le portail. Pour retrouver Internet, se reconnecter au réseau habituel.

Le clavier de la console est en AZERTY.

## Portail

Adresse Wi-Fi : http://192.168.4.1/meshia  
Adresse Ethernet : http://192.168.1.61/meshia

Compte : `meshia`  
Mot de passe : celui du portail dans `password.md`, profil administrateur.

Le changer dans la page Utilisateurs une fois connecté. Les pages Utilisateurs et Administration ne s’affichent que pour un administrateur.

![Connexion au portail](../docs/captures/portail-connexion.png)

![Recherche](../docs/captures/portail-recherche.png)

![Recherche etouffement](../docs/captures/portail-recherche-etouffement.png)

![Recherche blackout](../docs/captures/portail-recherche-blackout.png)

![Saisir une fiche](../docs/captures/portail-saisir.png)

![Importer un document](../docs/captures/portail-importer.png)

![Fiche depuis une URL](../docs/captures/portail-url.png)

![Nœuds](../docs/captures/portail-noeuds.png)

![Statistiques](../docs/captures/portail-statistiques.png)

![Utilisateurs](../docs/captures/portail-utilisateurs.png)

![Administration](../docs/captures/portail-administration.png)

## Nœud branché sur le Pi

Le compagnon USB du Pi s’annonce **`FR42-Meshia`**. Au 29 décembre 2026, le Pi le voit en Espressif `303a:1001` sur `/dev/ttyACM0`. Matériel Xiao S3 WIO, firmware Companion `v1.17.1-d929643`, radio 869.618 MHz / BW 62.5 / SF8 / CR8, 22 dBm, flood scope `fr-42`. MeshIA n’ouvre ce port qu’une fois, via `meshia.service`.

## Nœuds personnels

Un M9, un T-Lora Pager, un T-Deck ou un téléphone MeshCore doit utiliser le même preset EU/UK Narrow (869.618 MHz, BW 62.5, SF8, CR8) et le flood scope `fr-42`. Ajouter le contact `FR42-Meshia`, puis envoyer la question en message privé. La première demande reçoit « Inscription en attente. ». Un administrateur autorise ensuite le nœud dans la page Nœuds.

## Radio

Le service `meshia` est actif. `MESHIA_LLM=0`. Au démarrage, `MESHIA_SERIAL=auto` : MeshIA attend le modem USB, le cherche sur `/dev/ttyACM*` et `/dev/ttyUSB*`, puis s'y connecte.

Journal :

```bash
journalctl -u meshia -f
```

Le journal doit indiquer `Modem MeshCore connecté sur` puis le port trouvé. Pour forcer un port, mettre ce chemin dans `MESHIA_SERIAL` de `/etc/systemd/system/meshia.service`, puis :

```bash
sudo systemctl daemon-reload
sudo systemctl restart meshia
```

Un message doit être un message privé au contact `FR42-Meshia`. Le nœud qui interroge doit être autorisé dans la page Nœuds du portail. Tant qu'il est inconnu, MeshIA répond « Inscription en attente. » Après autorisation, MeshIA envoie « Vous êtes autorisé à poser vos questions. »

La page **Administration** (profil Administrateur seulement) permet d’envoyer un advert local ou un advert flood, et de régler la date et l’heure du Raspberry Pi sur celles du PC, du smartphone ou de la tablette utilisée.

Hors de portée directe du nœud, effacer le chemin du contact dans l'application (menu Chemin, Flood / reset) pour que l'envoi passe par les répéteurs. L'accusé qui compte est celui de `FR42-Meshia`. « Entendu par des répéteurs » décrit seulement le départ du message.

## Fiches

Les fiches livrées avec le dépôt sont déjà indexées. Pour en ajouter : déposer un fichier `.md` dans `/opt/meshia/fiches`, puis :

```bash
cd /opt/meshia && sudo -u meshia .venv/bin/python ingest.py fiches
```

Le minuteur `meshia-sync.timer` récupère chaque heure les fiches de crise, de vigilance et FR-Alert depuis GitHub, puis réindexe. Il lui faut un accès Internet, donc en pratique le câble Ethernet.

## Services

- `meshia` : réponses radio
- `meshia-web` : portail sur 127.0.0.1:8765
- `apache2` : publie http://192.168.4.1/meshia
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
- **Le téléphone refuse le mot de passe Wi-Fi** : voir `password.md`.
- **La page ne s'ouvre pas toute seule** : ouvrir le navigateur et saisir http://192.168.4.1/meshia.
- **`meshia.local` ne répond pas** : utiliser `192.168.4.1` en Wi-Fi, ou `192.168.1.61` en Ethernet.
- **Connexion refusée** : le compte portail et le compte système sont tous les deux `meshia`, avec les mots de passe de `password.md`.
- **Pas de réponse radio** : vérifier le contact `FR42-Meshia`, le flood scope `fr-42`, et l’autorisation du nœud dans le portail.
