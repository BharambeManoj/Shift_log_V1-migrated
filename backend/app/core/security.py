"""Security Utilities: Argon2id Hashing and Stateless HMAC-SHA256 JWT Tokens

Conforms strictly to OWASP Password Storage Guidelines using Argon2id and
provides zero-dependency HS256 JWT signing and verification.
"""
import os
import json
import hmac
import time
import base64
import hashlib
import secrets
from typing import Optional, Dict, Any
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from ..config import settings

# OWASP Recommended Parameters: memory_cost=65536 KiB (64 MiB), time_cost=3, parallelism=4
ph = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
)

# Derive a deterministic 256-bit signing key from environment or settings
_RAW_SECRET = getattr(settings, "SECRET_KEY", None) or os.environ.get(
    "SHIFTLOG_JWT_SECRET",
    "bosch-shiftlog-pro-industrial-hmac-sha256-secret-key-2026",
)
JWT_SECRET_BYTES = hashlib.sha256(str(_RAW_SECRET).encode("utf-8")).digest()


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def hash_password(plain_password: str) -> str:
    """Hashes a plaintext password using Argon2id."""
    return ph.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plaintext password against an Argon2id hash."""
    try:
        return ph.verify(hashed_password, plain_password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def generate_session_token() -> str:
    """Generates a cryptographically secure 256-bit hexadecimal token."""
    return secrets.token_hex(32)


def create_jwt_token(payload: Dict[str, Any], expires_in_seconds: int = 43200) -> str:
    """Creates a stateless HS256 signed JWT token."""
    now_ts = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    body = {
        **payload,
        "iat": now_ts,
        "exp": now_ts + int(expires_in_seconds),
    }

    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(body, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")

    signature = hmac.new(JWT_SECRET_BYTES, signing_input, hashlib.sha256).digest()
    signature_b64 = _b64url_encode(signature)

    return f"{header_b64}.{payload_b64}.{signature_b64}"


def decode_jwt_token(token: str) -> Optional[Dict[str, Any]]:
    """Verifies an HS256 JWT signature and expiration timestamp. Returns claims dict or None."""
    if not token or token.count(".") != 2:
        return None
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")

        expected_sig = hmac.new(JWT_SECRET_BYTES, signing_input, hashlib.sha256).digest()
        actual_sig = _b64url_decode(signature_b64)

        if not hmac.compare_digest(expected_sig, actual_sig):
            return None

        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        exp = payload.get("exp")
        if exp is not None and int(time.time()) >= int(exp):
            return None

        return payload
    except Exception:
        return None
