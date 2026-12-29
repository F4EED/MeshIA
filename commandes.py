#!/usr/bin/env python3
"""File de commandes radio : le portail dépose, meshia.py exécute (fichier hors git)."""
from __future__ import annotations

import os
import sqlite3
import stat
import time
from datetime import datetime
from pathlib import Path

DB = Path(os.environ.get("MESHIA_COMMANDES", "/opt/meshia/commandes.db"))
TYPES = ("mp", "advert_local", "advert_flood")


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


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
        """CREATE TABLE IF NOT EXISTS commandes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,
            pubkey TEXT,
            texte TEXT,
            statut TEXT NOT NULL,
            detail TEXT,
            cree TEXT NOT NULL,
            fini TEXT
        )"""
    )
    con.commit()
    _chmod(DB)
    for extra in (str(DB) + "-wal", str(DB) + "-shm"):
        if os.path.isfile(extra):
            _chmod(Path(extra))
    return con


def deposer(typ, pubkey="", texte=""):
    if typ not in TYPES:
        raise ValueError("Commande inconnue.")
    con = _con()
    try:
        cur = con.execute(
            "INSERT INTO commandes (type, pubkey, texte, statut, detail, cree) VALUES (?,?,?,?,?,?)",
            (typ, pubkey or "", texte or "", "attente", "", _now()),
        )
        con.commit()
        return int(cur.lastrowid)
    finally:
        con.close()


def reprendre_en_cours():
    con = _con()
    try:
        con.execute("UPDATE commandes SET statut='attente' WHERE statut='en_cours'")
        con.commit()
    finally:
        con.close()


def prendre():
    con = _con()
    try:
        row = con.execute(
            "SELECT id, type, pubkey, texte FROM commandes WHERE statut='attente' ORDER BY id LIMIT 1"
        ).fetchone()
        if row is None:
            return None
        con.execute(
            "UPDATE commandes SET statut='en_cours' WHERE id=? AND statut='attente'",
            (row["id"],),
        )
        if con.total_changes == 0:
            return None
        con.commit()
        return dict(row)
    finally:
        con.close()


def terminer(cid, ok, detail=""):
    con = _con()
    try:
        con.execute(
            "UPDATE commandes SET statut=?, detail=?, fini=? WHERE id=?",
            ("ok" if ok else "erreur", detail or "", _now(), int(cid)),
        )
        con.commit()
    finally:
        con.close()


def lire(cid):
    con = _con()
    try:
        row = con.execute(
            "SELECT id, type, pubkey, texte, statut, detail, cree, fini FROM commandes WHERE id=?",
            (int(cid),),
        ).fetchone()
        return dict(row) if row else None
    finally:
        con.close()


def attendre(cid, timeout=20.0):
    fin = time.monotonic() + max(1.0, float(timeout))
    while time.monotonic() < fin:
        row = lire(cid)
        if row and row["statut"] in ("ok", "erreur"):
            return row
        time.sleep(0.4)
    return lire(cid)


def recentes(limite=8):
    con = _con()
    try:
        rows = con.execute(
            "SELECT id, type, pubkey, texte, statut, detail, cree, fini "
            "FROM commandes ORDER BY id DESC LIMIT ?",
            (max(1, int(limite)),),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        con.close()
