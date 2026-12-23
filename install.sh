#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[[ "$(uname -m)" == aarch64 ]] || { echo "Use Raspberry Pi OS Lite 64-bit"; exit 1; }
sudo apt-get update
sudo apt-get install -y python3-venv libportaudio2 libopenblas0 alsa-utils
if ! id theater >/dev/null 2>&1; then
    sudo useradd --system --home-dir /var/lib/theater --shell /usr/sbin/nologin theater
fi
sudo install -d /opt/theater-4dx /etc/theater
sudo install -m 644 room.py main.py actuator.py audio_engine.py classifier.py requirements.txt /opt/theater-4dx/
if ! sudo test -e /etc/theater/config.yaml; then
    sudo install -m 644 config.yaml /etc/theater/config.yaml
fi
sudo python3 -m venv /opt/theater-4dx/.venv
sudo /opt/theater-4dx/.venv/bin/pip install -r /opt/theater-4dx/requirements.txt
sudo install -d /opt/theater-4dx/models
sudo install -m 644 models/yamnet.tflite models/yamnet_class_map.csv /opt/theater-4dx/models/
sudo install -m 644 theater-4dx.service /etc/systemd/system/
sudo systemctl daemon-reload
echo "Installed. See README.md for configuration and startup."
