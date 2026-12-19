#!/usr/bin/env bash
set -euo pipefail

if [[ ! -f /etc/os-release ]]; then
  echo "Unsupported system: /etc/os-release is missing" >&2
  exit 1
fi

echo "Installing Raspberry Pi OS dependencies..."
sudo apt-get update
sudo apt-get install -y \
  make git unzip ca-certificates raspi-config \
  locales \
  python3 python3-pip python3-venv python3-pil python3-numpy \
  fonts-dejavu-core network-manager dnsmasq-base openssh-server iw iproute2 iputils-ping zip openssl

sudo raspi-config nonint do_spi 0
sudo systemctl enable --now NetworkManager.service ssh.service

if ! locale -a 2>/dev/null | grep -qi '^en_US\.utf8$'; then
  echo "Generating en_US.UTF-8 locale..."
  sudo localedef -i en_US -f UTF-8 en_US.UTF-8
fi
sudo update-locale LANG=en_US.UTF-8

echo "Bootstrap complete. Locale and SPI changes may require a new login or reboot."
