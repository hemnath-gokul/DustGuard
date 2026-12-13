import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend import api, auth

app = FastAPI(title="DustGuard", version="0.1.0", docs_url=None, redoc_url=None)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(api.router, prefix="/api/v1")


@app.exception_handler(RequestValidationError)
async def invalid(req, error):
    return JSONResponse(
        {"detail": "Invalid input. Check field format, address network and integer amounts."}, 422
    )


@app.middleware("http")
async def protection(request: Request, call_next):
    origin = request.headers.get("origin")
    site = os.getenv("DG_ORIGIN") or str(request.base_url).rstrip("/")
    if request.method not in ("GET", "HEAD") and origin and origin != site:
        return JSONResponse({"detail": "Origin denied"}, 403)
    if request.method in ("POST", "PATCH", "PUT") and (
        not request.headers.get("content-length", "").isdigit()
        or int(request.headers["content-length"]) > 16384
    ):
        return JSONResponse({"detail": "Length required, maximum 16 KiB"}, 413)
    try:
        if request.url.path.startswith("/api/"):
            auth.throttle("all-" + (request.client.host if request.client else "local"), 600)
        result = await call_next(request)
    except HTTPException as error:
        result = JSONResponse({"detail": error.detail}, error.status_code)
    except Exception:
        result = JSONResponse({"detail": "Service unavailable"}, 503)
    result.headers.update(
        {
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        }
    )
    return result


app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=os.getenv("DG_HOSTS", "127.0.0.1,localhost,testserver").split(","),
)
dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="web")
