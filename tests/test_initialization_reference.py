import unittest

from protocol.initialization_reference import meets_initialization_rarity
from protocol.rarity_reference import score_centi_bits


class InitializationRarityTests(unittest.TestCase):
    def test_inclusive_threshold(self):
        for score, expected in ((0, False), (3999, False), (4000, True), (4001, True)):
            with self.subTest(score=score):
                self.assertIs(meets_initialization_rarity(score), expected)

    def test_published_scores_nearest_threshold(self):
        # Illustrative text with a synthetic checksum, as in the rarity spec.
        examples = (
            ("bc1q" + "candy" + "q" * 28 + "candy", 3962, False),
            ("bc1qqcandyqelevat0rqqqqqqqqqqqqqqqqqu0hce3", 4008, True),
            ("bc1qcandyqsweetqhum0rqqqqqqqqqqqqqqqy6vh5s", 3896, False),
        )
        for address, expected_score, eligible in examples:
            with self.subTest(address=address):
                score = score_centi_bits(address)
                self.assertEqual(score, expected_score)
                self.assertIs(meets_initialization_rarity(score), eligible)
