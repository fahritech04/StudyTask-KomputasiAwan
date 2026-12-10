#!/bin/bash
# Tugas 14 (backend) dan Tugas 15 (launch template) memakai skrip ini.
# Dijalankan sebagai root lewat EC2 user data atau manual setelah SSH.

set -euo pipefail

apt-get update -y
DEBIAN_FRONTEND=noninteractive apt-get install -y \
  python3 python3-venv python3-pip git nginx apache2 curl

# --- 1. Backend Flask sebagai service systemd -------------------------------
mkdir -p /opt/studytask
chown -R ubuntu:ubuntu /opt/studytask

if [ ! -d /opt/studytask/.git ]; then
  sudo -u ubuntu git clone https://github.com/<akun>/studytask.git /opt/studytask
fi
cd /opt/studytask
sudo -u ubuntu python3 -m venv .venv
sudo -u ubuntu .venv/bin/pip install --upgrade pip
sudo -u ubuntu .venv/bin/pip install -r requirements.txt

if [ ! -f /opt/studytask/.env ]; then
  install -o ubuntu -g ubuntu -m 600 /opt/studytask/.env.example /opt/studytask/.env
  sed -i 's/^APP_ENV=.*/APP_ENV=production/' /opt/studytask/.env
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

# --- 3. Apache2 untuk halaman identitas kelompok (Tugas 14 nomor 1) ---------
cat > /var/www/html/index.html <<'HTML'
<!doctype html>
<html lang="id">
<head><meta charset="utf-8"><title>Ayayo Team - Apache2</title></head>
<body style="font-family:Segoe UI,sans-serif;margin:48px">
  <h1>Apache2 di EC2 - Ayayo Team</h1>
  <p>Kelas IF-49-EXT01, Komputasi Awan dan Terdistribusi.</p>
  <ul>
    <li>Gede Astu Nugraha - 103012580026</li>
    <li>Rafa Suryaputra - 103012580048</li>
    <li>Firdaus Akbar Amrullah - 103012580011</li>
    <li>Muhammad Raihan Fahrifi - 103012580017</li>
  </ul>
  <p>Hostname: <strong>HOSTNAME_PLACEHOLDER</strong></p>
</body>
</html>
HTML
sed -i "s/HOSTNAME_PLACEHOLDER/$(hostname -f)/" /var/www/html/index.html
systemctl enable --now apache2

echo "StudyTask provisioning selesai: $(date -Is)" | tee /var/log/studytask-bootstrap.log
