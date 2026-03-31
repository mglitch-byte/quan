from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import sqlite3
import time
from pathlib import Path

from app.core.config import Settings
from app.schemas.auth import AuthenticatedUser, LoginResponse


class AuthService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.database_path = Path(settings.data_dir) / "auth.db"

    def initialize(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS admins (
                    email TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL,
                    updated_at INTEGER NOT NULL
                )
                """
            )
            connection.execute(
                """
                INSERT INTO admins (email, name, password_hash, role, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(email) DO UPDATE SET
                    name=excluded.name,
                    password_hash=excluded.password_hash,
                    role=excluded.role,
                    updated_at=excluded.updated_at
                """,
                (
                    self.settings.admin_email.lower(),
                    self.settings.admin_name,
                    self.hash_password(self.settings.admin_password),
                    "admin",
                    int(time.time()),
                ),
            )

    def login(self, email: str, password: str) -> LoginResponse | None:
        user_row = self._get_user(email.lower())
        if user_row is None:
            return None
        if not self.verify_password(password, user_row["password_hash"]):
            return None
        user = AuthenticatedUser(email=user_row["email"], name=user_row["name"], role=user_row["role"])
        token, expires_at = self.create_access_token(user)
        return LoginResponse(access_token=token, expires_at=expires_at, user=user)

    def verify_token(self, token: str) -> AuthenticatedUser | None:
        if not token:
            return None
        try:
            payload_part, signature_part = token.split(".", 1)
            expected_signature = self._sign(payload_part)
            if not hmac.compare_digest(signature_part, expected_signature):
                return None
            payload = json.loads(self._urlsafe_decode(payload_part))
            if payload["exp"] < int(time.time()):
                return None
            return AuthenticatedUser(email=payload["sub"], name=payload["name"], role=payload["role"])
        except Exception:
            return None

    def create_access_token(self, user: AuthenticatedUser) -> tuple[str, int]:
        expires_at = int(time.time()) + self.settings.auth_token_ttl_hours * 3600
        payload = {
            "sub": user.email,
            "name": user.name,
            "role": user.role,
            "exp": expires_at,
            "nonce": secrets.token_hex(6),
        }
        payload_part = self._urlsafe_encode(json.dumps(payload).encode("utf-8"))
        signature_part = self._sign(payload_part)
        return f"{payload_part}.{signature_part}", expires_at

    def hash_password(self, password: str, salt: str | None = None) -> str:
        salt = salt or secrets.token_hex(16)
        derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 390000)
        return f"{salt}${derived.hex()}"

    def verify_password(self, password: str, stored_hash: str) -> bool:
        salt, expected_hash = stored_hash.split("$", 1)
        candidate_hash = self.hash_password(password, salt).split("$", 1)[1]
        return hmac.compare_digest(candidate_hash, expected_hash)

    def _get_user(self, email: str) -> sqlite3.Row | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT email, name, password_hash, role FROM admins WHERE email = ?",
                (email,),
            ).fetchone()
        return row

    def _sign(self, payload_part: str) -> str:
        return hmac.new(
            self.settings.auth_secret_key.encode("utf-8"),
            payload_part.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _urlsafe_encode(self, value: bytes) -> str:
        return base64.urlsafe_b64encode(value).decode("utf-8").rstrip("=")

    def _urlsafe_decode(self, value: str) -> str:
        padding = "=" * (-len(value) % 4)
        return base64.urlsafe_b64decode(f"{value}{padding}").decode("utf-8")

