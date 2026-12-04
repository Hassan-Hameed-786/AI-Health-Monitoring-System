# AI Health Monitoring System: Dengue & Typhoid Fever

An offline, explainable desktop assistant that takes a patient's symptoms, temperature and fever duration and gives a preliminary assessment for **dengue** and **typhoid** fever. Every result is explained: the doctor sees which facts were entered, which rules fired and why the system reached its conclusion.

Semester project for **Artificial Intelligence Systems**, BE Mechatronics, Air University, Islamabad.
Built with **Python 3 and Tkinter**, standard library only.

![Diagnosis result](screenshots/01_app_diagnosis.png)

## AI techniques

| Technique | Where in the code |
|---|---|
| Knowledge base written in **Conjunctive Normal Form (CNF)**, one sentence with `∧`, `∨`, `¬` | `CNF_KB`, `CLAUSES`, `to_horn()` |
| **Forward chaining** (PL-FC-Entails: agenda + count + inferred, Modus Ponens) | `forward_chain()` |
| **AND-OR graph** of the rules (AND = all premises of a rule, OR = alternative rules for the same conclusion) | `and_or_graph()` |
| First-order rules that hold **for every patient x**, with substitution `{x / name}` | `fol()` and the report text |
| **Belief state** + **AND-OR contingency plan** when the evidence is not enough | `diagnose()`, `contingency_plan()` |
| Daily treatment schedule as a **Constraint Satisfaction Problem**: backtracking, MRV heuristic, forward checking | `allowed()`, `backtrack()` |

## Features

- Sign-up and login with SHA-256 hashed passwords
- Patient records saved encrypted on disk, with visit history
- Handles missing values and converts °C to °F automatically
- Built-in **Tests** page (expected vs actual result for every test case) plus Python unit tests
- Runs fully offline

## How to run

```bash
python health_monitoring_ai.py
```

On the first run, create an account, then log in. No internet connection or extra libraries are needed (Tkinter comes with the standard Python installer on Windows).

## Tests

```bash
python -m unittest test_health_monitoring    # 10 unit tests: CNF, Horn clauses, forward chaining, diagnosis
python run_tests.py                          # runs every case in test_template.csv: 8 / 8 passed
```

Add a row to `test_template.csv` (inputs + expected result) to add a new test case. The same cases appear on the app's Tests page.

## Performance of the CSP solver

```bash
python benchmark_csp.py
```

`benchmark_csp.py` runs the app's scheduler (backtracking + MRV + forward checking) against forward checking alone and plain backtracking, and checks every answer. "Values tried" counts how many task-time choices the search makes; it is the same on every machine. Times are averages of 500 runs on a laptop and vary by machine.

| Problem | Backtracking + MRV + forward checking (app) | Forward checking only (no MRV) | Plain backtracking |
|---|---|---|---|
| Real schedule: 6 tasks, 24,576 possible assignments | 19 values, ~0.2 ms | 19 values, ~0.2 ms | 126 values, ~0.35 ms |
| Same tasks in reverse order | 84 values, ~0.5 ms | 69 values, ~0.5 ms | 490 values, ~1.2 ms |
| Impossible: 4 doses 6 h apart in one day (196,608 assignments) | 80 values, ~0.9 ms, no solution | 80 values, ~0.8 ms, no solution | 776 values, ~2.3 ms, no solution |

Every solver finds a valid schedule, and every one correctly reports that the impossible case has no solution. Forward checking cuts the search 6 to 10 times compared with plain backtracking. On a problem this small MRV adds little (in one order it tries slightly more values); it should matter more on larger schedules, such as several patients sharing staff and lab slots.

## Screenshots

| Create account | Login |
|---|---|
| ![Create account](screenshots/02_app_create_account.png) | ![Login](screenshots/03_app_login.png) |

| Code | App |
|---|---|
| ![Knowledge base in CNF](screenshots/04_code_knowledge_base_cnf.png) | ![Diagnosis result](screenshots/01_app_diagnosis.png) |
| ![Forward chaining code](screenshots/05_code_forward_chaining.png) | ![Forward chaining and AND-OR graph](screenshots/06_app_forward_chaining_and_or_graph.png) |
| ![Contingency plan code](screenshots/07_code_contingency_plan.png) | ![Uncertain case with contingency plan](screenshots/08_app_contingency_plan.png) |
| ![CSP scheduler code](screenshots/09_code_csp_scheduler.png) | ![Treatment schedule](screenshots/10_app_treatment_schedule.png) |
| ![Unit tests code](screenshots/11_code_unit_tests.png) | ![Tests page](screenshots/12_app_test_cases.png) |

## Files

| File | Contents |
|---|---|
| `health_monitoring_ai.py` | The complete program |
| `test_health_monitoring.py` | Python unit tests |
| `run_tests.py`, `test_template.csv` | Test data template and its runner |
| `benchmark_csp.py` | Performance test for the CSP scheduler |
| `docs/231814_Hassan_Hameed_Project_Report.pdf` / `.docx` | Final project report |
| `docs/Project_Brief.pdf` | Project problem statement |
| `screenshots/` | App and code screenshots |

`users.txt` and `patient_records.txt` are created automatically when the app runs and are not part of the repository.

## Author

Hassan Hameed, BE Mechatronics (2023–2027), Air University, Islamabad.
Supervisor: Engr. Imran Shabkhez Sarwar.

> ⚠️ Educational project, not a medical device. The final diagnosis must always be made by a qualified doctor.
