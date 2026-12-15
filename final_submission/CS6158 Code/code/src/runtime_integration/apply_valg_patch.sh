#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VALG_ROOT="${1:-}"

if [[ -z "${VALG_ROOT}" || ! -d "${VALG_ROOT}/.git" ]]; then
  echo "Usage: bash apply_valg_patch.sh /absolute/path/to/Valg"
  exit 2
fi

for PATCH in \
  "${SCRIPT_DIR}/valg_patch/selective-location-policy.patch" \
  "${SCRIPT_DIR}/valg_patch/configurable-trace-heap.patch"; do
  if git -C "${VALG_ROOT}" apply --check "${PATCH}"; then
    git -C "${VALG_ROOT}" apply "${PATCH}"
    echo "[OK] Applied $(basename "${PATCH}")."
  elif git -C "${VALG_ROOT}" apply --reverse --check "${PATCH}"; then
    echo "[OK] $(basename "${PATCH}") was already applied; no files changed."
  else
    echo "[ERROR] $(basename "${PATCH}") does not apply cleanly."
    exit 1
  fi
done

echo "Valg revision used during development: $(git -C "${VALG_ROOT}" rev-parse HEAD)"
