# LabRoute roadmap • Local model choice and retraining

**Decision under test** — Can a small local model and a software controller match a team of specialists at lower total cost? The first deliverable is a reproducible comparison and retraining workflow for written security reports. The application mapper builds a graph from supplied inventories and documented dependencies. These tasks do not establish autonomous penetration-testing capability.

This plan sets development priorities ahead of the [web pilot](WEB_PLAN.md) and the full [dataset collection target](DATA_PLAN.md). Existing scripts remain experiments. The configuration below is a design example, not executable today.

## What the operator controls

Choose a supported model by task, point to a local dataset, select a training method, set resource limits and pin a release. The same application inventory and report format should work across supported profiles. Changing between registered profiles should require no Python edits. New architectures can require new integration code.

```json
{
  "mapping": "inventory-parser",
  "controller": "rules",
  "report_profile": "minilm-linear",
  "training": {
    "dataset": "local/reviewed-v1.jsonl",
    "method": "fit-head",
    "seed": 42
  },
  "limits": {
    "device": "cpu",
    "offline": true,
    "max_paid_requests": 0,
    "max_resident_models": 1
  }
}
```

### Candidate profiles

| Option | Appropriate use | What changes at training time | Current evidence |
|---|---|---|---|
| Rules only | Inventory parsing, orchestration and keyword baseline | No model training | Inventory graph and keyword routing demos exist |
| MiniLM-L6-v2 | Low-cost first candidate for report classification | Fit a multiclass head over frozen embeddings | Existing experiment trains three binary policies. A shared multiclass head is proposed |
| SmolLM2-135M-Instruct | Compare an open-weight language model on the same reports | Fit version-specific LoRA weights | Existing experiment uses three binary adapters and a hardcoded final layer |
| Additional user-selected models | Only for tasks with a demonstrated need | Depends on registered training support | Require independent compatibility and performance checks |

For each revision publish supported tasks, tokenizer and weight digests, license terms, runtime, device, dtype, measured memory, inference support and retraining support separately. Validate the task label order, preprocessing, adapter target, dimensions and exact base revision before use. Reject unsupported combinations and never fall back to a paid service. An inference-only profile must refuse a training request with an actionable explanation.

The current MiniLM and SmolLM2 weight files occupy about 90 MB and 269 MB respectively. The three balanced adapters together occupy about 204 KB. These are file sizes, not memory or speed estimates. Sharing weights saves storage but each extra inference still consumes time.

## Delivery order

1. **One evaluator.** Import reviewed local JSONL with source, application family, case ID, text, label and split. Validate labels and permissions, reject duplicates across splits and keep entire related application families together. Use the same cases and preprocessing policy for all candidates. Score OTHER as an explicit class. REVIEW is an abstention that consumes reviewer time and does not earn a correct classification. The 24 previously inspected cases remain regression tests only.
2. **One local comparison.** One command should benchmark rules, one MiniLM classifier and the existing SmolLM2 approach against the shared evaluator. Record the exact configuration, data digest, machine and per-case predictions. Validate offline execution with network access disabled after setup. Do not name a winner until independent cases exist.
3. **Retraining without source edits.** First implement import, validation, training, evaluation and rollback for MiniLM. Then support a pinned SmolLM2 adapter with the same workflow. Expose method-specific options such as learning rate, steps and adapter rank only where supported. Tune on validation data. Save each candidate separately with its dataset version, base revision, training options, seed and metrics. Promote explicitly, preserve the last working release and verify rollback by reproducing its predictions. Demonstrate the entire cycle on both model families before calling them interchangeable for this task.
4. **Architecture comparison.** Run the experiment below before investing in additional specialist weights or team RL. Keep the existing simulator as a test of state transitions. Its 81 cases say nothing about real model quality.
5. **Expand conditionally.** If the user-visible application state changes the answer, run the matched browser and structured-evidence experiments in the web plan. Revisit RL only for sequential decisions where supervised models or simple rules measurably fall short.

## Cost accounting

Count all models, retries and review time across the entire workflow. Measure cold start, warm median and p95 latency, throughput, peak memory, training time, review rate and review minutes. Show separate totals for 100, 1,000 and 10,000 reports between retraining runs. Use actual local rates or report time and resource units without guessing dollar costs.

```text
cycle cost = training and evaluation cost (including failed runs)
           + inference cost for the cycle + human review cost
cost per 1,000 reports = 1,000 × cycle cost / reports processed
```

Report correct automatic decisions and coverage alongside cost. If review time is unknown, show how the result changes with assumed review minutes. Zero paid API requests does not mean zero operating cost.

## One model or several agents?

An orchestrator is responsible for workflow state. It can be ordinary code that validates inputs, runs the inventory parser, selects a report profile, enforces budgets and sends uncertain results to review. An agent is a role with its own instructions and state. Multiple roles can reuse one loaded model. A separate model per role is an additional choice, not a requirement.

Start with one classifier. To test whether roles help, use one compatible language model across the following four conditions. A classifier that only outputs a label cannot be assumed to support self-review. Verify that capability before running the comparison.

| Condition | What runs | What the comparison tests |
|---|---|---|
| A | One model classifies once | Cheapest language-model baseline |
| B | The same model revisits its own decision within the team's budget | Value of additional inference |
| C | The same weights handle separate role prompts under the code controller | Value of splitting the task, compared with B |
| D | Same controller and roles, with role-specific adapters | Value of separate training, compared with C |

Use the same evidence, training data access, output labels, independent test families and total budget ceiling. Record realized cost as well as the ceiling. Count retries and coordination. Keep the stronger of the cheap rules and encoder baselines in the comparison. If C only beats A, more compute could explain the gain. Agreement between agents sharing weights is not independent verification.

Before opening the evaluation set, freeze thresholds and model versions. Compare macro-F1, per-class recall, abstentions, unsupported decisions and cost over repeated training seeds. For this report pilot, keep the simpler option unless a challenger reproducibly gains at least three macro-F1 percentage points at equal or lower cost, or saves at least 20% with no drop in macro-F1. In either case require no increase in unsupported decisions or review rate. Check uncertainty by application family and retain the simpler choice when evidence is inconclusive. These are proposed engineering gates, not measured gains. Workflow decisions need their own safety tests.

## Independent review

Two reviewers challenged the assumption that several specialists are worth their cost. The current scripts use incompatible scoring for abstentions and the LoRA trainer assumes one exact model layout. These findings moved consistent evaluation and rollback ahead of further simulation or model scaling. One reviewer would accept a one-point quality loss for cost savings. The proposed default preserves quality until the owner explicitly chooses a different tradeoff.
