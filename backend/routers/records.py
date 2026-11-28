"""Methods 1-3: the page sends the record id in the URL path (/api/records/7)."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend import services
from backend.database import get_db
from backend.schemas import PreferenceUpdate, RecordCreate, RecordOut

router = APIRouter(prefix="/api/records", tags=["records"])


@router.post("", response_model=RecordOut, status_code=status.HTTP_201_CREATED)
def create_record(data: RecordCreate, db: Session = Depends(get_db)):
    return services.create_record(db, data)


@router.get("/{record_id}", response_model=RecordOut)
def read_record(record_id: int, db: Session = Depends(get_db)):
    return services.get_record(db, record_id)


@router.patch("/{record_id}/preference", response_model=RecordOut)
def update_preference(
    record_id: int, data: PreferenceUpdate, db: Session = Depends(get_db)
):
    return services.set_preference(db, record_id, data.preference)


@router.get("/{record_id}/review", response_model=RecordOut)
def review_record(record_id: int, db: Session = Depends(get_db)):
    return services.get_review(db, record_id)
