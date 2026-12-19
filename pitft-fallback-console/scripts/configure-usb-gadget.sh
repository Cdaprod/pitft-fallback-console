#!/usr/bin/env bash
# Usage: sudo ./scripts/configure-usb-gadget.sh
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "configure-usb-gadget.sh must run as root" >&2; exit 1; }
if [[ -f /boot/firmware/config.txt ]]; then BOOT_CONFIG=/boot/firmware/config.txt; BOOT_CMDLINE=/boot/firmware/cmdline.txt
elif [[ -f /boot/config.txt ]]; then BOOT_CONFIG=/boot/config.txt; BOOT_CMDLINE=/boot/cmdline.txt
else echo "Unable to find Raspberry Pi boot configuration" >&2; exit 1; fi
[[ -f $BOOT_CMDLINE ]] || { echo "Unable to find $BOOT_CMDLINE" >&2; exit 1; }
[[ -f ${BOOT_CONFIG}.pitft-console.bak ]] || cp -a "$BOOT_CONFIG" "${BOOT_CONFIG}.pitft-console.bak"
[[ -f ${BOOT_CMDLINE}.pitft-console.bak ]] || cp -a "$BOOT_CMDLINE" "${BOOT_CMDLINE}.pitft-console.bak"
grep -Eq '^dtoverlay=dwc2([,[:space:]]|$)' "$BOOT_CONFIG" || printf '\n# PiTFT USB Ethernet gadget\ndtoverlay=dwc2,dr_mode=peripheral\n' >> "$BOOT_CONFIG"
grep -q 'modules-load=[^ ]*g_ether' "$BOOT_CMDLINE" || sed -i '1 s/$/ modules-load=dwc2,g_ether/' "$BOOT_CMDLINE"
install -d -m 0755 /etc/modprobe.d
cat > /etc/modprobe.d/pitft-usb-gadget.conf <<'EOF'
options g_ether dev_addr=02:50:49:54:46:54 host_addr=02:50:49:54:46:55
EOF
PROFILE=pitft-usb-gadget
if nmcli -g NAME connection show | grep -Fxq "$PROFILE"; then
 nmcli connection modify "$PROFILE" connection.interface-name usb0 connection.autoconnect yes ipv4.method shared ipv4.addresses 10.55.0.1/24 ipv6.method disabled
else
 nmcli connection add type ethernet ifname usb0 con-name "$PROFILE" connection.autoconnect yes ipv4.method shared ipv4.addresses 10.55.0.1/24 ipv6.method disabled
fi
if [[ -d /sys/class/net/usb0 ]]; then nmcli connection up "$PROFILE" >/dev/null || true; echo "USB Ethernet gadget is active at 10.55.0.1."
else echo "USB Ethernet gadget configured; reboot once to create usb0."; fi
