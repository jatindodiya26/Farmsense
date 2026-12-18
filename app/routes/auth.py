import hmac
import secrets

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from ..db import USERS_FILE, hash_password, iso_now, load_json, save_json
from ..errors import ApiError
from ..helpers import read_json
from ..security import get_current_user, sign_token

router = APIRouter(prefix="/auth")


def public_user(user: dict) -> dict:
    first = user.get("firstName") or ""
    last = user.get("lastName") or ""
    return {
        "uid": user.get("uid"),
        "email": user.get("email"),
        "firstName": first,
        "lastName": last,
        "displayName": f"{first} {last}".strip() or user.get("email"),
        "state": user.get("state") or "",
    }


@router.post("/signup")
async def signup(request: Request):
    body = await read_json(request)
    email = body.get("email")
    password = body.get("password")
    first_name = body.get("firstName")
    last_name = body.get("lastName")
    state = body.get("state")

    if not email or not password:
        raise ApiError(400, "Email and password are required")
    password = str(password)
    if len(password) < 8:
        raise ApiError(400, "Password must be at least 8 characters")

    users = load_json(USERS_FILE)
    email_lower = str(email).lower()
    if any(str(u.get("email", "")).lower() == email_lower for u in users):
        raise ApiError(409, "An account with this email already exists")

    digest, salt = hash_password(password)
    user = {
        "uid": secrets.token_hex(16),
        "email": str(email).lower().strip(),
        "firstName": str(first_name or "").strip(),
        "lastName": str(last_name or "").strip(),
        "state": str(state or "").strip(),
        "hash": digest,
        "salt": salt,
        "createdAt": iso_now(),
    }
    users.append(user)
    save_json(USERS_FILE, users)

    token = sign_token({"uid": user["uid"], "email": user["email"]})
    return JSONResponse(status_code=201, content={"token": token, "user": public_user(user)})


@router.post("/login")
async def login(request: Request):
    body = await read_json(request)
    email = body.get("email")
    password = body.get("password")

    if not email or not password:
        raise ApiError(400, "Email and password are required")

    users = load_json(USERS_FILE)
    email_lower = str(email).lower()
    user = next((u for u in users if str(u.get("email", "")).lower() == email_lower), None)
    if not user:
        raise ApiError(401, "Invalid email or password")

    digest, _ = hash_password(str(password), user.get("salt"))
    if not hmac.compare_digest(digest, str(user.get("hash", ""))):
        raise ApiError(401, "Invalid email or password")

    token = sign_token({"uid": user["uid"], "email": user["email"]})
    return {"token": token, "user": public_user(user)}


@router.get("/me")
async def me(current_user: dict = Depends(get_current_user)):
    users = load_json(USERS_FILE)
    user = next((u for u in users if u.get("uid") == current_user.get("uid")), None)
    if not user:
        raise ApiError(404, "User not found")
    return {"user": public_user(user)}
