# LabRoute

An offline experiment in routing labeled lab findings to security review specialists. Supply a component inventory and written findings. LabRoute draws the declared dependencies, learns which review category to choose, and exports chat training examples.

## Run the keyword baseline

Python 3.10+ with no third-party packages.

```sh
python3 labroute.py lab.json
python3 -m unittest -v
```

- `build/map.dot` contains the application graph. With Graphviz installed, run `dot -Tsvg build/map.dot -o build/map.svg`.
- `build/report.json` shows predictions, expected labels, review guidance and accuracy.
- `build/train.jsonl` contains only training rows in chat format for supervised fine-tuning. Adapt the chat template to the chosen model.

## How the experiment works

Each finding is a triple of component name, summary and CWE label. Each dependency points from a consumer to a component it uses. See [the synthetic fixture](lab.json) for the schema. Use sanitized, shareable exercise notes. Keep private lab exports outside the repository.

The contextual bandit observes summary words and selects one of three actions. It explores uniformly 25% of the time and otherwise picks the highest mean token score. Only the selected action receives a reward (+1 for a matching label, −1 otherwise). The graph provides report context and does not affect the policy.

| Action | Review focus |
| --- | --- |
| CWE-79 | Output encoding |
| CWE-89 | SQL parameter binding |
| CWE-862 | Authorization checks |

The baseline returns fixed review guidance and uses no pretrained encoder. The demo has six training rows and three closely related test rows. Unseen vocabulary can produce ties, which resolve to the first category. Do not use demo accuracy as a generalization estimate.

## Train three specialist policies

Use Python 3.11 in a virtual environment. Download the pinned [Apache-2.0 MiniLM encoder](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) once. Training and evaluation then run locally on CPU. The script verifies both file hashes before loading them.

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-rl.txt
mkdir -p build/minilm
base=https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41
curl -fLsS "$base/tokenizer.json" -o build/minilm/tokenizer.json
curl -fLsS "$base/onnx/model.onnx" -o build/minilm/model.onnx
python specialists.py lab.json --model build/minilm
python specialists.py lab.json --model build/minilm --reuse
python -m unittest -v
```

This is a separate routing mode. MiniLM encodes each written summary once, truncating at 256 tokens. Each CWE gets a linear Bernoulli policy on frozen normalized embeddings. At each step a specialist samples eight positive and eight negative reports with replacement, chooses accept or defer for each, and receives +1 for a correct decision or −1 otherwise. REINFORCE updates only that specialist's weights. Every category must appear in training.

The default run uses 300 steps per specialist and independent seeds starting at 42. Change them with `--steps` and `--seed`. Use a fresh `--out` directory to preserve previous runs. Each `build/rl/CWE-*.json` records weights, seed, step count and batch rewards. `--reuse` evaluates saved policies without updates. Use a disjoint test split for new evaluations.

The orchestrator routes only when exactly one acceptance score exceeds 0.5. Other reports go to manual review. Scores are uncalibrated. `build/rl/evaluation.json` includes per-class confusion counts, mean rewards and routing accuracy counting abstentions as misses. Guidance remains fixed. The six training summaries and three similar test summaries only exercise the pipeline.

## Contributing

Useful next contributions include evaluation on separate exercise families and calibration of the manual review threshold. Include synthetic regression fixtures and run the tests before submitting a pull request. The project has no target connection or scanning functionality.
