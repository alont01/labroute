import tempfile
import unittest
from pathlib import Path

from labroute import SPECIALISTS, load

try:
    import numpy as np
except ImportError:
    raise unittest.SkipTest("Install requirements-rl.txt to test specialists")
from specialists import evaluate, run, train


class PolicyTests(unittest.TestCase):
    def test_reload_and_label_isolation(self):
        data = load("lab.json")
        vectors = np.eye(3)[[0, 0, 1, 1, 2, 2, 0, 1, 2]]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            result = run(data, vectors, out)
            self.assertEqual(result["accuracy"], 1)
            self.assertEqual(run(data, vectors, out, reuse=True), result)
            before = [p.read_bytes() for p in sorted(out.glob("CWE*.json"))]
            data["test"][0][2] = "CWE-89"
            self.assertLess(run(data, vectors, out)["accuracy"], 1)
            self.assertEqual(before, [p.read_bytes() for p in sorted(out.glob("CWE*.json"))])

    def test_ambiguous_or_no_match(self):
        for weight in (0., 1.):
            policies = {k: np.array([weight]) for k in SPECIALISTS}
            result = evaluate(np.ones((1, 1)), [["portal", "example", "CWE-79"]], policies)
            self.assertIsNone(result["routes"][0]["route"])

    def test_missing_class(self):
        with self.assertRaises(ValueError):
            train(np.eye(2), np.array([False, False]), 5, 42)
