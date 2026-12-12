import unittest

from verify_public import assess, public_rating


class EvidenceTests(unittest.TestCase):
    def bot(self, rating=1200, sets=100):
        return {"name": "fixture-bot", "house": False, "theater": "armor",
                "theaters": {"armor": {"ladder": "public", "rating": rating, "sets": sets}}}

    def test_candidate_never_becomes_payment(self):
        result = assess(self.bot(), self.bot(900), {})
        self.assertTrue(result["observable_thresholds_met"])
        self.assertEqual(result["verified_income_mxn"], 0)
        self.assertEqual(result["status"], "candidate_only_not_submitted")
        self.assertTrue(result["pending"])

    def test_cup_rating_cannot_substitute_for_public_rating(self):
        bot = {"theater": "armor", "ladders": [{"ladder": "cup", "rating": 9999}]}
        self.assertIsNone(public_rating(bot))
        self.assertFalse(assess(self.bot(), bot, {})["observable_thresholds_met"])

    def test_missing_sets_fails_closed(self):
        self.assertFalse(assess(self.bot(1200, None), self.bot(900), {})
                         ["observable_thresholds_met"])

    def test_equal_rating_is_not_above(self):
        self.assertFalse(assess(self.bot(900), self.bot(900), {})
                         ["observable_thresholds_met"])

    def test_active_armor_fallback(self):
        bot = {"theater": "armor", "versions": [
            {"active": True, "label": "starter-3", "rating": 879, "games": 288}]}
        self.assertEqual(public_rating(bot)["rating"], 879)
        self.assertTrue(assess(self.bot(), bot, {})["observable_thresholds_met"])

    def test_ambiguous_active_versions_fail_closed(self):
        bot = {"theater": "armor", "versions": [
            {"active": True, "rating": 879}, {"active": True, "rating": 920}]}
        self.assertIsNone(public_rating(bot))


if __name__ == "__main__":
    unittest.main()
