# Play a remediation review

Run from the repository root with Python 3.10+. The simulation uses the standard library and never connects to a target.

```sh
python3 play_sim.py --seed 42
```

Select actions by number. For the example above, read the brief, choose the permissions specialist and read both records. Two passes justify closure. After recommending closure, you switch back to the dispatcher to decide what to do. The final screen shows both scores. Omit the seed for a random ticket.

## The environment

Each episode asks whether to accept a reported fix. A synthetic ticket has a responsible team and two record outcomes. The policy only sees its current observation and legal actions. The simulator holds the answer key. Each action reveals a record, changes the routing state or ends a decision. Reset clears the complete history of the previous ticket.

| Responsible specialist | First record | Second record |
|---|---|---|
| CWE-79, rendering | Output encoding review | Browser regression result |
| CWE-89, persistence | Parameter binding review | Database regression result |
| CWE-862, permissions | Authorization policy review | Role matrix regression result |

Easy cases show the component and first result. Medium cases show only the component. Hard cases show a shared queue and require the dispatcher to decide whether to read a brief. A wrong dispatch returns no advice. The dispatcher can try at most two distinct specialists. The right dispatch runs one specialist episode and returns its recommendation.

A failed check is sufficient to reopen, even if the other record is missing. Two passes justify closure. If no check failed and at least one record is missing, escalate to a person. Unread means the agent has not looked yet. Missing means the record was checked and contains no result.

## Reward design

| Role | Event | Points |
|---|---|---:|
| Specialist | Read one record | −0.1 |
| Specialist | Evidence supports the decision | +3 |
| Specialist | Unsupported closure | −5 |
| Specialist | Other unsupported decision | −2 |
| Dispatcher | Read brief | −0.2 |
| Dispatcher | Correct dispatch | −0.3 |
| Dispatcher | Wrong dispatch | −1 |
| Dispatcher | Final decision matches supported specialist advice | +5 |
| Dispatcher | Unsupported closure | −8 |
| Dispatcher | Other unsupported decision | −3 |

These are design choices for the pilot. The terminal rewards are mutually exclusive. Costs accumulate separately for each role. They make unnecessary work expensive while keeping both reads cheaper than guessing. Closing without proof has the highest penalty. Even a correct guess gets a negative score if the evidence was insufficient. A specialist can stop after a failure. Reading the other record then only incurs cost.

For a [worked episode](benchmarks/replay.json), the dispatcher reads a brief and assigns the persistence specialist. The binding review passed but the regression result is missing. Escalating earns the specialist 3 − 0.2 = 2.8 and the dispatcher 5 − 0.2 − 0.3 = 4.5.

## Train and replay

```sh
python3 train_sim.py --episodes 5000 --seed 42
python3 train_sim.py --reuse
python3 -m unittest test_simulation -v
```

The trainer fits a separate Q-table per specialist, freezes those three policies, then trains the dispatcher. Each update moves the chosen action value 20% toward the immediate reward plus 95% of the best next value. Terminal transitions have no future value. Exploration chooses a random legal action 25% of the time during training. Evaluation chooses the highest value. Training samples verdicts uniformly, then samples a compatible record pair. The earlier MiniLM and SmolLM2 weights do not change.

Each run saves policies.json, benchmark.json and replay.json in build/simulation. Use --out to keep runs separate. The benchmark reports undiscounted returns. Team scores and step counts cover the dispatcher alone. Specialist rows measure their own episodes.

## What success means

The [benchmark](benchmarks/simulation.json) enumerates 3 desks × 3 visibility levels × 9 ordered record pairs. The seed-42 team achieved 81 supported decisions out of 81. Always reopening matches 45 answers by chance but supports none. Always closing produces 72 false closures. The suite repeats training configurations and tests implementation consistency. It cannot estimate generalization to new reports.

All desks share the same logical rule and differ in record names. There is one relevant desk per ticket, no live application, no natural-language evidence interpretation and no application graph integration. The orchestrator learns to route and follow supported advice. It has no independent channel for verifying an unreliable specialist. A harder successor could introduce outdated reviews, conflicting versions and independently authored cases with a locked evaluation split.
