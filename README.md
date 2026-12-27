# MeshIA

**Version du document :** 1.38 — 27 décembre 2026 (Europe/Paris)

À chaque future mise à jour de ce README, incrémenter ce numéro.

Service de réponses **privées MeshCore** : une question envoyée en message privé au nœud `FR-42-Meshia` est rapprochée de fiches Markdown indexées dans **SQLite FTS5** (RAG lexical). La radio sert la fiche brute (`MESHIA_LLM=0` dans l’unité systemd). Ollama (`qwen2.5:0.5b`) ne reformule que si on repasse `MESHIA_LLM=1`. Un **portail web LAN** (Apache → Flask) permet de saisir/importer des fiches et de tester la même recherche, sans passer par la radio. Les embeddings viendront plus tard. Pas d’HTTPS ni d’ouverture Internet pour l’instant.

Dépôt : [github.com/F4EED/MeshIA](https://github.com/F4EED/MeshIA) — **public**, licence [MIT](LICENSE). Racine locale : `C:\Apps\meshia`.

## Avertissement — gestes de secours

Les fiches livrées d’origine (secourisme, préparation, radio, etc.) sont là pour **donner des exemples** de contenu et de format : elles ne sont pas à prendre au pied de la lettre. Celles qui décrivent des gestes (réanimation, hémorragie, plaie, brûlure, étouffement, position latérale de sécurité, fracture, etc.) restent de simples rappels indicatifs, souvent raccourcis pour tenir dans un message radio d’environ 130 octets. Elles ne constituent ni un avis médical, ni un protocole de soins, ni une formation : elles ne remplacent pas le PSC1, les gestes qui sauvent, l’enseignement d’un organisme agréé, ni l’intervention d’un professionnel de santé. Il est préférable de s’y préparer à l’avance et de se former au secourisme auprès d’une association agréée pour cela. Avant chaque réponse envoyée en radio, un message court rappelle ces limites. En situation réelle, alerter les secours — **15** (SAMU), **18** (pompiers), **112** ou **114** (SMS) — avant toute autre action. L’autrice, les contributeurs et toute personne qui exploite MeshIA ne peuvent être tenus responsables d’un geste effectué, omis, retardé ou mal compris à partir de ces textes, ni d’un dommage corporel, matériel ou moral lié à une information incomplète, erronée, périmée, mal indexée ou tronquée par la radio. Chacun lit et applique ces indications à ses propres risques. Ce paragraphe avertit les lecteurs du dépôt. Il ne vaut pas, à lui seul, une exonération de responsabilité en droit français : il ne concerne que les personnes qui en ont pris connaissance, et il laisse entière une faute qui causerait un dommage.

## FR-Alert (mise a jour automatique)

Le workflow [`.github/workflows/fr-alert.yml`](.github/workflows/fr-alert.yml) lance `tools/fralert_48h.py` chaque jour (cron 04:17 UTC, soit 5 h ou 6 h à Paris, parfois plus tard selon GitHub). Il lit https://fr-alert.gouv.fr/les-alertes (HTML, pas d’API), avec vérification TLS, écrit une fiche par alerte des 48 dernières heures dans `fiches/fr-alert/`, et pousse sur `main` seulement s’il y a un changement. Il échoue si la page ne contient aucune alerte lisible. Declenchement manuel : Actions > FR-Alert 48h > Run workflow. Sources detaillees : [SOURCES.md](SOURCES.md).

## Licence

[MIT](LICENSE) — Copyright (c) 2026 F4EED.

## Cloner

```bash
git clone https://github.com/F4EED/MeshIA.git
```

Copie de travail Windows : `C:\Apps\meshia`. Sur le ThinkCentre, le service tourne dans `/opt/meshia` (on y déploie `ingest.py`, `meshia.py`, `fiches/` et `meshia.service` ; ne pas versionner `.venv`, `meshia.db` ni de secrets).

## Architecture

![Architecture du système MeshIA](docs/Architecture_du_système_MeshIA.png)

```
[navigateur LAN]                  [téléphone / autre nœud]
        │                                  │  message privé MeshCore
        ▼                                  ▼
[Apache :80 /meshia]              [nœud Companion USB  FR-42-Meshia]
        │ ProxyPass                        │  /dev/ttyACM1
        ▼                                  ▼
[meshia-web 127.0.0.1:8765]       [meshia.py]
        │                                  │
        └────────►  meshia.db (FTS5)  ◄────┘
                        ▲
                        │
              ingest.py  ◄──  fiches/*.md
                        │
                        └──  Ollama qwen2.5:0.5b  (radio seulement)
```

- **Nœud** : Seeed XIAO nRF52840, firmware Companion Radio USB, nom annoncé `FR-42-Meshia`. Il transporte uniquement les messages privés.
- **ThinkCentre** : `ingest.py` reconstruit FTS5 ; `meshia.py` (un seul `/dev/ttyACM1`) répond en MP, envoie les adverts, sans boucle DTR. `/dev/ttyACM0` est un autre adaptateur Espressif : l’unité l’autorise aussi, elle ne l’ouvre pas.
- **Portail web** : Flask + Waitress `127.0.0.1:8765`, Apache `ProxyPass /meshia`. Rôles utilisateur / rédacteur / administrateur. Recherche : **toutes** les fiches MATCH. Import URL : aperçu puis Créer. Jeton CSRF sur les POST. Le brouillon d’URL n’est pas mis dans le cookie de session.
- **Radio** : nœud **autorisé** seulement. Avant la première réponse de la journée, un MP de limites (`MESHIA_AVIS`) : « Limites : fiches d'exemple, Meshia ne peut pas être tenue responsable. -> Urgence : 15/18/112. Se former (association agréée). » La fiche part dès l’ACK de ce MP, ou au plus tard après `MESHIA_PAUSE` (4 s) si l’ACK tarde. Le journal dit `MP en cours` puis `ACK` ou `Suite sans ACK`. Un refus du compagnon est réessayé. Il ne compte pas dans `MESHIA_MAXPARTS`. Un MATCH → la fiche (130 o). Plusieurs → liste de titres puis 2e MP = le titre. `aide` / `zzzz` inchangés, toujours précédés de ce MP. Inconnu → « Inscription en attente. ». Refusé → « Accès refusé. » une fois, puis silence. Ces deux messages d’accès, et les adverts, ne portent pas l’avis.
- **Fiches** : **106** dans git ; **106** sur le ThinkCentre (tests portail, etc.). Titre = mot-clé ; l’essentiel dans ~120 caractères.

## Matériel et machine

| Élément | Valeur constatée |
|---|---|
| Machine | ThinkCentre, Celeron G1840T, 16 Go DDR3 |
| OS | **Debian 13** (bannière OpenSSH 10.0p2 Debian-7+deb13u4). Les specs initiales parlaient de Debian 12. |
| Accès | `meshia@192.168.1.57` (utilisateur `meshia`, sudo, groupe `dialout`) |
| Dossier | `/opt/meshia` |
| Nœud | `FR-42-Meshia` (XIAO nRF52840, Companion USB) sur `/dev/ttyACM1` |
| Radio | EU_868 (869.618 MHz, BW 62.5, SF8, CR8) ; exercice terrain Gaulix plus tard |

Ce cloud n’atteint pas le LAN : le relais passe par la machine GMC-Poste-maitre.

## État d’avancement

- **Étapes 1 à 5** : faites (Debian 13, sudo, nœud MeshCore, venv, paquet `meshcore`).
- **Étape 6** : faite. `ingest.py`, `meshia.py`, **106** fiches git / **106** sur la machine.
- **Étape 8** : faite. Unité systemd `meshia.service` **enabled** + **active**.
- **Étape 7** : faite, puis coupée sur la radio. Ollama reste installé ; l’unité force `MESHIA_LLM=0` pour renvoyer la fiche SQLite tout de suite. RAG = FTS5 (synonymes `Mots:` + faute de frappe) ; embeddings plus tard.
- **Portail web** : fait. `http://192.168.1.57/meshia` (LAN, login/mot de passe). Unité `meshia-web.service` distincte : ne touche ni `meshia.service`, ni le port série, ni Ollama. `secret.key` d’au moins 16 caractères, jamais la valeur de développement. CSRF sur les POST. Import URL : pas d’adresse locale, privée ou `file://` ; le texte vient de `<main>` s’il existe ; espaces et lignes vides compactés ; 40 000 caractères max. Le cookie de session ne garde que l’URL source.
- **Adverts** : faits. Local 1 h, flood 2 h si région `fr-42` (`get_default_flood_scope`), même process série.
- **Rôles portail** : utilisateur / rédacteur / administrateur (`users.json` hors git).
- **Recherche web** : toutes les fiches MATCH (pas LIMIT 1).
- **Radio** : si plusieurs MATCH, liste de titres puis 2e MP = le titre.
- **Série** : verrou `serial.lock`, 2 essais, pause 20 s, pas de boucle DTR ; USB 5 s = dernier recours.
- **Nœuds** : liste d’attente admin. Inconnu enregistré dans `noeuds.db` (hors git, chmod 600). Page [Nœuds](http://192.168.1.57/meshia/noeuds) : Autoriser / Refuser. Pas visible rédacteur/utilisateur. Adverts inchangés.
- **Statistiques** : page admin seulement. Chaque recherche du portail et chaque message privé radio est une ligne de `demandes.db` (chmod 600, hors git) : qui a demandé, demandes les plus utilisées, fiches renvoyées, 30 dernières. Périodes 7, 30, 90 jours ou tout. [Statistiques](http://192.168.1.57/meshia/statistiques).

## Prérequis

- Python 3 du système Debian, `sqlite3` CLI (`sudo apt install sqlite3` si absent), FTS5 (inclus dans le SQLite de Debian).
- Environnement virtuel `/opt/meshia/.venv` avec `meshcore` et `pyserial`.
- Ollama (systemd `ollama.service`) et modèle `qwen2.5:0.5b` seulement si `MESHIA_LLM=1`. L’unité radio laisse `0`.
- Compte `meshia` dans le groupe `dialout`, compagnon USB `FR-42-Meshia` sur `/dev/ttyACM1` (`MESHIA_SERIAL` dans l’unité).
- Un **autre** nœud (téléphone / appli companion) pour poser les questions en privé.
- Portail web : `flask`, `waitress`, `python-docx` dans le venv ; paquets Debian `poppler-utils` et `catdoc` (PDF / .doc) ; Apache `proxy` + `proxy_http`.

L’API `meshcore` varie selon les versions : en cas d’erreur d’appel, `pip show meshcore` puis `python -c "import meshcore; help(meshcore)"` avant de changer le code (specs 01–02).

## Structure des dossiers

Sur le ThinkCentre, sous `/opt/meshia` :

```
/opt/meshia/
  .venv/          # Python : meshcore, pyserial, flask, waitress, python-docx (non versionné)
  fiches/         # 106 .md en git, identiques au ThinkCentre (+ fr-alert/ auto)
  tools/          # fralert_48h.py (MAJ alertes 48 h)
  SOURCES.md      # sources des fiches preparation / Loire / FR-Alert
  ingest.py
  meshia.py
  meshia.db       # généré par ingest.py (non versionné)
  noeuds.db       # liste d’attente MeshCore (chmod 600, hors git)
  noeuds.py
  demandes.py     # journal des demandes (portail et radio)
  demandes.db     # sqlite du journal (chmod 600, hors git)
  web/            # portail Flask, conf Apache, unité meshia-web
    users.json    # hashes de mots de passe, chmod 600, hors git
    secret.key    # secret de session, chmod 600, hors git
```

Unités systemd : `/etc/systemd/system/meshia.service` (radio) et `meshia-web.service` (portail). Copies dans ce dépôt : `meshia.service`, `web/meshia-web.service`, `web/apache-meshia.conf`. Même arborescence applicative (sans `.venv`, `meshia.db` ni secrets) dans `C:\Apps\meshia` et sur GitHub.

## Fiches et sources wiki

**106 fiches** dans git, les mêmes que sur le ThinkCentre. Origine :

- 5 exemples de départ (`brulure`, `saignement`, `eau`, `radio`, `urgence`) ;
- extraits du wiki [wiki-resilience-pi / wiki_pages](https://github.com/brunodesannicolas/wiki-resilience-pi/tree/main/wiki_pages) (**32 pages**, y compris les `start.txt`) ;
- extraits [wiki.meshcore.bzh](https://wiki.meshcore.bzh/) (MeshCore Bretagne) et [DeepWiki Meshtastic](https://deepwiki.com/meshtastic/meshtastic) : titres distincts MeshCore vs Meshtastic (ex. `MeshCore`, `Repeater` vs `Router`). La fiche `meshtastic.md` du ThinkCentre est versionnée.

Dernier parcours mesh : 16 fiches — MeshCore, Companion, Repeater, Regions, EUNarrow, Flasher, DutyCycle, Hop, ClientMute, Router, LongFast, Channel, MeshtasticApp, MeshtasticFlash, LoRaWAN, XIAO. Ignorés à l’époque : accueil, hubs vides, comparateur/catalogues, contact, tuto induction, internals firmware DeepWiki.

Saisie portail : `Blackout énergie`, `Blackout télécom`. Un mot-clé commun (`blackout`) matche les deux en FTS5 ; le portail les affiche toutes. Radio : liste des titres puis 2e MP = le titre choisi.

## Variables d’environnement

| Variable | Défaut | Rôle |
|---|---|---|
| `MESHIA_SERIAL` | `/dev/ttyACM0` | port série du nœud (l’unité systemd force `/dev/ttyACM1`) |
| `MESHIA_DB` | `/opt/meshia/meshia.db` | base SQLite FTS5 |
| `MESHIA_LLM` | `0` | `1` pour reformuler la fiche via Ollama (l’unité systemd force `0`) |
| `MESHIA_MODEL` | `qwen2.5:0.5b` | modèle Ollama |
| `MESHIA_OLLAMA` | `http://127.0.0.1:11434/api/generate` | API generate |
| `MESHIA_LLM_TIMEOUT` | `45` | secondes avant fallback fiche brute |
| `MESHIA_MAXLEN` | `130` | taille max d’un message, en octets UTF-8 |
| `MESHIA_MAXPARTS` | `3` | nombre max de messages par réponse |
| `MESHIA_MATCH_MAX` | `3` | titres proposés si plusieurs fiches MATCH |
| `MESHIA_PAUSE` | `4` | délai max entre l’avis et la fiche, et entre les parties. Moins si l’ACK arrive avant |
| `MESHIA_AVIS` | texte des limites | MP envoyé avant chaque réponse autorisée. Chaîne vide = aucun avis |
| `MESHIA_AVIS_INTERVALLE` | `86400` | secondes avant de renvoyer l’avis au même nœud (`0` : à chaque réponse) |
| `MESHIA_ATTENTE_INTERVALLE` | `600` | secondes entre deux « Inscription en attente » au même nœud |
| `MESHIA_ADVERT_LOCAL` | `3600` | intervalle (s) d’un advert local (`send_advert`, sans flood) |
| `MESHIA_ADVERT_FLOOD` | `7200` | intervalle (s) d’un advert flood, seulement si région `fr-42` |
| `MESHIA_FLOOD_REGION` | `fr-42` | tag de région exigé pour le flood |
| `MESHIA_SERIAL_PAUSE` | `20` | secondes d’attente si `create_serial` renvoie None, avant **un** retry |
| `MESHIA_SERIAL_ESSAIS` | `2` | ouvertures max par lancement (pas de boucle DTR) |
| `MESHIA_WEB_BIND` | `127.0.0.1` | écoute du portail Flask (localhost seulement) |
| `MESHIA_WEB_PORT` | `8765` | port local proxifié par Apache `/meshia` |
| `MESHIA_WEB_USERS` | `/opt/meshia/web/users.json` | identifiants hashés (chmod 600, hors git) |
| `MESHIA_WEB_SECRET` | `/opt/meshia/web/secret.key` | secret de session Flask (chmod 600, hors git) |
| `MESHIA_NOEUDS` | `/opt/meshia/noeuds.db` | nœuds attente / autorisés / refusés (chmod 600, hors git) |
| `MESHIA_DEMANDES` | `/opt/meshia/demandes.db` | journal des demandes portail et radio (chmod 600, hors git) |

## Indexer et lancer

Specs : [01](01-ingest.py.md), [02](02-meshia.py.md), [03](03-fiches.md), tests : [04](04-TESTS.md). Sur le ThinkCentre, créer ou coller un fichier avec `nano` (pas un heredoc indenté).

Activer le venv, puis indexer (à relancer après chaque modification de fiche) :

```bash
cd /opt/meshia && source .venv/bin/activate
python ingest.py fiches
sqlite3 meshia.db "SELECT titre FROM fiches"
```

Sortie attendue : `106 fiches indexées` (+ alertes sous `fiches/fr-alert/` si présentes). Une fiche illisible est ignorée et nommée dans le bilan. Si aucune fiche n'est lisible, l'index existant reste en place. Vérifier FTS5 : `MATCH 'brulure*'` ou `MATCH 'blackout*'`.

Le service 24/7 est **systemd**. Un seul process sur le port de `MESHIA_SERIAL` (`/dev/ttyACM1` dans l’unité) : ne pas lancer `python meshia.py` à la main tant que l’unité tourne.

```bash
sudo systemctl status meshia
sudo journalctl -u meshia -n 50 --no-pager
```

Log attendu : `MeshIA prête sur /dev/ttyACM1 (LLM=False)` (unité systemd avec `MESHIA_LLM=0` et `MESHIA_SERIAL=/dev/ttyACM1`). La recherche est du FTS5, synonymes compris ; le LLM ne reformule que si on le rallume.

```bash
sudo systemctl stop meshia     # libère le port
sudo systemctl start meshia    # une seule ouverture
```

L’unité a `Restart=on-failure`, `RestartSec=30` et `StartLimitBurst=3` / 10 min, et `DeviceAllow` pour `/dev/ttyACM0` et `/dev/ttyACM1`. `meshia.py` n’ouvre le port qu’une fois par essai (verrou `serial.lock`) : si `create_serial` est None, pause 20 s, **un** retry, puis arrêt propre (pas de boucle DTR toutes les 10 s). systemd peut relancer après 30 s. **Dernier recours** (manuel, pas d’auto-unplug) : `systemctl stop meshia`, débrancher l’USB 5 s, rebrancher 5 s, `start` **une** fois. Ne pas lancer `python meshia.py` tant que l’unité tourne.

### Tests radio

Depuis un **autre** nœud, message privé à `FR-42-Meshia` :

0. Nœud **inconnu** — MeshIA n’exécute pas la question ; MP « Inscription en attente. » ; le nœud apparaît sur [Nœuds](http://192.168.1.57/meshia/noeuds) (admin). Autoriser, puis renvoyer la question.
1. Nœud **autorisé** : `aide` — d’abord le MP des limites, puis la liste des sujets.
2. Une question libre — d’abord les limites, puis **un** MATCH : la fiche brute (130 octets). **Plusieurs** (ex. `blackout`) : un MP court « Plusieurs : Blackout énergie, Blackout télécom. Lequel transférer ? » ; le MP suivant = ce titre → limites, puis une fiche. Une faute proche (`hemoragie`, `innondation`) retrouve la fiche.
3. `zzzz` — limites, puis « Rien trouvé. Sujets : … ».
4. Nœud **refusé** — un MP « Accès refusé. » une fois, puis silence.

### Question loin du nœud (répéteurs)

À portée du ThinkCentre, le compagnon peut mémoriser un chemin **direct** (0 saut) vers `FR-42-Meshia`. Sur le terrain, éloigné du nœud Meshia, ce chemin ne passe par aucun répéteur : l’émission est entendue alentour, les répéteurs ne la relaient pas, et Meshia ne répond pas. L’appli affiche alors « entendu par N répéteurs ». L’accusé qui compte est celui du contact `FR-42-Meshia`.

Avant la question : conversation **privée** de ce contact, menu **Chemin**, **Flood (reset)**. L’en-tête passe à `[?]`. On peut aussi laisser le doigt sur **Envoyer** et choisir **flood** pour ce seul message. Écrire la question (`pmr`, `aide`, …) dans cette conversation. Un message de salon est répété de la même façon, et Meshia ne le lit pas.

À l’accusé de `FR-42-Meshia`, le compagnon garde la route des répéteurs. Les questions suivantes depuis le même endroit l’empruntent. De retour à portée directe, un advert peut réenregistrer le chemin 0 saut. Le jour suivant, hors de portée, refaire **Flood (reset)** si l’en-tête n’affiche plus `[?]`.

L’advert **local** (toutes les 1 h) ne sort pas du voisinage du nœud. Seul l’advert **flood** (toutes les 2 h, région `fr-42`) peut être entendu via les répéteurs.

### Advert (même process série)

Après `MeshIA prête`, le **même** process `meshia.py` envoie un advert **local** (`send_advert()`, meshcore 2.3.17) toutes les **1 h**, et un advert **flood** (`send_advert(flood=True)`) toutes les **2 h** seulement si `get_default_flood_scope()` (`scope_name`) contient **fr-42**. Premier envoi ~15 s après le démarrage, puis les intervalles. CLI `region` non supporté sur le Companion (`ERR_CODE_UNSUPPORTED_CMD`) : on utilise le flood_scope. Sinon : skip + log. Pas de second process série.

Logs constatés : `Advert local (command_ok)` ; `Région (flood_scope) : #fr-42` ; `Advert flood (command_ok)`. `command_ok` veut dire que le firmware a accepté l’ordre, pas qu’un autre nœud l’a entendu. Le nom annoncé est `FR-42-Meshia`.

## Portail web (LAN)

URL : [http://192.168.1.57/meshia](http://192.168.1.57/meshia) — Apache sur le port 80, `ProxyPass` vers Flask `127.0.0.1:8765`. Pas d’HTTPS.

**Login** : compte local `meshia`. Le mot de passe n’est **pas** dans git : hashes dans `web/users.json` (`chmod 600`). Créer le premier compte :

```bash
cd /opt/meshia && source .venv/bin/activate
python web/init_users.py meshia    # mot de passe sur stdin, une ligne
```

**Saisir** une fiche (titre + texte) → `fiches/<titre-safe>.md` puis `python ingest.py fiches`.

**Importer** un fichier `txt`, `md`, `pdf`, `doc` ou `docx` : extraction du texte, même pipeline. Les `.doc` anciens sont en best-effort.

**URL** : [http://192.168.1.57/meshia/url](http://192.168.1.57/meshia/url) — coller une adresse http(s). Refus : `file://`, `localhost`, `.local`, et toute IP locale, privée, loopback ou lien-local, y compris après redirection (5 au plus). S’il y a un `<main>`, seul ce bloc est gardé. Les espaces successifs deviennent une espace, les lignes vides répétées une seule ligne vide. MeshIA affiche d’abord la **fiche proposée** (titre + texte, 40 000 caractères max). Rien n’est écrit tant qu’on n’a pas cliqué sur **Créer** (`fiches/*.md` + `ingest.py`). Le cookie ne stocke que l’URL : le texte reste dans le formulaire. Timeout 15 s, page max 1 Mo.

**Rôles** (hashes + rôle dans `web/users.json`, chmod 600, hors git) :

| Profil | Recherche | Saisir / importer / URL | Nœuds | Statistiques | Comptes |
|---|---|---|---|---|---|
| **utilisateur** | oui | non (403) | non (403) | non (403) | non (403) |
| **rédacteur** | oui | oui | non (403) | non (403) | non (403) |
| **administrateur** | oui | oui | oui | oui | oui |

Le compte `meshia` reste **administrateur** (rôle non rétrogradable, compte non supprimable). Les menus ne montrent que les pages autorisées ; une URL directe hors rôle renvoie **403**.

**Nœuds** (administrateurs) : [http://192.168.1.57/meshia/noeuds](http://192.168.1.57/meshia/noeuds) — attente / autorisés / refusés, boutons Autoriser et Refuser.

**Utilisateurs** (administrateurs) : [http://192.168.1.57/meshia/utilisateurs](http://192.168.1.57/meshia/utilisateurs) — lister, créer (avec profil), changer mot de passe, changer le profil, supprimer. Jamais les mots de passe en clair.

**Statistiques** (administrateurs) : [http://192.168.1.57/meshia/statistiques](http://192.168.1.57/meshia/statistiques) — lien dans la barre, à côté de Nœuds. Qui a fait des demandes (compte du portail ou nom du nœud radio), demandes les plus utilisées (majuscules, accents et espaces regroupés), fiches les plus renvoyées, 30 dernières. Filtres 7 jours, 30 jours (défaut), 90 jours, tout. L’historique commence au déploiement : les recherches d’avant ne sont pas reconstituées. Un autre profil ne voit pas le lien ; l’URL directe renvoie 403.

**Recherche** : [http://192.168.1.57/meshia/recherche](http://192.168.1.57/meshia/recherche) — GET `?q=…`. Toutes les fiches FTS5 MATCH s’affichent (ex. `blackout` → Blackout énergie **et** Blackout télécom), sans Ollama. Login conserve `?q=` après connexion. Rien trouvé : « Rien trouvé. Sujets : … ». Ctrl+F5 si cache.

Service web (ne pas confondre avec `meshia.service` radio) :

```bash
sudo systemctl status meshia-web
sudo journalctl -u meshia-web -n 50 --no-pager
```

Apache : copier `web/apache-meshia.conf` vers `/etc/apache2/conf-available/meshia.conf`, puis `a2enmod proxy proxy_http headers && a2enconf meshia && systemctl reload apache2`.

## Image Raspberry Pi

Une image Raspberry Pi OS Lite 64 bits, pour Pi 3 et Pi 4, est préparée par [`raspberry/build-image.sh`](raspberry/build-image.sh). Elle installe MeshIA sans Ollama. La notice d'utilisation est [`raspberry/CONFIGURATION.md`](raspberry/CONFIGURATION.md). La construction et le point d'accès sont décrits dans [`raspberry/README.md`](raspberry/README.md). Le fichier `.img.xz` reste local : il est trop lourd pour git, et le mot de passe initial n'est écrit que sur la carte, dans `LISEZMOI-MESHIA.txt`.

Le Wi-Fi du Pi est le point d'accès `MeshIAWifi`, mot de passe `MeshIAWifi`, adresse `192.168.4.1`. En rejoignant ce réseau, la page http://meshia.local/meshia s'ouvre toute seule. L'adresse de secours est http://192.168.4.1/meshia. Le Wi-Fi du Pi ne se connecte pas à la box. Le câble Ethernet reste possible.

## Synchroniser les fiches du jour

`tools/sync-fiches.sh` récupère depuis GitHub les fiches de crise, de vigilance et FR-Alert, puis réindexe. Unités : `tools/meshia-sync.service` et `.timer` (toutes les heures).

```bash
sudo apt install git
sudo cp tools/meshia-sync.* /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now meshia-sync.timer
```

## Pièges connus

1. **Port série** : ouvertures répétées → nœud muet, `create_serial` renvoie `None` (« No response from meshcore node »). Le compagnon en service est sur `/dev/ttyACM1`. Remède : débrancher 5 s, rebrancher 5 s, un seul script, `fuser -v /dev/ttyACM1` avant.
2. **Heredoc indenté** : `cat > fichier << 'EOF'` collé avec de l’indentation ne se termine jamais (prompt `>`). Ctrl+C, puis `nano`.
3. **Firmware** : seul **Companion Radio USB** parle sur le série. Room Server, Repeater et Companion BLE ne répondent pas.
4. **`dmesg`** exige `sudo` sur Debian.
5. **Payload MeshCore** ~130–150 octets : réponses découpées (`MESHIA_MAXLEN` / `MESHIA_MAXPARTS` / `MESHIA_PAUSE`). Si un message est refusé, baisser `MESHIA_MAXLEN` (ex. 110) ; si les parties se perdent, augmenter `MESHIA_PAUSE` (ex. 6).
6. **Secrets et journaux locaux** : `web/users.json`, `web/secret.key`, `noeuds.db` et `demandes.db` hors git, `chmod 600`. Ne pas les coller dans le README.

## Documentation

Specs à lire plutôt que recopier :

- [Prompt, règles et pièges](00-LISEZ-MOI-PROMPT-IA.md)
- [ingest.py](01-ingest.py.md)
- [meshia.py](02-meshia.py.md)
- [Fiches Markdown](03-fiches.md)
- [Tests étape 6](04-TESTS.md)
- [Image Raspberry Pi](raspberry/CONFIGURATION.md)
- [Construction de l'image Raspberry Pi](raspberry/README.md)
