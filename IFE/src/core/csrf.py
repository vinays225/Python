import hmac
import secrets

from fastapi import HTTPException, Request


def csrf_token(request: Request) -> str:
    if "csrf_token" not in request.session:
        request.session["csrf_token"] = secrets.token_urlsafe(24)
    return request.session["csrf_token"]


def validate_csrf(request: Request, supplied: str) -> None:
    expected = request.session.get("csrf_token", "")
    if not expected or not hmac.compare_digest(expected, supplied or ""):
        raise HTTPException(status_code=403, detail="Invalid CSRF token")

