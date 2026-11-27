from sqlalchemy.orm import Session

from backend.models import NavRecord
from backend.schemas import RecordCreate


class RecordNotFound(Exception):
    """No record with this id exists."""


class StepNotAllowed(Exception):
    """The user tried to skip ahead in the flow."""


def create_record(db: Session, data: RecordCreate) -> NavRecord:
    record = NavRecord(name=data.name, email=data.email)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_record(db: Session, record_id: int) -> NavRecord:
    record = db.get(NavRecord, record_id)
    if record is None:
        raise RecordNotFound(record_id)
    return record


def set_preference(db: Session, record_id: int, preference: str) -> NavRecord:
    record = get_record(db, record_id)
    record.preference = preference
    db.commit()
    db.refresh(record)
    return record


def get_review(db: Session, record_id: int) -> NavRecord:
    record = get_record(db, record_id)
    if record.preference is None:
        raise StepNotAllowed("Choose a preference before reviewing.")
    return record
