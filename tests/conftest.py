"""Shared test fixtures.

Every test uses a fresh in-memory database and a FIXED "now", so time-based rules
give the same result every time the tests run (QR3).
"""

from datetime import datetime

import pytest

from examseat.models import ADMIN, STUDENT, Room, User
from examseat.service import ExamSeatService
from examseat.storage import Database

NOW = datetime(2026, 12, 1, 10, 0)  # Tue 1 Dec 2026, 10:00 Brisbane time


@pytest.fixture
def db():
    database = Database(":memory:")
    database.add_room(Room("HALL", "Exam Hall", 40))
    database.add_room(Room("TINY", "Tiny Room", 2))
    yield database
    database.close()


@pytest.fixture
def service(db):
    return ExamSeatService(db)


@pytest.fixture
def admin():
    return User("A001", "Admin", ADMIN)


@pytest.fixture
def alice():
    return User("S1001", "Alice", STUDENT)


@pytest.fixture
def ben():
    return User("S1002", "Ben", STUDENT)


@pytest.fixture
def chen():
    return User("S1003", "Chen", STUDENT)
