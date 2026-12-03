import re
from copy import deepcopy
from datetime import date

from .data import seed
from .errors import ApiError

STATUSES = ("belum", "dikerjakan", "selesai")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
NIM_PATTERN = re.compile(r"^\d{6,20}$")


class Store:
    def __init__(self):
        self.reset()

    def reset(self):
        data = seed()
        self.mahasiswa = deepcopy(data["mahasiswa"])
        self.mata_kuliah = deepcopy(data["mata_kuliah"])
        self.tugas = deepcopy(data["tugas"])

    @staticmethod
    def _next_id(items):
        return max((item["id"] for item in items), default=0) + 1

    @staticmethod
    def _find(items, item_id, label):
        for item in items:
            if item["id"] == item_id:
                return item
        raise ApiError(404, f"{label} tidak ditemukan.")

    @staticmethod
    def _text(value, label, field, max_length):
        if not isinstance(value, str) or not value.strip():
            raise ApiError(400, f"{label} wajib diisi.", {field: f"{label} wajib diisi."})
        value = value.strip()
        if len(value) > max_length:
            raise ApiError(
                400,
                f"{label} maksimal {max_length} karakter.",
                {field: f"{label} maksimal {max_length} karakter."},
            )
        return value

    @staticmethod
    def _positive_int(value, label, field):
        if isinstance(value, bool):
            raise ApiError(400, f"{label} tidak valid.", {field: f"{label} tidak valid."})
        try:
            number = int(value)
        except (TypeError, ValueError):
            raise ApiError(400, f"{label} tidak valid.", {field: f"{label} tidak valid."})
        if number <= 0:
            raise ApiError(400, f"{label} tidak valid.", {field: f"{label} tidak valid."})
        return number

    def _mahasiswa_record(self, payload, current=None):
        base = current or {}
        nama = self._text(payload.get("nama", base.get("nama")), "Nama", "nama", 80)
        nim = self._text(payload.get("nim", base.get("nim")), "NIM", "nim", 20)
        email = self._text(payload.get("email", base.get("email")), "Email", "email", 120)
        program_studi = self._text(
            payload.get("program_studi", base.get("program_studi")),
            "Program studi",
            "program_studi",
            80,
        )

        if not NIM_PATTERN.fullmatch(nim):
            raise ApiError(400, "NIM harus berupa 6 sampai 20 digit angka.", {"nim": "NIM tidak valid."})
        if not EMAIL_PATTERN.fullmatch(email):
            raise ApiError(400, "Format email tidak valid.", {"email": "Format email tidak valid."})

        current_id = base.get("id")
        if any(item["nim"] == nim and item["id"] != current_id for item in self.mahasiswa):
            raise ApiError(400, "NIM sudah dipakai mahasiswa lain.", {"nim": "NIM sudah dipakai."})

        return {
            "nama": nama,
            "nim": nim,
            "email": email,
            "program_studi": program_studi,
        }

    def _mata_kuliah_record(self, payload, current=None):
        base = current or {}
        kode = self._text(payload.get("kode", base.get("kode")), "Kode mata kuliah", "kode", 20)
        nama = self._text(payload.get("nama", base.get("nama")), "Nama mata kuliah", "nama", 80)
        dosen = self._text(payload.get("dosen", base.get("dosen")), "Dosen", "dosen", 80)
        sks_value = payload.get("sks", base.get("sks"))
        sks = self._positive_int(sks_value, "SKS", "sks")
        if not 1 <= sks <= 6:
            raise ApiError(400, "SKS harus bernilai 1 sampai 6.", {"sks": "SKS harus 1 sampai 6."})

        current_id = base.get("id")
        if any(item["kode"].casefold() == kode.casefold() and item["id"] != current_id
               for item in self.mata_kuliah):
            raise ApiError(400, "Kode mata kuliah sudah dipakai.", {"kode": "Kode sudah dipakai."})

        return {"kode": kode, "nama": nama, "sks": sks, "dosen": dosen}

    def _tugas_record(self, payload, current=None):
        base = current or {}
        id_mahasiswa = self._positive_int(
            payload.get("id_mahasiswa", base.get("id_mahasiswa")),
            "Mahasiswa",
            "id_mahasiswa",
        )
        id_mata_kuliah = self._positive_int(
            payload.get("id_mata_kuliah", base.get("id_mata_kuliah")),
            "Mata kuliah",
            "id_mata_kuliah",
        )
        if not any(item["id"] == id_mahasiswa for item in self.mahasiswa):
            raise ApiError(400, "Mahasiswa tidak ditemukan.", {"id_mahasiswa": "Pilih mahasiswa yang ada."})
        if not any(item["id"] == id_mata_kuliah for item in self.mata_kuliah):
            raise ApiError(400, "Mata kuliah tidak ditemukan.", {"id_mata_kuliah": "Pilih mata kuliah yang ada."})

        judul = self._text(payload.get("judul", base.get("judul")), "Judul tugas", "judul", 120)
        deskripsi_value = payload.get("deskripsi", base.get("deskripsi", ""))
        if deskripsi_value is None:
            deskripsi_value = ""
        if not isinstance(deskripsi_value, str):
            raise ApiError(400, "Deskripsi tidak valid.", {"deskripsi": "Deskripsi tidak valid."})
        deskripsi = deskripsi_value.strip()
        if len(deskripsi) > 500:
            raise ApiError(400, "Deskripsi maksimal 500 karakter.", {"deskripsi": "Deskripsi terlalu panjang."})

        deadline = self._text(payload.get("deadline", base.get("deadline")), "Tenggat", "deadline", 10)
        try:
            date.fromisoformat(deadline)
        except ValueError:
            raise ApiError(400, "Format tenggat tidak valid.", {"deadline": "Gunakan format YYYY-MM-DD."})

        status = self._text(payload.get("status", base.get("status")), "Status", "status", 20)
        if status not in STATUSES:
            raise ApiError(400, "Status tidak dikenal.", {"status": "Pilih status yang tersedia."})

        return {
            "id_mahasiswa": id_mahasiswa,
            "id_mata_kuliah": id_mata_kuliah,
            "judul": judul,
            "deskripsi": deskripsi,
            "deadline": deadline,
            "status": status,
        }

    def list_mahasiswa(self):
        return sorted((dict(item) for item in self.mahasiswa), key=lambda item: item["nama"].casefold())

    def get_mahasiswa(self, item_id):
        return dict(self._find(self.mahasiswa, item_id, "Mahasiswa"))

    def create_mahasiswa(self, payload):
        record = self._mahasiswa_record(payload)
        record["id"] = self._next_id(self.mahasiswa)
        self.mahasiswa.append(record)
        return dict(record)

    def update_mahasiswa(self, item_id, payload):
        current = self._find(self.mahasiswa, item_id, "Mahasiswa")
        record = self._mahasiswa_record(payload, current)
        current.update(record)
        return dict(current)

    def delete_mahasiswa(self, item_id):
        current = self._find(self.mahasiswa, item_id, "Mahasiswa")
        related = [item for item in self.tugas if item["id_mahasiswa"] == item_id]
        if related:
            raise ApiError(
                409,
                f"Mahasiswa masih memiliki {len(related)} tugas. Hapus tugasnya lebih dulu.",
                code="referenced",
            )
        self.mahasiswa.remove(current)
        return dict(current)

    def list_mata_kuliah(self):
        return sorted((dict(item) for item in self.mata_kuliah), key=lambda item: item["kode"].casefold())

    def get_mata_kuliah(self, item_id):
        return dict(self._find(self.mata_kuliah, item_id, "Mata kuliah"))

    def create_mata_kuliah(self, payload):
        record = self._mata_kuliah_record(payload)
        record["id"] = self._next_id(self.mata_kuliah)
        self.mata_kuliah.append(record)
        return dict(record)

    def update_mata_kuliah(self, item_id, payload):
        current = self._find(self.mata_kuliah, item_id, "Mata kuliah")
        record = self._mata_kuliah_record(payload, current)
        current.update(record)
        return dict(current)

    def delete_mata_kuliah(self, item_id):
        current = self._find(self.mata_kuliah, item_id, "Mata kuliah")
        related = [item for item in self.tugas if item["id_mata_kuliah"] == item_id]
        if related:
            raise ApiError(
                409,
                f"Mata kuliah masih memiliki {len(related)} tugas. Hapus tugasnya lebih dulu.",
                code="referenced",
            )
        self.mata_kuliah.remove(current)
        return dict(current)

    def _task_view(self, task):
        mahasiswa = next((item for item in self.mahasiswa if item["id"] == task["id_mahasiswa"]), None)
        mata_kuliah = next(
            (item for item in self.mata_kuliah if item["id"] == task["id_mata_kuliah"]),
            None,
        )
        return {
            **task,
            "mahasiswa_nama": mahasiswa["nama"] if mahasiswa else "Tidak dikenal",
            "mahasiswa_nim": mahasiswa["nim"] if mahasiswa else "",
            "mata_kuliah_kode": mata_kuliah["kode"] if mata_kuliah else "",
            "mata_kuliah_nama": mata_kuliah["nama"] if mata_kuliah else "Tidak dikenal",
        }

    def list_tugas(self, q=None, status=None, id_mata_kuliah=None, id_mahasiswa=None):
        items = self.tugas
        if q:
            needle = q.casefold()
            items = [
                item for item in items
                if needle in item["judul"].casefold() or needle in item["deskripsi"].casefold()
            ]
        if status:
            items = [item for item in items if item["status"] == status]
        if id_mata_kuliah is not None:
            items = [item for item in items if item["id_mata_kuliah"] == id_mata_kuliah]
        if id_mahasiswa is not None:
            items = [item for item in items if item["id_mahasiswa"] == id_mahasiswa]
        ordered = sorted(items, key=lambda item: (item["deadline"], item["id"]))
        return [self._task_view(item) for item in ordered]

    def get_tugas(self, item_id):
        return self._task_view(self._find(self.tugas, item_id, "Tugas"))

    def create_tugas(self, payload):
        record = self._tugas_record(payload)
        record["id"] = self._next_id(self.tugas)
        self.tugas.append(record)
        return self._task_view(record)

    def update_tugas(self, item_id, payload):
        current = self._find(self.tugas, item_id, "Tugas")
        record = self._tugas_record(payload, current)
        current.update(record)
        return self._task_view(current)

    def delete_tugas(self, item_id):
        current = self._find(self.tugas, item_id, "Tugas")
        self.tugas.remove(current)
        return self._task_view(current)

    def rekap(self):
        today = date.today()
        per_mata_kuliah = []
        for mata_kuliah in sorted(self.mata_kuliah, key=lambda item: item["kode"].casefold()):
            items = [item for item in self.tugas if item["id_mata_kuliah"] == mata_kuliah["id"]]
            per_mata_kuliah.append(
                {
                    "id": mata_kuliah["id"],
                    "kode": mata_kuliah["kode"],
                    "nama": mata_kuliah["nama"],
                    "total": len(items),
                    "selesai": sum(1 for item in items if item["status"] == "selesai"),
                }
            )

        per_mahasiswa = []
        for mahasiswa in sorted(self.mahasiswa, key=lambda item: item["nama"].casefold()):
            items = [item for item in self.tugas if item["id_mahasiswa"] == mahasiswa["id"]]
            courses = []
            for mata_kuliah in sorted(self.mata_kuliah, key=lambda item: item["kode"].casefold()):
                course_items = [item for item in items if item["id_mata_kuliah"] == mata_kuliah["id"]]
                courses.append(
                    {
                        "id_mata_kuliah": mata_kuliah["id"],
                        "kode": mata_kuliah["kode"],
                        "nama": mata_kuliah["nama"],
                        "total": len(course_items),
                        "selesai": sum(1 for item in course_items if item["status"] == "selesai"),
                    }
                )
            per_mahasiswa.append(
                {
                    "id": mahasiswa["id"],
                    "nama": mahasiswa["nama"],
                    "nim": mahasiswa["nim"],
                    "total": len(items),
                    "selesai": sum(1 for item in items if item["status"] == "selesai"),
                    "per_mata_kuliah": courses,
                }
            )

        return {
            "total_tugas": len(self.tugas),
            "selesai": sum(1 for item in self.tugas if item["status"] == "selesai"),
            "dikerjakan": sum(1 for item in self.tugas if item["status"] == "dikerjakan"),
            "belum": sum(1 for item in self.tugas if item["status"] == "belum"),
            "lewat_tenggat": sum(
                1
                for item in self.tugas
                if item["status"] != "selesai" and date.fromisoformat(item["deadline"]) < today
            ),
            "mahasiswa": per_mahasiswa,
            "mata_kuliah": per_mata_kuliah,
        }
