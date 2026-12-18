<!-- cdaprod:branding:start -->
<p align="center">
  <img src="https://raw.githubusercontent.com/Cdaprod/Cdaprod/main/assets/branding/logo.svg#gh-light-mode-only" alt="Cdaprod/" width="80%">
  <img src="https://raw.githubusercontent.com/Cdaprod/Cdaprod/main/assets/branding/logo-dark.svg#gh-dark-mode-only" alt="Cdaprod/" width="80%">
</p>
<!-- cdaprod:branding:end -->

Created the complete version-controlled project package:

[Download pitft\-fallback\-console\-0.1.0.zip](sandbox:/workspace/scratch/0a2e3f4db424/pitft-fallback-console/dist/pitft-fallback-console-0.1.0.zip?_chatgptios_conversationID=6a7e5680-5d40-83ea-bb47-fe2e29f53b66&_chatgptios_messageID=e9962b52-907b-5c6c-ac6d-c6ca576090a7)

Included:

- Root `Makefile`
- PiTFT display/UI application
- QR-code fallback AP page
- NetworkManager recovery agent
- Progress-state rendering
- Debounced button controls
- Clean shutdown command handling
- Two systemd services
- Automatic SSH/NetworkManager setup
- Random AP-password generation
- Configuration outside Git
- Install/update/uninstall scripts
- Unit tests and diagnostics
- Git workflow documentation
- MIT license

On the Pi:

```bash
unzip pitft-fallback-console-0.1.0.zip
cd pitft-fallback-console
make install RUN_USER=cdaprod
```

The installer automatically disables the old `pitft-stats.service` to prevent SPI conflicts.

Then establish version control:

```bash
git init
git add .
git commit -m “feat: initial PiTFT fallback console”
git branch -M main
```

Useful commands:

```bash
make status
make logs
make diagnose
make test
make deploy RUN_USER=cdaprod
make update RUN_USER=cdaprod
```

The ZIP passed eight unit tests, Python and shell syntax validation, systemd unit parsing, and archive integrity verification.

SHA-256:

```text
4c6ca39c3921ea0dbd637c89fdc84e7cd1ba0bedf5958cfaa287d6fb25884c62
```