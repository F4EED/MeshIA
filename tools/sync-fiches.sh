#!/bin/bash
# Recupere les fiches quotidiennes depuis GitHub, puis reindexe.
# Les autres fiches (saisies au portail) ne sont pas touchees.
set -euo pipefail
ROOT="${MESHIA_ROOT:-/opt/meshia}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
git clone -q --depth 1 https://github.com/F4EED/MeshIA.git "$TMP/depot"
for f in "$TMP"/depot/fiches/vigi*.md "$TMP"/depot/fiches/crise-*.md; do
  cp "$f" "$ROOT/fiches/"
done
mkdir -p "$ROOT/fiches/fr-alert"
rm -f "$ROOT"/fiches/fr-alert/fr-alert-*.md
if compgen -G "$TMP/depot/fiches/fr-alert/*.md" >/dev/null; then
  cp "$TMP"/depot/fiches/fr-alert/*.md "$ROOT/fiches/fr-alert/"
fi
MESHIA_DB="$ROOT/meshia.db" "$ROOT/.venv/bin/python" "$ROOT/ingest.py" "$ROOT/fiches"
