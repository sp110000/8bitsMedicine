#!/usr/bin/env bash
# Recrea en local las ramas consolidadas en Main a partir de sus SHA.
# Uso: tools/restaurar_ramas.sh            (todas, como restaurada/<rama>)
#      tools/restaurar_ramas.sh <rama>     (solo una)
# No toca el remoto. Requiere un clon completo (sin --depth).
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
hechas=0
while IFS=$'\t' read -r sha rama; do
  case "$sha" in ''|\#*) continue;; esac
  [ $# -gt 0 ] && [ "$1" != "$rama" ] && continue
  git cat-file -e "$sha^{commit}"
  git branch --no-track "restaurada/$rama" "$sha"
  hechas=$((hechas + 1))
done < docs/respaldo/RAMAS_2026-12-24.tsv
[ "$hechas" -gt 0 ] || { echo "Rama no encontrada en el respaldo" >&2; exit 1; }
echo "Ramas restauradas: $hechas"
