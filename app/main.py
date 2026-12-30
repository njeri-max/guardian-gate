from pathlib import Path
from urllib.parse import urlsplit

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.routers import accounts, authorisations, children, demo, gate, owl, records, screens
from app.services.pickups import Refused

app = FastAPI(title="GuardianGate", description="Keeping school pickups safe")


@app.middleware("http")
async def protect_browsers(request: Request, call_next):
    """Stops other websites from acting as a logged-in person, and limits what pages may load."""
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        origin = request.headers.get("origin")
        if origin and urlsplit(origin).netloc != request.headers.get("host"):
            return JSONResponse({"detail": "Requests from other sites are refused."}, 403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    if settings.secure_cookies:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"
    elif not request.url.path.startswith(("/docs", "/redoc")):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
    return response


@app.exception_handler(Refused)
async def explain_refusal(request: Request, refused: Refused):
    return JSONResponse({"detail": refused.message, "reason": refused.reason}, 409)


api = APIRouter(prefix="/api")
api.include_router(accounts.router)
api.include_router(children.router)
api.include_router(authorisations.router)
api.include_router(gate.router)
api.include_router(records.router)
api.include_router(owl.router)
api.include_router(screens.router)
api.include_router(demo.router)


@api.get("/", tags=["about"])
def welcome():
    return {"message": "Welcome to GuardianGate🛡️"}


app.include_router(api)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/about")
def about():
    return {"project": "GuardianGate", "purpose": "keeping our kids safe"}


@app.get("/version")
def version():
    return {"version": "0.6.0"}


# The built web pages. Any other address opens the app, which shows the right page.
WEB = Path(__file__).parent.parent / "web" / "dist"
if WEB.is_dir():
    app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="assets")

    @app.get("/{page:path}", include_in_schema=False)
    def web_page(page: str):
        if page == "api" or page.startswith("api/"):
            raise HTTPException(404, "Not found.")
        return FileResponse(WEB / "index.html", headers={"Cache-Control": "no-cache"})
