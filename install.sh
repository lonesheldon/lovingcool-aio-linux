#!/bin/sh
# Installs the display feeder as a systemd service (run as your normal user; it uses sudo).
set -e
D="$(cd "$(dirname "$0")" && pwd)"
sudo install -m 755 -D "$D/aio_live.py" /usr/local/lib/aio-display/aio_live.py
sudo install -m 644 "$D/aio-display.service" /etc/systemd/system/aio-display.service
sudo systemctl daemon-reload
sudo systemctl enable --now aio-display.service
systemctl is-active aio-display
