import unittest
from collections import Counter
from corpus import corpus, LABELS, LEVELS


class CorpusTests(unittest.TestCase):
    def test_splits(self):
        rows = corpus()
        self.assertEqual(len({r["text"].casefold() for r in rows}), 180)
        families = {}
        for row in rows:
            self.assertEqual(families.setdefault(row["family"], row["split"]), row["split"])
        self.assertEqual(len(families), 72)
        counts = Counter((r["label"], r["level"], r["split"]) for r in rows)
        for label in LABELS:
            for level in LEVELS:
                for split, expected in [("train", 12), ("dev", 1), ("test", 2)]:
                    self.assertEqual(counts[label, level, split], expected)
