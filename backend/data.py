"""Seed data for the in-memory StudyTask store.

Dates are relative to the day the server starts so the demo always has
overdue, current, and upcoming tasks.
"""

from datetime import date, timedelta


def _iso(days):
    return (date.today() + timedelta(days=days)).isoformat()


def seed():
    mahasiswa = [
        {
            "id": 1,
            "nama": "Rafa Suryaputra",
            "nim": "103012580048",
            "email": "rafa.suryaputra@example.com",
            "program_studi": "S1 Teknik Informatika",
        },
        {
            "id": 2,
            "nama": "Firdaus Akbar Amrullah",
            "nim": "103012580011",
            "email": "firdaus.akbar@example.com",
            "program_studi": "S1 Teknik Informatika",
        },
        {
            "id": 3,
            "nama": "Muhammad Raihan Fahrifi",
            "nim": "103012580017",
            "email": "raihan.fahrifi@example.com",
            "program_studi": "S1 Teknik Informatika",
        },
        {
            "id": 4,
            "nama": "Gede Astu Nugraha",
            "nim": "103012580026",
            "email": "gede.astu@example.com",
            "program_studi": "S1 Teknik Informatika",
        },
    ]

    mata_kuliah = [
        {"id": 1, "kode": "IF2101", "nama": "Basis Data", "sks": 3, "dosen": "Dosen pengampu"},
        {"id": 2, "kode": "IF2202", "nama": "Pemrograman Web", "sks": 3, "dosen": "Dosen pengampu"},
        {"id": 3, "kode": "IF2303", "nama": "Jaringan Komputer", "sks": 3, "dosen": "Dosen pengampu"},
        {"id": 4, "kode": "IF2404", "nama": "Sistem Operasi", "sks": 2, "dosen": "Dosen pengampu"},
    ]

    tugas = [
        {
            "id": 1,
            "id_mahasiswa": 1,
            "id_mata_kuliah": 1,
            "judul": "Responsi normalisasi",
            "deskripsi": "Kerjakan studi kasus normalisasi sampai bentuk ketiga.",
            "deadline": _iso(-3),
            "status": "belum",
        },
        {
            "id": 2,
            "id_mahasiswa": 2,
            "id_mata_kuliah": 1,
            "judul": "ERD perpustakaan",
            "deskripsi": "Gambarkan entitas, relasi, dan kardinalitas.",
            "deadline": _iso(-1),
            "status": "dikerjakan",
        },
        {
            "id": 3,
            "id_mahasiswa": 3,
            "id_mata_kuliah": 2,
            "judul": "Halaman formulir pendaftaran",
            "deskripsi": "Buat formulir HTML dengan validasi dasar.",
            "deadline": _iso(0),
            "status": "dikerjakan",
        },
        {
            "id": 4,
            "id_mahasiswa": 4,
            "id_mata_kuliah": 3,
            "judul": "Subnetting kelas C",
            "deskripsi": "Hitung pembagian subnet untuk lima divisi.",
            "deadline": _iso(1),
            "status": "belum",
        },
        {
            "id": 5,
            "id_mahasiswa": 1,
            "id_mata_kuliah": 2,
            "judul": "Validasi form sisi klien",
            "deskripsi": "Tambahkan pesan kesalahan pada setiap field.",
            "deadline": _iso(2),
            "status": "selesai",
        },
        {
            "id": 6,
            "id_mahasiswa": 2,
            "id_mata_kuliah": 3,
            "judul": "Konfigurasi VLAN",
            "deskripsi": "Susun konfigurasi VLAN untuk topologi lab.",
            "deadline": _iso(4),
            "status": "belum",
        },
        {
            "id": 7,
            "id_mahasiswa": 3,
            "id_mata_kuliah": 1,
            "judul": "Latihan query JOIN",
            "deskripsi": "Selesaikan sepuluh query gabungan pada skema kelas.",
            "deadline": _iso(6),
            "status": "selesai",
        },
        {
            "id": 8,
            "id_mahasiswa": 4,
            "id_mata_kuliah": 4,
            "judul": "Laporan praktikum proses",
            "deskripsi": "Catat hasil pengamatan proses dan thread.",
            "deadline": _iso(8),
            "status": "dikerjakan",
        },
        {
            "id": 9,
            "id_mahasiswa": 1,
            "id_mata_kuliah": 4,
            "judul": "Simulasi penjadwalan CPU",
            "deskripsi": "Bandingkan FCFS, SJF, dan round robin.",
            "deadline": _iso(10),
            "status": "belum",
        },
        {
            "id": 10,
            "id_mahasiswa": 2,
            "id_mata_kuliah": 4,
            "judul": "Slide presentasi kelompok",
            "deskripsi": "Rangkum bab manajemen memori menjadi delapan slide.",
            "deadline": _iso(14),
            "status": "belum",
        },
        {
            "id": 11,
            "id_mahasiswa": 3,
            "id_mata_kuliah": 3,
            "judul": "Analisis paket dengan Wireshark",
            "deskripsi": "Identifikasi tiga protokol dari tangkapan paket.",
            "deadline": _iso(21),
            "status": "selesai",
        },
        {
            "id": 12,
            "id_mahasiswa": 4,
            "id_mata_kuliah": 2,
            "judul": "Refleksi mingguan",
            "deskripsi": "Tulis catatan belajar dan kendala minggu ini.",
            "deadline": _iso(28),
            "status": "belum",
        },
    ]

    return {"mahasiswa": mahasiswa, "mata_kuliah": mata_kuliah, "tugas": tugas}
