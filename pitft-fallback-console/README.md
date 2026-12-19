# PiTFT Fallback Console

A boot-managed system console for the Adafruit Mini PiTFT 1.14-inch 240x135
display on a Raspberry Pi Zero W. It shows system/network status and creates a
QR-code recovery access point when no saved Wi-Fi network is available, giving
you a deterministic SSH path while away from home.

## What it does

- Displays IP, CPU load, memory, disk, and temperature.
- Starts the PiTFT before the network agent and shows an animated boot sequence.
- Uses GPIO23/GPIO24 with active-low debounce.
- Runs a three-color waveform screensaver after inactivity.
- Provides direct USB Ethernet SSH at `10.55.0.1` and host-link diagnostics.
- Automatically tries saved NetworkManager Wi-Fi profiles at boot.
- Starts a WPA2 fallback AP after a configurable timeout.
- Shows an iPhone-compatible Wi-Fi QR code and connection progress.
- Uses the fixed AP address `10.42.0.1` for SSH recovery.
- Detects when a client joins and changes the screen to `SSH READY`.
- Runs the display and network controller as separate systemd services.
- Generates AP credentials locally; secrets are never committed.

## Hardware assumptions

- Raspberry Pi Zero W running Raspberry Pi OS Trixie/Bookworm or newer.
- Adafruit Mini PiTFT 1.14-inch 240x135 ST7789.
- Display: CE0, GPIO25 D/C, GPIO22 backlight.
- Buttons: GPIO23 and GPIO24, hardware pull-ups, LOW when pressed.
- SPI device: `/dev/spidev0.0`.

## Repository layout

```text
pitft-fallback-console/
├── Makefile
├── README.md
├── install.sh
├── pyproject.toml
├── config/
│   └── pitft-console.env.example
├── docs/
│   └── PRECONDITIONS.md
├── scripts/
│   ├── bootstrap.sh
│   ├── install.sh
│   ├── uninstall.sh
│   └── update.sh
├── src/pitft_console/
│   ├── buttons.py
│   ├── config.py
│   ├── diagnostics.py
│   ├── display.py
│   ├── metrics.py
│   ├── network.py
│   └── state.py
├── systemd/
│   ├── pitft-display.service.in
│   └── pitft-network.service.in
└── tests/
```

## Install on the Pi

No commands from the original manual Adafruit setup are required. Installation
creates its own virtual environment and provisions Python, SPI, SSH,
NetworkManager, groups, services, and boot enablement idempotently.

### Fresh Raspberry Pi OS or Make unavailable

The repository-root installer can bootstrap GNU Make before delegating to the
same Make workflow:

```bash
git clone https://github.com/Cdaprod/pitft-fallback-console.git
cd pitft-fallback-console
./install.sh
```

### Make already available

Do not run `make` itself with `sudo`; individual installation steps request
privilege where required.

```bash
git clone https://github.com/Cdaprod/pitft-fallback-console.git
cd pitft-fallback-console
make install RUN_USER=cdaprod
```

The installer:

1. Enables SPI and installs Raspberry Pi OS dependencies.
   It also generates and selects `en_US.UTF-8`, preventing SSH/Perl locale
   warnings on minimal Raspberry Pi OS images.
2. Creates `.venv` with access to apt-installed Pillow/NumPy.
3. Installs the project in editable mode.
4. Generates a random 16-character fallback AP password.
5. Enables SSH, NetworkManager, and both project services.

If the earlier tutorial service `pitft-stats.service` exists, installation
disables it so two applications cannot compete for the display's SPI/GPIO pins.

If SPI was disabled before installation, reboot once:

```bash
sudo reboot
```

The unavoidable base-image contract is limited to a bootable Raspberry Pi OS,
`sudo`/`apt-get`/systemd, temporary Internet access for the initial install,
and an extracted or cloned project directory. See
[`docs/PRECONDITIONS.md`](docs/PRECONDITIONS.md) for the complete boundary.

## Button controls

| Gesture | Action |
| --- | --- |
| GPIO23 / upper | Cycle System, Network, and USB Host pages |
| GPIO24 tap while online | Show the current SSH address |
| GPIO24 tap while disconnected | Start the fallback AP immediately |
| GPIO24 tap while AP active | Toggle QR and readable credentials |
| GPIO24 hold while AP active | Stop the AP and retry saved Wi-Fi |
| GPIO24 hold otherwise | Start the waveform screensaver |
| Either button while idle/off | Wake only |
| Hold both for 3 seconds | Request a clean system shutdown |

The Network page opens automatically when fallback AP mode starts.

## USB direct management

Run `make usb-gadget`, reboot, and connect the Zero W **USB** data port. SSH to
`cdaprod@10.55.0.1`. See [`docs/USB_GADGET.md`](docs/USB_GADGET.md).

## Away-from-home recovery

When saved Wi-Fi cannot be reached:

1. The screen shows scanning/connection progress.
2. After `FALLBACK_TIMEOUT`, the Pi becomes the displayed AP.
3. Scan the QR code using the iPhone Camera app.
4. Join the network.
5. SSH to the fixed address:

```bash
ssh cdaprod@10.42.0.1
```

The fallback AP is a local management link. With only the Zero W's internal
Wi-Fi radio it should not be treated as simultaneous upstream Internet access.

## Configuration

Runtime configuration and generated credentials live outside Git:

```text
/etc/pitft-console/pitft-console.env
```

Edit it, then restart:

```bash
sudo nano /etc/pitft-console/pitft-console.env
make restart
```

Important values:

```dotenv
AP_SSID=CDA-RPI-ZW2
AP_ADDRESS=10.42.0.1/24
AUTO_FALLBACK=true
FALLBACK_TIMEOUT=30
DISPLAY_BAUDRATE=24000000
```

`make deploy` and `make update` preserve this file and the generated password.

## Development workflow

Initialize the extracted source as a Git repository:

```bash
git init
git add .
git commit -m "feat: initial PiTFT fallback console"
git branch -M main
```

Add your GitHub remote after creating the repository:

```bash
git remote add origin git@github.com:Cdaprod/pitft-fallback-console.git
git push -u origin main
```

Normal edit/test/deploy loop:

```bash
make test
make lint
make deploy RUN_USER=cdaprod
make logs
```

Pull and deploy an upstream Git update:

```bash
make update RUN_USER=cdaprod
```

`make update` refuses to pull over uncommitted changes and uses
`git pull --ff-only`.

## Operations

```bash
make status
make logs
make restart
make diagnose
make stop
make start
```

State and commands are exchanged through:

```text
/run/pitft-console/state.json
/run/pitft-console/command.json
```

The directory is accessible only to root and members of `pitft-console`.

## Uninstall

```bash
make uninstall
```

The uninstaller deliberately preserves `/etc/pitft-console` so generated
credentials remain recoverable. Remove that directory manually only when you
intend to destroy the configuration.

## Security model

- NetworkManager control and poweroff run only in `pitft-network.service` as root.
- The display runs as `cdaprod` with `spi`, `gpio`, and `pitft-console` groups.
- The QR contains only WPA2 AP credentials, never SSH credentials.
- AP credentials are generated during installation and excluded from Git.
- SSH authentication still requires your Pi password or authorized key.

## License

MIT
