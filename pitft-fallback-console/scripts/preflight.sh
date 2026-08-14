#!/usr/bin/env bash
# Usage: ./scripts/preflight.sh pi
set -euo pipefail

RUN_USER="${1:-$(id -un)}"
FAILURES=0

pass() { printf '[OK]   %s\n' "$1"; }
fail() { printf '[FAIL] %s\n' "$1" >&2; FAILURES=$((FAILURES + 1)); }
warn() { printf '[WARN] %s\n' "$1"; }

[[ "$(uname -s)" == "Linux" ]] && pass "Linux host" || fail "Linux is required"
command -v sudo >/dev/null 2>&1 && pass "sudo available" || fail "sudo is required"
command -v apt-get >/dev/null 2>&1 && pass "apt-get available" || fail "Debian/Raspberry Pi OS apt-get is required"
command -v systemctl >/dev/null 2>&1 && pass "systemd available" || fail "systemd is required"

if id "$RUN_USER" >/dev/null 2>&1; then
  pass "service user exists: $RUN_USER"
else
  fail "service user does not exist: $RUN_USER"
fi

if [[ "$RUN_USER" == "root" ]]; then
  fail "RUN_USER must be the normal Pi account, not root"
fi

if [[ -r /proc/device-tree/model ]]; then
  MODEL=$(tr -d '\0' < /proc/device-tree/model)
  [[ "$MODEL" == *"Raspberry Pi"* ]] && pass "$MODEL" || warn "Unrecognized board: $MODEL"
else
  warn "Raspberry Pi model could not be detected"
fi

if [[ $FAILURES -gt 0 ]]; then
  echo "Preflight failed with $FAILURES blocking issue(s)." >&2
  exit 1
fi

echo "Preflight complete."
