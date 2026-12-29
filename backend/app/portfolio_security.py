"""Keep the public synthetic viewer account read-only on a portfolio deployment."""

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

from .auth import User, authenticated
from .db import SessionLocal, settings


async def guest_write_guard(request: Request, call_next):
    if settings().app_env != "portfolio" or request.method not in {
        "POST", "PUT", "PATCH", "DELETE",
    } or not request.url.path.startswith("/api/v1/") or request.url.path in {
        "/api/v1/auth/refresh", "/api/v1/auth/logout",
    }:
        return await call_next(request)
    scheme, separator, token = request.headers.get("authorization", "").partition(" ")
    if separator and scheme.casefold() == "bearer":
        with SessionLocal() as db:
            try:
                session = authenticated(db, token)
            except HTTPException:
                # The endpoint retains responsibility for invalid token responses.
                return await call_next(request)
            user = db.get(User, session.user_id)
            if user and user.email == settings().portfolio_guest_email:
                return JSONResponse(
                    {"detail": "The public portfolio account is read-only"},
                    status_code=403,
                    headers={"Cache-Control": "no-store"},
                )
    return await call_next(request)
