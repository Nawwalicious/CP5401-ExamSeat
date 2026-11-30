# ExamSeat — Requirements and Quality Baseline (V1.0)

CP5401 Software Quality Engineering · Assessment 3 · Nawwal Ahmed Mohammed

This document is the quality baseline for **Release V1.0**. Every requirement has an ID
so it can be traced to the tests that verify it (see `tests/`).

---

## 1. Problem, users and purpose

**Problem.** Each trimester, students sitting a written final exam can book a seat in a
proctored exam room. Managing this by email or spreadsheet leads to overbooked rooms,
duplicate bookings, bookings made too early or too late, and exam sessions scheduled
on top of each other in the same room.

**Purpose.** ExamSeat lets exam administrators schedule exam sessions into rooms and lets
students book a seat in those sessions. Every booking is checked against clear,
testable business rules.

**Intended users (roles)**

| Role | Description |
|---|---|
| **Exam Admin** | University staff who schedule exam sessions into rooms and check who has booked. |
| **Student** | An enrolled student who books one seat for their subject's exam. |

---

## 2. Functional requirements (FR)

### FR1 — Create exam session (Exam Admin)
The admin enters a subject code, room, exam start and end time, and a booking window
(open and close date/time). The session is saved only if it is valid. Otherwise it is
rejected with a clear reason.

| ID | Acceptance criterion |
|---|---|
| AC1.1 | A valid session is saved and appears on the timetable. |
| AC1.2 | A session with invalid times or an invalid subject code is rejected (BR5). |
| AC1.3 | A session that overlaps another session in the same room is rejected (BR4). |

### FR2 — View exam timetable (both roles)
Sessions are listed in date and time order, showing subject, room, exam time, booking
window, booking status (*Not yet open / Open / Closed*) and seats remaining.
The admin can also view the roster (students booked) for a session.

| ID | Acceptance criterion |
|---|---|
| AC2.1 | Seats remaining = room capacity − number of bookings. |
| AC2.2 | Booking status is calculated from the current time and the booking window (BR1). |
| AC2.3 | A student cannot view a roster (QR2). |

### FR3 — Book a seat (Student)
A student books one seat in an exam session.

| ID | Acceptance criterion |
|---|---|
| AC3.1 | Inside the booking window, with a seat free and no existing booking for that subject, the booking is confirmed. |
| AC3.2 | Outside the booking window, the booking is rejected (BR1). |
| AC3.3 | If the session is full, the booking is rejected (BR2). |
| AC3.4 | If the student already has a booking for that subject, the booking is rejected (BR3). |
| AC3.5 | A rejected booking changes nothing: no seat is used and no record is saved. |

---

## 3. Business rules (BR)

| ID | Rule | Exact definition (edges matter) |
|---|---|---|
| **BR1** | Booking window | A booking is allowed only when `booking_opens ≤ now < booking_closes`. The opening moment is **included**; the closing moment is **excluded**. |
| **BR2** | Capacity | The number of bookings for a session never exceeds the room's capacity. |
| **BR3** | One booking per subject | A student holds at most one booking per subject code, even if that subject has several sittings. |
| **BR4** | Room conflict | Two sessions in the same room may not overlap. Back-to-back sessions (one ends exactly when the next starts) are **allowed** in V1.0. |
| **BR5** | Session validity | Subject code is two letters followed by four digits (e.g. `CP5401`; input is trimmed and upper-cased). Exam end is after exam start. Booking window opens before it closes. Booking window closes **no later than** the exam start. |

---

## 4. Software quality requirements (QR) — based on McCall's model

| ID | McCall factor | Requirement | How it is measured |
|---|---|---|---|
| **QR1** | Correctness & Reliability | BR1–BR5 are enforced in the logic layer, not only in the user interface. Each rule has automated tests for a valid case, a boundary case and an invalid case. | 100% of automated tests pass in GitHub Actions before any merge to `main`. |
| **QR2** | Integrity | Only the Exam Admin can create sessions and view rosters. Only a Student can book a seat. A student sees only their own bookings. Checks are enforced in the service layer, not only by hiding buttons. | Automated permission tests pass in CI. |
| **QR3** | Testability & Maintainability | Business rules live in plain Python modules with no Streamlit code. The current time is passed in as a parameter so time-based rules can be tested. | Line coverage of the `examseat` package is **at least 90%**, enforced in CI (`--cov-fail-under=90`). |

---

## 5. Risks

| ID | Risk | Type | Mitigation |
|---|---|---|---|
| **R1** | Date/time boundary errors (inclusive vs exclusive edges; server clock in UTC instead of Brisbane time). | Product | Exact edges written into BR1/BR5. A boundary test at each edge. All times use Brisbane time (`Australia/Brisbane`) explicitly. |
| **R2** | Overbooking or duplicate bookings (including two bookings arriving at the same time). | Product | Rules checked in the service layer. The check-and-save runs under a lock. A database `UNIQUE (student_id, subject_code)` constraint acts as a second guard. |
| **R3** | Streamlit Community Cloud storage is not permanent; data can reset when the app restarts. | Deployment | Demo data is seeded at startup. Documented as a known limitation. |
| **R4** | AI-generated code or tests are wrong, over-scoped or only "confirm" buggy code. | Process | Human review against FR/BR/QR. Tests are derived from the requirements, not from the code. AI use is logged in `docs/ai-use-log.md`. |

---

## 6. Assumptions

- **A1.** Identity comes from a *simulated login* (a user picker in the sidebar). Real authentication is out of scope. Role permissions are still enforced and tested (QR2).
- **A2.** All times are Brisbane time (AEST, UTC+10, no daylight saving).
- **A3.** Rooms and their capacities are pre-loaded and cannot be edited in the app.
- **A4.** A session's capacity equals its room's capacity.

## 7. Out of scope (V1.0)

Booking cancellation · waitlists · email or other notifications · enrolment checks ·
detecting clashes between a student's different exams · automatic room optimisation ·
real authentication · editing or deleting sessions.

---

## 8. Quality plan (summary)

| Item | Plan |
|---|---|
| Quality goals | QR1–QR3 above (quantitative where possible). |
| Verification | Automated unit tests (business rules) and integration tests (service + database + permissions); requirements review against acceptance criteria; code review on each Pull Request. |
| Validation | Acceptance scenarios walked through on the deployed app from the student and admin points of view. |
| Continuous integration | `.github/workflows/quality-checks.yml` runs lint (ruff) + tests + coverage on every push and Pull Request. |
| Stage exit criteria | A stage is complete only when CI is green, coverage ≥ 90%, and the affected acceptance criteria pass. |
| Change control | Changes after V1.0 go through a GitHub Issue (change request) → impact analysis → feature branch → new or updated tests → Pull Request with CI → review → justified merge decision → new release. |
| Releases | `v1.0` = baseline. `v1.1` = after the approved change. |
