"""Business rules and database work (step guards, sessions). Knows nothing about HTTP."""

import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from backend.models import NavRecord, NavSession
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


SESSION_LIFETIME = timedelta(minutes=30)


class SessionNotFound(Exception):
    """No valid (existing, unexpired) session for this cookie."""


def create_session(db: Session, record_id: int) -> NavSession:
    user_session = NavSession(
        token=secrets.token_urlsafe(32),
        record_id=record_id,
        expires_at=datetime.now(timezone.utc) + SESSION_LIFETIME,
    )
    db.add(user_session)
    db.commit()
    return user_session


def get_valid_session(db: Session, token: str | None) -> NavSession:
    if not token:
        raise SessionNotFound()
    user_session = db.get(NavSession, token)
    if user_session is None or user_session.expires_at <= datetime.now(timezone.utc):
        raise SessionNotFound()
    return user_session


def delete_session(db: Session, token: str | None) -> None:
    if not token:
        return
    user_session = db.get(NavSession, token)
    if user_session is not None:
        db.delete(user_session)
        db.commit()
