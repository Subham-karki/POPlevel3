"""
Automated tests for the Lab Sample and Test Management System.
"""
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import main


class LabTestCase(unittest.TestCase):
    """Fresh data files for every test."""
    def setUp(self):
        old = os.getcwd()
        folder = tempfile.TemporaryDirectory()
        os.chdir(folder.name)
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, old)   # runs first (last in, first out)
        main.setup_files()

    def run_with(self, action, *answers):
        """Run a function, typing the answers for it. Returns printed text."""
        out = io.StringIO()
        with patch("builtins.input", side_effect=answers), redirect_stdout(out):
            action()
        return out.getvalue()

    def make_sample_and_test(self):
        tech = main.Technician("tech")
        self.run_with(tech.add_sample, "P1", "yes", "2")   # 2 = Blood
        self.run_with(tech.add_test, "S1")
        return tech


class TestResultRules(LabTestCase):
    def test_blood_pressure_boundaries(self):
        cases = [("89", "59", "Low"), ("119", "79", "Normal"),
                 ("120", "79", "Slightly High"), ("140", "80", "High Blood")]
        for upper, lower, expected in cases:
            with self.subTest(upper=upper, lower=lower):
                with patch("builtins.input", side_effect=[upper, lower]):
                    condition = main.check_result("Blood Pressure")[2]
                self.assertTrue(condition.startswith(expected), condition)

    def test_sugar_boundaries(self):
        fasting, urine = "Blood Sugar (Fasting)", "Urine Sugar"
        cases = [(fasting, "69", "Low"), (fasting, "70", "Normal"),
                 (fasting, "100", "Possible Prediabetes"),
                 (fasting, "126", "Possible Diabetes"),
                 (urine, "15", "Normal"), (urine, "16", "Sugar in Urine")]
        for name, level, expected in cases:
            with self.subTest(name=name, level=level):
                with patch("builtins.input", side_effect=[level]):
                    condition = main.check_result(name)[2]
                self.assertTrue(condition.startswith(expected), condition)

    def test_bad_numbers_are_asked_again(self):
        with patch("builtins.input", side_effect=["abc", "-1", "500", "nan", "90"]), \
            redirect_stdout(io.StringIO()):
            self.assertEqual(main.number("x"), 90)

    def test_diastolic_above_systolic_is_rejected(self):   # earlier defect
        with patch("builtins.input", side_effect=["80", "120", "120", "80"]), \
             redirect_stdout(io.StringIO()):
            self.assertEqual(main.check_result("Blood Pressure")[0], "120/80 mmHg")


class TestAccounts(LabTestCase):
    def test_new_patient_gets_next_id(self):
        self.assertEqual(main.create_patient("A", "9811111111", "x")[0], "P2")

    def test_duplicate_phone_rejected(self):
        with self.assertRaises(main.LabError):
            main.create_patient("A", "9800000000", "x")

    def test_password_none_can_log_in(self):               # earlier defect
        main.create_patient("A", "9811111111", "None")
        with patch("builtins.input", side_effect=["p2", "None"]):
            self.assertIsInstance(main.login(), main.Patient)

    def test_three_wrong_passwords(self):
        with patch("builtins.input", side_effect=["admin", "no"] * 3), \
             redirect_stdout(io.StringIO()):
            self.assertIsNone(main.login())

    def test_admin_cannot_delete_self(self):
        with self.assertRaises(main.LabError):
            self.run_with(main.Admin("admin").delete_user, "admin")


class TestWorkflow(LabTestCase):
    def test_patient_sees_result_only_after_approval(self):
        tech = self.make_sample_and_test()
        self.run_with(tech.enter_result, "T1", "90")
        patient = main.Patient("P1")
        self.assertNotIn("90 mg/dL", self.run_with(patient.my_results))
        self.run_with(main.Doctor("doctor").approve, "T1")
        self.assertIn("90 mg/dL", self.run_with(patient.my_results))
        self.assertIn("READY", self.run_with(main.track_sample, "S1", "P1"))

    def test_pending_test_cannot_be_approved(self):
        self.make_sample_and_test()
        with self.assertRaises(main.LabError):
            self.run_with(main.Doctor("doctor").approve, "T1")

    def test_approved_result_cannot_be_changed(self):
        tech = self.make_sample_and_test()
        self.run_with(tech.enter_result, "T1", "90")
        self.run_with(main.Doctor("doctor").approve, "T1")
        with self.assertRaises(main.LabError):
            self.run_with(tech.enter_result, "T1")

    def test_same_test_cannot_be_assigned_twice(self):
        tech = self.make_sample_and_test()
        with self.assertRaises(main.LabError):
            self.run_with(tech.add_test, "S1")

    def test_deleting_patient_removes_records(self):       # earlier defect
        self.make_sample_and_test()
        self.run_with(main.Admin("admin").delete_user, "P1")
        self.assertTrue(main.load("samples.csv").empty)
        self.assertTrue(main.load("tests.csv").empty)


if __name__ == "__main__":
    unittest.main()