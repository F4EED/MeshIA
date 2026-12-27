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
