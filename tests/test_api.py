import unittest

from backend.app import create_app
from backend.accounts import AccountStore


class StudyTaskApiTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()

    # -- helpers ---------------------------------------------------------
    def credentials(self, email="koordinator@example.com", password="sandi-kelas-2026", nama="Koordinator Kelas"):
        return {"nama": nama, "email": email, "password": password}

    def register(self, **kwargs):
        response = self.client.post("/api/auth/register", json=self.credentials(**kwargs))
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()

    def auth_header(self, token):
        return {"Authorization": f"Bearer {token}"}

    # -- tests -----------------------------------------------------------
    def test_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})

    def test_meta_reports_environment(self):
        meta = self.client.get("/api/meta").get_json()
        self.assertEqual(meta["app"], "StudyTask")
        self.assertIn("environment", meta)

    def test_register_login_me_logout_flow(self):
        created = self.register()
        self.assertEqual(created["account"]["email"], "koordinator@example.com")
        self.assertNotIn("password_hash", created["account"])

        me = self.client.get("/api/auth/me", headers=self.auth_header(created["token"]))
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.get_json()["nama"], "Koordinator Kelas")

        login = self.client.post(
            "/api/auth/login",
            json={"email": "koordinator@example.com", "password": "sandi-kelas-2026"},
        )
        self.assertEqual(login.status_code, 200)
        token = login.get_json()["token"]

        logout = self.client.post("/api/auth/logout", headers=self.auth_header(token))
        self.assertEqual(logout.status_code, 200)
        self.assertEqual(
            self.client.get("/api/auth/me", headers=self.auth_header(token)).status_code, 401
        )

    def test_login_rejects_wrong_password(self):
        self.register()
        response = self.client.post(
            "/api/auth/login",
            json={"email": "koordinator@example.com", "password": "salah-sekali"},
        )
        self.assertEqual(response.status_code, 401)
        self.assertNotIn("password", response.get_json()["error"].lower())

    def test_register_rejects_duplicate_email_and_short_password(self):
        self.register()
        duplicate = self.client.post("/api/auth/register", json=self.credentials())
        self.assertEqual(duplicate.status_code, 409)

        short = self.client.post(
            "/api/auth/register",
            json=self.credentials(email="lain@example.com", password="pendek"),
        )
        self.assertEqual(short.status_code, 400)
        self.assertIn("password", short.get_json()["fields"])

    def test_writes_require_token_but_reads_do_not(self):
        self.assertEqual(self.client.get("/api/tugas").status_code, 200)
        payload = {
            "nama": "Nadia Putri",
            "nim": "103012580099",
            "email": "nadia.putri@example.com",
            "program_studi": "S1 Teknik Informatika",
        }
        self.assertEqual(self.client.post("/api/mahasiswa", json=payload).status_code, 401)
        token = self.register()["token"]
        self.assertEqual(
            self.client.post("/api/mahasiswa", json=payload, headers=self.auth_header(token)).status_code,
            201,
        )
        self.assertEqual(
            self.client.get("/api/auth/me", headers=self.auth_header("token-palsu")).status_code, 401
        )

    def test_account_store_hashes_password(self):
        store = AccountStore()
        account = store.register(
            {"nama": "Uji", "email": "uji@example.com", "password": "sandi-panjang"}
        )
        self.assertNotEqual(account["password_hash"], "sandi-panjang")
        self.assertTrue(account["password_hash"].startswith("scrypt:"))
        self.assertIn("password_hash", account)

    def test_seed_has_three_entities(self):
        mahasiswa = self.client.get("/api/mahasiswa").get_json()
        mata_kuliah = self.client.get("/api/mata-kuliah").get_json()
        tugas = self.client.get("/api/tugas").get_json()
        self.assertEqual(len(mahasiswa), 4)
        self.assertEqual(len(mata_kuliah), 4)
        self.assertEqual(len(tugas), 12)
        self.assertIn("mahasiswa_nama", tugas[0])
        self.assertIn("mata_kuliah_kode", tugas[0])

    def test_mahasiswa_crud(self):
        token = self.register()["token"]
        payload = {
            "nama": "Nadia Putri",
            "nim": "103012580099",
            "email": "nadia.putri@example.com",
            "program_studi": "S1 Teknik Informatika",
        }
        created = self.client.post("/api/mahasiswa", json=payload, headers=self.auth_header(token))
        self.assertEqual(created.status_code, 201)
        item_id = created.get_json()["id"]

        fetched = self.client.get(f"/api/mahasiswa/{item_id}")
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.get_json()["nim"], payload["nim"])

        updated = self.client.put(
            f"/api/mahasiswa/{item_id}",
            json={"program_studi": "S1 Sistem Informasi"},
            headers=self.auth_header(token),
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["program_studi"], "S1 Sistem Informasi")
        self.assertEqual(updated.get_json()["nama"], payload["nama"])

        deleted = self.client.delete(f"/api/mahasiswa/{item_id}", headers=self.auth_header(token))
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(self.client.get(f"/api/mahasiswa/{item_id}").status_code, 404)

    def test_mata_kuliah_crud(self):
        token = self.register()["token"]
        payload = {"kode": "IF2505", "nama": "Kecerdasan Buatan", "sks": 3, "dosen": "Dosen pengampu"}
        created = self.client.post("/api/mata-kuliah", json=payload, headers=self.auth_header(token))
        self.assertEqual(created.status_code, 201)
        item_id = created.get_json()["id"]

        updated = self.client.put(
            f"/api/mata-kuliah/{item_id}", json={"sks": 4}, headers=self.auth_header(token)
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["sks"], 4)

        deleted = self.client.delete(f"/api/mata-kuliah/{item_id}", headers=self.auth_header(token))
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(self.client.get(f"/api/mata-kuliah/{item_id}").status_code, 404)

    def test_tugas_crud_and_relation_fields(self):
        token = self.register()["token"]
        payload = {
            "id_mahasiswa": 1,
            "id_mata_kuliah": 2,
            "judul": "Uji endpoint tugas",
            "deskripsi": "Dibuat oleh test suite.",
            "deadline": "2027-01-10",
            "status": "belum",
        }
        created = self.client.post("/api/tugas", json=payload, headers=self.auth_header(token))
        self.assertEqual(created.status_code, 201)
        body = created.get_json()
        self.assertEqual(body["mahasiswa_nama"], "Rafa Suryaputra")
        self.assertEqual(body["mata_kuliah_kode"], "IF2202")

        updated = self.client.put(
            f"/api/tugas/{body['id']}", json={"status": "selesai"}, headers=self.auth_header(token)
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["status"], "selesai")
        self.assertEqual(updated.get_json()["judul"], payload["judul"])

        deleted = self.client.delete(f"/api/tugas/{body['id']}", headers=self.auth_header(token))
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(self.client.get(f"/api/tugas/{body['id']}").status_code, 404)

    def test_tugas_filters(self):
        by_status = self.client.get("/api/tugas?status=selesai").get_json()
        self.assertTrue(by_status)
        self.assertTrue(all(item["status"] == "selesai" for item in by_status))

        by_course = self.client.get("/api/tugas?id_mata_kuliah=1").get_json()
        self.assertTrue(by_course)
        self.assertTrue(all(item["id_mata_kuliah"] == 1 for item in by_course))

        by_student = self.client.get("/api/tugas?id_mahasiswa=2").get_json()
        self.assertTrue(by_student)
        self.assertTrue(all(item["id_mahasiswa"] == 2 for item in by_student))

        by_query = self.client.get("/api/tugas?q=normalisasi").get_json()
        self.assertEqual(len(by_query), 1)
        self.assertIn("normalisasi", by_query[0]["judul"].lower())

    def test_rekap_combines_three_entities(self):
        rekap = self.client.get("/api/rekap").get_json()
        self.assertEqual(rekap["total_tugas"], 12)
        self.assertEqual(rekap["selesai"] + rekap["dikerjakan"] + rekap["belum"], 12)
        self.assertEqual(len(rekap["mahasiswa"]), 4)
        self.assertEqual(len(rekap["mata_kuliah"]), 4)
        self.assertEqual(
            sum(row["total"] for row in rekap["mahasiswa"]),
            rekap["total_tugas"],
        )
        self.assertEqual(
            sum(row["total"] for row in rekap["mata_kuliah"]),
            rekap["total_tugas"],
        )
        first = rekap["mahasiswa"][0]
        self.assertIn("per_mata_kuliah", first)
        self.assertEqual(len(first["per_mata_kuliah"]), 4)

    def test_delete_referenced_student_and_course(self):
        token = self.register()["token"]
        student = self.client.delete("/api/mahasiswa/1", headers=self.auth_header(token))
        self.assertEqual(student.status_code, 409)
        self.assertEqual(student.get_json()["code"], "referenced")

        course = self.client.delete("/api/mata-kuliah/1", headers=self.auth_header(token))
        self.assertEqual(course.status_code, 409)
        self.assertEqual(course.get_json()["code"], "referenced")

    def test_duplicate_nim_rejected(self):
        token = self.register()["token"]
        response = self.client.post(
            "/api/mahasiswa",
            headers=self.auth_header(token),
            json={
                "nama": "Duplikat",
                "nim": "103012580048",
                "email": "duplikat@example.com",
                "program_studi": "S1 Teknik Informatika",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("NIM", response.get_json()["error"])

    def test_duplicate_course_code_rejected(self):
        token = self.register()["token"]
        response = self.client.post(
            "/api/mata-kuliah",
            headers=self.auth_header(token),
            json={"kode": "IF2101", "nama": "Basis Data Lanjut", "sks": 3, "dosen": "Dosen pengampu"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Kode", response.get_json()["error"])

    def test_invalid_status_rejected(self):
        token = self.register()["token"]
        response = self.client.post(
            "/api/tugas",
            headers=self.auth_header(token),
            json={
                "id_mahasiswa": 1,
                "id_mata_kuliah": 1,
                "judul": "Status salah",
                "deadline": "2027-01-10",
                "status": "proses",
            },
        )
        self.assertEqual(response.status_code, 400)

    def test_unknown_relation_rejected(self):
        token = self.register()["token"]
        response = self.client.post(
            "/api/tugas",
            headers=self.auth_header(token),
            json={
                "id_mahasiswa": 999,
                "id_mata_kuliah": 1,
                "judul": "Relasi salah",
                "deadline": "2027-01-10",
                "status": "belum",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Mahasiswa", response.get_json()["error"])

    def test_missing_field_rejected(self):
        token = self.register()["token"]
        response = self.client.post(
            "/api/mahasiswa", headers=self.auth_header(token), json={"nama": "Tanpa NIM"}
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("fields", response.get_json())

    def test_api_404_is_json(self):
        response = self.client.get("/api/tidak-ada")
        self.assertEqual(response.status_code, 404)
        self.assertIn("error", response.get_json())

    def test_frontend_pages_are_served(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"StudyTask", response.data)
        self.assertIn(b"auth-screen", response.data)
        response.close()

        profile = self.client.get("/profil.html")
        self.assertEqual(profile.status_code, 200)
        self.assertIn(b"Ayayo", profile.data)
        profile.close()


if __name__ == "__main__":
    unittest.main()
