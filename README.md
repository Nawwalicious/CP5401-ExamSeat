# ExamSeat — Proctored Exam Room Booking

CP5401 Software Quality Engineering · Assessment 3 · Nawwal Ahmed

ExamSeat lets **exam administrators** schedule exam sessions into rooms and lets
**students** book a seat in those sessions. Every action is checked against clear,
testable business rules: booking windows, room capacity, one booking per subject, no
room double-booking, and valid session times.

> The goal of this project is the **software quality engineering process**, not
> application complexity. Requirements, tests, CI, change control and releases are the
> main deliverables.

| | |
|---|---|
| **Live app** | https://cp5401-examseatgit-nciiz9snv3irz8gag4jbd2.streamlit.app/ |
| **Requirements & quality baseline** | [requirements.md](requirements.md) |
| **CI workflow** | [.github/workflows/quality-checks.yml](.github/workflows/quality-checks.yml) |
| **Releases** | V1.0 baseline · V1.1 after the approved change (see GitHub Releases) |

## Users and features (V1.0)

| Role | Can do |
|---|---|
| Exam Admin | **FR1** create exam sessions · **FR2** view timetable and session rosters |
| Student | **FR2** view timetable · **FR3** book a seat · see own bookings |

Login is **simulated** with a user picker in the sidebar (requirements.md, A1). Role
permissions are still enforced in the service layer and covered by tests (QR2).

## Design: why the code is split this way

```
app.py                 Streamlit UI: displays data, collects input, nothing else
examseat/
  rules.py             BR1-BR5 as pure functions (no database, no UI)  -> unit tests
  service.py           one method per user action: role check -> rules -> save
  storage.py           SQLite load/save only
  models.py, errors.py simple records and error types
  seed.py              simulated users + demo data
tests/
  test_rules.py        unit tests: every rule at valid, boundary and invalid inputs
  test_service.py      integration tests: whole actions, permissions, "rejected = no change"
```

The UI can only act through `service.py`, so a rule cannot be skipped by the interface.
Keeping the rules free of Streamlit is what makes them testable (QR3).

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
streamlit run app.py
```

## Run the quality checks locally (same as CI)

```bash
ruff check .
pytest --cov=examseat --cov-report=term-missing --cov-fail-under=90
```

## Continuous integration

GitHub Actions runs **lint (ruff) → tests → coverage ≥ 90%** on every push and every
Pull Request into `main`. A Pull Request is only merged when this workflow is green.

## Known limitations

- Streamlit Community Cloud storage is not permanent, so data resets when the app restarts. Demo data is re-seeded automatically (R3).
- Authentication is simulated (A1).
- See requirements.md, section 7, for features that are out of scope.
