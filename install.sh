#!/usr/bin/env bash
# Usage: ./install.sh
set -euo pipefail

REPO_ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
exec "$REPO_ROOT/pitft-fallback-console/install.sh"
