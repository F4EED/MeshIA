# 01 — `ingest.py` : indexer les fiches dans SQLite

## Rôle

Lit tous les fichiers `*.md` d'un dossier (par défaut `fiches/`) et construit une table SQLite **FTS5** dans `/opt/meshia/meshia.db`. À relancer à chaque modification des fiches : la table est recréée entièrement, dans une seule transaction. Sur le Raspberry Pi, l'index compte **106** fiches. Le portail s'en sert pour la recherche.

![Recherche etouffement après indexation](docs/captures/portail-recherche-etouffement.png)

Capture du portail du 29 décembre 2026.

## Règles de conception

- Le titre de la fiche est la première ligne si elle commence par `#`, sinon le nom du fichier sans extension.
- Le contenu est le reste du fichier, sur une seule ligne (les retours à la ligne sont remplacés par des espaces).
- Une ligne `Mots:` ou `Mots-clés:` va dans la colonne `mots`, pas dans `contenu`.
- Tokenizer `unicode61 remove_diacritics 2` : « brulure » trouve « Brûlure ».
- Colonnes : `titre`, `contenu`, `mots`, `fichier` (non indexée). Le code de vérité est `ingest.py`.
- Variable d'environnement : `MESHIA_DB` (chemin de la base, défaut `/opt/meshia/meshia.db`).
- Le champ `fichier` est le chemin relatif (`fr-alert/alerte.md`), pas seulement le nom.
- Sortie attendue : `N fiches indexées` (git : 106). Le portail relance `ingest.py` après Créer.
- Dans `vigi*.md` et `crise-*.md`, une dernière ligne faite d’au moins huit mots-clés séparés par des virgules va dans `mots`.
- Lecture en `utf-8-sig` (UTF-8, avec ou sans BOM).
- Une fiche illisible (mauvais encodage, erreur disque) est ignorée et signalée sur la sortie d'erreur ; son nom apparaît dans le bilan : `N fiches indexées ; ignorées : x.md`.
- Toutes les fiches sont lues **avant** d'ouvrir la base. Si aucune n'est lisible (dossier vide, faux chemin), le script s'arrête en erreur et l'index ne change pas.
- La suppression, la création et le remplissage de la table tiennent dans une transaction : en cas d'erreur, l'ancien index reste en place.

## Création du fichier

```bash
cd /opt/meshia && source .venv/bin/activate
nano ingest.py
```

Coller le code ci-dessous, puis Ctrl+O, Entrée, Ctrl+X.

## Code

```python
import os, pathlib, re, sqlite3, sys

DB = os.environ.get("MESHIA_DB", "/opt/meshia/meshia.db")
dossier = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "fiches")
_LIGNE_MOTS = re.compile(r"(?i)^mots(?:\s*-?\s*cl[eé]s)?\s*:\s*(.*)$")

fichiers = list(dossier.glob("*.md"))
# Alertes FR-Alert générées (sous-dossier, un fichier par alerte récente)
fichiers += list((dossier / "fr-alert").glob("*.md")) if (dossier / "fr-alert").is_dir() else []
lignes_index = []
ignorees = []
for f in sorted(set(fichiers), key=lambda x: x.as_posix()):
    try:
        lignes = f.read_text(encoding="utf-8-sig").strip().splitlines()
    except (OSError, UnicodeError) as e:
        ignorees.append(f.name)
        print(f"Fiche ignorée {f} : {e}", file=sys.stderr)
        continue
    titre = f.stem
    if lignes and lignes[0].startswith("#"):
        titre = lignes[0].lstrip("# ").strip()
        lignes = lignes[1:]
    corps = []
    mots = []
    # Fiches quotidiennes : la derniere ligne est une liste de mots-cles sans "Mots:".
    if f.name.startswith(("vigi", "crise-")):
        while lignes and not lignes[-1].strip():
            lignes.pop()
        if lignes and lignes[-1].count(",") >= 7 and all(
            len(x.split()) <= 3 for x in lignes[-1].split(",")
        ):
            mots.append(lignes.pop().strip().rstrip("."))
    for brut in lignes:
        ligne = brut.strip()
        if not ligne:
            continue
        m = _LIGNE_MOTS.match(ligne)
        if m:
            mots.append(m.group(1).strip())
            continue
        corps.append(ligne)
    contenu = " ".join(corps)
    lignes_index.append(
        (titre, contenu, " ".join(mots), f.relative_to(dossier).as_posix())
    )

# Dossier vide ou faux chemin : on garde l'index existant.
if not lignes_index:
    sys.exit(f"Aucune fiche lisible dans {dossier} : index inchangé")

# Une seule transaction : en cas d'erreur, l'ancien index reste en place.
con = sqlite3.connect(DB, timeout=30, isolation_level=None)
try:
    con.execute("BEGIN IMMEDIATE")
    con.execute("DROP TABLE IF EXISTS fiches")
    con.execute(
        "CREATE VIRTUAL TABLE fiches USING fts5("
        "titre, contenu, mots, fichier UNINDEXED, "
        "tokenize='unicode61 remove_diacritics 2')"
    )
    con.executemany(
        "INSERT INTO fiches(titre, contenu, mots, fichier) VALUES (?, ?, ?, ?)",
        lignes_index,
    )
    con.execute("COMMIT")
except BaseException:
    if con.in_transaction:
        con.execute("ROLLBACK")
    raise
finally:
    con.close()

bilan = f"{len(lignes_index)} fiches indexées"
if ignorees:
    bilan += f" ; ignorées : {', '.join(ignorees)}"
print(bilan)
```

## Vérification

```bash
python ingest.py fiches
sqlite3 meshia.db "SELECT titre FROM fiches"
sqlite3 meshia.db "SELECT titre FROM fiches WHERE fiches MATCH 'brulure*'"
```

Si `sqlite3` n'est pas installé : `sudo apt install sqlite3`.
Si l'erreur `no such module: fts5` apparaît : vérifier avec `python -c "import sqlite3; print(sqlite3.sqlite_version)"` ; FTS5 est normalement inclus dans le Python de Debian 13.
