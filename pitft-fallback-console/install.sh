#!/usr/bin/env bash
# Usage: RUN_USER=pi ./install.sh
set -euo pipefail

REPO_ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)

if [[ $EUID -eq 0 ]]; then
  RUN_USER="${RUN_USER:-${SUDO_USER:-}}"
else
  RUN_USER="${RUN_USER:-$(id -un)}"
fi

if [[ -z "$RUN_USER" || "$RUN_USER" == "root" ]]; then
  echo "Unable to determine the normal service user." >&2
  echo "Run as that user, or use: RUN_USER=cdaprod ./install.sh" >&2
  exit 1
fi

if ! command -v make >/dev/null 2>&1; then
  if ! command -v sudo >/dev/null 2>&1 || ! command -v apt-get >/dev/null 2>&1; then
    echo "This installer requires Raspberry Pi OS with sudo and apt-get." >&2
    exit 1
  fi
  echo "GNU Make is missing; installing the bootstrap command..."
  sudo apt-get update
  sudo apt-get install -y make
fi

exec make -C "$REPO_ROOT" install RUN_USER="$RUN_USER"
