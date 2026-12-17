"""Checks the rules in points.py against the law text. Run: .venv/bin/python -m unittest discover api"""
import re
import unittest

import legal
from points import SHORTAGE_GROUPS, THRESHOLD, calculate
from test_points import DEGREE, INSTITUTION, profile


class LegalTest(unittest.TestCase):
    def test_search_returns_whole_sections(self):
        self.assertEqual([chunk["label"] for chunk in legal.search(["§20b AufenthG", "Anlage AufenthG"])],
                         ["§20b Abs. 1 AufenthG", "§20b Abs. 2 AufenthG", "§20b Abs. 3 AufenthG", "Anlage AufenthG"])
        self.assertEqual(len(legal.CHUNKS), 64)  # 63 paragraphs and the funds amount
        self.assertEqual(legal.search([]), [])

    def test_points_match_the_annex(self):
        annex = legal.CHUNKS["law:aufenthg-anlage"]["text"]
        expected = {int(number): int(points) for number, points in re.findall(r"^(\d+) (\d)$", annex, re.M)}
        profiles = [
            profile(partial_recognition=True, german_level="B2", english_level="C1", work_years_last_7=5, age=35,
                    isco08_code="2512", six_months_in_germany=True, partner_applies_too=True),
            profile(german_level="B1", work_years_last_5=2, age=40),
            profile(german_level="A2"),
        ]
        actual = {int(row["legal_ref"].rsplit(" ", 1)[1]): row["points"]
                  for item in profiles for row in calculate(item, INSTITUTION, DEGREE)["breakdown"]}
        self.assertEqual(actual, expected)
        self.assertEqual(THRESHOLD, 6)
        self.assertIn("Mindestpunktzahl beträgt sechs Punkte", annex)

    def test_shortage_groups_match_the_law(self):
        text = legal.CHUNKS["law:aufenthg-18g-abs1"]["text"]
        groups = re.search(r"Gruppen ([\d, oder]+) nach", text)[1]
        self.assertEqual(set(re.findall(r"\d+", groups)), set(SHORTAGE_GROUPS))

    def test_citation_needs_the_exact_paragraph(self):
        def cited(answer):
            return [chunk["label"] for chunk in legal.CHUNKS.values() if legal.is_cited(chunk, answer)]

        self.assertEqual(cited("根据§20a Abs. 2 AufenthG，可以。"), ["§20a Abs. 2 AufenthG"])
        self.assertEqual(cited("See § 2 Abs. 11a AufenthG."), ["§2 Abs. 11a AufenthG"])
        self.assertEqual(cited("§2 Abs. 11 AufenthG means B1."), ["§2 Abs. 11 AufenthG"])
        self.assertEqual(cited("You need EUR 1,091 per month."), ["Make it in Germany"])
        self.assertEqual(cited("No source here."), [])
        both = ["§20a Abs. 3 AufenthG", "§20a Abs. 4 AufenthG"]
        for answer in ("§20a Abs. 3 und 4 AufenthG", "§ 20a Absatz 3, 4 AufenthG.", "（§20a Abs. 3和4 AufenthG）", "§20a Abs. 3 and Abs. 4."):
            self.assertEqual(cited(answer), both, answer)
        self.assertEqual(cited("§20a Abs. 3 and 6 points"), both[:1])
        self.assertEqual(cited("See the Annex AufenthG."), ["Anlage AufenthG"])
        self.assertEqual(cited("§8 Abs. 1 Satz 2 AufenthG"), [])
        self.assertEqual(cited("§8 Abs. 1 BeschV"), ["§8 Abs. 1 BeschV"])


if __name__ == "__main__":
    unittest.main()
