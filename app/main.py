import time

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import MAX_BODY_BYTES, PORT, PUBLIC_DIR
from .errors import ApiError, GroqError, error_response
from .routes import ai, auth, health, produce

app = FastAPI(title="FarmSense Backend", docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def body_limit_and_logger(request: Request, call_next):
    start = time.perf_counter()

    # Express applies the 20MB limit to JSON and urlencoded bodies only.
    content_type = request.headers.get("content-type", "").lower()
    if "multipart/form-data" not in content_type:
        length = request.headers.get("content-length")
        if length:
            try:
                if int(length) > MAX_BODY_BYTES:
                    return error_response(413, "Request body too large", "Maximum body size is 20MB.")
            except ValueError:
                pass

    response = await call_next(request)
    ms = int((time.perf_counter() - start) * 1000)
    print(f"{request.method} {request.url.path} -> {response.status_code} ({ms}ms)")
    return response


# Added last so CORS headers wrap all other middleware and error responses.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ApiError)
async def api_error_handler(_request: Request, exc: ApiError):
    return error_response(exc.status_code, exc.error, exc.detail)


@app.exception_handler(GroqError)
async def groq_error_handler(_request: Request, exc: GroqError):
    message = str(exc)
    print(f"[ERROR] {message}")

    if "GROQ_API_KEY" in message:
        return error_response(
            503,
            "AI service not configured",
            "Add your GROQ_API_KEY to the .env file. Get a free key at https://console.groq.com/keys",
        )

    if "429" in message:
        return error_response(429, "Rate limit reached — wait a moment and retry", message)

    return error_response(502, "AI service error", message)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(_request: Request, exc: StarletteHTTPException):
    return error_response(exc.status_code, str(exc.detail))


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request: Request, exc: RequestValidationError):
    return error_response(400, "Bad request", str(exc))


@app.exception_handler(Exception)
async def unhandled_error_handler(_request: Request, exc: Exception):
    message = str(exc) or "Unknown error"
    print(f"[ERROR] {message}")
    return error_response(500, "Internal server error", message)


app.include_router(auth.router)
app.include_router(produce.router)
app.include_router(health.router)
app.include_router(ai.router)


@app.get("/")
@app.get("/index.html")
async def index_page():
    return FileResponse(PUBLIC_DIR / "index.html")


@app.get("/login")
@app.get("/login.html")
async def login_page():
    return FileResponse(PUBLIC_DIR / "login.html")


def _safe_public_file(relative_path: str):
    public_root = PUBLIC_DIR.resolve()
    candidate = (public_root / relative_path).resolve()
    try:
        candidate.relative_to(public_root)
    except ValueError:
        return None
    if candidate.is_file():
        return candidate
    return None


@app.api_route(
    "/{full_path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"],
)
async def static_or_login_fallback(full_path: str):
    # Like express.static(public, { index: false }) followed by a login.html fallback.
    if full_path:
        file_path = _safe_public_file(full_path)
        if file_path is not None:
            return FileResponse(file_path)
    return FileResponse(PUBLIC_DIR / "login.html")


if __name__ == "__main__":
    import uvicorn

    print(f"\nFarmSense -> http://localhost:{PORT}")
    uvicorn.run(app, host="0.0.0.0", port=PORT)
