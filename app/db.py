import hashlib
import json
import secrets
from datetime import datetime, timezone
from pathlib import Path

from .config import ROOT_DIR

DATA_DIR = ROOT_DIR / "data"
USERS_FILE = DATA_DIR / "users.json"
PRODUCE_FILE = DATA_DIR / "produce.json"


def iso_now() -> str:
    """Match JavaScript new Date().toISOString()."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def ensure_data() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for path in (USERS_FILE, PRODUCE_FILE):
        if not path.exists():
            path.write_text("[]", encoding="utf-8")


def load_json(path: Path):
    ensure_data()
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []


def save_json(path: Path, data) -> None:
    ensure_data()
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def hash_password(password: str, salt: str | None = None):
    """sha256(salt + password) as hex, with a random 16-byte hex salt."""
    s = salt or secrets.token_hex(16)
    digest = hashlib.sha256((s + password).encode("utf-8")).hexdigest()
    return digest, s
