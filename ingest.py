import os, pathlib, re, sqlite3, sys

DB = os.environ.get("MESHIA_DB", "/opt/meshia/meshia.db")
dossier = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "fiches")
_LIGNE_MOTS = re.compile(r"(?i)^mots(?:\s*-?\s*cl[eé]s)?\s*:\s*(.*)$")

con = sqlite3.connect(DB)
con.execute("DROP TABLE IF EXISTS fiches")
con.execute(
    "CREATE VIRTUAL TABLE fiches USING fts5("
    "titre, contenu, mots, fichier UNINDEXED, "
    "tokenize='unicode61 remove_diacritics 2')"
)

n = 0
fichiers = list(dossier.glob("*.md"))
# Alertes FR-Alert générées (sous-dossier, un fichier par alerte récente)
fichiers += list((dossier / "fr-alert").glob("*.md")) if (dossier / "fr-alert").is_dir() else []
for f in sorted(set(fichiers), key=lambda x: x.as_posix()):
    lignes = f.read_text(encoding="utf-8").strip().splitlines()
    titre = f.stem
    if lignes and lignes[0].startswith("#"):
        titre = lignes[0].lstrip("# ").strip()
        lignes = lignes[1:]
    corps = []
    mots = []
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
    con.execute(
        "INSERT INTO fiches(titre, contenu, mots, fichier) VALUES (?, ?, ?, ?)",
        (titre, contenu, " ".join(mots), f.relative_to(dossier).as_posix()),
    )
    n += 1

con.commit()
con.close()
print(f"{n} fiches indexées")
