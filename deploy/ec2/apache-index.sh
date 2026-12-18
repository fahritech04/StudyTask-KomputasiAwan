#!/bin/bash
# Halaman identitas kelompok di Apache2 (Tugas 14 nomor 1).
# Dipakai pada instance khusus Apache2; jangan dijalankan di instance yang
# juga memasang nginx pada port 80.

set -euo pipefail

DEBIAN_FRONTEND=noninteractive apt-get update -y
DEBIAN_FRONTEND=noninteractive apt-get install -y apache2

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
curl -sI http://localhost | head -1
