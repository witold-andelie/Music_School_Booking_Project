"""ORM models (Data Mapper): SQLAlchemy classes mapped to the tables of db/01_schema.sql.

The services work with these objects; e.g. lesson.teacher.hourly_rate is translated by the
ORM into a JOIN / extra SELECT.
"""
import enum
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Optional

from sqlalchemy import Enum, ForeignKey, Numeric, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class LessonStatus(enum.Enum):
    booked = "booked"
    completed = "completed"
    cancelled = "cancelled"


class Student(Base):
    __tablename__ = "student"

    student_id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(50))
    last_name: Mapped[str] = mapped_column(String(50))
    email: Mapped[str] = mapped_column(String(100), unique=True)
    birth_date: Mapped[date]


class Teacher(Base):
    __tablename__ = "teacher"

    teacher_id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(50))
    last_name: Mapped[str] = mapped_column(String(50))
    email: Mapped[str] = mapped_column(String(100), unique=True)
    hourly_rate: Mapped[Decimal] = mapped_column(Numeric(8, 2))


class Room(Base):
    __tablename__ = "room"

    room_id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(30), unique=True)
    capacity: Mapped[int]


class Lesson(Base):
    __tablename__ = "lesson"

    lesson_id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("student.student_id"))
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teacher.teacher_id"))
    room_id: Mapped[int] = mapped_column(ForeignKey("room.room_id"))
    start_time: Mapped[datetime]
    duration_min: Mapped[int]
    status: Mapped[LessonStatus] = mapped_column(
        Enum(LessonStatus, native_enum=False, length=10, create_constraint=False),
        default=LessonStatus.booked)

    student: Mapped[Student] = relationship()
    teacher: Mapped[Teacher] = relationship()
    room: Mapped[Room] = relationship()
    payment: Mapped[Optional["Payment"]] = relationship(back_populates="lesson")          # 0..1
    notifications: Mapped[list["Notification"]] = relationship(back_populates="lesson")  # 1..2

    @property
    def end_time(self) -> datetime:
        """OCL  context Lesson::endTime() : DateTime  body: self.startTime + self.durationMin * 60"""
        return self.start_time + timedelta(minutes=self.duration_min)


class Payment(Base):
    __tablename__ = "payment"

    payment_id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lesson.lesson_id"), unique=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    method: Mapped[str] = mapped_column(String(10))
    paid_at: Mapped[datetime]

    lesson: Mapped[Lesson] = relationship(back_populates="payment")


class Notification(Base):
    __tablename__ = "notification"

    notification_id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lesson.lesson_id"))
    type: Mapped[str] = mapped_column(String(12))
    sent_at: Mapped[datetime]

    lesson: Mapped[Lesson] = relationship(back_populates="notifications")
