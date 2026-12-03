# StudyTask

Ruang kerja kelas untuk mengelola mahasiswa, mata kuliah, tugas, dan progres. Backend Flask menyajikan REST API dan frontend HTML/CSS/JavaScript memakai endpoint yang sama. Tidak ada basis data: semua data berada di memori sebagai list of dict dan kembali ke data awal saat server dimuat ulang.

## Menjalankan

```bash
cd studytask
python -m pip install -r requirements.txt
python run.py
```

Buka `http://127.0.0.1:5000`.

## Struktur

```
studytask/
  backend/
    app.py        Flask app, REST routes, static frontend
    data.py       seed data (list of dict)
    store.py      in-memory CRUD, validation, recap
    errors.py     API error type
  frontend/
    index.html    app shell, views, dialogs, templates
    css/styles.css
    js/app.js     router, fetch, rendering, forms
  tests/
    test_api.py   unittest suite for the API
  DESIGN.md       visual direction and reasons
```

## API

| Method | Path | Fungsi |
| --- | --- | --- |
| GET | `/api/health` | Cek server |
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

Tugas memakai `status` bernilai `belum`, `dikerjakan`, atau `selesai`. Relasi memakai `id_mahasiswa` dan `id_mata_kuliah`. Penghapusan data induk yang masih dipakai tugas menghasilkan `409` dengan pesan yang menjelaskan jumlah tugas terkait.

## Uji

```bash
python -m unittest discover -s tests -v
```

## Catatan data

Data awal memakai nama dan NIM anggota kelompok dari lembar tugas. Email memakai domain `example.com`, kode mata kuliah dan nama dosen adalah placeholder, dan UI menyebut data sebagai data contoh. Server tidak menulis ke disk.
