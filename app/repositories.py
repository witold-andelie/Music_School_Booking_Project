"""Repositories (data access): they hide SQL / ORM from the business logic in services.py."""
from datetime import date, datetime, timedelta

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from models import Lesson, LessonStatus, Notification, Payment
from services import overlaps

# SQL query Q1 (section 5) as plain SQL: the week is a parameter, lesson_id is added for the web page
UPCOMING = text("""
SELECT l.start_time, s.first_name || ' ' || s.last_name AS student,
       t.last_name AS teacher, r.name AS room, l.duration_min AS min, l.lesson_id
FROM lesson l
JOIN student s ON s.student_id = l.student_id
JOIN teacher t ON t.teacher_id = l.teacher_id
JOIN room    r ON r.room_id    = l.room_id
WHERE l.status = 'booked'
  AND l.start_time >= :start AND l.start_time < :end
ORDER BY l.start_time, r.name
""")

LONGEST_LESSON = timedelta(minutes=90)


class LessonRepository:
    # columns that can be checked for a conflict: room, teacher and student of a lesson
    COLUMNS = {"room_id": Lesson.room_id, "teacher_id": Lesson.teacher_id, "student_id": Lesson.student_id}

    def __init__(self, db: Session):
        self.db = db

    def get(self, id: int) -> Lesson | None:
        return self.db.get(Lesson, id)

    def add(self, l: Lesson) -> Lesson:
        self.db.add(l)
        self.db.flush()  # INSERT now, so that lesson_id is known
        return l

    def overlapping(self, column: str, value: int, start: datetime, dur: int) -> bool:
        """True if an active lesson with lesson.<column> = value overlaps the new lesson.

        any (λl. active l ∧ overlap new l) lessons - the database returns the active lessons that
        start inside the window (index on (room_id, start_time) etc.), overlaps() decides.
        """
        candidates = self.db.scalars(select(Lesson).where(
            self.COLUMNS[column] == value,
            Lesson.status != LessonStatus.cancelled,
            Lesson.start_time > start - LONGEST_LESSON,
            Lesson.start_time < start + timedelta(minutes=dur)))
        return any(overlaps(l.start_time, l.duration_min, start, dur) for l in candidates)

    def upcoming(self, start: date, days: int = 7) -> list[dict]:
        """Booked lessons from the given day on (one week) - query Q1."""
        rows = self.db.execute(UPCOMING, {"start": start, "end": start + timedelta(days=days)})
        return [dict(row._mapping) for row in rows]


class PaymentRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, p: Payment) -> Payment:
        self.db.add(p)
        self.db.flush()
        return p


class NotificationRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, n: Notification) -> Notification:
        self.db.add(n)
        self.db.flush()
        return n
