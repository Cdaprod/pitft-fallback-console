#!/usr/bin/env bash
set -euo pipefail

if [[ ! -f /etc/os-release ]]; then
  echo "Unsupported system: /etc/os-release is missing" >&2
  exit 1
fi

echo "Installing Raspberry Pi OS dependencies..."
sudo apt-get update
sudo apt-get install -y \
  python3 python3-pip python3-venv python3-pil python3-numpy \
  fonts-dejavu-core network-manager openssh-server iw iproute2 zip openssl

sudo raspi-config nonint do_spi 0
sudo systemctl enable --now NetworkManager.service ssh.service

echo "Bootstrap complete. SPI changes may require a reboot on first installation."
