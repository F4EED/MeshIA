# MeshIA — procédure réutilisable (à donner à une IA)

Ce dossier contient tout ce qu'il faut pour recréer le socle MeshIA (étapes 5 et 6 du TODO) et continuer les tests.

## Comment s'en servir

1. Donne à l'IA **tous les fichiers .md de ce dossier** (00 à 04).
2. Colle-lui le prompt ci-dessous.
3. Elle te guidera pas à pas ; tu lui renvoies les sorties de terminal.

## Prompt à coller

> Tu es mon assistant technique pour le projet MeshIA. Lis les fichiers 00 à 04 que je te joins.
> Objectif : recréer sur mon ThinkCentre les fichiers `ingest.py`, `meshia.py` et les fiches Markdown, puis dérouler les tests de l'étape 6.
> Règles :
> - Une étape à la fois, dans l'ordre du fichier 04-TESTS. Attends ma sortie de terminal avant de passer à la suivante.
> - Je travaille en SSH sur Debian 13. Donne-moi les commandes prêtes à copier-coller.
> - Pour créer un fichier, donne-moi le contenu complet et dis-moi de l'ouvrir avec `nano` (pas de heredoc indenté, ça casse au collage).
> - Réponds en français, de façon concise.
> - Si une erreur apparaît, demande-moi la sortie complète avant de proposer un correctif.
> - L'API de la librairie `meshcore` varie selon les versions : si une méthode n'existe pas, vérifie avec `pip show meshcore` et `python -c "import meshcore; help(meshcore)"` avant de modifier le code.

## Contexte du projet

- **Projet** : MeshIA, un service qui répond à des questions envoyées en message privé sur un réseau mesh **MeshCore**. Les réponses viennent de fiches Markdown indexées dans SQLite (FTS5). La radio sert la fiche brute (`MESHIA_LLM=0`). Ollama ne reformule que si `MESHIA_LLM=1`. Portail web LAN (Apache → Flask) : rôles, recherche multi-MATCH, import URL.
- **Réseau** : mesh français, radio EU_868 (869.618 MHz, BW 62.5, SF8, CR8). Exercice terrain prévu plus tard avec le réseau Gaulix.
- **Machine** : ThinkCentre (Celeron G1840T, 16 Go DDR3), Debian **13**, accès SSH. Portail web LAN Apache + Flask. Pas de secrets dans git.
- **Raspberry Pi** : image Lite 64 bits pour Pi 3 et Pi 4, notice [`raspberry/CONFIGURATION.md`](raspberry/CONFIGURATION.md). Wi-Fi en point d'accès `MeshIAWifi` ; le portail est http://192.168.4.1/meshia. Ethernet actuel : `192.168.1.61`. Les mots de passe sont dans `password.md` sur le Pi, hors git. Pas d'Ollama. Compagnon sur `/dev/ttyACM0`.
- **Utilisateur** : `meshia` (droits sudo, groupe `dialout`).
- **Dossier de travail** : `/opt/meshia` (propriétaire `meshia`), avec :
  - `.venv/` : environnement virtuel Python (`meshcore`, `pyserial`, `flask`, `waitress`).
  - `fiches/` : **106** `.md`, les mêmes que sur le ThinkCentre.
  - `meshia.db` : base SQLite générée par `ingest.py`.
  - `noeuds.db` : liste d’attente des nœuds (chmod 600, hors git).
  - `demandes.db` : journal des demandes portail et radio (chmod 600, hors git).
  - `web/` : portail Flask (`users.json` / `secret.key` hors git, chmod 600).
- **Nœud radio** : Seeed XIAO nRF52840, firmware **Companion Radio USB**, nom annoncé `FR-42-Meshia`, port série `/dev/ttyACM1` (unité `MESHIA_SERIAL`). `/dev/ttyACM0` est un autre adaptateur, pas le compagnon.

## État d'avancement (1.32 — 1 déc. 2026)

- Étapes 1 à 8 faites. `meshia.service` + `meshia-web.service`. Ollama installé, radio en `MESHIA_LLM=0`.
- **106** fiches git, y compris les essais du portail et `meshtastic.md`. Les fiches de base ont une ligne `Mots:`. Portail : rôles, recherche multi-MATCH, import URL (CSRF, pas d’URL locale, texte de `<main>`, blancs compactés), pages admin **Nœuds** et **Statistiques**. Radio : nœud autorisé seulement (inconnu → inscription en attente) ; un MP de limites précède chaque réponse, puis la fiche dès l’ACK (ou après `MESHIA_PAUSE`). Chaque demande est journalisée dans `demandes.db`. Adverts local 1 h / flood 2 h si le flood scope contient `fr-42`. Série : pas de boucle DTR.
- Code de vérité : `meshia.py`, `noeuds.py`, `ingest.py`, `web/` dans le dépôt — pas les listings historiques des specs 01–02.

## Pièges connus (à rappeler à l'IA)

1. **Nœud qui ne répond plus après des ouvertures répétées du port série.** Ouvrir et fermer le port plusieurs fois de suite peut bloquer la carte (lignes DTR/RTS). Symptôme : `MeshCore.create_serial(...)` renvoie `None` avec les logs « No response from meshcore node ». **Remède** : débrancher l'USB, attendre 5 secondes, rebrancher, attendre 5 secondes, puis lancer directement le script voulu. Avant chaque test, il faut aussi s'assurer qu'aucun autre script ne tient le port (`fuser -v /dev/ttyACM1`).
2. **Heredoc et indentation** : une commande `cat > fichier << 'EOF'` collée avec de l'indentation ne se termine jamais (le prompt affiche `>`). Solution : Ctrl+C, puis utiliser `nano`.
3. **Mauvais firmware** : seul **Companion Radio USB** fonctionne avec la librairie. Room Server, Repeater et Companion BLE ne répondent pas sur le port série.
4. **`dmesg` demande `sudo`** sur Debian 13.
5. **Limite de payload MeshCore** : environ 130 à 150 octets par message. Les réponses sont donc découpées (voir fichier 02).

## Fichiers de ce dossier

| Fichier | Contenu |
|---|---|
| `00-LISEZ-MOI-PROMPT-IA.md` | ce fichier : prompt, contexte, pièges |
| `01-ingest.py.md` | spécification et code de `ingest.py` |
| `02-meshia.py.md` | spec `meshia.py` (listing historique ; code vivant = `meshia.py`) |
| `03-fiches.md` | format des fiches et exemples à valider |
| `04-TESTS.md` | procédure de tests de l'étape 6, critères et dépannage |
| `raspberry/CONFIGURATION.md` | notice de l'image Raspberry Pi |
| `raspberry/README.md` | construction de l'image et point d'accès `MeshIAWifi` |
