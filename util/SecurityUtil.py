import base64
import configparser
import hashlib
import hmac
import json
import os
import secrets
import time


def _get_secret_key() -> bytes:
    env_key = os.environ.get("MEDICART_SECRET_KEY")
    if env_key:
        return env_key.encode("utf-8")

    config_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "config.ini",
    )
    parser = configparser.ConfigParser()
    if os.path.exists(config_path):
        parser.read(config_path)
        key = parser.get("security", "secret_key", fallback="medicart-secret-key")
        return key.encode("utf-8")
    return b"medicart-secret-key"


def _get_token_ttl() -> int:
    config_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "config.ini",
    )
    parser = configparser.ConfigParser()
    if os.path.exists(config_path):
        parser.read(config_path)
        return parser.getint("security", "token_ttl_seconds", fallback=86400)
    return 86400


class SecurityUtil:
    """Password hashing (PBKDF2-HMAC-SHA256) and HMAC-signed session tokens."""

    ITERATIONS = 120000

    @staticmethod
    def hash_password(password: str) -> str:
        if not password or len(password) < 4:
            raise ValueError("Password must be at least 4 characters long.")
        salt = secrets.token_hex(16)
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            SecurityUtil.ITERATIONS,
        )
        return f"pbkdf2_sha256${SecurityUtil.ITERATIONS}${salt}${dk.hex()}"

    @staticmethod
    def verify_password(password: str, stored_hash: str) -> bool:
        if not password or not stored_hash:
            return False
        parts = stored_hash.split("$")
        if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
            return False
        try:
            iterations = int(parts[1])
        except ValueError:
            return False
        salt = parts[2]
        expected_hex = parts[3]
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            iterations,
        )
        return hmac.compare_digest(dk.hex(), expected_hex)

    @staticmethod
    def create_token(user_id: int, username: str, role: str) -> str:
        payload = {
            "user_id": user_id,
            "username": username,
            "role": role,
            "exp": int(time.time()) + _get_token_ttl(),
        }
        payload_b64 = base64.urlsafe_b64encode(
            json.dumps(payload, separators=(",", ":")).encode("utf-8")
        ).decode("ascii").rstrip("=")
        sig = hmac.new(
            _get_secret_key(),
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).digest()
        sig_b64 = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
        return f"{payload_b64}.{sig_b64}"

    @staticmethod
    def verify_token(token: str):
        if not token or "." not in token:
            return None
        try:
            payload_b64, sig_b64 = token.split(".", 1)
            expected_sig = hmac.new(
                _get_secret_key(),
                payload_b64.encode("ascii"),
                hashlib.sha256,
            ).digest()
            expected_b64 = base64.urlsafe_b64encode(expected_sig).decode("ascii").rstrip("=")
            if not hmac.compare_digest(sig_b64, expected_b64):
                return None

            padding = "=" * (-len(payload_b64) % 4)
            payload = json.loads(
                base64.urlsafe_b64decode(payload_b64 + padding).decode("utf-8")
            )
            if payload.get("exp", 0) < int(time.time()):
                return None
            return payload
        except Exception:
            return None
