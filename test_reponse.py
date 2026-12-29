"""Test logique radio : aide, zzzz, blackout → liste, titre → une fiche."""
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["MESHIA_DB"] = db.name
os.environ["MESHIA_LLM"] = "0"
os.environ.setdefault("MESHIA_MAXLEN", "130")
os.environ.setdefault("MESHIA_MAXPARTS", "3")

subprocess.check_call(
    [sys.executable, str(ROOT / "ingest.py"), str(ROOT / "fiches")],
    cwd=str(ROOT),
    env=os.environ.copy(),
)

sys.path.insert(0, str(ROOT))
from meshia import (  # noqa: E402
    MAX_OCTETS,
    MAX_PARTS,
    code_erreur,
    envois_radio,
    message_avis,
    parts_pour_question,
    ts_suivant,
)


def _ok_parts(parts, nmax=None):
    assert parts, "aucune part"
    assert len(parts) <= (nmax if nmax is not None else MAX_PARTS)
    for p in parts:
        assert len(p.encode("utf-8")) <= MAX_OCTETS + 8, p


aide = parts_pour_question("aide")
_ok_parts(aide)
assert "Sujets" in " ".join(aide), aide

zzzz = parts_pour_question("zzzz")
_ok_parts(zzzz)
assert "Rien trouvé" in " ".join(zzzz), zzzz

blackout = parts_pour_question("blackout")
_ok_parts(blackout, nmax=1)
texte = " ".join(blackout)
assert "Lequel" in texte, blackout
assert "énergie" in texte.lower() or "energie" in texte.lower(), blackout
assert "télécom" in texte.lower() or "telecom" in texte.lower(), blackout
assert "Coupure générale" not in texte, blackout
assert len(blackout[0].encode("utf-8")) <= MAX_OCTETS, blackout[0]

avis = message_avis()
assert avis, "avis radio vide"
assert len(avis.encode("utf-8")) <= MAX_OCTETS, avis
assert "exemple" in avis.lower() and "responsable" in avis and "112" in avis and "agréée" in avis
bo = envois_radio("blackout")
assert bo[0] == avis and bo[1:] == blackout, bo

a = ts_suivant(1000)
b = ts_suivant(1000)
assert b == a + 1, (a, b)
assert ts_suivant(b + 5) == b + 5


class _Ev:
    def __init__(self, kind, payload):
        self.type = kind
        self.payload = payload


assert code_erreur(_Ev("message_sent", {"expected_ack": b"abcd"})) is None
assert code_erreur(_Ev("command_error", {"error_code": 3, "code_string": "ERR_CODE_TABLE_FULL"})) == 3

telecom = parts_pour_question("Blackout télécom")
_ok_parts(telecom)
t2 = " ".join(telecom)
assert "télécom" in t2.lower() or "telecom" in t2.lower() or "mobile" in t2.lower(), telecom
assert "Coupure générale" not in t2, telecom

saigne = " ".join(parts_pour_question("je saigne beaucoup")).lower()
assert "hemorragie" in saigne or "saignement" in saigne, saigne

typo = " ".join(parts_pour_question("hemoragie")).lower()
assert "garrot" in typo, typo
assert "mots:" not in typo, typo

crue = " ".join(parts_pour_question("innondation")).lower()
assert "inondation" in crue or "crue" in crue or "etage" in crue or "étage" in crue, crue

kit = parts_pour_question("kit72h")
_ok_parts(kit)
kit_txt = " ".join(kit)
assert "10-15 kg" in kit_txt, kit
assert "Medicaments 7 jours" in kit_txt, kit
assert "sifflet" in kit_txt, kit
for p in kit:
    assert not p.lstrip().startswith("kg"), kit
    if "10-15" in p:
        assert "10-15 kg" in p, kit

print("OK", len(aide), "aide,", len(zzzz), "zzzz,", len(blackout), "blackout,", len(telecom), "titre")
print("blackout:", blackout)
print("titre:", telecom[0][:80])
