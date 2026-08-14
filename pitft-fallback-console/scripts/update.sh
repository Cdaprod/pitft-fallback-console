#!/usr/bin/env bash
set -euo pipefail

RUN_USER="${1:-$(id -un)}"
REPO_ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)

cd "$REPO_ROOT"

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  if git remote get-url origin >/dev/null 2>&1; then
    if [[ -n "$(git status --porcelain)" ]]; then
      echo "Refusing to update: the working tree has uncommitted changes." >&2
      echo "Commit or stash them, then rerun make update." >&2
      exit 1
    fi
    git pull --ff-only
  else
    echo "No origin remote configured; deploying the current checkout."
  fi
else
  echo "This extracted directory is not a Git repository; deploying current files."
  echo "Run 'git init' and add a remote when ready for pull-based updates."
fi

make venv
make test
sudo "$REPO_ROOT/scripts/install.sh" --repo "$REPO_ROOT" --user "$RUN_USER" --preserve-config
