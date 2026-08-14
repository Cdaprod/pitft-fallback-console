# USB Host Diagnostics and Direct SSH

Run `make usb-gadget`, reboot, and connect a data cable to the Pi Zero **USB** port. The Pi is reachable at `10.55.0.1` independently of Wi-Fi:

```bash
ping 10.55.0.1
ssh cdaprod@10.55.0.1
```

The USB Host display page reports link state, Pi/host addresses, latency, and traffic. Install optional macOS host-private diagnostics with `./host/install-macos.sh`.
