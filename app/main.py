from fastapi import FastAPI

from app.routers import authorisations, children

app = FastAPI(title="GuardianGate", description="Keeping school pickups safe")
app.include_router(children.router)
app.include_router(authorisations.router)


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
    return {"version": "0.1.0"}
