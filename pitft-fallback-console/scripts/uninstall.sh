#!/usr/bin/env bash
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "uninstall.sh must run as root" >&2
  exit 1
fi

systemctl disable --now pitft-display.service pitft-network.service 2>/dev/null || true
rm -f /etc/systemd/system/pitft-display.service /etc/systemd/system/pitft-network.service
systemctl daemon-reload

echo "Services and unit files removed."
echo "Configuration remains at /etc/pitft-console for recovery."
echo "Remove it manually only if you no longer need the generated AP credentials."
