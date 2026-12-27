"""Service layer: the business rules of booking and paying for a lesson.

Patterns: Service Layer (BookingService, PaymentService) and Strategy (PaymentStrategy with
CardPayment, CashPayment).  The services get their repositories in the constructor (main.py).
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

from models import Lesson, LessonStatus, Notification, Payment

if TYPE_CHECKING:
    from repositories import LessonRepository, NotificationRepository, PaymentRepository

log = logging.getLogger("musicschool")

ALLOWED_DURATIONS = {30, 45, 60, 90}
SCHOOL_TZ = ZoneInfo("Europe/Prague")


def now() -> datetime:
    """Current local time of the school. Lesson times are stored without a time zone, as Prague local
    time, so they must not be compared with the clock of the container (UTC)."""
    return datetime.now(SCHOOL_TZ).replace(tzinfo=None)


# --- pure functions (lambda calculus, see diagrams/supplementary/README.md) ---

def price(rate: Decimal, duration_min: int) -> Decimal:
    """price = λr.λd. (r × d) / 60"""
    return rate * duration_min / 60


def overlaps(start_a: datetime, duration_a: int, start_b: datetime, duration_b: int) -> bool:
    """overlap = λa.λb. (start a < end b) ∧ (start b < end a),  end = λx. start x + duration x"""
    end_a = start_a + timedelta(minutes=duration_a)
    end_b = start_b + timedelta(minutes=duration_b)
    return start_a < end_b and start_b < end_a


class InvalidRequestError(Exception):
    """The request itself is invalid (duration, start in the past, payment method); the API answers 422."""


class ConflictError(Exception):
    """The current state does not allow the action (busy room / teacher / student, wrong lesson status);
    the API answers 409 with the reason."""


class NotFoundError(Exception):
    """The lesson does not exist; the API answers 404."""


# --- Strategy: one class per payment method ---

class PaymentStrategy(ABC):
    method: str

    @abstractmethod
    def pay(self, amount: Decimal) -> bool:
        """Take the money; True if the payment was accepted."""


class CardPayment(PaymentStrategy):
    method = "card"

    def pay(self, amount: Decimal) -> bool:
        log.info("payment gateway: card payment of %s CZK accepted", amount)  # external system
        return True


class CashPayment(PaymentStrategy):
    method = "cash"

    def pay(self, amount: Decimal) -> bool:
        log.info("cash payment of %s CZK at the reception", amount)
        return True


STRATEGIES = {s.method: s for s in (CardPayment(), CashPayment())}


# --- services ---

class BookingService:
    def __init__(self, lessons: LessonRepository, notifications: NotificationRepository):
        self.lessons = lessons
        self.notifications = notifications

    def schedule(self, start: date | None = None) -> list[dict]:
        """Booked lessons of one week from `start` (default today)."""
        return self.lessons.upcoming(start or now().date())

    def book(self, student_id: int, teacher_id: int, room_id: int, start_time: datetime,
             duration_min: int) -> Lesson:
        if duration_min not in ALLOWED_DURATIONS:
            raise InvalidRequestError("duration must be 30, 45, 60 or 90 minutes")
        if start_time <= now():
            raise InvalidRequestError("a lesson can be booked only in the future")
        for name, column, value in (("room", "room_id", room_id), ("teacher", "teacher_id", teacher_id),
                                    ("student", "student_id", student_id)):
            if self.lessons.overlapping(column, value, start_time, duration_min):
                raise ConflictError(f"the {name} is not free at this time")
        lesson = self.lessons.add(Lesson(student_id=student_id, teacher_id=teacher_id, room_id=room_id,
                                         start_time=start_time, duration_min=duration_min,
                                         status=LessonStatus.booked))
        self._notify(lesson, "booking")
        return lesson

    def cancel(self, lesson_id: int) -> Lesson:
        lesson = self._get(lesson_id)
        if lesson.status != LessonStatus.booked:
            raise ConflictError("only a booked lesson can be cancelled")
        if lesson.start_time <= now():
            raise ConflictError("the lesson has already started")
        lesson.status = LessonStatus.cancelled
        self._notify(lesson, "cancellation")
        return lesson

    def complete(self, lesson_id: int) -> Lesson:
        lesson = self._get(lesson_id)
        if lesson.status != LessonStatus.booked:
            raise ConflictError("only a booked lesson can be completed")
        if lesson.start_time > now():
            raise ConflictError("the lesson has not started yet")
        lesson.status = LessonStatus.completed
        return lesson

    def _get(self, lesson_id: int) -> Lesson:
        lesson = self.lessons.get(lesson_id)
        if lesson is None:
            raise NotFoundError(f"lesson {lesson_id} does not exist")
        return lesson

    def _notify(self, lesson: Lesson, type: str) -> None:
        """Save the notification and send the e-mail (external e-mail service)."""
        self.notifications.add(Notification(lesson=lesson, type=type, sent_at=now()))
        log.info("e-mail service: %s e-mail to %s (lesson %s)", type, lesson.student.email, lesson.lesson_id)


class PaymentService:
    def __init__(self, lessons: LessonRepository, payments: PaymentRepository):
        self.lessons = lessons
        self.payments = payments

    def pay(self, lesson_id: int, method: str) -> Payment:
        lesson = self.lessons.get(lesson_id)
        if lesson is None:
            raise NotFoundError(f"lesson {lesson_id} does not exist")
        if lesson.status != LessonStatus.completed or lesson.payment is not None:
            raise ConflictError("only a completed lesson that is not paid yet can be paid")
        strategy = STRATEGIES.get(method)
        if strategy is None:
            raise InvalidRequestError(f"unknown payment method '{method}'")
        # OCL postcondition of pay: the amount is correct at the moment of payment, rounded to 0.01 (half up)
        amount = price(lesson.teacher.hourly_rate, lesson.duration_min).quantize(Decimal("0.01"), ROUND_HALF_UP)
        if not strategy.pay(amount):
            raise ConflictError("the payment was not accepted")
        return self.payments.add(Payment(lesson=lesson, amount=amount, method=strategy.method,
                                         paid_at=now()))
