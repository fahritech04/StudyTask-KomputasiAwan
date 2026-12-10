"""In-memory account store.

Accounts live next to the class data: no database is used in this course, so
the list resets whenever the process restarts. Passwords are stored only as
Werkzeug password hashes.
"""

import re

from werkzeug.security import check_password_hash, generate_password_hash

from .errors import ApiError

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 8
# Checked when the email is unknown so a failed login costs the same time as a
# wrong password on an existing account.
_DUMMY_HASH = generate_password_hash("studytask-dummy-password")


class AccountStore:
    def __init__(self):
        self.reset()

    def reset(self):
        self.accounts = []

    @staticmethod
    def _next_id(accounts):
        return max((account["id"] for account in accounts), default=0) + 1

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

    def public(self, account):
        return {
            "id": account["id"],
            "nama": account["nama"],
            "email": account["email"],
            "peran": account["peran"],
        }

    def register(self, payload):
        nama = self._text(payload.get("nama"), "Nama", "nama", 80)
        email = self._text(payload.get("email"), "Email", "email", 120).lower()
        password = payload.get("password")
        if not isinstance(password, str) or len(password) < MIN_PASSWORD:
            raise ApiError(
                400,
                f"Kata sandi minimal {MIN_PASSWORD} karakter.",
                {"password": f"Minimal {MIN_PASSWORD} karakter."},
            )
        if not EMAIL_PATTERN.fullmatch(email):
            raise ApiError(400, "Format email tidak valid.", {"email": "Format email tidak valid."})
        if any(account["email"] == email for account in self.accounts):
            raise ApiError(409, "Email sudah terdaftar.", {"email": "Email sudah terdaftar."}, code="exists")

        account = {
            "id": self._next_id(self.accounts),
            "nama": nama,
            "email": email,
            "password_hash": generate_password_hash(password),
            "peran": "Koordinator kelas",
        }
        self.accounts.append(account)
        return dict(account)

    def authenticate(self, payload):
        email = self._text(payload.get("email"), "Email", "email", 120).lower()
        password = payload.get("password")
        if not isinstance(password, str) or not password:
            raise ApiError(400, "Kata sandi wajib diisi.", {"password": "Kata sandi wajib diisi."})
        account = next((item for item in self.accounts if item["email"] == email), None)
        if account is None:
            check_password_hash(_DUMMY_HASH, password)
            raise ApiError(401, "Email atau kata sandi salah.")
        if not check_password_hash(account["password_hash"], password):
            raise ApiError(401, "Email atau kata sandi salah.")
        return dict(account)

    def get(self, account_id):
        return next((item for item in self.accounts if item["id"] == account_id), None)
