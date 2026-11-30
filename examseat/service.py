"""Service layer for ExamSeat.

Each public method is one thing a user can do (FR1-FR3). A method:
  1. checks the user's role (QR2 - Integrity),
  2. checks the business rules (rules.py, BR1-BR5),
  3. only then saves to the database.

The Streamlit UI calls these methods and nothing else, so the rules cannot be
skipped by the UI.
"""

import sqlite3
from dataclasses import dataclass
from datetime import datetime

from examseat import rules
from examseat.errors import NotFound, PermissionDenied, RuleViolation
from examseat.models import ADMIN, STUDENT, Booking, ExamSession, Room, User
from examseat.storage import Database


@dataclass(frozen=True)
class TimetableRow:
    """One line of the timetable (FR2)."""

    session: ExamSession
    room_name: str
    capacity: int
    seats_remaining: int
    status: str


def _require_role(user: User, role: str, action: str) -> None:
    """QR2: stop the action unless the user has the required role."""
    if user.role != role:
        raise PermissionDenied(f"Only a {role} can {action}.")


class ExamSeatService:
    def __init__(self, db: Database):
        self.db = db

    def rooms(self) -> list[Room]:
        return self.db.list_rooms()

    # ----- FR1: create exam session (Exam Admin) -------------------------
    def create_session(
        self,
        user: User,
        subject_code: str,
        room_id: str,
        starts_at: datetime,
        ends_at: datetime,
        booking_opens: datetime,
        booking_closes: datetime,
    ) -> ExamSession:
        _require_role(user, ADMIN, "create exam sessions")

        subject_code = subject_code.strip().upper()
        if self.db.get_room(room_id) is None:
            raise NotFound(f"Room '{room_id}' does not exist.")

        rules.validate_session(subject_code, starts_at, ends_at, booking_opens, booking_closes)

        with self.db.lock:
            rules.check_room_available(room_id, starts_at, ends_at, self.db.list_sessions())
            return self.db.add_session(
                subject_code, room_id, starts_at, ends_at, booking_opens, booking_closes
            )

    # ----- FR2: view timetable (both roles) ------------------------------
    def timetable(self, now: datetime) -> list[TimetableRow]:
        rows = []
        for session in self.db.list_sessions():
            room = self.db.get_room(session.room_id)
            booked = self.db.count_bookings(session.id)
            rows.append(
                TimetableRow(
                    session=session,
                    room_name=room.name,
                    capacity=room.capacity,
                    seats_remaining=rules.seats_remaining(room.capacity, booked),
                    status=rules.booking_status(session, now),
                )
            )
        return rows

    def roster(self, user: User, session_id: int) -> list[Booking]:
        """FR2 (admin only): who has booked a session."""
        _require_role(user, ADMIN, "view session rosters")
        if self.db.get_session(session_id) is None:
            raise NotFound(f"Exam session {session_id} does not exist.")
        return self.db.list_bookings_for_session(session_id)

    # ----- FR3: book a seat (Student) ------------------------------------
    def book_seat(self, user: User, session_id: int, now: datetime) -> Booking:
        _require_role(user, STUDENT, "book exam seats")

        session = self.db.get_session(session_id)
        if session is None:
            raise NotFound(f"Exam session {session_id} does not exist.")
        room = self.db.get_room(session.room_id)

        with self.db.lock:
            rules.check_booking_window(session, now)  # BR1
            rules.check_not_already_booked(  # BR3
                session.subject_code, self.db.list_bookings_for_student(user.id)
            )
            rules.check_capacity(room.capacity, self.db.count_bookings(session.id))  # BR2
            try:
                return self.db.add_booking(session.id, user.id, session.subject_code, now)
            except sqlite3.IntegrityError:
                # BR3 second guard: the database UNIQUE constraint caught a duplicate.
                raise RuleViolation(
                    "BR3", f"You already have a booking for {session.subject_code}."
                ) from None

    def my_bookings(self, user: User) -> list[tuple[Booking, ExamSession]]:
        """QR2: a user only ever sees their own bookings."""
        result = []
        for booking in self.db.list_bookings_for_student(user.id):
            result.append((booking, self.db.get_session(booking.session_id)))
        return result
