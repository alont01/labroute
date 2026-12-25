# LabRoute

An offline experiment in routing labeled lab findings to security review specialists. Supply a component inventory and written findings. LabRoute draws the declared dependencies, learns which review category to choose, and exports chat training examples.

## Run the demo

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

The specialists currently return fixed review guidance. No language model is loaded or trained. The demo has six training rows and three closely related test rows. Unseen vocabulary can produce ties, which resolve to the first category. Do not use demo accuracy as a generalization estimate.

## Contributing

Useful next contributions include an abstention option, evaluation on separate exercise families, and an offline open-weight model adapter for classifying supplied reports. Include synthetic regression fixtures and run the tests before submitting a pull request. The project has no target connection or scanning functionality.
