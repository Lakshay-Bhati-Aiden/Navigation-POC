from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend import models  # noqa: F401  (registers the tables)
from backend import services
from backend.database import Base, engine
from backend.routers import records

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Navigation POC")


@app.exception_handler(services.RecordNotFound)
def record_not_found(request: Request, exc: services.RecordNotFound):
    return JSONResponse(status_code=404, content={"detail": "Record not found"})


@app.exception_handler(services.StepNotAllowed)
def step_not_allowed(request: Request, exc: services.StepNotAllowed):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.get("/api/health")
def health():
    return {"status": "ok"}


app.include_router(records.router)
