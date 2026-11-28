"""App wiring: create tables, turn business errors into status codes,
attach the API routers, and serve the HTML pages."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend import models  # noqa: F401  (registers the tables)
from backend import services
from backend.database import Base, engine
from backend.routers import records, session_flow

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Navigation POC")


@app.exception_handler(services.RecordNotFound)
def record_not_found(request: Request, exc: services.RecordNotFound):
    return JSONResponse(status_code=404, content={"detail": "Record not found"})


@app.exception_handler(services.StepNotAllowed)
def step_not_allowed(request: Request, exc: services.StepNotAllowed):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(services.SessionNotFound)
def session_not_found(request: Request, exc: services.SessionNotFound):
    return JSONResponse(status_code=401, content={"detail": "No valid session. Please start again."})


app.include_router(records.router)
app.include_router(session_flow.router)

# Must stay last: a mount at "/" matches every path not handled above.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
