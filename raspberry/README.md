# Image Raspberry Pi MeshIA

Ce dossier prépare l'image Raspberry Pi OS Lite 64 bits de MeshIA, pour Pi 3 et Pi 4. Notice du 29 décembre 2026 : [CONFIGURATION.md](CONFIGURATION.md). Elle est copiée sur la carte sous le nom `LISEZMOI-MESHIA.txt`.

Le fichier `.img.xz` reste local : il est trop lourd pour git. Les mots de passe sont seulement sur le Pi, dans `password.md`. Ce fichier n'est pas dans git.

## Contenu de l'image

- Raspberry Pi OS Lite arm64, nom de machine `meshia`, utilisateur `meshia`.
- MeshIA dans `/opt/meshia`, sans Ollama. La radio sert la fiche indexée (`MESHIA_LLM=0`).
- Au démarrage, recherche du modem MeshCore sur les ports USB série (`MESHIA_SERIAL=auto`).
- Portail Apache + Flask sur http://meshia.local/meshia.
- Wi-Fi en point d'accès `MeshIAWifi`.

## Point d'accès Wi-Fi

Le Wi-Fi du Pi ne rejoint pas la box. NetworkManager crée le réseau partagé suivant :

| | |
|---|---|
| SSID | `MeshIAWifi` |
| Mot de passe | `MeshIAWifi` |
| Adresse | `192.168.4.1/24` |
| Interface | `wlan0` |
| Bande | 2,4 GHz, canal 6 |

À la connexion, le portail captif ouvre http://192.168.4.1/meshia :

1. `meshia-ap.service` active le profil NetworkManager `MeshIAWifi`.
2. Le DNS du point d'accès renvoie tous les noms vers `192.168.4.1`.
3. L'option DHCP 114 annonce l'adresse du portail.
4. Apache redirige toute adresse hors `/meshia` vers `/meshia` sur le même hôte. Cette règle est incluse dans le VirtualHost : hors de ce contexte, Apache l'ignore.

L'adresse de secours est http://192.168.4.1/meshia. En Ethernet, l'adresse actuelle est http://192.168.1.61/meshia.

![Connexion au portail](../docs/captures/portail-connexion.png)

![Recherche etouffement](../docs/captures/portail-recherche-etouffement.png)

![Nœuds](../docs/captures/portail-noeuds.png)

![Administration](../docs/captures/portail-administration.png)

## Fichiers

| Fichier | Rôle |
|---|---|
| `CONFIGURATION.md` | notice d'utilisation, copiée sur la carte |
| `password.md` | mots de passe du Pi, hors git, copié sur la carte |
| `build-image.sh` | construit l'image complète depuis `base.img` |
| `setup-ap.sh` | installe le point d'accès et le portail captif dans une racine |
| `MeshIAWifi.nmconnection` | profil NetworkManager du point d'accès |
| `meshia-ap.service` | unité systemd qui active le point d'accès |
| `meshia-ap-start.sh` | débloque le Wi-Fi et monte `MeshIAWifi` |
| `dnsmasq-captive.conf` | DNS captif et option DHCP 114 |
| `apache-captive.conf` | redirection Apache vers `/meshia` |
| `finish-ap-image.sh` | ajoute le point d'accès à une image déjà construite, puis la recompresse |
| `meshia-raspios-lite-arm64.img.xz` | image à graver, hors git |
| `meshia-raspios-lite-arm64.img.xz.sha256` | empreinte de l'image, hors git |

## Construire l'image

La construction se fait dans WSL Ubuntu, en root, avec `qemu-aarch64` et le binfmt aarch64. Le script attend l'image de base `/root/meshia-image/base.img` et le dépôt monté en `/mnt/c/Apps/meshia`.

```bash
wsl -d Ubuntu -u root -- bash /mnt/c/Apps/meshia/raspberry/build-image.sh
```

`build-image.sh` copie MeshIA, installe Apache, crée le compte `meshia`, indexe les fiches, active les services, puis appelle `setup-ap.sh`. Il écrit les mots de passe seulement dans `password.md` sur la carte, compresse l'image et calcule l'empreinte.

Ne pas coller ces mots de passe dans un fichier git.

## Mettre à jour une image déjà construite

Si l'image décompressée est `/root/meshia-image/meshia-ap.img` :

```bash
wsl -d Ubuntu -u root -- bash /mnt/c/Apps/meshia/raspberry/finish-ap-image.sh
```

Ce script installe le point d'accès, remet la notice et `password.md` sur la carte, puis recompresse `meshia-raspios-lite-arm64.img.xz`.

## Graver

Voir [CONFIGURATION.md](CONFIGURATION.md). Dans Raspberry Pi Imager, ne pas redéfinir le Wi-Fi : le point d'accès est déjà dans l'image.
