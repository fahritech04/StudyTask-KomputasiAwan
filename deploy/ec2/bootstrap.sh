#!/bin/bash
# Provisioning backend Flask + frontend statis (nginx) dalam satu instance.
# Dipakai Tugas 14 (backend, frontend nginx) dan Tugas 15 (launch template).
# Halaman Apache2 (Tugas 14 nomor 1) memakai deploy/ec2/apache-index.sh di
# instance terpisah, karena Apache2 dan nginx tidak bisa sama-sama memakai port 80.

set -euo pipefail

REPO=https://github.com/fahritech04/StudyTask-KomputasiAwan.git

apt-get update -y
DEBIAN_FRONTEND=noninteractive apt-get install -y \
  python3 python3-venv python3-pip git nginx rsync curl

# --- 1. Backend Flask sebagai service systemd -------------------------------
mkdir -p /opt/studytask
chown -R ubuntu:ubuntu /opt/studytask

if [ ! -d /opt/studytask/.git ]; then
  sudo -u ubuntu git clone "$REPO" /opt/studytask
fi
cd /opt/studytask
sudo -u ubuntu python3 -m venv .venv
sudo -u ubuntu .venv/bin/pip install --upgrade pip
sudo -u ubuntu .venv/bin/pip install -r requirements.lock

# .env dibuat sekali dari contoh, lalu disesuaikan untuk server. Nilai di
# EnvironmentFile inilah yang menang atas default kode (Twelve-Factor: Config).
if [ ! -f /opt/studytask/.env ]; then
  install -o ubuntu -g ubuntu -m 600 /opt/studytask/.env.example /opt/studytask/.env
  sed -i 's/^APP_ENV=.*/APP_ENV=production/' /opt/studytask/.env
  sed -i 's/^HOST=.*/HOST=0.0.0.0/' /opt/studytask/.env
fi

install -m 644 /opt/studytask/deploy/systemd/studytask.service /etc/systemd/system/studytask.service
useradd --system --home /opt/studytask --shell /usr/sbin/nologin studytask 2>/dev/null || true
chown -R studytask:studytask /opt/studytask
systemctl daemon-reload
systemctl enable --now studytask

# --- 2. Nginx melayani frontend statis dan meneruskan /api ------------------
mkdir -p /var/www/studytask
rsync -a --delete /opt/studytask/frontend/ /var/www/studytask/
install -m 644 /opt/studytask/deploy/nginx/studytask.conf /etc/nginx/sites-available/studytask
ln -sf /etc/nginx/sites-available/studytask /etc/nginx/sites-enabled/studytask
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl enable --now nginx
systemctl restart nginx

echo "StudyTask provisioning selesai: $(date -Is)" | tee /var/log/studytask-bootstrap.log
