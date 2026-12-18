import base64
import hashlib
import hmac
import json
import time

from fastapi import Request

from .config import JWT_EXPIRES_IN, JWT_SECRET
from .errors import ApiError


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def sign_token(payload: dict) -> str:
    header = _b64url(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8"))
    now = int(time.time())
    body = _b64url(
        json.dumps({**payload, "iat": now, "exp": now + JWT_EXPIRES_IN}, separators=(",", ":")).encode("utf-8")
    )
    signature = _b64url(
        hmac.new(JWT_SECRET.encode("utf-8"), f"{header}.{body}".encode("utf-8"), hashlib.sha256).digest()
    )
    return f"{header}.{body}.{signature}"


def verify_token(token: str) -> dict | None:
    try:
        header, body, signature = token.split(".")
        expected = _b64url(
            hmac.new(JWT_SECRET.encode("utf-8"), f"{header}.{body}".encode("utf-8"), hashlib.sha256).digest()
        )
        if not hmac.compare_digest(signature, expected):
            return None
        padded = body + "=" * (-len(body) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded))
        if payload.get("exp", 0) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def get_current_user(request: Request) -> dict:
    header = request.headers.get("authorization", "")
    token = header[7:] if header.startswith("Bearer ") else None
    if not token:
        raise ApiError(401, "Not authenticated")
    payload = verify_token(token)
    if not payload:
        raise ApiError(401, "Invalid or expired token")
    return payload
