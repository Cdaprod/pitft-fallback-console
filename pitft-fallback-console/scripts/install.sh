#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT=""
RUN_USER=""
RESET_CONFIG=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo)
      REPO_ROOT="$2"
      shift 2
      ;;
    --user)
      RUN_USER="$2"
      shift 2
      ;;
    --preserve-config)
      # Retained for Makefile/backward compatibility. Existing config is
      # preserved by default.
      shift
      ;;
    --reset-config)
      RESET_CONFIG=true
      shift
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

if [[ $EUID -ne 0 ]]; then
  echo "install.sh must run as root" >&2
  exit 1
fi
if [[ -z "$REPO_ROOT" || -z "$RUN_USER" ]]; then
  echo "Usage: install.sh --repo PATH --user USER [--reset-config]" >&2
  exit 2
fi
if [[ ! -x "$REPO_ROOT/.venv/bin/python" ]]; then
  echo "Virtual environment missing; run make venv first" >&2
  exit 1
fi
if ! id "$RUN_USER" >/dev/null 2>&1; then
  echo "User does not exist: $RUN_USER" >&2
  exit 1
fi

groupadd --system --force pitft-console
usermod -aG spi,gpio,pitft-console "$RUN_USER"

install -d -m 0750 -o root -g pitft-console /etc/pitft-console
CONFIG_PATH=/etc/pitft-console/pitft-console.env

if [[ ! -f "$CONFIG_PATH" || "$RESET_CONFIG" == true ]]; then
  HOST_LABEL=$(hostname | tr '[:lower:]' '[:upper:]' | tr -cd 'A-Z0-9-')
  AP_PASSWORD=$(openssl rand -hex 8)
  sed \
    -e "s/^AP_SSID=.*/AP_SSID=${HOST_LABEL}/" \
    -e "s/^AP_PASSWORD=.*/AP_PASSWORD=${AP_PASSWORD}/" \
    "$REPO_ROOT/config/pitft-console.env.example" > "$CONFIG_PATH"
  chown root:pitft-console "$CONFIG_PATH"
  chmod 0640 "$CONFIG_PATH"
  echo "Generated fallback AP credentials in $CONFIG_PATH"
else
  echo "Preserving existing $CONFIG_PATH"
fi

"$REPO_ROOT/scripts/configure-usb-gadget.sh"

render_unit() {
  local source="$1"
  local destination="$2"
  sed \
    -e "s|@REPO_ROOT@|$REPO_ROOT|g" \
    -e "s|@RUN_USER@|$RUN_USER|g" \
    "$source" > "$destination"
  chmod 0644 "$destination"
}

render_unit "$REPO_ROOT/systemd/pitft-network.service.in" /etc/systemd/system/pitft-network.service
render_unit "$REPO_ROOT/systemd/pitft-display.service.in" /etc/systemd/system/pitft-display.service

# Migrate from the one-file stats service created during initial display testing.
# Leaving it running would make two processes compete for SPI/GPIO.
systemctl disable --now pitft-stats.service 2>/dev/null || true

systemctl daemon-reload
systemctl enable pitft-network.service pitft-display.service
systemctl restart pitft-network.service
systemctl restart pitft-display.service

echo
echo "PiTFT fallback console installed."
echo "Run: make status"
echo "Logs: make logs"
echo "Config: $CONFIG_PATH"
if [[ ! -d /sys/class/net/usb0 ]]; then
  echo "USB gadget: reboot once, then SSH to 10.55.0.1 over the USB data port"
fi
