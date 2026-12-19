# Installation Preconditions

The project intentionally automates every mutable software prerequisite after
the repository has been extracted. Earlier manual `pip`, `systemctl`, SPI, SSH,
or group commands are not required.

## Base-image contract

The only assumptions that cannot be provisioned from inside a Makefile are:

1. Raspberry Pi OS or another compatible Debian system is already bootable.
2. The normal user can run `sudo` and the system provides `apt-get`/systemd.
3. The Pi has temporary Internet access during initial `apt` and PyPI installs.
4. The archive has already been extracted or the source was cloned.

If GNU Make is missing, run the repository-root installer instead of Make:

```bash
./install.sh
```

It installs Make first and then delegates to the same `make install` workflow.

## Provisioned by `make install`

- GNU Make, Git, unzip, CA certificates, raspi-config
- `en_US.UTF-8` locale generation and system default selection
- Python 3, pip, venv, Pillow, NumPy
- Adafruit RGB Display, Blinka and transitive Python dependencies
- QR-code Python support
- NetworkManager, `nmcli`, `iw`, and `iproute2`
- OpenSSH server
- SPI enablement
- `spi`, `gpio`, and project runtime group membership
- Generated WPA2 fallback-AP credentials
- NetworkManager fallback profile
- Both systemd services and boot enablement
- USB Ethernet gadget boot configuration and NetworkManager profile
- Migration away from the older `pitft-stats.service`

All operations are idempotent. Re-running installation updates code/dependencies
and unit files while preserving `/etc/pitft-console/pitft-console.env`.

## Reboot boundary

If `/dev/spidev0.0` did not exist before installation, enabling SPI changes boot
configuration. Installation completes, but the display service may remain
inactive until one reboot:

```bash
sudo reboot
```

After reboot:

```bash
make diagnose
make status
```
