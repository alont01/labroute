# Dynamic web environments for LabRoute

**Status** — Proposed pilot. The current 81-case simulator remains a regression test. This document describes future work. No web environment is running yet.

## What should vary

Load a running local site at the beginning of each episode. Keep its data consistent across page refreshes. Use reviewed application code and a seeded configuration to select the workflow, fictional records, roles, revision history, enabled features, defensive controls, evidence quality and presentation. A seed plus the app and fixture versions should reproduce an episode. Count independent workflows separately from regenerated data or themes.

Use secure reference apps. Vary which controls apply and which past findings the review covers. Represent past issues in labeled synthetic reports, with no switch that turns a live vulnerability on. The task is to check whether a fix is supported by current evidence and whether a documented workflow meets its acceptance criteria. This experiment cannot establish autonomous vulnerability discovery.

| Application | Workflow | Question the live state can answer |
|---|---|---|
| Publishing | Edit, approve and release a revision | Does the approval cover the current revision? |
| Expenses | Submit a claim, amend it and reconcile receipts | Does the approval still cover the current amount and attachments? |
| Support | Independently authored evaluation only | Keep the workflow and acceptance cases out of pilot development. |

The first two are development applications. The support application must come from a separate author who has not copied the development templates. Until it exists, report that no independent evaluation has taken place.

## The first experiment

Start with publishing. Create twelve pairs of episodes. Give both members of a pair byte-identical ticket text and the same initial instructions. Give them different current records that justify different answers. For example, both say “Confirm the release was approved.” In one, the editor approved revision 8 and revision 8 is current. In the other, revision 9 superseded that approval and the site correctly blocked release. Request fresh approval for the latter. Neither state requires a broken security control.

Include ready, needs rework and insufficient-evidence outcomes. Require a specific citation such as the revision and approval record. Keep the answer key outside agent-visible data. Shuffle cases, hide identifiers that disclose pairing or labels, isolate browser sessions and clear agent memory between runs. Rerun each case with cosmetic changes that preserve the answer.

1. Start each case with a fresh local database and browser context. Provide only the ordinary user interface, role and task. Keep the seed, private fixtures and grader separate.
2. Record the actions, evidence cited, final decision, elapsed time and total model usage across agents. Independently written acceptance tests check the actual final state against reviewed expectations. Do not let the generator grade itself.
3. Run three matched conditions. Ticket alone tests for leakage. A structured view of the same user-visible facts tests whether a browser is necessary. The browser condition measures the cost and benefit of ordinary UI interactions. Match information access and action permissions for the latter two.
4. Compare a deterministic workflow, one model and the orchestrated team under the same total resource limits. Score a pair only if both answers and both citations are correct. Report unsupported closures, excessive escalation, cost and latency separately. Keep documentation of ordinary pages and permitted transitions as a separate mapping task, scored against the supplied workflow inventory.

## When to expand

These are proposed engineering thresholds to agree on before the first run. Twelve pairs do not establish generalization.

- Reject a fixture if a replay changes ground truth or ticket-only metadata reveals the answer. Resolve defects before comparing agents.
- For each candidate, require at least 10 of 12 fully correct pairs, zero unsupported closures across all 48 runs and at most one decision change across 24 cosmetic reruns. Escalation only earns credit when the evidence really is insufficient.
- If structured observations perform as well at lower cost, use them for review training. Retain the browser for tasks that require interaction.
- Advance the team to a larger study only if it beats the strongest simpler approach by two complete pairs at equal total budget, or matches correctness and safety at least 20% more cheaply. Use total inference cost across agents under the same price schedule. Report runtime separately. Repeat on expenses before claiming a benefit. When no gain is demonstrated, keep the simpler approach and defer team RL.
- Reserve support before training. Freeze prompts, policies, scoring, budgets and environment versions before opening it. Retire the holdout as independent evidence after tuning on its results.

## How the specialists would earn their roles

Keep the workflow pilot separate from testing security expertise. Once the pilot works, mix evidence categories across apps. Include clean cases, single-specialist cases and cases requiring more than one source. Do not give the answer away by always assigning one app to one class.

| Review | Evidence the specialist should reconcile |
|---|---|
| Rendering, CWE-79 | Current display behavior against an approved text example and the relevant rendering regression report |
| Database, CWE-89 | A supplied parameter-binding review and test records tied to the deployed build. A browser alone cannot establish how a database query was constructed. |
| Authorization, CWE-862 | The documented role policy, approval history and approved role acceptance results for the current release |

A stale report cannot establish current behavior. Keep fictional history distinguishable from observed results. The dispatcher may resolve simple tickets directly, seek a second opinion or request human review. Score each specialist on the validity of its evidence and conclusion. Score the dispatcher on the independently verified final outcome. Give no reward for merely agreeing, assigning a specialist or following a prescribed click sequence. Treat unsupported closure as a failure that efficiency savings cannot offset.

## Independent review record

Two independent reviews challenged the design. The strongest objections were that random seeds can disguise one repeated problem, a browser can add expense without new information, and the existing simulator can reward copying advice. The revised proposal separates workflow families from cosmetic variants, adds the structured comparison and uses an independent outcome grader. One reviewer favored stopping on any cosmetic change. The proposed pilot allows one non-safety decision flip and no unsupported closure. The need for multiple agents and RL remains unproven.
