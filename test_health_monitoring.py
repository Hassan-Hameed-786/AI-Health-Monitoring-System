# =====================================================================
#   UNIT TESTS (Python unittest)  -  run:  python -m unittest -v test_health_monitoring
#   Each test checks ONE small part of the program on its own.
# =====================================================================
import unittest                                           # Python's built-in testing library
src = open("health_monitoring_ai.py", encoding="utf-8").read()   # read the main program as text
exec(src[:src.index("# ============ CH 6")])            # load the knowledge base functions (no GUI window)
class TestKnowledgeBase(unittest.TestCase):               # tests for the CNF knowledge base
    def test_cnf_has_8_clauses(self):                     # the KB sentence splits into 8 clauses on ∧
        self.assertEqual(len(CLAUSES), 8)
    def test_clause_to_horn(self):                        # ¬a ∨ ¬b ∨ c  becomes  a ∧ b ⇒ c
        self.assertEqual(to_horn("¬high_fever ∨ ¬eye_pain ∨ dengue_pattern"), (["high_fever", "eye_pain"], "dengue_pattern"))
    def test_every_clause_is_horn(self):                  # every clause has exactly ONE positive literal
        for clause in CLAUSES:
            self.assertEqual(sum(not lit.startswith("¬") for lit in clause.split(" ∨ ")), 1)
class TestForwardChaining(unittest.TestCase):             # tests for forward chaining (Modus Ponens)
    def test_rule_fires(self):                            # all premises known -> conclusion derived
        fired = forward_chain(["high_fever", "eye_pain", "fever"])
        self.assertIn((["fever", "dengue_pattern"], "Dengue"), fired)
    def test_rule_does_not_fire(self):                    # one premise missing -> nothing derived
        self.assertEqual(forward_chain(["high_fever"]), [])
class TestDiagnosis(unittest.TestCase):                   # tests for the final result
    def test_dengue(self):
        self.assertEqual(diagnose(103, 3, ["eye_pain", "joint_pain", "rash"])[3], "Dengue Fever")
    def test_typhoid(self):
        self.assertEqual(diagnose(101.3, 7, ["stomach_pain", "appetite_loss", "weakness"])[3], "Typhoid Fever")
    def test_uncertain(self):                             # not enough evidence -> belief state keeps both fevers
        self.assertEqual(diagnose(101, 2, ["eye_pain", "stomach_pain"])[3], "Uncertain - Test Needed")
    def test_no_fever(self):
        self.assertEqual(diagnose(98.6, 1, [])[3], "No Fever Detected")
    def test_missing_temperature(self):                   # missing temperature -> fever assumed
        self.assertEqual(diagnose(None, None, ["joint_pain", "rash"])[3], "Dengue Fever")
if __name__ == "__main__":                                # allows:  python test_health_monitoring.py
    unittest.main(verbosity=2)
