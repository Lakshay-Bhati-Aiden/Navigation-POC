from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from backend import services
from backend.database import get_db
from backend.schemas import PreferenceUpdate, RecordCreate, RecordOut

router = APIRouter(prefix="/api/signed", tags=["signed cookie"])


def signed_record_id(request: Request) -> int:
    record_id = request.session.get("record_id")
    if record_id is None:
        raise services.SessionNotFound()
    return record_id


@router.post("/record", response_model=RecordOut, status_code=status.HTTP_201_CREATED)
def start_flow(data: RecordCreate, request: Request, db: Session = Depends(get_db)):
    record = services.create_record(db, data)
    request.session["record_id"] = record.id
    return record


@router.get("/record", response_model=RecordOut)
def read_my_record(
    record_id: int = Depends(signed_record_id), db: Session = Depends(get_db)
):
    return services.get_record(db, record_id)


@router.patch("/record/preference", response_model=RecordOut)
def update_my_preference(
    data: PreferenceUpdate,
    record_id: int = Depends(signed_record_id),
    db: Session = Depends(get_db),
):
    return services.set_preference(db, record_id, data.preference)


@router.get("/record/review", response_model=RecordOut)
def review_my_record(
    record_id: int = Depends(signed_record_id), db: Session = Depends(get_db)
):
    return services.get_review(db, record_id)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request):
    request.session.clear()
