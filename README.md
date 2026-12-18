# StudyTask

Ruang kerja kelas untuk mengelola mahasiswa, mata kuliah, tugas, dan progres. Backend Flask menyajikan REST API dan frontend HTML/CSS/JavaScript memakai endpoint yang sama. Tidak ada basis data: semua data berada di memori sebagai list of dict dan kembali ke data awal saat server dimuat ulang.

Ruang lingkup repositori ini adalah tugas 9 sampai 15: satu aplikasi yang sama dipakai untuk sketsa, wireframe, kode GitHub, deploy frontend ke Vercel, deploy frontend/backend ke EC2, dan contoh application load balancer. Autentikasi memakai token bearer di memori; tidak ada basis data dan tidak ada sesi yang bertahan setelah server dimuat ulang.

## Kelompok Ayayo Team
| No | Nama | NIM |
| --- | --- | --- |
| 1 | Rafa Suryaputra | 103012580048 |
| 2 | Firdaus Akbar Amrullah | 103012580011 |
| 3 | Gede Astu Nugraha | 103012580026 |
| 4 | Muhammad Raihan Fahrifi | 103012580017 |


## Prasyarat

- Python 3.9 atau lebih baru (diuji pada Python 3.14.7 dan Flask 3.1.3)
- `pip` (biasanya ikut Python)
- Git, untuk tugas 11
- Tanpa database, tanpa Node.js, tanpa layanan cloud untuk menjalankan secara lokal

## Dependensi

Tiga berkas memisahkan dependensi langsung, versi terkunci, dan alat bantu:

| Berkas | Isi | Dipakai untuk |
| --- | --- | --- |
| `requirements.txt` | `Flask==3.1.3`, satu-satunya dependensi langsung | deklarasi; versi dinaikkan di sini |
| `requirements.lock` | Flask + Jinja2, MarkupSafe, Werkzeug, blinker, click, itsdangerous (semua terkunci) | `pip install -r requirements.lock` di mesin baru, pengembangan maupun server |
| `requirements-tools.txt` | `-r requirements.lock` + `websocket-client==1.9.2` | hanya `tools/capture.py` (tangkapan layar lewat CDP) |

Frontend tidak punya dependensi: HTML, CSS, dan JavaScript murni tanpa build step, sehingga `vercel.json` cukup menetapkan `outputDirectory: frontend`. Berkas `.python-version` mencatat versi Python pengembangan (3.14.7); server memakai `python3` bawaan Ubuntu yang memenuhi syarat `>= 3.9`.

## Instalasi

Jalankan dari root repositori (folder yang berisi `run.py`).

### Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.lock
```

Bila PowerShell menolak aktivasi (`running scripts is disabled`), pakai Command Prompt:

```bat
py -3 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.lock
```

atau izinkan hanya untuk sesi itu:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### Linux dan macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.lock
```

Tanpa virtual environment juga bisa (`python -m pip install -r requirements.lock`), tetapi tidak disarankan karena versi Flask bercampur dengan proyek lain.

## Menjalankan

```bash
python run.py
```

Buka `http://127.0.0.1:5000`.

Host dan port dapat diubah lewat argumen atau environment variable:

```bash
python run.py --host 0.0.0.0 --port 8000
```

```powershell
$env:HOST = "0.0.0.0"; $env:PORT = "8000"; python run.py
```

```bat
set HOST=0.0.0.0
set PORT=8000
python run.py
```

```bash
HOST=0.0.0.0 PORT=8000 python run.py
```

| Variabel | Default | Fungsi |
| --- | --- | --- |
| `HOST` | `127.0.0.1` | Alamat bind. `0.0.0.0` agar bisa diakses anggota lain di LAN atau dari internet di EC2. |
| `PORT` | `5000` | Port HTTP. |
| `CORS_ORIGINS` | kosong | Daftar origin yang dipisah koma, misalnya `https://studytask.vercel.app`. Hanya diperlukan bila frontend dan backend berada di domain berbeda. |
| `APP_ENV` | `development` | Nama lingkungan pada `GET /api/meta`; ubah ke `production` di server. |
| `APP_VERSION` | `1.0.0` | Versi aplikasi pada `GET /api/meta`. |
| `LOG_LEVEL` | `INFO` | Level log ke stdout. Log ditulis sebagai event stream, bukan berkas yang dikelola aplikasi. |

Semua variabel itu juga dapat ditulis di `.env` (lihat `.env.example`); `run.py` memuat berkas tersebut tanpa menimpa nilai environment yang sudah ada.

Nilai yang salah ditangani secara eksplisit, bukan dibiarkan gagal diam-diam: `PORT` non-numerik menghentikan proses lewat `SystemExit` dengan pesan yang menyebut variabelnya, sedangkan `LOG_LEVEL` yang tidak dikenal diganti `INFO` disertai satu baris peringatan di stdout.

### Diakses anggota lain di LAN

1. Jalankan `python run.py --host 0.0.0.0`.
2. Izinkan Python atau port 5000 pada firewall Windows bila diminta.
3. Cari IPv4 komputer server (`ipconfig` di Windows, `ip addr` di Linux, `ipconfig getifaddr en0` di macOS).
4. Anggota lain membuka `http://<ip-server>:5000`.

## Uji

```bash
python -m unittest discover -s tests -v
```

21 test mencakup health check, registrasi/login/logout, penolakan token palsu, CRUD tiga entitas, validasi, relasi, rekap, dan penyajian halaman statis.

## Struktur

```
studytask/
  backend/
    app.py        Flask app, REST + auth routes, static frontend
    accounts.py   akun in-memory, hash kata sandi, token
    data.py       seed data (list of dict)
    store.py      in-memory CRUD, validation, recap
    errors.py     API error type
  frontend/
    index.html    auth screen, app shell, views, dialogs, templates
    profil.html   halaman profil anggota untuk tugas 12
    data/demo.json snapshot read-only untuk deploy Vercel
    css/styles.css
    js/app.js     router, auth, fetch, rendering, forms
  deploy/
    nginx/studytask.conf     reverse proxy + static frontend
    systemd/studytask.service unit backend
    ec2/bootstrap.sh         provisioning EC2 (nginx, Flask, apache2)
  tools/
    export_demo.py  menulis frontend/data/demo.json dari seed
    capture.py      tangkapan layar UI lewat CDP (Edge/Chrome)
  tests/
    test_api.py   unittest suite untuk API dan autentikasi
  run.py          entry point (host/port dari argumen, environment, .env)
  vercel.json     konfigurasi deploy frontend statis
  DESIGN.md       visual direction and reasons
```

## Alur aplikasi

1. Halaman `/` menampilkan layar masuk/daftar. Pengguna membuat akun (`POST /api/auth/register`) atau masuk (`POST /api/auth/login`).
2. Setelah masuk, token disimpan di `localStorage` dan dikirim sebagai `Authorization: Bearer <token>` pada setiap penulisan.
3. Rute aplikasi: `#/dashboard`, `#/tugas`, `#/rekap`, `#/mahasiswa`, `#/mata-kuliah`. Halaman `/profil.html` berisi profil anggota dan tidak butuh token.
4. Tanpa `VITE`/Node: frontend hanya HTML, CSS, dan JavaScript; backend Flask menyajikan keduanya pada origin yang sama.

## Akun demo

Tidak ada akun bawaan. Daftar lewat layar Daftar atau:

```bash
curl -s -X POST http://127.0.0.1:5000/api/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"nama":"Ayayo Team","email":"ayayo@example.com","password":"sandi-kelas-2026"}'
```

Kata sandi disimpan sebagai hash `scrypt`; token hidup di memori dan hilang saat server dimuat ulang.

## API

| Method | Path | Fungsi |
| --- | --- | --- |
| GET | `/api/health` | Cek server |
| GET | `/api/meta` | Nama aplikasi, versi, dan environment |
| POST | `/api/auth/register` | Buat akun; mengembalikan token |
| POST | `/api/auth/login` | Masuk; mengembalikan token |
| GET | `/api/auth/me` | Akun pemilik token (butuh `Authorization`) |
| POST | `/api/auth/logout` | Cabut token (butuh `Authorization`) |
| GET | `/api/mahasiswa` | Daftar mahasiswa |
| POST | `/api/mahasiswa` | Tambah mahasiswa |
| GET | `/api/mahasiswa/<id>` | Satu mahasiswa |
| PUT | `/api/mahasiswa/<id>` | Ubah mahasiswa |
| DELETE | `/api/mahasiswa/<id>` | Hapus mahasiswa, ditolak bila masih punya tugas |
| GET | `/api/mata-kuliah` | Daftar mata kuliah |
| POST | `/api/mata-kuliah` | Tambah mata kuliah |
| GET | `/api/mata-kuliah/<id>` | Satu mata kuliah |
| PUT | `/api/mata-kuliah/<id>` | Ubah mata kuliah |
| DELETE | `/api/mata-kuliah/<id>` | Hapus mata kuliah, ditolak bila masih punya tugas |
| GET | `/api/tugas` | Daftar tugas, mendukung `q`, `status`, `id_mata_kuliah`, `id_mahasiswa` |
| POST | `/api/tugas` | Tambah tugas |
| GET | `/api/tugas/<id>` | Satu tugas dengan nama mahasiswa dan mata kuliah |
| PUT | `/api/tugas/<id>` | Ubah tugas |
| DELETE | `/api/tugas/<id>` | Hapus tugas |
| GET | `/api/rekap` | Rekap per mahasiswa, per mata kuliah, dan total |

Semua `GET` bersifat publik agar mudah didemokan; setiap `POST`, `PUT`, dan `DELETE` pada entitas wajib menyertakan header `Authorization: Bearer <token>`. Tugas memakai `status` bernilai `belum`, `dikerjakan`, atau `selesai`. Relasi memakai `id_mahasiswa` dan `id_mata_kuliah`. Penghapusan data induk yang masih dipakai tugas menghasilkan `409` dengan pesan yang menjelaskan jumlah tugas terkait.

## Deploy

### GitHub (tugas 11)

```bash
git add .
git commit -m "StudyTask"
git remote add origin https://github.com/fahritech04/StudyTask-KomputasiAwan.git
git push -u origin master
```

Jangan commit `.venv/`, `.env`, atau `*.log` (sudah ada di `.gitignore`).

### Vercel, frontend saja (tugas 12)

Vercel hanya menjalankan berkas statis, jadi yang di-deploy adalah folder `frontend`. Tanpa backend, halaman mendeteksi bahwa `/api/meta` tidak tersedia dan otomatis membaca `frontend/data/demo.json` (mode demo read-only, banner kuning di atas konten, tombol ubah data disembunyikan).

1. `python tools/export_demo.py` untuk menyegarkan snapshot dari seed.
2. Import repositori di Vercel. `vercel.json` sudah menetapkan `outputDirectory: frontend`; bila memakai dashboard, set Root Directory `frontend`, Framework Preset `Other`, Build Command kosong, Output Directory `.`.
3. Deploy, lalu buka tab **Deployment** untuk screenshot dan domain `*.vercel.app`.
4. Halaman profil anggota: `/profil.html`.
5. Bila ingin frontend memanggil backend sungguhan, isi `frontend/index.html`:

```html
<meta name="studytask-api-base" content="https://<alamat-backend>">
```

lalu set `CORS_ORIGINS=https://<domain-vercel>` di backend dan hapus `?demo=1` dari URL. Tanpa itu, frontend tetap berjalan dalam mode demo.

### EC2, backend (tugas 14)

Cara cepat: lampirkan `deploy/ec2/bootstrap.sh` sebagai user data, atau jalankan manual.

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip git
sudo git clone https://github.com/fahritech04/StudyTask-KomputasiAwan.git /opt/studytask
cd /opt/studytask
sudo python3 -m venv .venv
sudo .venv/bin/pip install -r requirements.lock
sudo cp .env.example .env && sudo nano .env      # APP_ENV=production, HOST=0.0.0.0
sudo cp deploy/systemd/studytask.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now studytask
curl http://127.0.0.1:5000/api/health
```

Security group backend: inbound TCP 22 dari IP sendiri, TCP 5000 hanya dari security group frontend. Jangan buka 5000 ke publik untuk pemakaian nyata.

### EC2, frontend dengan nginx (tugas 14)

```bash
sudo apt install -y nginx
sudo mkdir -p /var/www/studytask
sudo rsync -a --delete frontend/ /var/www/studytask/
sudo cp deploy/nginx/studytask.conf /etc/nginx/sites-available/studytask
sudo nano /etc/nginx/sites-available/studytask   # ganti proxy_pass ke private IP backend
sudo ln -s /etc/nginx/sites-available/studytask /etc/nginx/sites-enabled/studytask
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl restart nginx
```

Security group frontend: inbound TCP 80 dari `0.0.0.0/0`. Dengan proxy ini frontend memanggil `/api` pada origin yang sama, jadi `CORS_ORIGINS` tidak diperlukan.

Halaman Apache2 untuk Tugas 14 nomor 1 berada di instance tersendiri karena Apache2 dan nginx sama-sama memakai port 80:

```bash
sudo bash deploy/ec2/apache-index.sh
```

Alternatif tanpa proxy: isi `studytask-api-base` dengan public DNS backend dan set `CORS_ORIGINS` ke domain frontend.

### Membersihkan resource (tugas 11)

Setelah screenshot: terminate instance, hapus load balancer, target group, launch template, auto scaling group, security group, dan lepaskan Elastic IP. Voucher gratis tetap menagih resource yang tertinggal.

## Troubleshooting

| Gejala | Penyebab dan solusi |
| --- | --- |
| `python` tidak dikenali | Windows: pakai `py -3`. Linux/macOS: pakai `python3`. |
| Aktivasi venv ditolak PowerShell | Pakai `.venv\Scripts\activate.bat` di Command Prompt, atau `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`. |
| `Address already in use` | Port 5000 dipakai proses lain. Jalankan `python run.py --port 8001`. |
| Halaman terbuka tetapi CSS/JS 404 | Server harus dijalankan dari root repositori, karena `frontend/` dicari relatif terhadap `backend/app.py`. |
| Anggota lain tidak bisa membuka IP server | Jalankan dengan `--host 0.0.0.0` dan izinkan port di firewall. |
| Fetch gagal saat frontend di Vercel | `studytask-api-base` belum diisi, backend belum publik, atau origin belum terdaftar di `CORS_ORIGINS`. |
| Data kembali seperti awal | Memang by design: penyimpanan hanya di memori. |
| Diminta masuk terus setelah restart | Token hidup di memori; daftar ulang atau masuk lagi. |
| Banner mode demo muncul padahal backend hidup | `frontend/data/demo.json` ada dan `/api/meta` gagal dijangkau; periksa alamat backend atau hapus `?demo=1`. |

## Catatan data

Data awal memakai nama dan NIM anggota kelompok dari lembar tugas. Email memakai domain `example.com`, kode mata kuliah dan nama dosen adalah placeholder, dan UI menyebut data sebagai data contoh. Server tidak menulis ke disk.
