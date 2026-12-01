"""Demo data for ExamSeat.

USERS is the simulated login list (requirements.md, A1).
seed_demo_data() fills an empty database with rooms and sessions placed relative to
"now", so the deployed demo always has open, not-yet-open and closed sessions (R3).
"""

from datetime import datetime, timedelta

from examseat.models import ADMIN, STUDENT, Room, User
from examseat.storage import Database

USERS = [
    User("A001", "Dana Reyes (Exam Admin)", ADMIN),
    User("S1001", "Alice Nguyen", STUDENT),
    User("S1002", "Ben Carter", STUDENT),
    User("S1003", "Chen Wei", STUDENT),
]

ROOMS = [
    Room("A1-01", "A1.01 Exam Hall", 40),
    Room("B2-05", "B2.05 Seminar Room", 10),
    Room("C1-02", "C1.02 Quiet Room", 2),  # tiny on purpose: shows BR2 (full) in the demo
]


def _day(now: datetime, days_ahead: int, hour: int, minute: int = 0) -> datetime:
    return (now + timedelta(days=days_ahead)).replace(hour=hour, minute=minute, second=0, microsecond=0)


def seed_demo_data(db: Database, now: datetime) -> None:
    """Add demo rooms and sessions, but only if the database is empty."""
    if db.list_rooms():
        return

    for room in ROOMS:
        db.add_room(room)

    # (subject, room, exam start, exam end, booking opens, booking closes)
    sessions = [
        # Open now. Two sessions in the Exam Hall with exactly the 30-minute buffer (BR4, CR-001).
        ("CP5401", "A1-01", _day(now, 7, 9), _day(now, 7, 12), now - timedelta(days=3), _day(now, 5, 17)),
        (
            "CP5307",
            "A1-01",
            _day(now, 7, 12, 30),
            _day(now, 7, 14, 30),
            now - timedelta(days=3),
            _day(now, 5, 17),
        ),
        # Second CP5401 sitting in the 2-seat Quiet Room: shows BR2 (full) and BR3 (one per subject).
        ("CP5401", "C1-02", _day(now, 8, 9), _day(now, 8, 12), now - timedelta(days=3), _day(now, 6, 17)),
        # Not yet open.
        ("CP5503", "B2-05", _day(now, 14, 13), _day(now, 14, 16), now + timedelta(days=2), _day(now, 12, 17)),
        # Already closed.
        (
            "CP5310",
            "B2-05",
            _day(now, 1, 14),
            _day(now, 1, 16),
            now - timedelta(days=10),
            now - timedelta(hours=1),
        ),
    ]
    created = []
    for subject, room_id, starts, ends, opens, closes in sessions:
        created.append(db.add_session(subject, room_id, starts, ends, opens, closes))

    # One seat in the Quiet Room is already taken, so one more booking fills it.
    quiet_room_session = created[2]
    db.add_booking(quiet_room_session.id, "S1003", "CP5401", now - timedelta(days=1))