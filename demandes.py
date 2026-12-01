#!/usr/bin/env python3
"""Journal des demandes (portail web et radio). Fichier hors git, chmod 600."""
from __future__ import annotations

import os
import sqlite3
import stat
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

_ROOT = Path(os.environ.get("MESHIA_ROOT", "/opt/meshia"))
if not _ROOT.is_dir():
    _ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get("MESHIA_DEMANDES", str(_ROOT / "demandes.db")))

CANAUX = {"web": "Portail", "radio": "Radio"}
ISSUES = {
    "trouve": "Fiche trouvée",
    "choix": "Plusieurs fiches",
    "vide": "Rien trouvé",
    "aide": "Aide",
    "erreur": "Erreur",
    "attente": "En attente",
    "refus": "Accès refusé",
    "silence": "Refusé (silence)",
    "autre": "Autre",
}
PERIODES = (("7", "7 jours"), ("30", "30 jours"), ("90", "90 jours"), ("tout", "Tout"))


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.casefold().split())[:200]


def _court(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return iso or ""


def _chmod(path: Path) -> None:
    try:
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass


def _con():
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(DB), timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=5000")
    con.execute(
        """CREATE TABLE IF NOT EXISTS demandes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quand TEXT NOT NULL,
            canal TEXT NOT NULL,
            auteur TEXT NOT NULL,
            ident TEXT NOT NULL DEFAULT '',
            question TEXT NOT NULL,
            question_norm TEXT NOT NULL,
            issue TEXT NOT NULL,
            titre TEXT NOT NULL DEFAULT ''
        )"""
    )
    con.execute("CREATE INDEX IF NOT EXISTS idx_demandes_quand ON demandes(quand)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_demandes_norm ON demandes(question_norm)")
    con.commit()
    _chmod(DB)
    for extra in (str(DB) + "-wal", str(DB) + "-shm"):
        if os.path.isfile(extra):
            _chmod(Path(extra))
    return con


def enregistrer(canal: str, auteur: str, question: str, issue: str, titre: str = "", ident: str = "") -> None:
    """Une ligne par demande. Ne filtre pas les refus radio : ils comptent aussi."""
    q = (question or "").strip()
    if not q:
        return
    canal = canal if canal in CANAUX else "web"
    issue = issue if issue in ISSUES else "autre"
    auteur = ((auteur or "").strip() or "?")[:80]
    con = _con()
    try:
        con.execute(
            "INSERT INTO demandes (quand, canal, auteur, ident, question, question_norm, issue, titre) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (
                _now(),
                canal,
                auteur,
                (ident or "")[:128],
                q[:400],
                _norm(q) or q.casefold()[:200],
                issue,
                (titre or "").strip()[:160],
            ),
        )
        con.commit()
    finally:
        con.close()


def _depuis(jours: int | None) -> str | None:
    if not jours:
        return None
    return (datetime.now().astimezone() - timedelta(days=jours)).isoformat(timespec="seconds")


def resume(jours: int | None = 30) -> dict:
    """Agrégats pour la page Statistiques. jours vide ou 0 : tout l'historique."""
    depuis = _depuis(jours)
    where = "WHERE quand >= ?" if depuis else ""
    args = (depuis,) if depuis else ()
    con = _con()
    try:
        total = con.execute(f"SELECT COUNT(*) FROM demandes {where}", args).fetchone()[0]
        personnes = con.execute(
            f"SELECT COUNT(*) FROM (SELECT DISTINCT canal, auteur FROM demandes {where})",
            args,
        ).fetchone()[0]
        distinctes = con.execute(
            f"SELECT COUNT(*) FROM (SELECT DISTINCT question_norm FROM demandes {where})",
            args,
        ).fetchone()[0]
        par_canal = {c: 0 for c in CANAUX}
        for row in con.execute(
            f"SELECT canal, COUNT(*) AS n FROM demandes {where} GROUP BY canal",
            args,
        ):
            if row["canal"] in par_canal:
                par_canal[row["canal"]] = row["n"]
        par_issue = {k: 0 for k in ISSUES}
        for row in con.execute(
            f"SELECT issue, COUNT(*) AS n FROM demandes {where} GROUP BY issue",
            args,
        ):
            par_issue[row["issue"]] = row["n"]
        auteurs = [
            {
                "auteur": r["auteur"],
                "canal": r["canal"],
                "n": r["n"],
                "dernier": _court(r["dernier"]),
            }
            for r in con.execute(
                f"SELECT canal, auteur, COUNT(*) AS n, MAX(quand) AS dernier "
                f"FROM demandes {where} GROUP BY canal, auteur ORDER BY n DESC, dernier DESC LIMIT 20",
                args,
            )
        ]
        questions = [
            {
                "question": r["exemple"] or r["question_norm"],
                "n": r["n"],
                "dernier": _court(r["dernier"]),
            }
            for r in con.execute(
                f"SELECT question_norm, COUNT(*) AS n, MAX(quand) AS dernier, "
                f"(SELECT d2.question FROM demandes d2 WHERE d2.question_norm = demandes.question_norm "
                f"ORDER BY d2.id DESC LIMIT 1) AS exemple "
                f"FROM demandes {where} GROUP BY question_norm ORDER BY n DESC, dernier DESC LIMIT 15",
                args,
            )
        ]
        fiches = [
            {"titre": r["titre"], "n": r["n"]}
            for r in con.execute(
                f"SELECT titre, COUNT(*) AS n FROM demandes {where} "
                f"{'AND' if where else 'WHERE'} issue = 'trouve' AND titre != '' "
                f"GROUP BY titre ORDER BY n DESC, titre LIMIT 15",
                args,
            )
        ]
        recentes = [
            {
                "quand": _court(r["quand"]),
                "canal": r["canal"],
                "auteur": r["auteur"],
                "question": r["question"],
                "issue": r["issue"],
                "titre": r["titre"],
            }
            for r in con.execute(
                f"SELECT quand, canal, auteur, question, issue, titre FROM demandes {where} "
                f"ORDER BY id DESC LIMIT 30",
                args,
            )
        ]
    finally:
        con.close()
    return {
        "total": total,
        "personnes": personnes,
        "distinctes": distinctes,
        "par_canal": par_canal,
        "par_issue": par_issue,
        "auteurs": auteurs,
        "questions": questions,
        "fiches": fiches,
        "recentes": recentes,
    }
