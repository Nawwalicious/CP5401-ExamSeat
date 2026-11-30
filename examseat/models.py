"""Data models for ExamSeat.

These are simple, read-only records. They hold data but contain no rules.
All times are naive datetimes in Brisbane time (see requirements.md, A2).
"""

from dataclasses import dataclass
from datetime import datetime

ADMIN = "admin"
STUDENT = "student"


@dataclass(frozen=True)
class User:
    id: str
    name: str
    role: str  # ADMIN or STUDENT


@dataclass(frozen=True)
class Room:
    id: str
    name: str
    capacity: int


@dataclass(frozen=True)
class ExamSession:
    id: int
    subject_code: str
    room_id: str
    starts_at: datetime
    ends_at: datetime
    booking_opens: datetime
    booking_closes: datetime


@dataclass(frozen=True)
class Booking:
    id: int
    session_id: int
    student_id: str
    subject_code: str
    booked_at: datetime
