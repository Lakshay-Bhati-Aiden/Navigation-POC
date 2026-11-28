"""Method 4: no id in the URL. The session cookie tells the server which record is yours."""

from fastapi import APIRouter, Cookie, Depends, Response, status
from sqlalchemy.orm import Session

from backend import services
from backend.database import get_db
from backend.models import NavSession
from backend.schemas import PreferenceUpdate, RecordCreate, RecordOut

COOKIE_NAME = "nav_session"

router = APIRouter(prefix="/api/session", tags=["cookie session"])


@router.post("/record", response_model=RecordOut, status_code=status.HTTP_201_CREATED)
def start_flow(data: RecordCreate, response: Response, db: Session = Depends(get_db)):
    record = services.create_record(db, data)
    user_session = services.create_session(db, record.id)
    response.set_cookie(
        key=COOKIE_NAME,
        value=user_session.token,
        max_age=int(services.SESSION_LIFETIME.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=False,  # must be True in production (HTTPS only)
    )
    return record


def current_session(
    token: str | None = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
) -> NavSession:
    return services.get_valid_session(db, token)


@router.get("/record", response_model=RecordOut)
def read_my_record(
    user_session: NavSession = Depends(current_session), db: Session = Depends(get_db)
):
    return services.get_record(db, user_session.record_id)


@router.patch("/record/preference", response_model=RecordOut)
def update_my_preference(
    data: PreferenceUpdate,
    user_session: NavSession = Depends(current_session),
    db: Session = Depends(get_db),
):
    return services.set_preference(db, user_session.record_id, data.preference)


@router.get("/record/review", response_model=RecordOut)
def review_my_record(
    user_session: NavSession = Depends(current_session), db: Session = Depends(get_db)
):
    return services.get_review(db, user_session.record_id)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    token: str | None = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
):
    services.delete_session(db, token)
    response.delete_cookie(COOKIE_NAME)
