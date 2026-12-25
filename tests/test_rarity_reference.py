import unittest

from protocol.rarity_reference import best_readings, score_centi_bits, verify_table_scores


class RarityReferenceTests(unittest.TestCase):
    def test_overlapping_ties(self):
        score, readings = best_readings("bc1qq0ccurve" + "q" * 30)
        self.assertEqual(score, 1138)
        self.assertEqual(readings, (((1, 6, "0ccur"),), ((3, 8, "curve"),)))
        self.assertEqual(best_readings("bc1q" + "q" * 38), (0, ()))

    def test_published_table(self):
        self.assertEqual(verify_table_scores(), 8727)

    def test_pdf_examples(self):
        examples = {
            "candy96lh5zcx9agssweet35va80syjgdcandy": 5005,
            "pr0tectnzdqkypmang07vrqtuats0lartt8l2c": 4955,
            "hum0rl3f9u6rsgh7dadthnlzq3ay08elevat0r": 4802,
            "m0nstergwyg55c4dfm6007w4njt9tul3jaguar": 4624,
            "harvestsnnaepkypzqmnsczsjsd38swl0yal4v": 3688,
            "camerafyq5ulkv6ya9xt95hz0alsatv0yagenu": 3636,
        }
        for payload, expected in examples.items():
            with self.subTest(payload=payload):
                self.assertEqual(score_centi_bits("bc1q" + payload), expected)

    def test_boundaries_repetition_and_overlap(self):
        examples = {
            "q" * 38: 0,
            "uantum" + "q" * 32: 0,
            "quantum" + "q" * 31: 2562,
            "candy" + "q" * 33: 1501,
            "q" * 33 + "candy": 1501,
            "q" * 32 + "candyq": 1138,
            "candy" + "q" * 28 + "sweet": 3074,
            "candy" + "q" * 28 + "candy": 3962,
            "0range" + "q" * 32: 2041,
            "candysweet" + "q" * 28: 2659,
        }
        for payload, expected in examples.items():
            with self.subTest(payload=payload):
                self.assertEqual(score_centi_bits("bc1q" + payload), expected)

    def test_rejects_text_outside_scoring_domain(self):
        for address in ("tb1q" + "q" * 38, "bc1q" + "q" * 37, "bc1q" + "o" * 38):
            with self.subTest(address=address), self.assertRaises(ValueError):
                score_centi_bits(address)
