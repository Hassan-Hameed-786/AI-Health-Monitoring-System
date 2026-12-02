# =====================================================================
#   TEST RUNNER  -  checks the AI Health Monitoring System with test data
#   Add new test cases to test_template.csv, then run:  python run_tests.py
# =====================================================================
import csv                                                # read the test template (a CSV table)
src = open("health_monitoring_ai.py", encoding="utf-8").read()   # read the main program as text
exec(src[:src.index("# ============ CH 6")])            # load only the knowledge base + diagnose() (no GUI window)
def number(text):                                         # empty or wrong text -> None (missing value)
    try: return float(text)                               # a valid number
    except ValueError: return None                        # missing / invalid value
passed = 0                                                # count of passed tests
rows = list(csv.DictReader(open("test_template.csv", encoding="utf-8")))   # every row = one test case
print(f"{'ID':<5}{'Patient':<10}{'Expected':<26}{'Actual':<26}Status")    # table heading
for row in rows:                                          # run each test case
    temp, days = number(row["temperature_F_or_C"]), number(row["fever_days"])   # read the numbers
    if temp is not None and temp < 50: temp = round(temp * 9 / 5 + 32, 1)      # °C -> °F, same as the app
    actual = diagnose(temp, days, row["symptoms"].split(";"))[3]               # the program's own result
    ok = actual == row["expected_result"]                 # PASS if the result matches the expected one
    passed += ok                                          # add 1 when the test passed
    print(f"{row['test_id']:<5}{row['patient_name']:<10}{row['expected_result']:<26}{actual:<26}{'PASS' if ok else 'FAIL'}")
print(f"\n{passed} of {len(rows)} tests passed")          # final summary
