"""Offline routing of supplied lab findings to review specialists."""
import argparse
import json
import random
import re
from collections import defaultdict
from pathlib import Path

SPECIALISTS = {
    "CWE-79": "Review context-aware output encoding and safe rendering APIs.",
    "CWE-89": "Review parameter binding and separation of SQL from data.",
    "CWE-862": "Review server-side permission checks and deny-by-default behavior.",
}


def load(path):
    data = json.loads(Path(path).read_text())
    nodes = data["components"]
    if not nodes or len(nodes) != len(set(nodes)):
        raise ValueError("Provide unique components")
    for source, dest in data["dependencies"]:
        if source not in nodes or dest not in nodes:
            raise ValueError("Unknown dependency endpoint")
    for split in ("train", "test"):
        if not data[split]:
            raise ValueError("Empty split")
        for node, summary, label in data[split]:
            if node not in nodes or label not in SPECIALISTS or not tokens(summary):
                raise ValueError("Invalid finding")
    if {r[1].casefold() for r in data["train"]} & {r[1].casefold() for r in data["test"]}:
        raise ValueError("Repeated summary across splits")
    return data


def tokens(summary):
    return set(re.findall(r"[a-z]+", summary.lower()))


class Router:
    def __init__(self):
        self.weights = defaultdict(float)

    def score(self, summary, action):
        words = sorted(tokens(summary))
        return sum(self.weights.get((action, w), 0) for w in words) / max(len(words), 1)

    def route(self, summary):
        return max(SPECIALISTS, key=lambda a: self.score(summary, a))

    def train(self, rows, seed=42, epochs=100):
        rng = random.Random(seed)
        for _ in range(epochs):
            for _, summary, label in rng.sample(rows, len(rows)):
                action = (rng.choice(list(SPECIALISTS)) if rng.random() < 0.25
                          else self.route(summary))
                reward = 1 if action == label else -1
                delta = 0.2 * (reward - self.score(summary, action))
                for word in tokens(summary):
                    self.weights[action, word] += delta


def run(data, out):
    out.mkdir(parents=True, exist_ok=True)
    quote = json.dumps
    lines = ["digraph lab {"]
    lines += [f"  {quote(n)};" for n in data["components"]]
    lines += [f"  {quote(a)} -> {quote(b)};" for a, b in data["dependencies"]]
    (out / "map.dot").write_text("\n".join(lines + ["}"]) + "\n")
    with (out / "train.jsonl").open("w") as stream:
        for _, summary, label in data["train"]:
            messages = [
                {"role": "system", "content": "Classify as one of " + ", ".join(SPECIALISTS)},
                {"role": "user", "content": summary},
                {"role": "assistant", "content": label},
            ]
            print(json.dumps({"messages": messages}), file=stream)
    router = Router()
    router.train(data["train"])
    results = []
    for node, summary, label in data["test"]:
        action = router.route(summary)
        results.append(dict(component=node, summary=summary, predicted=action,
                            expected=label, guidance=SPECIALISTS[action]))
    report = dict(accuracy=sum(r["predicted"] == r["expected"] for r in results)
                  / len(results), results=results)
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path, default=Path("build"))
    args = parser.parse_args()
    print(json.dumps(run(load(args.input), args.out), indent=2))
