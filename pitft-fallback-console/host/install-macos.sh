#!/usr/bin/env bash
# Usage: ./host/install-macos.sh
set -euo pipefail
[[ $(uname -s) == Darwin ]] || { echo "This installer is for macOS." >&2; exit 1; }
PYTHON=$(command -v python3 || true); [[ -n $PYTHON ]] || { echo "python3 is required." >&2; exit 1; }
SOURCE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
DIR="$HOME/Library/Application Support/PiTFTHostAgent"; PLIST="$HOME/Library/LaunchAgents/com.cdaprod.pitft-host-agent.plist"
mkdir -p "$DIR" "$(dirname "$PLIST")" "$HOME/Library/Logs"; install -m 0755 "$SOURCE/pitft_host_agent.py" "$DIR/agent.py"
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict><key>Label</key><string>com.cdaprod.pitft-host-agent</string><key>ProgramArguments</key><array><string>$PYTHON</string><string>$DIR/agent.py</string></array><key>RunAtLoad</key><true/><key>KeepAlive</key><true/></dict></plist>
EOF
launchctl bootout "gui/$(id -u)/com.cdaprod.pitft-host-agent" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
