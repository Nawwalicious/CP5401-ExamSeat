# """Business rules BR1-BR5 for ExamSeat.

# Pure functions only: no database and no Streamlit. Each function gets everything it
# needs as arguments, including the current time ("now"). This keeps every rule easy
# to test on its own (QR3).

# A rule either returns normally (the action is allowed) or raises RuleViolation.
# """

# import re
# from datetime import datetime

# from examseat.errors import RuleViolation
# from examseat.models import Booking, ExamSession

# SUBJECT_CODE_PATTERN = re.compile(r"[A-Z]{2}\d{4}")

# NOT_YET_OPEN = "Not yet open"
# OPEN = "Open"
# CLOSED = "Closed"


# # ---------------------------------------------------------------------------
# # BR5 - Session validity
# # ---------------------------------------------------------------------------
# def validate_session(
#     subject_code: str,
#     starts_at: datetime,
#     ends_at: datetime,
#     booking_opens: datetime,
#     booking_closes: datetime,
# ) -> None:
#     """BR5: check that a new session's subject code and times make sense."""
#     if not SUBJECT_CODE_PATTERN.fullmatch(subject_code):
#         raise RuleViolation("BR5", "Subject code must be two letters followed by four digits, e.g. CP5401.")
#     if ends_at <= starts_at:
#         raise RuleViolation("BR5", "Exam end time must be after the start time.")
#     if booking_opens >= booking_closes:
#         raise RuleViolation("BR5", "The booking window must open before it closes.")
#     if booking_closes > starts_at:
#         raise RuleViolation("BR5", "The booking window must close no later than the exam start.")


# # ---------------------------------------------------------------------------
# # BR4 - Room conflict
# # ---------------------------------------------------------------------------
# def sessions_overlap(start_a: datetime, end_a: datetime, start_b: datetime, end_b: datetime) -> bool:
#     """True if two time ranges overlap.

#     Back-to-back ranges (end_a == start_b) do NOT overlap, so they are allowed in V1.0.
#     """
#     return start_a < end_b and start_b < end_a


# def check_room_available(
#     room_id: str,
#     starts_at: datetime,
#     ends_at: datetime,
#     existing_sessions: list[ExamSession],
# ) -> None:
#     """BR4: a new session must not overlap any existing session in the same room."""
#     for other in existing_sessions:
#         if other.room_id != room_id:
#             continue
#         if sessions_overlap(starts_at, ends_at, other.starts_at, other.ends_at):
#             raise RuleViolation(
#                 "BR4",
#                 f"The room is already used by {other.subject_code} on "
#                 f"{other.starts_at:%d %b %Y} from {other.starts_at:%H:%M} to {other.ends_at:%H:%M}.",
#             )


# # ---------------------------------------------------------------------------
# # BR1 - Booking window
# # ---------------------------------------------------------------------------
# def booking_status(session: ExamSession, now: datetime) -> str:
#     """Return NOT_YET_OPEN, OPEN or CLOSED.

#     Open means booking_opens <= now < booking_closes (opening included, closing excluded).
#     """
#     if now < session.booking_opens:
#         return NOT_YET_OPEN
#     if now < session.booking_closes:
#         return OPEN
#     return CLOSED


# def check_booking_window(session: ExamSession, now: datetime) -> None:
#     """BR1: bookings are only allowed while the booking window is open."""
#     status = booking_status(session, now)
#     if status == NOT_YET_OPEN:
#         raise RuleViolation(
#             "BR1", f"Bookings for this session open on {session.booking_opens:%d %b %Y %H:%M}."
#         )
#     if status == CLOSED:
#         raise RuleViolation(
#             "BR1", f"Bookings for this session closed on {session.booking_closes:%d %b %Y %H:%M}."
#         )


# # ---------------------------------------------------------------------------
# # BR2 - Capacity
# # ---------------------------------------------------------------------------
# def seats_remaining(capacity: int, booked_count: int) -> int:
#     """Seats left in a session (never below zero)."""
#     return max(capacity - booked_count, 0)


# def check_capacity(capacity: int, booked_count: int) -> None:
#     """BR2: a session cannot take more bookings than its room's capacity."""
#     if booked_count >= capacity:
#         raise RuleViolation("BR2", "This session is full.")


# # ---------------------------------------------------------------------------
# # BR3 - One booking per subject
# # ---------------------------------------------------------------------------
# def check_not_already_booked(subject_code: str, student_bookings: list[Booking]) -> None:
#     """BR3: a student may hold only one booking per subject code."""
#     for booking in student_bookings:
#         if booking.subject_code == subject_code:
#             raise RuleViolation("BR3", f"You already have a booking for {subject_code}.")

"""Business rules BR1-BR5 for ExamSeat.

Pure functions only: no database and no Streamlit. Each function gets everything it
needs as arguments, including the current time ("now"). This keeps every rule easy
to test on its own (QR3).

A rule either returns normally (the action is allowed) or raises RuleViolation.
"""

import re
from datetime import datetime, timedelta

from examseat.errors import RuleViolation
from examseat.models import Booking, ExamSession

SUBJECT_CODE_PATTERN = re.compile(r"[A-Z]{2}\d{4}")

NOT_YET_OPEN = "Not yet open"
OPEN = "Open"
CLOSED = "Closed"

# BR4 (changed in V1.1 by CR-001): turnaround time needed between two sessions in the
# same room, for cleaning and invigilator changeover.
ROOM_BUFFER = timedelta(minutes=30)


# ---------------------------------------------------------------------------
# BR5 - Session validity
# ---------------------------------------------------------------------------
def validate_session(
    subject_code: str,
    starts_at: datetime,
    ends_at: datetime,
    booking_opens: datetime,
    booking_closes: datetime,
) -> None:
    """BR5: check that a new session's subject code and times make sense."""
    if not SUBJECT_CODE_PATTERN.fullmatch(subject_code):
        raise RuleViolation("BR5", "Subject code must be two letters followed by four digits, e.g. CP5401.")
    if ends_at <= starts_at:
        raise RuleViolation("BR5", "Exam end time must be after the start time.")
    if booking_opens >= booking_closes:
        raise RuleViolation("BR5", "The booking window must open before it closes.")
    if booking_closes > starts_at:
        raise RuleViolation("BR5", "The booking window must close no later than the exam start.")


# ---------------------------------------------------------------------------
# BR4 - Room conflict (V1.1: with a turnaround buffer, CR-001)
# ---------------------------------------------------------------------------
def sessions_too_close(
    start_a: datetime,
    end_a: datetime,
    start_b: datetime,
    end_b: datetime,
    buffer: timedelta = ROOM_BUFFER,
) -> bool:
    """True if two sessions overlap OR the gap between them is shorter than `buffer`.

    A gap of exactly `buffer` is allowed. With buffer = 0 this is a plain overlap check
    (the V1.0 behaviour, where back-to-back sessions were allowed).
    """
    return start_a < end_b + buffer and start_b < end_a + buffer


def check_room_available(
    room_id: str,
    starts_at: datetime,
    ends_at: datetime,
    existing_sessions: list[ExamSession],
) -> None:
    """BR4: a new session must not overlap, or come within ROOM_BUFFER of, any session in the same room."""
    minutes = int(ROOM_BUFFER.total_seconds() // 60)
    for other in existing_sessions:
        if other.room_id != room_id:
            continue
        if sessions_too_close(starts_at, ends_at, other.starts_at, other.ends_at):
            raise RuleViolation(
                "BR4",
                f"Sessions in the same room need at least {minutes} minutes between them. "
                f"The room is used by {other.subject_code} on "
                f"{other.starts_at:%d %b %Y} from {other.starts_at:%H:%M} to {other.ends_at:%H:%M}.",
            )


# ---------------------------------------------------------------------------
# BR1 - Booking window
# ---------------------------------------------------------------------------
def booking_status(session: ExamSession, now: datetime) -> str:
    """Return NOT_YET_OPEN, OPEN or CLOSED.

    Open means booking_opens <= now < booking_closes (opening included, closing excluded).
    """
    if now < session.booking_opens:
        return NOT_YET_OPEN
    if now < session.booking_closes:
        return OPEN
    return CLOSED


def check_booking_window(session: ExamSession, now: datetime) -> None:
    """BR1: bookings are only allowed while the booking window is open."""
    status = booking_status(session, now)
    if status == NOT_YET_OPEN:
        raise RuleViolation(
            "BR1", f"Bookings for this session open on {session.booking_opens:%d %b %Y %H:%M}."
        )
    if status == CLOSED:
        raise RuleViolation(
            "BR1", f"Bookings for this session closed on {session.booking_closes:%d %b %Y %H:%M}."
        )


# ---------------------------------------------------------------------------
# BR2 - Capacity
# ---------------------------------------------------------------------------
def seats_remaining(capacity: int, booked_count: int) -> int:
    """Seats left in a session (never below zero)."""
    return max(capacity - booked_count, 0)


def check_capacity(capacity: int, booked_count: int) -> None:
    """BR2: a session cannot take more bookings than its room's capacity."""
    if booked_count >= capacity:
        raise RuleViolation("BR2", "This session is full.")


# ---------------------------------------------------------------------------
# BR3 - One booking per subject
# ---------------------------------------------------------------------------
def check_not_already_booked(subject_code: str, student_bookings: list[Booking]) -> None:
    """BR3: a student may hold only one booking per subject code."""
    for booking in student_bookings:
        if booking.subject_code == subject_code:
            raise RuleViolation("BR3", f"You already have a booking for {subject_code}.")