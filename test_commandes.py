"""File de commandes radio : dépôt, prise, clôture."""
import os
import pathlib
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
os.environ["MESHIA_COMMANDES"] = tempfile.NamedTemporaryFile(suffix=".db", delete=False).name
import sys

sys.path.insert(0, str(ROOT))
from commandes import deposer, lire, prendre, recentes, reprendre_en_cours, terminer  # noqa: E402

cid = deposer("advert_local")
row = prendre()
assert row and row["id"] == cid and row["type"] == "advert_local", row
assert prendre() is None
terminer(cid, True, "Advert local envoyé.")
fini = lire(cid)
assert fini["statut"] == "ok" and fini["detail"] == "Advert local envoyé.", fini

cid2 = deposer("mp", pubkey="aabb", texte="Vous êtes autorisé à poser vos questions.")
row2 = prendre()
assert row2["id"] == cid2
reprendre_en_cours()
row3 = prendre()
assert row3["id"] == cid2
terminer(cid2, False, "Contact introuvable, message non envoyé.")
assert lire(cid2)["statut"] == "erreur"
assert recentes(2)[0]["id"] == cid2

print("OK commandes dépôt / prise / reprise / clôture")
