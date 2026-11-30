"""SQLite storage for ExamSeat.

This module only saves and loads data. It does not decide what is allowed;
that is the job of rules.py and service.py.

Times are stored as ISO text (e.g. "2026-12-08T09:00:00").
"""

import sqlite3
import threading
from datetime import datetime

from examseat.models import Booking, ExamSession, Room

SCHEMA = """
CREATE TABLE IF NOT EXISTS rooms (
    id        TEXT PRIMARY KEY,
    name      TEXT NOT NULL,
    capacity  INTEGER NOT NULL CHECK (capacity > 0)
);

CREATE TABLE IF NOT EXISTS sessions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_code    TEXT NOT NULL,
    room_id         TEXT NOT NULL REFERENCES rooms(id),
    starts_at       TEXT NOT NULL,
    ends_at         TEXT NOT NULL,
    booking_opens   TEXT NOT NULL,
    booking_closes  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bookings (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id    INTEGER NOT NULL REFERENCES sessions(id),
    student_id    TEXT NOT NULL,
    subject_code  TEXT NOT NULL,
    booked_at     TEXT NOT NULL,
    -- BR3 second guard: the database itself refuses a duplicate subject booking.
    UNIQUE (student_id, subject_code)
);
"""


class Database:
    def __init__(self, path: str = ":memory:"):
        # check_same_thread=False lets Streamlit share one connection between reruns.
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)
        # R2: only one "check the rules, then save" step runs at a time.
        self.lock = threading.Lock()

    def close(self) -> None:
        self.conn.close()

    # ----- rooms ---------------------------------------------------------
    def add_room(self, room: Room) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO rooms (id, name, capacity) VALUES (?, ?, ?)",
                (room.id, room.name, room.capacity),
            )

    def get_room(self, room_id: str) -> Room | None:
        row = self.conn.execute("SELECT * FROM rooms WHERE id = ?", (room_id,)).fetchone()
        return Room(row["id"], row["name"], row["capacity"]) if row else None

    def list_rooms(self) -> list[Room]:
        rows = self.conn.execute("SELECT * FROM rooms ORDER BY id").fetchall()
        return [Room(r["id"], r["name"], r["capacity"]) for r in rows]

    # ----- sessions ------------------------------------------------------
    def add_session(
        self,
        subject_code: str,
        room_id: str,
        starts_at: datetime,
        ends_at: datetime,
        booking_opens: datetime,
        booking_closes: datetime,
    ) -> ExamSession:
        with self.conn:
            cursor = self.conn.execute(
                "INSERT INTO sessions (subject_code, room_id, starts_at, ends_at, "
                "booking_opens, booking_closes) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    subject_code,
                    room_id,
                    starts_at.isoformat(),
                    ends_at.isoformat(),
                    booking_opens.isoformat(),
                    booking_closes.isoformat(),
                ),
            )
        return self.get_session(cursor.lastrowid)

    def get_session(self, session_id: int) -> ExamSession | None:
        row = self.conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        return _row_to_session(row) if row else None

    def list_sessions(self) -> list[ExamSession]:
        rows = self.conn.execute("SELECT * FROM sessions ORDER BY starts_at, id").fetchall()
        return [_row_to_session(r) for r in rows]

    # ----- bookings ------------------------------------------------------
    def add_booking(
        self, session_id: int, student_id: str, subject_code: str, booked_at: datetime
    ) -> Booking:
        with self.conn:
            cursor = self.conn.execute(
                "INSERT INTO bookings (session_id, student_id, subject_code, booked_at) VALUES (?, ?, ?, ?)",
                (session_id, student_id, subject_code, booked_at.isoformat()),
            )
        row = self.conn.execute("SELECT * FROM bookings WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return _row_to_booking(row)

    def count_bookings(self, session_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) AS n FROM bookings WHERE session_id = ?", (session_id,)
        ).fetchone()
        return row["n"]

    def list_bookings_for_session(self, session_id: int) -> list[Booking]:
        rows = self.conn.execute(
            "SELECT * FROM bookings WHERE session_id = ? ORDER BY booked_at, id", (session_id,)
        ).fetchall()
        return [_row_to_booking(r) for r in rows]

    def list_bookings_for_student(self, student_id: str) -> list[Booking]:
        rows = self.conn.execute(
            "SELECT * FROM bookings WHERE student_id = ? ORDER BY booked_at, id", (student_id,)
        ).fetchall()
        return [_row_to_booking(r) for r in rows]


def _row_to_session(row: sqlite3.Row) -> ExamSession:
    return ExamSession(
        id=row["id"],
        subject_code=row["subject_code"],
        room_id=row["room_id"],
        starts_at=datetime.fromisoformat(row["starts_at"]),
        ends_at=datetime.fromisoformat(row["ends_at"]),
        booking_opens=datetime.fromisoformat(row["booking_opens"]),
        booking_closes=datetime.fromisoformat(row["booking_closes"]),
    )


def _row_to_booking(row: sqlite3.Row) -> Booking:
    return Booking(
        id=row["id"],
        session_id=row["session_id"],
        student_id=row["student_id"],
        subject_code=row["subject_code"],
        booked_at=datetime.fromisoformat(row["booked_at"]),
    )
