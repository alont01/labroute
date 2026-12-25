"""Train independent one-step REINFORCE policies on written reports."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from labroute import SPECIALISTS, load

REV = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
FILES = {
    "model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
}


def encode(folder, texts):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    for name, digest in FILES.items():
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected file digest for {name}")
    tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tok.enable_padding()
    tok.enable_truncation(max_length=256)
    ort.disable_telemetry_events()
    model = ort.InferenceSession(str(folder / "model.onnx"), providers=["CPUExecutionProvider"])
    vectors = []
    for start in range(0, len(texts), 32):
        batch = tok.encode_batch(texts[start:start + 32])
        ids = np.array([item.ids for item in batch], dtype=np.int64)
        mask = np.array([item.attention_mask for item in batch], dtype=np.int64)
        hidden = model.run(None, dict(input_ids=ids, attention_mask=mask,
                                      token_type_ids=np.zeros_like(ids)))[0]
        pooled = (hidden * mask[:, :, None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
        vectors.extend(pooled / np.linalg.norm(pooled, axis=1, keepdims=True))
    return np.array(vectors)


def probability(x, weights):
    return 1 / (1 + np.exp(-np.clip(x @ weights, -40, 40)))


def train(x, labels, steps, seed):
    rng = np.random.default_rng(seed)
    groups = [np.flatnonzero(labels == value) for value in (False, True)]
    if steps < 1 or any(len(g) == 0 for g in groups):
        raise ValueError("Need positive steps and both positive and negative examples")
    weights = np.zeros(x.shape[1])
    rewards = []
    for _ in range(steps):
        indices = np.concatenate([rng.choice(group, 8) for group in groups])
        batch = x[indices]
        p = probability(batch, weights)
        accept = rng.random(len(batch)) < p
        reward = np.where(accept == labels[indices], 1., -1.)
        # Gradient of log Bernoulli policy times sampled reward.
        weights += 0.5 * batch.T @ (reward * (accept - p)) / len(batch)
        rewards.append(float(reward.mean()))
    return weights, rewards


def evaluate(x, rows, weights):
    names = list(SPECIALISTS)
    scores = np.column_stack([probability(x, weights[name]) for name in names])
    report = {"specialists": {}, "routes": []}
    for j, name in enumerate(names):
        target = np.array([row[2] == name for row in rows])
        accept = scores[:, j] > 0.5
        report["specialists"][name] = {
            "tp": int(sum(target & accept)), "fp": int(sum(~target & accept)),
            "tn": int(sum(~target & ~accept)), "fn": int(sum(target & ~accept)),
            "mean_reward": float(np.where(target == accept, 1, -1).mean())}
    for (node, _, label), values in zip(rows, scores):
        choices = np.flatnonzero(values > 0.5)
        route = names[choices[0]] if len(choices) == 1 else None
        report["routes"].append(dict(component=node, expected=label, route=route,
                                     guidance=SPECIALISTS.get(route, "Manual review"),
                                     scores=dict(zip(names, values.tolist()))))
    report["accuracy"] = sum(r["route"] == r["expected"] for r in report["routes"]) / len(rows)
    return report


def run(data, vectors, out, steps=300, seed=42, reuse=False):
    out.mkdir(exist_ok=True, parents=True)
    n = len(data["train"])
    policies = {}
    for i, name in enumerate(SPECIALISTS):
        path = out / (name + ".json")
        if not reuse:
            labels = np.array([row[2] == name for row in data["train"]])
            weights, history = train(vectors[:n], labels, steps, seed + i)
            checkpoint = dict(encoder=REV, name=name, seed=seed+i, steps=steps,
                              weights=weights.tolist(), rewards=history)
            path.write_text(json.dumps(checkpoint))
        saved = json.loads(path.read_text())
        if saved["name"] != name or saved["encoder"] != REV:
            raise ValueError("Incompatible checkpoint")
        policies[name] = np.array(saved["weights"])
    report = evaluate(vectors[n:], data["test"], policies)
    (out / "evaluation.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("build/rl"))
    parser.add_argument("--steps", type=int, default=300)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--reuse", action="store_true")
    args = parser.parse_args()
    data = load(args.input)
    vectors = encode(args.model, [r[1] for r in data["train"] + data["test"]])
    print(json.dumps(run(data, vectors, args.out, args.steps, args.seed, args.reuse), indent=2))
