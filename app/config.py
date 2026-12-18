import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

PUBLIC_DIR = ROOT_DIR / "public"

PORT = int(os.getenv("PORT") or 3000)

# Same behavior as the original jwtHelper.js: a random secret per process if unset.
JWT_SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)
JWT_EXPIRES_IN = 7 * 24 * 60 * 60  # 7 days in seconds

MAX_BODY_BYTES = 20 * 1024 * 1024
MAX_IMAGE_BYTES = 10 * 1024 * 1024
