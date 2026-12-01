# Change Request CR-001: 30-minute room turnaround buffer

Covers Assessment 3 **Step 3** (controlled change, regression testing and release).

| | |
|---|---|
| **Baseline** | Release [`v1.0`](https://github.com/Nawwalicious/CP5401-ExamSeat/releases/tag/v1.0) |
| **Target release** | [`v1.1`](https://github.com/Nawwalicious/CP5401-ExamSeat/releases/tag/v1.1) |
| **Requested by** | Campus Facilities (scenario) |
| **GitHub Issue** | [#1](https://github.com/Nawwalicious/CP5401-ExamSeat/issues/1) |
| **Branch** | `feature/cr-001-room-buffer` |
| **Pull Request** | [#2](https://github.com/Nawwalicious/CP5401-ExamSeat/pull/2) |
| **Status** | Approved · implemented · ready to merge (see §8) |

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

## 4. Implementation

- `ROOM_BUFFER = timedelta(minutes=30)` in `rules.py` (one named place).
- Two sessions are "too close" when `start_a < end_b + buffer and start_b < end_a + buffer`.
  With a buffer of 0 this is exactly the V1.0 overlap check.
- The BR4 message now says *"Sessions in the same room need at least 30 minutes between them…"*.
- Version bumped to `1.1.0` (`examseat/__init__.py`, `pyproject.toml`).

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

---

## 6. Regression testing: what actually happened on Pull Request #2

All **V1.0 tests were kept and rerun** on every push. Only the three tests listed in §5 had
their expected result changed, because the requirement itself changed.

| Commit | What it did | CI result |
|---|---|---|
| `afafb5f` | Requirement + impact analysis (documents only) | ✅ passed (66 tests) |
| `6d612e0` | BR4 rule change + new/updated tests, **with the old V1.0 code left in the files as comments** | ❌ **lint failed** (ruff E501, line too long in a commented-out line), so tests did not run |
| `3865001` | Commented-out code removed | ❌ **1 failed, 73 passed**: `test_seed_data_obeys_the_business_rules` |
| `bee253d` | Demo data fixed; version 1.1.0 | ✅ **74 passed, coverage 100%** |

**Regression failure found.** The failing test is an *unchanged V1.0 test*. The demo data had
CP5401 09:00–12:00 and CP5307 12:00–14:00 back-to-back in the Exam Hall: valid under V1.0,
invalid under the new BR4. The impact analysis (§2) listed existing sessions as a risk, and
the regression suite confirmed it. **Fix:** CP5307 moved to 12:30–14:30 (exactly the buffer).

*Lesson:* the code change was one function, but it also affected **data**. Without the
seed-data regression test, the live demo would have shown sessions that break the
system's own rule.

---

## 7. Review findings and disposition

| # | Finding | Disposition | Reason |
|---|---|---|---|
| F1 | Old V1.0 code was left in the changed files as comments (commit `6d612e0`). CI lint caught it. | **Corrected** (`3865001`) | Commented-out code is clutter and hides the real change. The old version is kept by git history and release `v1.0`. |
| F2 | Demo (seed) data breaks the new rule. | **Corrected** (`bee253d`) | Caught by the V1.0 regression test (§6). |
| F3 | The 30-minute buffer is hard-coded; Facilities may want a different value later. | **Dismissed for V1.1** | It is one named constant (`ROOM_BUFFER`) with a test pinning its value. Making it an admin setting is a new feature, outside CR-001. |
| F4 | Sessions already saved in a live database before V1.1 are not re-checked against the buffer. | **Unresolved: accepted risk** | V1.0 has no edit/delete feature, and moving a published exam affects students who already booked. This needs a policy decision from exam administration, not a code fix. Recorded in `requirements.md` §9. |
| F5 | Commit `3865001` reused the previous commit's message, so its message does not describe what it did. | **Accepted, explained here** | Rewriting already-pushed history is riskier than the problem. This table records what the commit actually did. |

AI-assisted review was used as input. **Tool output, including a green CI check, is not
approval.** The merge decision below is mine.

---

## 8. Merge decision

**Decision: Ready to merge** (merge commit, so the red → green history stays visible on `main`).

Justification:
- Every CR-001 acceptance criterion in Issue #1 has a passing test (§5).
- All V1.0 regression tests pass: **74/74**, line and branch coverage **100%** (gate 90%), lint clean.
- Both failures seen on the PR (F1 lint, F2 regression) were understood and corrected.
- The one unresolved finding (F4) is a documented, accepted risk that needs a policy decision.
- No security-relevant area was changed (roles, permissions, caller input, data access); the
  QR2 permission tests were rerun as regression and pass.

---

## 9. Release `v1.1`: release notes

**ExamSeat V1.1: room turnaround buffer (CR-001)**
- **Changed:** BR4. Sessions in the same room now need at least 30 minutes between them (exactly 30 allowed).
- **Fixed:** demo data updated to respect the new rule (found by regression testing).
- **Tests:** 74 passing (8 new, 3 updated for the changed requirement); coverage 100%.
- **Known limitation:** sessions created before V1.1 are not re-checked (F4).
- **Change record:** Issue #1 · Pull Request #2 · `docs/change-request-CR-001.md`