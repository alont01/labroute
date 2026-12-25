import json
import tempfile
import unittest
from pathlib import Path
from labroute import load, run


class LabTest(unittest.TestCase):
    def test_demo(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            data = load("lab.json")
            report = run(data, out)
            self.assertEqual(report["accuracy"], 1)
            self.assertEqual(report, run(data, out))
            self.assertIn('"orders" -> "storage"', (out / "map.dot").read_text())
            rows = (out / "train.jsonl").read_text().splitlines()
            self.assertEqual([json.loads(r)["messages"][1]["content"] for r in rows],
                             [r[1] for r in data["train"]])

    def test_invalid_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            for key, row in [("dependencies", ["portal", "unknown"]),
                             ("test", load("lab.json")["train"][0])]:
                data = load("lab.json")
                data[key].append(row)
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    load(path)
