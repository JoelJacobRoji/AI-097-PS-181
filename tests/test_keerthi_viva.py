"""Check the command-order exercise against hand calculations."""

import unittest

from learning.keerthi_viva import simulate


class VivaTests(unittest.TestCase):
    def test_exact_rc_and_default(self):
        for tonnes, expected in [(30, ["137500", "127500"]), (40, ["87500", "77500"])]:
            with self.subTest(tonnes=tonnes):
                totals = [simulate(tonnes, swap)["closed_totals"]["ec_payable"]
                          for swap in (False, True)]
                self.assertEqual(totals, expected)

    def test_surplus_rc_can_cover_substitution_after_i(self):
        for swap in (False, True):
            result = simulate(55, swap)
            self.assertEqual(result["closed_totals"]["ec_payable"], "7500")
            self.assertEqual(result["categories"]["II"]["cross_category_applied"], "4.000")
