"""ExamSeat - Streamlit user interface.

This file only displays data and collects input. Every action goes through
ExamSeatService, which enforces roles (QR2) and business rules (BR1-BR5).
Run locally with:  streamlit run app.py
"""

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import streamlit as st

from examseat import __version__
from examseat.errors import ExamSeatError
from examseat.models import ADMIN
from examseat.seed import USERS, seed_demo_data
from examseat.service import ExamSeatService
from examseat.storage import Database

BRISBANE = ZoneInfo("Australia/Brisbane")


def now_brisbane() -> datetime:
    """Current Brisbane time as a naive datetime.

    R1: the cloud server's clock runs in UTC, so we always convert to Brisbane time
    explicitly instead of using datetime.now() on its own.
    """
    return datetime.now(BRISBANE).replace(tzinfo=None, microsecond=0)


@st.cache_resource
def get_service() -> ExamSeatService:
    """Create the database and service once and share it between reruns."""
    db = Database("examseat.db")
    seed_demo_data(db, now_brisbane())
    return ExamSeatService(db)


def flash(kind: str, message: str) -> None:
    """Remember a message, then rerun so tables show the new data."""
    st.session_state["flash"] = (kind, message)
    st.rerun()


def show_flash() -> None:
    if "flash" in st.session_state:
        kind, message = st.session_state.pop("flash")
        getattr(st, kind)(message)


def session_label(row) -> str:
    s = row.session
    return (
        f"#{s.id} · {s.subject_code} · {s.starts_at:%a %d %b %H:%M} · "
        f"{row.room_name} · {row.status} · {row.seats_remaining} seat(s) left"
    )


def show_timetable(service: ExamSeatService, now: datetime) -> list:
    rows = service.timetable(now)
    table = [
        {
            "ID": r.session.id,
            "Subject": r.session.subject_code,
            "Date": f"{r.session.starts_at:%a %d %b %Y}",
            "Time": f"{r.session.starts_at:%H:%M}–{r.session.ends_at:%H:%M}",
            "Room": r.room_name,
            "Booking window": (
                f"{r.session.booking_opens:%d %b %H:%M} → {r.session.booking_closes:%d %b %H:%M}"
            ),
            "Status": r.status,
            "Seats left": f"{r.seats_remaining} / {r.capacity}",
        }
        for r in rows
    ]
    if table:
        st.dataframe(table, hide_index=True)
    else:
        st.info("No exam sessions scheduled yet.")
    return rows


# ---------------------------------------------------------------------------
# Exam Admin screens
# ---------------------------------------------------------------------------
def admin_view(service: ExamSeatService, user, now: datetime) -> None:
    tab_timetable, tab_create, tab_roster = st.tabs(["Timetable", "Create exam session", "Rosters"])

    with tab_timetable:
        show_timetable(service, now)

    with tab_create:
        st.subheader("FR1 · Create an exam session")
        with st.form("create_session"):
            subject = st.text_input("Subject code", placeholder="e.g. CP5401")
            room = st.selectbox(
                "Room",
                service.rooms(),
                format_func=lambda r: f"{r.name} (capacity {r.capacity})",
            )
            c1, c2, c3 = st.columns(3)
            exam_date = c1.date_input("Exam date", value=now.date() + timedelta(days=14))
            start_t = c2.time_input("Exam start", value=time(9, 0))
            end_t = c3.time_input("Exam end", value=time(12, 0))
            c4, c5 = st.columns(2)
            opens_d = c4.date_input("Booking opens (date)", value=now.date())
            opens_t = c4.time_input("Booking opens (time)", value=time(9, 0))
            closes_d = c5.date_input("Booking closes (date)", value=now.date() + timedelta(days=12))
            closes_t = c5.time_input("Booking closes (time)", value=time(17, 0))
            submitted = st.form_submit_button("Create session")

        if submitted:
            try:
                created = service.create_session(
                    user,
                    subject,
                    room.id,
                    datetime.combine(exam_date, start_t),
                    datetime.combine(exam_date, end_t),
                    datetime.combine(opens_d, opens_t),
                    datetime.combine(closes_d, closes_t),
                )
                flash(
                    "success",
                    f"Created session #{created.id}: {created.subject_code} "
                    f"on {created.starts_at:%a %d %b %Y %H:%M}.",
                )
            except ExamSeatError as error:
                st.error(str(error))

    with tab_roster:
        st.subheader("FR2 · Session roster")
        rows = service.timetable(now)
        if not rows:
            st.info("No exam sessions scheduled yet.")
            return
        chosen = st.selectbox("Exam session", rows, format_func=session_label)
        bookings = service.roster(user, chosen.session.id)
        if bookings:
            st.dataframe(
                [
                    {"Student ID": b.student_id, "Booked at": f"{b.booked_at:%d %b %Y %H:%M}"}
                    for b in bookings
                ],
                hide_index=True,
            )
        else:
            st.info("No bookings yet for this session.")


# ---------------------------------------------------------------------------
# Student screens
# ---------------------------------------------------------------------------
def student_view(service: ExamSeatService, user, now: datetime) -> None:
    tab_book, tab_mine = st.tabs(["Timetable & booking", "My bookings"])

    with tab_book:
        st.subheader("FR3 · Book a seat")
        rows = service.timetable(now)
        if rows:
            chosen = st.selectbox("Exam session", rows, format_func=session_label)
            if st.button("Book seat", type="primary"):
                try:
                    booking = service.book_seat(user, chosen.session.id, now)
                    flash(
                        "success",
                        f"Booked: {booking.subject_code}, session #{booking.session_id}.",
                    )
                except ExamSeatError as error:
                    st.error(str(error))
        st.subheader("FR2 · Exam timetable")
        show_timetable(service, now)

    with tab_mine:
        mine = service.my_bookings(user)
        if mine:
            st.dataframe(
                [
                    {
                        "Subject": s.subject_code,
                        "Session": f"#{s.id}",
                        "Exam": f"{s.starts_at:%a %d %b %Y %H:%M}–{s.ends_at:%H:%M}",
                        "Booked at": f"{b.booked_at:%d %b %Y %H:%M}",
                    }
                    for b, s in mine
                ],
                hide_index=True,
            )
        else:
            st.info("You have no bookings yet.")


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(page_title="ExamSeat", page_icon="📝", layout="wide")
    service = get_service()
    now = now_brisbane()

    with st.sidebar:
        st.title("ExamSeat")
        st.caption(f"Version {__version__}")
        user = st.selectbox(
            "Simulated login",
            USERS,
            format_func=lambda u: f"{u.name} · {u.id}",
        )
        st.caption(
            "Real authentication is out of scope (requirements.md, A1). "
            "Role permissions are still enforced and tested (QR2)."
        )
        st.write(f"Brisbane time: **{now:%a %d %b %Y, %H:%M}**")

    st.title("ExamSeat · Proctored exam room booking")
    show_flash()

    if user.role == ADMIN:
        admin_view(service, user, now)
    else:
        student_view(service, user, now)


main()
