# """Unit tests for the business rules (rules.py).

# Each rule is tested with a valid case, a boundary case and an invalid case (QR1).
# Expected results come from requirements.md, not from reading the code.
# """

# from datetime import datetime, timedelta

# import pytest

# from examseat import rules
# from examseat.errors import RuleViolation
# from examseat.models import Booking, ExamSession

# EXAM_START = datetime(2026, 12, 10, 9, 0)
# EXAM_END = datetime(2026, 12, 10, 12, 0)
# OPENS = datetime(2026, 12, 1, 9, 0)
# CLOSES = datetime(2026, 12, 8, 17, 0)
# ONE_MINUTE = timedelta(minutes=1)


# def make_session(room_id="HALL", start=EXAM_START, end=EXAM_END, subject="CP5401"):
#     return ExamSession(1, subject, room_id, start, end, OPENS, CLOSES)


# # ---------------------------------------------------------------------------
# # BR1 - Booking window: open when opens <= now < closes
# # ---------------------------------------------------------------------------
# class TestBR1BookingWindow:
#     def test_one_minute_before_opening_is_rejected(self):
#         with pytest.raises(RuleViolation) as error:
#             rules.check_booking_window(make_session(), OPENS - ONE_MINUTE)
#         assert error.value.rule_id == "BR1"

#     def test_exactly_at_opening_is_allowed(self):
#         """Boundary: the opening moment is INCLUDED."""
#         rules.check_booking_window(make_session(), OPENS)

#     def test_one_minute_before_closing_is_allowed(self):
#         rules.check_booking_window(make_session(), CLOSES - ONE_MINUTE)

#     def test_exactly_at_closing_is_rejected(self):
#         """Boundary: the closing moment is EXCLUDED."""
#         with pytest.raises(RuleViolation) as error:
#             rules.check_booking_window(make_session(), CLOSES)
#         assert error.value.rule_id == "BR1"

#     def test_after_closing_is_rejected(self):
#         with pytest.raises(RuleViolation):
#             rules.check_booking_window(make_session(), CLOSES + timedelta(days=1))

#     @pytest.mark.parametrize(
#         ("now", "expected"),
#         [
#             (OPENS - ONE_MINUTE, rules.NOT_YET_OPEN),
#             (OPENS, rules.OPEN),
#             (CLOSES - ONE_MINUTE, rules.OPEN),
#             (CLOSES, rules.CLOSED),
#         ],
#     )
#     def test_booking_status_at_each_edge(self, now, expected):
#         assert rules.booking_status(make_session(), now) == expected


# # ---------------------------------------------------------------------------
# # BR2 - Capacity
# # ---------------------------------------------------------------------------
# class TestBR2Capacity:
#     def test_last_seat_can_be_booked(self):
#         """Boundary: 1 seat left (booked = capacity - 1)."""
#         rules.check_capacity(capacity=2, booked_count=1)

#     def test_full_session_is_rejected(self):
#         with pytest.raises(RuleViolation) as error:
#             rules.check_capacity(capacity=2, booked_count=2)
#         assert error.value.rule_id == "BR2"

#     def test_overfull_session_is_rejected(self):
#         with pytest.raises(RuleViolation):
#             rules.check_capacity(capacity=2, booked_count=3)

#     @pytest.mark.parametrize(("capacity", "booked", "left"), [(40, 0, 40), (2, 1, 1), (2, 2, 0), (2, 5, 0)])
#     def test_seats_remaining_never_negative(self, capacity, booked, left):
#         assert rules.seats_remaining(capacity, booked) == left


# # ---------------------------------------------------------------------------
# # BR3 - One booking per subject
# # ---------------------------------------------------------------------------
# class TestBR3OneBookingPerSubject:
#     def _booking(self, subject):
#         return Booking(1, 1, "S1001", subject, OPENS)

#     def test_no_existing_bookings_is_allowed(self):
#         rules.check_not_already_booked("CP5401", [])

#     def test_booking_for_a_different_subject_is_allowed(self):
#         rules.check_not_already_booked("CP5401", [self._booking("CP5307")])

#     def test_second_booking_for_same_subject_is_rejected(self):
#         with pytest.raises(RuleViolation) as error:
#             rules.check_not_already_booked("CP5401", [self._booking("CP5401")])
#         assert error.value.rule_id == "BR3"


# # ---------------------------------------------------------------------------
# # BR4 - Room conflict (V1.0: back-to-back allowed)
# # ---------------------------------------------------------------------------
# class TestBR4RoomConflict:
#     existing = [make_session(room_id="HALL")]  # 09:00-12:00

#     def test_partial_overlap_is_rejected(self):
#         with pytest.raises(RuleViolation) as error:
#             rules.check_room_available(
#                 "HALL", datetime(2026, 12, 10, 11, 0), datetime(2026, 12, 10, 13, 0), self.existing
#             )
#         assert error.value.rule_id == "BR4"

#     def test_session_inside_another_is_rejected(self):
#         with pytest.raises(RuleViolation):
#             rules.check_room_available(
#                 "HALL", datetime(2026, 12, 10, 10, 0), datetime(2026, 12, 10, 11, 0), self.existing
#             )

#     def test_identical_times_are_rejected(self):
#         with pytest.raises(RuleViolation):
#             rules.check_room_available("HALL", EXAM_START, EXAM_END, self.existing)

#     def test_back_to_back_after_is_allowed(self):
#         """Boundary: new session starts exactly when the existing one ends."""
#         rules.check_room_available(
#             "HALL", datetime(2026, 12, 10, 12, 0), datetime(2026, 12, 10, 14, 0), self.existing
#         )

#     def test_back_to_back_before_is_allowed(self):
#         """Boundary: new session ends exactly when the existing one starts."""
#         rules.check_room_available(
#             "HALL", datetime(2026, 12, 10, 7, 0), datetime(2026, 12, 10, 9, 0), self.existing
#         )

#     def test_same_time_in_a_different_room_is_allowed(self):
#         rules.check_room_available("TINY", EXAM_START, EXAM_END, self.existing)


# # ---------------------------------------------------------------------------
# # BR5 - Session validity
# # ---------------------------------------------------------------------------
# class TestBR5SessionValidity:
#     def test_valid_session_is_accepted(self):
#         rules.validate_session("CP5401", EXAM_START, EXAM_END, OPENS, CLOSES)

#     def test_end_equal_to_start_is_rejected(self):
#         with pytest.raises(RuleViolation) as error:
#             rules.validate_session("CP5401", EXAM_START, EXAM_START, OPENS, CLOSES)
#         assert error.value.rule_id == "BR5"

#     def test_end_before_start_is_rejected(self):
#         with pytest.raises(RuleViolation):
#             rules.validate_session("CP5401", EXAM_END, EXAM_START, OPENS, CLOSES)

#     def test_window_opening_equal_to_closing_is_rejected(self):
#         with pytest.raises(RuleViolation):
#             rules.validate_session("CP5401", EXAM_START, EXAM_END, CLOSES, CLOSES)

#     def test_window_closing_exactly_at_exam_start_is_allowed(self):
#         """Boundary: 'closes no later than the exam start' includes equality."""
#         rules.validate_session("CP5401", EXAM_START, EXAM_END, OPENS, EXAM_START)

#     def test_window_closing_after_exam_start_is_rejected(self):
#         with pytest.raises(RuleViolation):
#             rules.validate_session("CP5401", EXAM_START, EXAM_END, OPENS, EXAM_START + ONE_MINUTE)

#     @pytest.mark.parametrize("bad_code", ["", "CP540", "CP54011", "5401CP", "C P5401", "cp5401", "CP540A"])
#     def test_invalid_subject_codes_are_rejected(self, bad_code):
#         with pytest.raises(RuleViolation) as error:
#             rules.validate_session(bad_code, EXAM_START, EXAM_END, OPENS, CLOSES)
#         assert error.value.rule_id == "BR5"

"""Unit tests for the business rules (rules.py).

Each rule is tested with a valid case, a boundary case and an invalid case (QR1).
Expected results come from requirements.md, not from reading the code.
"""

from datetime import datetime, timedelta

import pytest

from examseat import rules
from examseat.errors import RuleViolation
from examseat.models import Booking, ExamSession

EXAM_START = datetime(2026, 12, 10, 9, 0)
EXAM_END = datetime(2026, 12, 10, 12, 0)
OPENS = datetime(2026, 12, 1, 9, 0)
CLOSES = datetime(2026, 12, 8, 17, 0)
ONE_MINUTE = timedelta(minutes=1)


def make_session(room_id="HALL", start=EXAM_START, end=EXAM_END, subject="CP5401"):
    return ExamSession(1, subject, room_id, start, end, OPENS, CLOSES)


# ---------------------------------------------------------------------------
# BR1 - Booking window: open when opens <= now < closes
# ---------------------------------------------------------------------------
class TestBR1BookingWindow:
    def test_one_minute_before_opening_is_rejected(self):
        with pytest.raises(RuleViolation) as error:
            rules.check_booking_window(make_session(), OPENS - ONE_MINUTE)
        assert error.value.rule_id == "BR1"

    def test_exactly_at_opening_is_allowed(self):
        """Boundary: the opening moment is INCLUDED."""
        rules.check_booking_window(make_session(), OPENS)

    def test_one_minute_before_closing_is_allowed(self):
        rules.check_booking_window(make_session(), CLOSES - ONE_MINUTE)

    def test_exactly_at_closing_is_rejected(self):
        """Boundary: the closing moment is EXCLUDED."""
        with pytest.raises(RuleViolation) as error:
            rules.check_booking_window(make_session(), CLOSES)
        assert error.value.rule_id == "BR1"

    def test_after_closing_is_rejected(self):
        with pytest.raises(RuleViolation):
            rules.check_booking_window(make_session(), CLOSES + timedelta(days=1))

    @pytest.mark.parametrize(
        ("now", "expected"),
        [
            (OPENS - ONE_MINUTE, rules.NOT_YET_OPEN),
            (OPENS, rules.OPEN),
            (CLOSES - ONE_MINUTE, rules.OPEN),
            (CLOSES, rules.CLOSED),
        ],
    )
    def test_booking_status_at_each_edge(self, now, expected):
        assert rules.booking_status(make_session(), now) == expected


# ---------------------------------------------------------------------------
# BR2 - Capacity
# ---------------------------------------------------------------------------
class TestBR2Capacity:
    def test_last_seat_can_be_booked(self):
        """Boundary: 1 seat left (booked = capacity - 1)."""
        rules.check_capacity(capacity=2, booked_count=1)

    def test_full_session_is_rejected(self):
        with pytest.raises(RuleViolation) as error:
            rules.check_capacity(capacity=2, booked_count=2)
        assert error.value.rule_id == "BR2"

    def test_overfull_session_is_rejected(self):
        with pytest.raises(RuleViolation):
            rules.check_capacity(capacity=2, booked_count=3)

    @pytest.mark.parametrize(("capacity", "booked", "left"), [(40, 0, 40), (2, 1, 1), (2, 2, 0), (2, 5, 0)])
    def test_seats_remaining_never_negative(self, capacity, booked, left):
        assert rules.seats_remaining(capacity, booked) == left


# ---------------------------------------------------------------------------
# BR3 - One booking per subject
# ---------------------------------------------------------------------------
class TestBR3OneBookingPerSubject:
    def _booking(self, subject):
        return Booking(1, 1, "S1001", subject, OPENS)

    def test_no_existing_bookings_is_allowed(self):
        rules.check_not_already_booked("CP5401", [])

    def test_booking_for_a_different_subject_is_allowed(self):
        rules.check_not_already_booked("CP5401", [self._booking("CP5307")])

    def test_second_booking_for_same_subject_is_rejected(self):
        with pytest.raises(RuleViolation) as error:
            rules.check_not_already_booked("CP5401", [self._booking("CP5401")])
        assert error.value.rule_id == "BR3"


# ---------------------------------------------------------------------------
# BR4 - Room conflict (V1.1: 30-minute buffer, CR-001)
# ---------------------------------------------------------------------------
class TestBR4RoomConflict:
    existing = [make_session(room_id="HALL")]  # 09:00-12:00

    def test_partial_overlap_is_rejected(self):
        with pytest.raises(RuleViolation) as error:
            rules.check_room_available(
                "HALL", datetime(2026, 12, 10, 11, 0), datetime(2026, 12, 10, 13, 0), self.existing
            )
        assert error.value.rule_id == "BR4"

    def test_session_inside_another_is_rejected(self):
        with pytest.raises(RuleViolation):
            rules.check_room_available(
                "HALL", datetime(2026, 12, 10, 10, 0), datetime(2026, 12, 10, 11, 0), self.existing
            )

    def test_identical_times_are_rejected(self):
        with pytest.raises(RuleViolation):
            rules.check_room_available("HALL", EXAM_START, EXAM_END, self.existing)

    def test_back_to_back_after_is_rejected(self):
        """Boundary: new session starts exactly when the existing one ends.

        CR-001: expected result CHANGED from 'allowed' (V1.0) to 'rejected' (V1.1).
        """
        with pytest.raises(RuleViolation) as error:
            rules.check_room_available(
                "HALL", datetime(2026, 12, 10, 12, 0), datetime(2026, 12, 10, 14, 0), self.existing
            )
        assert error.value.rule_id == "BR4"

    def test_back_to_back_before_is_rejected(self):
        """Boundary: new session ends exactly when the existing one starts.

        CR-001: expected result CHANGED from 'allowed' (V1.0) to 'rejected' (V1.1).
        """
        with pytest.raises(RuleViolation):
            rules.check_room_available(
                "HALL", datetime(2026, 12, 10, 7, 0), datetime(2026, 12, 10, 9, 0), self.existing
            )

    # --- New in V1.1 (CR-001): buffer boundaries. Existing session is 09:00-12:00. ---
    def test_gap_of_exactly_30_minutes_after_is_allowed(self):
        """Boundary: new session starts 12:30, exactly ROOM_BUFFER after 12:00."""
        rules.check_room_available(
            "HALL", datetime(2026, 12, 10, 12, 30), datetime(2026, 12, 10, 14, 0), self.existing
        )

    def test_gap_of_29_minutes_after_is_rejected(self):
        with pytest.raises(RuleViolation) as error:
            rules.check_room_available(
                "HALL", datetime(2026, 12, 10, 12, 29), datetime(2026, 12, 10, 14, 0), self.existing
            )
        assert error.value.rule_id == "BR4"

    def test_gap_of_exactly_30_minutes_before_is_allowed(self):
        """Boundary: new session ends 08:30, exactly ROOM_BUFFER before 09:00."""
        rules.check_room_available(
            "HALL", datetime(2026, 12, 10, 6, 30), datetime(2026, 12, 10, 8, 30), self.existing
        )

    def test_gap_of_29_minutes_before_is_rejected(self):
        with pytest.raises(RuleViolation):
            rules.check_room_available(
                "HALL", datetime(2026, 12, 10, 6, 30), datetime(2026, 12, 10, 8, 31), self.existing
            )

    def test_buffer_does_not_apply_across_different_rooms(self):
        """Cleaning/changeover is per room, so back-to-back in another room is fine."""
        rules.check_room_available(
            "TINY", datetime(2026, 12, 10, 12, 0), datetime(2026, 12, 10, 14, 0), self.existing
        )

    def test_buffer_value_matches_cr001(self):
        assert rules.ROOM_BUFFER == timedelta(minutes=30)

    def test_rejection_message_explains_the_buffer(self):
        with pytest.raises(RuleViolation) as error:
            rules.check_room_available(
                "HALL", datetime(2026, 12, 10, 12, 0), datetime(2026, 12, 10, 14, 0), self.existing
            )
        assert "at least 30 minutes" in error.value.message

    def test_same_time_in_a_different_room_is_allowed(self):
        rules.check_room_available("TINY", EXAM_START, EXAM_END, self.existing)


# ---------------------------------------------------------------------------
# BR5 - Session validity
# ---------------------------------------------------------------------------
class TestBR5SessionValidity:
    def test_valid_session_is_accepted(self):
        rules.validate_session("CP5401", EXAM_START, EXAM_END, OPENS, CLOSES)

    def test_end_equal_to_start_is_rejected(self):
        with pytest.raises(RuleViolation) as error:
            rules.validate_session("CP5401", EXAM_START, EXAM_START, OPENS, CLOSES)
        assert error.value.rule_id == "BR5"

    def test_end_before_start_is_rejected(self):
        with pytest.raises(RuleViolation):
            rules.validate_session("CP5401", EXAM_END, EXAM_START, OPENS, CLOSES)

    def test_window_opening_equal_to_closing_is_rejected(self):
        with pytest.raises(RuleViolation):
            rules.validate_session("CP5401", EXAM_START, EXAM_END, CLOSES, CLOSES)

    def test_window_closing_exactly_at_exam_start_is_allowed(self):
        """Boundary: 'closes no later than the exam start' includes equality."""
        rules.validate_session("CP5401", EXAM_START, EXAM_END, OPENS, EXAM_START)

    def test_window_closing_after_exam_start_is_rejected(self):
        with pytest.raises(RuleViolation):
            rules.validate_session("CP5401", EXAM_START, EXAM_END, OPENS, EXAM_START + ONE_MINUTE)

    @pytest.mark.parametrize("bad_code", ["", "CP540", "CP54011", "5401CP", "C P5401", "cp5401", "CP540A"])
    def test_invalid_subject_codes_are_rejected(self, bad_code):
        with pytest.raises(RuleViolation) as error:
            rules.validate_session(bad_code, EXAM_START, EXAM_END, OPENS, CLOSES)
        assert error.value.rule_id == "BR5"