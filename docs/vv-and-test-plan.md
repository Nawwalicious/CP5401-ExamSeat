# ExamSeat: Verification, Validation and Test Plan

Covers Assessment 3 **Step 2** (V&V and automated testing) and **Step 4** (traceability).
Requirement IDs refer to `requirements.md`.

**Version:** V1.1 (74 automated test runs), updated for change CR-001. The V1.0 version of this
document is preserved in release `v1.0`.

---

## 1. Verification vs validation

| | Question | ExamSeat activities |
|---|---|---|
| **Verification** | *Are we building the product right?* Does it match its specification? | V1 requirements review · V2 automated unit and integration tests in CI · V3 code review on each Pull Request |
| **Validation** | *Are we building the right product?* Does it meet the users' real needs? | VA1 acceptance walkthrough on the deployed app from the Exam Admin's and the Student's point of view |

---

## 2. Verification activities

### V1: Requirements review (before coding)
Each FR, BR and QR was checked against four questions: is it **testable**, **unambiguous**,
**consistent** with the other requirements, and **traceable** (has an ID)?

| Finding | Requirement | Action taken |
|---|---|---|
| "Bookings close at the closing time": is the closing minute itself allowed? Ambiguous edge. | BR1 | Defined exactly: `opens ≤ now < closes` (opening included, closing excluded). |
| "Booking window must close before the exam": is closing *at* the exam start allowed? | BR5 | Defined as "no later than the exam start", so equality is allowed. |
| "Students can only see their own bookings" was a UI idea only. | QR2 | Moved into the service layer so it is enforced and testable, not just hidden. |
| "The system should be reliable" was not measurable. | QR1/QR3 | Made measurable: 100% of tests pass in CI before merge; coverage ≥ 90%. |

### V2: Automated testing (every push and Pull Request)
See sections 4 to 6. Run by GitHub Actions (`.github/workflows/quality-checks.yml`):
**ruff lint → pytest → coverage ≥ 90%**. A red check blocks merging into `main`.

### V3: Code review (Pull Request)
Every change to `main` after V1.0 goes through a Pull Request that is reviewed against the
change request and the requirements, not just "does the code run". Findings and their
disposition are recorded (see `docs/change-request-CR-001.md`, section 7).

---

## 3. Validation activity: VA1 acceptance walkthrough

Performed on the **deployed** Streamlit app, acting as each real user. The question is
"would an exam admin and a student actually be able to do their job with this?", not
"does the code match the spec".

| # | Scenario (user's goal) | Steps | Expected | Result |
|---|---|---|---|---|
| VA1.1 | Admin schedules an exam | Login as Dana → *Create exam session* → CP5402, Exam Hall, 14 days ahead | Session appears on the timetable as *Open* with 40/40 seats | ✔ |
| VA1.2 | Admin is stopped from double-booking a room | Create another session in the same room overlapping VA1.1 | Rejected with a BR4 message naming the clashing exam | ✔ |
| VA1.3 | Student books their exam | Login as Alice → book CP5401 in the Quiet Room | Confirmed; shows in *My bookings*; seats drop to 0/2 | ✔ |
| VA1.4 | Student can't book the same subject twice | Alice → book CP5401 in the Exam Hall | Rejected with BR3 message | ✔ |
| VA1.5 | Full room is protected | Login as Ben → book the Quiet Room | Rejected with BR2 "This session is full." | ✔ |
| VA1.6 | Late and early bookings are refused | Book CP5310 (*Closed*) and CP5503 (*Not yet open*) | Each rejected with a BR1 message showing the relevant date | ✔ |
| VA1.7 | Privacy | As a student, look for other students' bookings | No roster tab; only own bookings visible | ✔ |

**Usability observations**

The acceptance walkthrough was completed successfully. The application provided a straightforward experience for both Admin and Student roles, with clear navigation, appropriate booking status information and understandable validation messages. Business rules BR1–BR4 behaved as expected during the walkthrough (BR5, invalid session data, is covered by automated tests). No significant usability issues were identified during the walkthrough.

---

## 4. Test strategy

- **Incremental, bottom-up** (Module 5): rules are tested alone first (unit tests), then
  combined with the database and permission checks (integration tests).
- **Black-box** design from the requirements: **boundary value analysis** at every edge
  (opening minute, closing minute, last seat, exact buffer) and **equivalence classes**
  (valid / invalid subject codes, before / inside / after the window).
- **White-box** check: **line and branch coverage** measured in CI (`--cov-fail-under=90`).
- **Deterministic time**: tests use a fixed `NOW`, never the real clock, so results never
  depend on when the tests run (QR3, R1).
- **Expected results come from `requirements.md`, not from reading the code.** This
  matters most for AI-generated tests: a test that copies the code's behaviour just
  confirms the bug (R4).

| Level | File | Tests | What it proves |
|---|---|---|---|
| Unit | `tests/test_rules.py` | 33 | Each rule BR1–BR5 is right at valid, boundary and invalid inputs |
| Integration | `tests/test_service.py` | 29 | Whole user actions work with a real SQLite DB; roles enforced; rejected actions change nothing |

(Counts are test functions; with parametrised cases, pytest reports **74** test runs in V1.1.)

---

## 5. Test rationale: what risk each group controls

| Test group | Risk controlled |
|---|---|
| BR1 edge tests (1 min before / exactly at opening and closing) | R1: an off-by-one at the window edge lets a student book late, or blocks an on-time booking |
| BR2 last seat / full / over-full | R2: overbooking a proctored room (more students than desks or invigilators) |
| BR3 duplicate subject + DB constraint test | R2: one student holding two seats, blocking another student |
| BR4 overlap, back-to-back and buffer tests | Two exams scheduled into one room; (V1.1) no time to clean or change invigilators |
| BR5 invalid times and subject codes | Bad data entered by an admin that breaks every later rule |
| QR2 permission tests | Integrity: students creating sessions or reading other students' bookings |
| "Rejected = nothing saved" assertions (AC3.5) | Partial failures that silently use up seats |
| Seed-data test | Demo data that breaks the rules, so the live demo shows invalid states |
| Timestamp round-trip test | Data corruption when saving and loading dates from SQLite |

---

## 6. Traceability matrix (requirement → test → evidence)

| Requirement | Verified by (test functions) | Evidence |
|---|---|---|
| **FR1** Create session | `test_ac1_1_valid_session_appears_on_timetable`, `test_ac1_2_invalid_times_are_rejected_and_not_saved`, `test_ac1_3_overlap_in_same_room_is_rejected_and_not_saved`, `test_back_to_back_in_same_room_is_rejected_and_not_saved`, `test_cr001_session_30_minutes_after_in_same_room_is_saved`, `test_subject_code_is_trimmed_and_upper_cased`, `test_unknown_room_is_rejected`, `test_room_list_offered_to_admin` | CI run · VA1.1, VA1.2 |
| **FR2** Timetable and roster | `test_ac2_1_seats_remaining_drops_after_booking`, `test_ac2_2_status_follows_the_clock`, `test_timetable_is_sorted_by_start_time`, `test_admin_sees_roster`, `test_roster_for_unknown_session_is_rejected` | CI run · VA1.1, VA1.3 |
| **FR3** Book a seat | `test_ac3_1_valid_booking_is_confirmed`, `test_ac3_2_*` (×2), `test_ac3_3_full_session_is_rejected_and_nothing_changes`, `test_ac3_4_second_sitting_of_same_subject_is_rejected`, `test_student_can_book_different_subjects`, `test_unknown_session_is_rejected` | CI run · VA1.3–VA1.6 |
| **BR1** Booking window | `TestBR1BookingWindow` (6 tests, 9 runs incl. parametrised), `test_ac3_2_*` | CI run · VA1.6 |
| **BR2** Capacity | `TestBR2Capacity` (4 tests, 7 runs), `test_ac3_3_*` | CI run · VA1.5 |
| **BR3** One per subject | `TestBR3OneBookingPerSubject` (3), `test_ac3_4_*`, `test_database_blocks_duplicates_even_if_rule_check_is_skipped` | CI run · VA1.4 |
| **BR4** Room conflict (**changed by CR-001**) | `TestBR4RoomConflict` (13), `test_ac1_3_*`, `test_back_to_back_in_same_room_is_rejected_and_not_saved`, `test_cr001_session_30_minutes_after_in_same_room_is_saved`, `test_seed_data_obeys_the_business_rules` | CI run on PR · VA1.2 |
| **BR5** Session validity | `TestBR5SessionValidity` (7 tests, 13 runs), `test_ac1_2_*` | CI run |
| **QR1** Correctness | All of the above; 100% pass required before merge | Green CI check on PR |
| **QR2** Integrity | `test_qr2_student_cannot_create_session`, `test_ac2_3_qr2_student_cannot_view_roster`, `test_qr2_admin_cannot_book_a_seat`, `test_qr2_student_only_sees_own_bookings` | CI run · VA1.7 |
| **QR3** Testability | Rules have no Streamlit import; fixed `NOW`; coverage report | CI log: coverage 100% (gate 90%) |
| Data managed correctly | `test_timestamps_survive_a_save_and_load`, `test_seeding_twice_does_not_duplicate_data` | CI run |

---

## 7. Known limitations of this test approach

- **100% coverage ≠ correct.** It shows every line ran, not that the requirement was right.
- The **Streamlit UI has no automated tests**. It is checked by the VA1 walkthrough. The UI
  holds no rules, which limits this risk.
- **Concurrency** (two bookings at the same instant) is handled by a lock and a DB
  constraint, but not load-tested.
- **Authentication is simulated** (A1), so real identity attacks are not tested.