# Change Request CR-001: 30-minute room turnaround buffer

Covers Assessment 3 **Step 3** (controlled change, regression testing and release).
Sections 6–9 (regression results, review findings, merge decision, release) are added once they have happened.

| | |
|---|---|
| **Baseline** | Release `v1.0` |
| **Target release** | `v1.1` |
| **Requested by** | Campus Facilities (scenario) |
| **GitHub Issue** | [#1](https://github.com/Nawwalicious/CP5401-ExamSeat/issues/1) |
| **Branch** | `feature/cr-001-room-buffer` |
| **Pull Request** | *(added when opened)* |
| **Status** | Approved · implementation in progress |

---

## 1. Change request (as raised in the GitHub Issue)

> **Problem.** In V1.0 two exam sessions can be scheduled back-to-back in the same room
> (e.g. 09:00–12:00 then 12:00–14:00). Facilities and invigilators report there is no time
> to clean the room, reset desks, collect papers and change invigilators between exams.
>
> **Requested change.** Sessions in the same room must have **at least 30 minutes** between
> them. A gap of exactly 30 minutes is acceptable.
>
> **Acceptance criteria.**
> - A session starting less than 30 min after another session in the same room ends is rejected (BR4).
> - A session ending less than 30 min before another session in the same room starts is rejected.
> - A gap of exactly 30 min is allowed.
> - Different rooms are not affected.
> - The rejection message tells the admin about the 30-minute rule.
> - All V1.0 behaviour not covered by this change is unchanged (regression).

---

## 2. Impact analysis (done before coding)

| Area | Impact | Action |
|---|---|---|
| **BR4** in `requirements.md` | Rule changes: back-to-back was *allowed*, is now *rejected*. | Update BR4, AC1.3 and the change log. |
| `examseat/rules.py` | `sessions_overlap` → `sessions_too_close` with a `ROOM_BUFFER` of 30 min; new BR4 message. | Change one function and its caller only. |
| `examseat/service.py`, `app.py` | Call `check_room_available` unchanged. No code change expected. | Confirm with the regression run. |
| **Existing tests** | 3 tests asserted "back-to-back allowed", so their expected result must change. | **Update (not delete)** them, marked `CR-001: expected result CHANGED`. |
| **New tests** | Buffer boundaries: exactly 30 min allowed, 29 min rejected, both directions, other rooms unaffected. | Add to `test_rules.py` and `test_service.py`. |
| **Existing sessions / demo data** | Sessions created under V1.0 may now break the new rule. The seed data contains a back-to-back pair in the Exam Hall. | Run the seed-data regression test; fix demo data if it fails; decide policy for existing sessions (F4). |
| BR1, BR2, BR3, BR5, FR2, FR3, QR2 | Not touched by the change. | Covered by the unchanged V1.0 tests (regression). |
| **Security** | The change does not touch roles, permissions, caller-controlled input or data access, so no new security surface. | QR2 permission tests rerun as regression. |

---

## 3. AI-assisted change: review intake record

| Item | Record |
|---|---|
| **1. Intended behaviour** | BR4 enforces a 30-minute minimum gap between sessions in the same room; exactly 30 minutes is allowed; other rooms are unaffected. |
| **2. AI tool and task** | Claude (Anthropic). Task: "Implement CR-001 in `rules.py` and update/add tests for the new buffer boundaries." |
| **3. Affected files and AI assumptions** | `examseat/rules.py`, `tests/test_rules.py`, `tests/test_service.py`, `examseat/seed.py`, `requirements.md`. **Assumptions the AI made:** (a) the buffer is fixed at 30 min (a constant, not a setting); (b) "exactly 30 min" is allowed; (c) the rule is only checked when a session is created, so existing sessions are not re-checked; (d) the buffer is per room. I checked (b) and (d) against the change request. I accepted (a) and (c) as decisions (see F1 and F4). |
| **4. Human verification and risk** | Read the diff line by line against the acceptance criteria. Checked every new test's expected result against the change request, not against the code. Ran the full suite locally and in CI. **Risk classification: Medium.** It changes an existing business rule and existing expected results, but it is confined to one function and touches no permissions or data access. |

---

## 4. Implementation plan

- `ROOM_BUFFER = timedelta(minutes=30)` in `rules.py` (one named place).
- Two sessions are "too close" when `start_a < end_b + buffer and start_b < end_a + buffer`.
  With a buffer of 0 this is exactly the V1.0 overlap check.
- The BR4 message now says *"Sessions in the same room need at least 30 minutes between them…"*.
- Version to be bumped to `1.1.0` on release.

---

## 5. Tests for the change

| Test | Expected | Type |
|---|---|---|
| `test_gap_of_exactly_30_minutes_after_is_allowed` (12:30 after 12:00 end) | allowed | new, boundary |
| `test_gap_of_29_minutes_after_is_rejected` (12:29) | BR4 | new, boundary |
| `test_gap_of_exactly_30_minutes_before_is_allowed` (ends 08:30, next starts 09:00) | allowed | new, boundary |
| `test_gap_of_29_minutes_before_is_rejected` (ends 08:31) | BR4 | new, boundary |
| `test_buffer_does_not_apply_across_different_rooms` | allowed | new |
| `test_rejection_message_explains_the_buffer` | message mentions 30 minutes | new |
| `test_buffer_value_matches_cr001` | 30 min | new |
| `test_cr001_session_30_minutes_after_in_same_room_is_saved` | saved | new, integration |
| `test_back_to_back_after_is_rejected` | BR4 | **updated** (V1.0: allowed) |
| `test_back_to_back_before_is_rejected` | BR4 | **updated** (V1.0: allowed) |
| `test_back_to_back_in_same_room_is_rejected_and_not_saved` | BR4, nothing saved | **updated** (V1.0: allowed) |