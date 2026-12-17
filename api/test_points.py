"""Run: .venv/bin/python -m unittest discover api"""
import unittest

from points import Profile, calculate

INSTITUTION = {"id": "i", "name": "Sample University", "status": "H+"}
DEGREE = {"id": "d", "name": "Sample Bachelor", "university_level": True,
          "equivalences": [{"class": "Entspricht", "german_degree_type": "Bachelor", "university_level": True}]}
POSTGRADUATE = {**DEGREE, "university_level": False, "equivalences": [
    {"class": "Entspricht", "german_degree_type": "Postgraduale Studienangebote", "university_level": False}]}


def profile(**changes):
    base = dict(degree_id="d", age=29, german_level="A2", german_certificate=False, english_level="C1",
                english_certificate=False, work_years_last_5=4, work_years_last_7=4, isco08_code="2411",
                six_months_in_germany=False, partner_applies_too=False, partial_recognition=False)
    return Profile(**{**base, **changes})


class PointsTest(unittest.TestCase):
    def check(self, route, points, institution=INSTITUTION, degree=DEGREE, **changes):
        result = calculate(profile(**changes), institution, degree)
        self.assertEqual((result["route"], result["points"]), (route, points))
        return result

    def test_demo_profile(self):
        result = self.check("A", 6)
        self.assertEqual([check["status"] for check in result["checks"]], ["pass", "pass"])
        self.assertEqual(result["missing_facts"], [])

    def test_postgraduate_master_needs_points(self):
        self.check("B", 6, degree=POSTGRADUATE)
        result = self.check("none", 5, degree=POSTGRADUATE, german_level="A1")
        self.assertIn("Gain 1 more points.", result["next_steps"])
        self.assertIn("German: A2 adds 1, B1 adds 2, B2 adds 3.", result["next_steps"])

    def test_institution_status(self):
        self.check("B", 6, institution={**INSTITUTION, "status": "H+/-"})
        self.check("none", 6, institution={**INSTITUTION, "status": "H-"})
        self.check("none", 6, institution=None)

    def test_unrated_degree_is_not_route_a(self):
        self.check("B", 6, degree={**DEGREE, "university_level": None, "equivalences": []})

    def test_exclusive_rows_count_once(self):
        self.check("A", 2 + 3 + 3 + 1, german_level="C1", work_years_last_5=5, work_years_last_7=7)

    def test_work_years_given_for_one_period(self):
        self.check("B", 6, degree=POSTGRADUATE, english_level="none", work_years_last_5=5, work_years_last_7=None)
        self.check("A", 6, work_years_last_5=None, work_years_last_7=4)
        self.check("A", 4, work_years_last_5=None, work_years_last_7=3)

    def test_partial_recognition_needs_no_degree(self):
        result = self.check("B", 10, institution=None, degree=None, partial_recognition=True)
        self.assertNotIn("ZAB", result["next_steps"][0])

    def test_age_limits(self):
        self.check("A", 6, age=35)
        self.check("A", 5, age=36)
        self.check("A", 4, age=41)
        self.assertEqual(self.check("A", 4, age=None)["missing_facts"], ["age"])

    def test_points_without_entry_language(self):
        # age 2, work 2, shortage 1, partner 1
        self.check("none", 6, degree=POSTGRADUATE, german_level="none", english_level="B1",
                   isco08_code="2512", partner_applies_too=True)


if __name__ == "__main__":
    unittest.main()
