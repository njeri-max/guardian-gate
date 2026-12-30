from urllib.parse import urlsplit

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse

from app.routers import accounts, authorisations, children, gate, records
from app.services.pickups import Refused

app = FastAPI(title="GuardianGate", description="Keeping school pickups safe")


@app.middleware("http")
async def refuse_other_websites(request: Request, call_next):
    """Stops another website from making a logged-in person's browser change things here."""
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        origin = request.headers.get("origin")
        if origin and urlsplit(origin).netloc != request.headers.get("host"):
            return JSONResponse({"detail": "Requests from other sites are refused."}, 403)
    return await call_next(request)


@app.exception_handler(Refused)
async def explain_refusal(request: Request, refused: Refused):
    return JSONResponse({"detail": refused.message, "reason": refused.reason}, 409)


api = APIRouter(prefix="/api")
api.include_router(accounts.router)
api.include_router(children.router)
api.include_router(authorisations.router)
api.include_router(gate.router)
api.include_router(records.router)
app.include_router(api)


@app.get("/")
def welcome():
    return {"message": "Welcome to GuardianGate🛡️"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/about")
def about():
    return {"project": "GuardianGate", "purpose": "keeping our kids safe"}


@app.get("/version")
def version():
    return {"version": "0.3.0"}
