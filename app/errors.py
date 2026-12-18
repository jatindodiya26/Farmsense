from fastapi.responses import JSONResponse


class ApiError(Exception):
    """Error with an HTTP status and the same JSON shape as the Express app."""

    def __init__(self, status_code: int, error: str, detail: str | None = None):
        super().__init__(error)
        self.status_code = status_code
        self.error = error
        self.detail = detail


class GroqError(Exception):
    """Error raised by the Groq client (missing key, HTTP error, empty reply)."""


def error_response(status_code: int, error: str, detail: str | None = None) -> JSONResponse:
    body = {"error": error}
    if detail is not None:
        body["detail"] = detail
    return JSONResponse(status_code=status_code, content=body)
