# """Integration tests for the service layer (service.py + storage.py + rules.py).

# These check whole user actions (FR1-FR3) against a real (in-memory) SQLite database,
# including role permissions (QR2) and "a rejected action changes nothing" (AC3.5).
# """

# from datetime import datetime, timedelta

# import pytest

# from examseat import rules
# from examseat.errors import NotFound, PermissionDenied, RuleViolation
# from examseat.seed import ROOMS, USERS, seed_demo_data
# from examseat.storage import Database
# from tests.conftest import NOW

# EXAM_DAY = NOW + timedelta(days=9)  # 10 Dec 2026


# def create(
#     service,
#     admin,
#     subject="CP5401",
#     room="HALL",
#     start_hour=9,
#     end_hour=12,
#     opens=NOW - timedelta(days=1),
#     closes=NOW + timedelta(days=7),
# ):
#     """Helper: admin creates a session on EXAM_DAY with a window that is open at NOW."""
#     return service.create_session(
#         admin,
#         subject,
#         room,
#         EXAM_DAY.replace(hour=start_hour),
#         EXAM_DAY.replace(hour=end_hour),
#         opens,
#         closes,
#     )


# # ---------------------------------------------------------------------------
# # FR1 - Create exam session
# # ---------------------------------------------------------------------------
# class TestFR1CreateSession:
#     def test_ac1_1_valid_session_appears_on_timetable(self, service, admin):
#         session = create(service, admin)
#         rows = service.timetable(NOW)
#         assert [r.session.id for r in rows] == [session.id]
#         assert rows[0].seats_remaining == 40
#         assert rows[0].status == rules.OPEN

#     def test_subject_code_is_trimmed_and_upper_cased(self, service, admin):
#         session = create(service, admin, subject="  cp5401 ")
#         assert session.subject_code == "CP5401"

#     def test_ac1_2_invalid_times_are_rejected_and_not_saved(self, service, admin):
#         with pytest.raises(RuleViolation) as error:
#             create(service, admin, start_hour=12, end_hour=9)
#         assert error.value.rule_id == "BR5"
#         assert service.timetable(NOW) == []

#     def test_ac1_3_overlap_in_same_room_is_rejected_and_not_saved(self, service, admin):
#         create(service, admin, start_hour=9, end_hour=12)
#         with pytest.raises(RuleViolation) as error:
#             create(service, admin, subject="CP5307", start_hour=11, end_hour=13)
#         assert error.value.rule_id == "BR4"
#         assert len(service.timetable(NOW)) == 1

#     def test_back_to_back_in_same_room_is_allowed(self, service, admin):
#         create(service, admin, start_hour=9, end_hour=12)
#         create(service, admin, subject="CP5307", start_hour=12, end_hour=14)
#         assert len(service.timetable(NOW)) == 2

#     def test_room_list_offered_to_admin(self, service):
#         assert [r.id for r in service.rooms()] == ["HALL", "TINY"]

#     def test_unknown_room_is_rejected(self, service, admin):
#         with pytest.raises(NotFound):
#             create(service, admin, room="NOPE")

#     def test_qr2_student_cannot_create_session(self, service, alice):
#         with pytest.raises(PermissionDenied):
#             create(service, alice)


# # ---------------------------------------------------------------------------
# # FR2 - View timetable and rosters
# # ---------------------------------------------------------------------------
# class TestFR2Timetable:
#     def test_timetable_is_sorted_by_start_time(self, service, admin):
#         later = create(service, admin, subject="CP5307", start_hour=13, end_hour=15)
#         earlier = create(service, admin, subject="CP5401", start_hour=9, end_hour=12)
#         assert [r.session.id for r in service.timetable(NOW)] == [earlier.id, later.id]

#     def test_ac2_1_seats_remaining_drops_after_booking(self, service, admin, alice):
#         session = create(service, admin, room="TINY")
#         service.book_seat(alice, session.id, NOW)
#         assert service.timetable(NOW)[0].seats_remaining == 1

#     def test_ac2_2_status_follows_the_clock(self, service, admin):
#         create(service, admin, opens=NOW + timedelta(days=1), closes=NOW + timedelta(days=5))
#         assert service.timetable(NOW)[0].status == rules.NOT_YET_OPEN
#         assert service.timetable(NOW + timedelta(days=2))[0].status == rules.OPEN
#         assert service.timetable(NOW + timedelta(days=6))[0].status == rules.CLOSED

#     def test_admin_sees_roster(self, service, admin, alice):
#         session = create(service, admin)
#         service.book_seat(alice, session.id, NOW)
#         assert [b.student_id for b in service.roster(admin, session.id)] == ["S1001"]

#     def test_roster_for_unknown_session_is_rejected(self, service, admin):
#         with pytest.raises(NotFound):
#             service.roster(admin, 999)

#     def test_ac2_3_qr2_student_cannot_view_roster(self, service, admin, alice):
#         session = create(service, admin)
#         with pytest.raises(PermissionDenied):
#             service.roster(alice, session.id)


# # ---------------------------------------------------------------------------
# # FR3 - Book a seat
# # ---------------------------------------------------------------------------
# class TestFR3BookSeat:
#     def test_ac3_1_valid_booking_is_confirmed(self, service, admin, alice):
#         session = create(service, admin)
#         booking = service.book_seat(alice, session.id, NOW)
#         assert booking.student_id == "S1001"
#         assert booking.subject_code == "CP5401"
#         assert booking.booked_at == NOW

#     def test_ac3_2_booking_before_window_is_rejected_and_not_saved(self, service, admin, alice):
#         session = create(service, admin, opens=NOW + timedelta(hours=1))
#         with pytest.raises(RuleViolation) as error:
#             service.book_seat(alice, session.id, NOW)
#         assert error.value.rule_id == "BR1"
#         assert service.my_bookings(alice) == []

#     def test_ac3_2_booking_at_closing_moment_is_rejected(self, service, admin, alice):
#         session = create(service, admin, closes=NOW)
#         with pytest.raises(RuleViolation) as error:
#             service.book_seat(alice, session.id, NOW)
#         assert error.value.rule_id == "BR1"

#     def test_ac3_3_full_session_is_rejected_and_nothing_changes(self, service, admin, alice, ben, chen):
#         session = create(service, admin, room="TINY")  # capacity 2
#         service.book_seat(alice, session.id, NOW)
#         service.book_seat(ben, session.id, NOW)
#         with pytest.raises(RuleViolation) as error:
#             service.book_seat(chen, session.id, NOW)
#         assert error.value.rule_id == "BR2"
#         assert len(service.roster(admin, session.id)) == 2  # AC3.5
#         assert service.my_bookings(chen) == []

#     def test_ac3_4_second_sitting_of_same_subject_is_rejected(self, service, admin, alice):
#         first = create(service, admin, room="HALL")
#         second = create(service, admin, room="TINY")  # same subject, another sitting
#         service.book_seat(alice, first.id, NOW)
#         with pytest.raises(RuleViolation) as error:
#             service.book_seat(alice, second.id, NOW)
#         assert error.value.rule_id == "BR3"
#         assert len(service.my_bookings(alice)) == 1  # AC3.5

#     def test_student_can_book_different_subjects(self, service, admin, alice):
#         a = create(service, admin, subject="CP5401", start_hour=9, end_hour=11)
#         b = create(service, admin, subject="CP5307", start_hour=13, end_hour=15)
#         service.book_seat(alice, a.id, NOW)
#         service.book_seat(alice, b.id, NOW)
#         assert len(service.my_bookings(alice)) == 2

#     def test_database_blocks_duplicates_even_if_rule_check_is_skipped(
#         self, service, admin, alice, monkeypatch
#     ):
#         """R2 second guard: the UNIQUE constraint still stops a duplicate (BR3)."""
#         session = create(service, admin)
#         service.book_seat(alice, session.id, NOW)
#         monkeypatch.setattr(rules, "check_not_already_booked", lambda *args: None)
#         with pytest.raises(RuleViolation) as error:
#             service.book_seat(alice, session.id, NOW)
#         assert error.value.rule_id == "BR3"

#     def test_unknown_session_is_rejected(self, service, alice):
#         with pytest.raises(NotFound):
#             service.book_seat(alice, 999, NOW)

#     def test_qr2_admin_cannot_book_a_seat(self, service, admin):
#         session = create(service, admin)
#         with pytest.raises(PermissionDenied):
#             service.book_seat(admin, session.id, NOW)

#     def test_qr2_student_only_sees_own_bookings(self, service, admin, alice, ben):
#         session = create(service, admin)
#         service.book_seat(alice, session.id, NOW)
#         assert service.my_bookings(ben) == []
#         assert [b.student_id for b, _ in service.my_bookings(alice)] == ["S1001"]


# # ---------------------------------------------------------------------------
# # Demo seed data
# # ---------------------------------------------------------------------------
# @pytest.fixture
# def empty_db():
#     database = Database(":memory:")
#     yield database
#     database.close()


# class TestSeedData:
#     def test_seed_data_obeys_the_business_rules(self, empty_db):
#         """The demo data itself must not break BR4/BR5 or BR2."""
#         db = empty_db
#         seed_demo_data(db, NOW)
#         sessions = db.list_sessions()
#         assert len(db.list_rooms()) == len(ROOMS)
#         for index, s in enumerate(sessions):
#             rules.validate_session(s.subject_code, s.starts_at, s.ends_at, s.booking_opens, s.booking_closes)
#             rules.check_room_available(s.room_id, s.starts_at, s.ends_at, sessions[:index])
#             assert db.count_bookings(s.id) <= db.get_room(s.room_id).capacity

#     def test_seeding_twice_does_not_duplicate_data(self, empty_db):
#         db = empty_db
#         seed_demo_data(db, NOW)
#         seed_demo_data(db, NOW)
#         assert len(db.list_rooms()) == len(ROOMS)
#         assert len(db.list_sessions()) == 5

#     def test_seed_users_cover_both_roles(self):
#         assert {u.role for u in USERS} == {"admin", "student"}


# def test_timestamps_survive_a_save_and_load(service, admin):
#     """Data managed correctly: datetimes come back from SQLite unchanged."""
#     session = create(service, admin)
#     loaded = service.db.get_session(session.id)
#     assert loaded.starts_at == datetime(2026, 12, 10, 9, 0)
#     assert loaded == session

"""Integration tests for the service layer (service.py + storage.py + rules.py).

These check whole user actions (FR1-FR3) against a real (in-memory) SQLite database,
including role permissions (QR2) and "a rejected action changes nothing" (AC3.5).
"""

from datetime import datetime, timedelta

import pytest

from examseat import rules
from examseat.errors import NotFound, PermissionDenied, RuleViolation
from examseat.seed import ROOMS, USERS, seed_demo_data
from examseat.storage import Database
from tests.conftest import NOW

EXAM_DAY = NOW + timedelta(days=9)  # 10 Dec 2026


def create(
    service,
    admin,
    subject="CP5401",
    room="HALL",
    start_hour=9,
    end_hour=12,
    opens=NOW - timedelta(days=1),
    closes=NOW + timedelta(days=7),
):
    """Helper: admin creates a session on EXAM_DAY with a window that is open at NOW."""
    return service.create_session(
        admin,
        subject,
        room,
        EXAM_DAY.replace(hour=start_hour),
        EXAM_DAY.replace(hour=end_hour),
        opens,
        closes,
    )


# ---------------------------------------------------------------------------
# FR1 - Create exam session
# ---------------------------------------------------------------------------
class TestFR1CreateSession:
    def test_ac1_1_valid_session_appears_on_timetable(self, service, admin):
        session = create(service, admin)
        rows = service.timetable(NOW)
        assert [r.session.id for r in rows] == [session.id]
        assert rows[0].seats_remaining == 40
        assert rows[0].status == rules.OPEN

    def test_subject_code_is_trimmed_and_upper_cased(self, service, admin):
        session = create(service, admin, subject="  cp5401 ")
        assert session.subject_code == "CP5401"

    def test_ac1_2_invalid_times_are_rejected_and_not_saved(self, service, admin):
        with pytest.raises(RuleViolation) as error:
            create(service, admin, start_hour=12, end_hour=9)
        assert error.value.rule_id == "BR5"
        assert service.timetable(NOW) == []

    def test_ac1_3_overlap_in_same_room_is_rejected_and_not_saved(self, service, admin):
        create(service, admin, start_hour=9, end_hour=12)
        with pytest.raises(RuleViolation) as error:
            create(service, admin, subject="CP5307", start_hour=11, end_hour=13)
        assert error.value.rule_id == "BR4"
        assert len(service.timetable(NOW)) == 1

    def test_back_to_back_in_same_room_is_rejected_and_not_saved(self, service, admin):
        """CR-001: expected result CHANGED from 'allowed' (V1.0) to 'rejected' (V1.1)."""
        create(service, admin, start_hour=9, end_hour=12)
        with pytest.raises(RuleViolation) as error:
            create(service, admin, subject="CP5307", start_hour=12, end_hour=14)
        assert error.value.rule_id == "BR4"
        assert len(service.timetable(NOW)) == 1

    def test_cr001_session_30_minutes_after_in_same_room_is_saved(self, service, admin):
        create(service, admin, start_hour=9, end_hour=12)
        service.create_session(
            admin,
            "CP5307",
            "HALL",
            EXAM_DAY.replace(hour=12, minute=30),
            EXAM_DAY.replace(hour=14, minute=30),
            NOW - timedelta(days=1),
            NOW + timedelta(days=7),
        )
        assert len(service.timetable(NOW)) == 2

    def test_room_list_offered_to_admin(self, service):
        assert [r.id for r in service.rooms()] == ["HALL", "TINY"]

    def test_unknown_room_is_rejected(self, service, admin):
        with pytest.raises(NotFound):
            create(service, admin, room="NOPE")

    def test_qr2_student_cannot_create_session(self, service, alice):
        with pytest.raises(PermissionDenied):
            create(service, alice)


# ---------------------------------------------------------------------------
# FR2 - View timetable and rosters
# ---------------------------------------------------------------------------
class TestFR2Timetable:
    def test_timetable_is_sorted_by_start_time(self, service, admin):
        later = create(service, admin, subject="CP5307", start_hour=13, end_hour=15)
        earlier = create(service, admin, subject="CP5401", start_hour=9, end_hour=12)
        assert [r.session.id for r in service.timetable(NOW)] == [earlier.id, later.id]

    def test_ac2_1_seats_remaining_drops_after_booking(self, service, admin, alice):
        session = create(service, admin, room="TINY")
        service.book_seat(alice, session.id, NOW)
        assert service.timetable(NOW)[0].seats_remaining == 1

    def test_ac2_2_status_follows_the_clock(self, service, admin):
        create(service, admin, opens=NOW + timedelta(days=1), closes=NOW + timedelta(days=5))
        assert service.timetable(NOW)[0].status == rules.NOT_YET_OPEN
        assert service.timetable(NOW + timedelta(days=2))[0].status == rules.OPEN
        assert service.timetable(NOW + timedelta(days=6))[0].status == rules.CLOSED

    def test_admin_sees_roster(self, service, admin, alice):
        session = create(service, admin)
        service.book_seat(alice, session.id, NOW)
        assert [b.student_id for b in service.roster(admin, session.id)] == ["S1001"]

    def test_roster_for_unknown_session_is_rejected(self, service, admin):
        with pytest.raises(NotFound):
            service.roster(admin, 999)

    def test_ac2_3_qr2_student_cannot_view_roster(self, service, admin, alice):
        session = create(service, admin)
        with pytest.raises(PermissionDenied):
            service.roster(alice, session.id)


# ---------------------------------------------------------------------------
# FR3 - Book a seat
# ---------------------------------------------------------------------------
class TestFR3BookSeat:
    def test_ac3_1_valid_booking_is_confirmed(self, service, admin, alice):
        session = create(service, admin)
        booking = service.book_seat(alice, session.id, NOW)
        assert booking.student_id == "S1001"
        assert booking.subject_code == "CP5401"
        assert booking.booked_at == NOW

    def test_ac3_2_booking_before_window_is_rejected_and_not_saved(self, service, admin, alice):
        session = create(service, admin, opens=NOW + timedelta(hours=1))
        with pytest.raises(RuleViolation) as error:
            service.book_seat(alice, session.id, NOW)
        assert error.value.rule_id == "BR1"
        assert service.my_bookings(alice) == []

    def test_ac3_2_booking_at_closing_moment_is_rejected(self, service, admin, alice):
        session = create(service, admin, closes=NOW)
        with pytest.raises(RuleViolation) as error:
            service.book_seat(alice, session.id, NOW)
        assert error.value.rule_id == "BR1"

    def test_ac3_3_full_session_is_rejected_and_nothing_changes(self, service, admin, alice, ben, chen):
        session = create(service, admin, room="TINY")  # capacity 2
        service.book_seat(alice, session.id, NOW)
        service.book_seat(ben, session.id, NOW)
        with pytest.raises(RuleViolation) as error:
            service.book_seat(chen, session.id, NOW)
        assert error.value.rule_id == "BR2"
        assert len(service.roster(admin, session.id)) == 2  # AC3.5
        assert service.my_bookings(chen) == []

    def test_ac3_4_second_sitting_of_same_subject_is_rejected(self, service, admin, alice):
        first = create(service, admin, room="HALL")
        second = create(service, admin, room="TINY")  # same subject, another sitting
        service.book_seat(alice, first.id, NOW)
        with pytest.raises(RuleViolation) as error:
            service.book_seat(alice, second.id, NOW)
        assert error.value.rule_id == "BR3"
        assert len(service.my_bookings(alice)) == 1  # AC3.5

    def test_student_can_book_different_subjects(self, service, admin, alice):
        a = create(service, admin, subject="CP5401", start_hour=9, end_hour=11)
        b = create(service, admin, subject="CP5307", start_hour=13, end_hour=15)
        service.book_seat(alice, a.id, NOW)
        service.book_seat(alice, b.id, NOW)
        assert len(service.my_bookings(alice)) == 2

    def test_database_blocks_duplicates_even_if_rule_check_is_skipped(
        self, service, admin, alice, monkeypatch
    ):
        """R2 second guard: the UNIQUE constraint still stops a duplicate (BR3)."""
        session = create(service, admin)
        service.book_seat(alice, session.id, NOW)
        monkeypatch.setattr(rules, "check_not_already_booked", lambda *args: None)
        with pytest.raises(RuleViolation) as error:
            service.book_seat(alice, session.id, NOW)
        assert error.value.rule_id == "BR3"

    def test_unknown_session_is_rejected(self, service, alice):
        with pytest.raises(NotFound):
            service.book_seat(alice, 999, NOW)

    def test_qr2_admin_cannot_book_a_seat(self, service, admin):
        session = create(service, admin)
        with pytest.raises(PermissionDenied):
            service.book_seat(admin, session.id, NOW)

    def test_qr2_student_only_sees_own_bookings(self, service, admin, alice, ben):
        session = create(service, admin)
        service.book_seat(alice, session.id, NOW)
        assert service.my_bookings(ben) == []
        assert [b.student_id for b, _ in service.my_bookings(alice)] == ["S1001"]


# ---------------------------------------------------------------------------
# Demo seed data
# ---------------------------------------------------------------------------
@pytest.fixture
def empty_db():
    database = Database(":memory:")
    yield database
    database.close()


class TestSeedData:
    def test_seed_data_obeys_the_business_rules(self, empty_db):
        """The demo data itself must not break BR4/BR5 or BR2."""
        db = empty_db
        seed_demo_data(db, NOW)
        sessions = db.list_sessions()
        assert len(db.list_rooms()) == len(ROOMS)
        for index, s in enumerate(sessions):
            rules.validate_session(s.subject_code, s.starts_at, s.ends_at, s.booking_opens, s.booking_closes)
            rules.check_room_available(s.room_id, s.starts_at, s.ends_at, sessions[:index])
            assert db.count_bookings(s.id) <= db.get_room(s.room_id).capacity

    def test_seeding_twice_does_not_duplicate_data(self, empty_db):
        db = empty_db
        seed_demo_data(db, NOW)
        seed_demo_data(db, NOW)
        assert len(db.list_rooms()) == len(ROOMS)
        assert len(db.list_sessions()) == 5

    def test_seed_users_cover_both_roles(self):
        assert {u.role for u in USERS} == {"admin", "student"}


def test_timestamps_survive_a_save_and_load(service, admin):
    """Data managed correctly: datetimes come back from SQLite unchanged."""
    session = create(service, admin)
    loaded = service.db.get_session(session.id)
    assert loaded.starts_at == datetime(2026, 12, 10, 9, 0)
    assert loaded == session