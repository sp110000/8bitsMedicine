#!/usr/bin/env bash
# Termina la consolidación con la cuenta del propietario: Main como rama predeterminada y borrado de las ramas integradas.
# Requiere gh con sesión iniciada (gh auth login). Es seguro repetirlo.
#   tools/cerrar_ramas.sh            comprueba y muestra lo que haría
#   tools/cerrar_ramas.sh --borrar   lo ejecuta
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
git fetch -q origin Main
listas=()
while IFS=$'\t' read -r sha rama; do
  case "$sha" in ''|\#*) continue;; esac
  actual=$(git ls-remote origin "refs/heads/$rama" | cut -f1)
  [ -z "$actual" ] && { echo "ya no existe  $rama"; continue; }
  if [ "$actual" != "$sha" ]; then echo "CAMBIÓ        $rama: recibió commits nuevos; intégrala en Main antes"; continue; fi
  git merge-base --is-ancestor "$sha" origin/Main || { echo "NO INTEGRADA  $rama"; continue; }
  echo "integrada     $rama"; listas+=("$sha $rama")
done < docs/respaldo/RAMAS_2026-12-24.tsv
[ "${1:-}" = "--borrar" ] || { echo "Comprobación terminada. Repite con --borrar para ejecutarlo."; exit 0; }
gh api -X PATCH "repos/$REPO" -f default_branch=Main --jq '"predeterminada: " + .default_branch'
for x in ${listas[@]+"${listas[@]}"}; do
  # la condición de SHA impide borrar una rama que cambie entre la comprobación y el borrado
  git push origin --force-with-lease="refs/heads/${x#* }:${x%% *}" ":refs/heads/${x#* }"
done
git ls-remote --heads origin
