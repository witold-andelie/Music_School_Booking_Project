"""REST API controllers (FastAPI).  One request = one database session = one transaction."""
import logging
import os
from datetime import date

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, NaiveDatetime
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from models import Lesson, Payment
from repositories import LessonRepository, NotificationRepository, PaymentRepository
from services import BookingService, ConflictError, InvalidRequestError, NotFoundError, PaymentService

logging.basicConfig(level=logging.INFO)

engine = create_engine(os.environ["DATABASE_URL"])
SessionLocal = sessionmaker(engine, expire_on_commit=False)

app = FastAPI(title="Music School Booking API")


def get_db():
    with SessionLocal() as db:  # not committed = rolled back
        yield db


class BookingRequest(BaseModel):
    student_id: int
    teacher_id: int
    room_id: int
    start_time: NaiveDatetime
    duration_min: int


class PaymentRequest(BaseModel):
    method: str


def lesson_json(l: Lesson) -> dict:
    return {"lesson_id": l.lesson_id, "student_id": l.student_id, "teacher_id": l.teacher_id,
            "room_id": l.room_id, "start_time": l.start_time, "duration_min": l.duration_min,
            "status": l.status.value}


def payment_json(p: Payment) -> dict:
    return {"payment_id": p.payment_id, "lesson_id": p.lesson_id, "amount": p.amount,
            "method": p.method, "paid_at": p.paid_at}


@app.exception_handler(InvalidRequestError)
def invalid(request: Request, exc: InvalidRequestError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(ConflictError)
def conflict(request: Request, exc: ConflictError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(NotFoundError)
def not_found(request: Request, exc: NotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


RESOURCE_CONSTRAINTS = {"lesson_room_free": "room", "lesson_teacher_free": "teacher", "lesson_student_free": "student"}


@app.exception_handler(IntegrityError)
def integrity(request: Request, exc: IntegrityError):
    # a student / teacher / room that does not exist (foreign key violation) makes the request invalid: 422;
    # an overlap refused by an exclusion constraint (two bookings at the same moment) and any other
    # violated constraint are conflicts with the stored data: 409
    code = getattr(exc.orig, "pgcode", None)
    constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
    if code == "23P01" and constraint in RESOURCE_CONSTRAINTS:
        return JSONResponse(status_code=409, content={"detail": f"the {RESOURCE_CONSTRAINTS[constraint]} is not free at this time"})
    status = 422 if code == "23503" else 409
    return JSONResponse(status_code=status, content={"detail": str(exc.orig).splitlines()[0]})


@app.get("/api/schedule")
def schedule(start: date | None = None, db: Session = Depends(get_db)):
    """Booked lessons of one week from `start` (default today)."""
    return BookingService(LessonRepository(db), NotificationRepository(db)).schedule(start)


@app.post("/api/lessons", status_code=201)
def book(req: BookingRequest, db: Session = Depends(get_db)):
    service = BookingService(LessonRepository(db), NotificationRepository(db))
    lesson = service.book(req.student_id, req.teacher_id, req.room_id, req.start_time, req.duration_min)
    db.commit()
    return lesson_json(lesson)


@app.post("/api/lessons/{lesson_id}/cancel")
def cancel(lesson_id: int, db: Session = Depends(get_db)):
    lesson = BookingService(LessonRepository(db), NotificationRepository(db)).cancel(lesson_id)
    db.commit()
    return lesson_json(lesson)


@app.post("/api/lessons/{lesson_id}/complete")
def complete(lesson_id: int, db: Session = Depends(get_db)):
    lesson = BookingService(LessonRepository(db), NotificationRepository(db)).complete(lesson_id)
    db.commit()
    return lesson_json(lesson)


@app.post("/api/lessons/{lesson_id}/payment", status_code=201)
def pay(lesson_id: int, req: PaymentRequest, db: Session = Depends(get_db)):
    payment = PaymentService(LessonRepository(db), PaymentRepository(db)).pay(lesson_id, req.method)
    db.commit()
    return payment_json(payment)
