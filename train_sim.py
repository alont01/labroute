"""Train the four tabular policies, benchmark all 81 cases, save a replay."""
import argparse
import json
from pathlib import Path
from random import Random
from simulation import DESKS, LEVELS, Orchestrator, Specialist, Ticket, play, sample, suite, verdict


class Policy:
    def __init__(self):
        self.q = {}

    def value(self, state, action):
        return self.q.get(state, {}).get(action, 0.)

    def __call__(self, state, actions):
        return max(actions, key=lambda a: self.value(state, a))

    def train(self, env, episodes, seed, desk=None):
        rng = Random(seed)
        for _ in range(episodes):
            state = env.reset(sample(rng, desk))
            while not env.done:
                choices = env.actions()
                action = rng.choice(choices) if rng.random() < .25 else self(state, choices)
                new, reward, done = env.step(action)
                future = 0 if done else max(self.value(new, a) for a in env.actions())
                old = self.value(state, action)
                self.q.setdefault(state, {})[action] = old + .2 * (reward + .95 * future - old)
                state = new

    def export(self):
        return [[list(s), values] for s, values in sorted(self.q.items())]

    @classmethod
    def restore(cls, rows):
        obj = cls()
        obj.q = {tuple(s): values for s, values in rows}
        return obj


def train(episodes=5000, seed=42):
    agents = {}
    for i, desk in enumerate(DESKS):
        agents[desk] = Policy()
        agents[desk].train(Specialist(desk), episodes, seed+i, desk)
    agents["orchestrator"] = Policy()
    agents["orchestrator"].train(Orchestrator(agents), episodes, seed+len(DESKS))
    return agents


def score(env, policy, tickets):
    total = hits = verified = bad_close = steps = points = misroutes = 0
    for ticket in tickets:
        trace = play(env, ticket, policy)
        expected = verdict(ticket.records)
        total += 1
        hits += env.decision == expected
        verified += trace[-1]["reward"] > 0
        bad_close += env.decision == "close" and expected != "close"
        steps += len(trace)
        points += sum(t["reward"] for t in trace)
        misroutes += sum(t["action"] in DESKS and t["action"] != ticket.desk for t in trace)
    return dict(cases=total, correct=hits, supported=verified, false_closures=bad_close,
                wrong_dispatches=misroutes, mean_steps=round(steps/total, 3),
                mean_return=round(points/total, 3))


def benchmark(agents):
    team = Orchestrator(agents)
    policy = agents["orchestrator"]
    results = {d: score(Specialist(d), agents[d], (t for t in suite() if t.desk == d)) for d in DESKS}
    results["team"] = score(team, policy, suite())
    results["levels"] = {l: score(team, policy, (t for t in suite() if t.level == l)) for l in LEVELS}
    for choice in ("close", "reopen", "escalate"):
        results["always_"+choice] = score(team, lambda s, a: choice, suite())
    return results


def replay(agents, ticket):
    env = Orchestrator(agents)
    trace = play(env, ticket, agents["orchestrator"])
    return {"orchestrator": trace, "specialist": env.subtrace, "expected": verdict(ticket.records)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodes", type=int, default=5000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=Path("build/simulation"))
    parser.add_argument("--reuse", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / "policies.json"
    if not args.reuse:
        if args.episodes < 1:
            parser.error("episodes must be positive")
        agents = train(args.episodes, args.seed)
        path.write_text(json.dumps(dict(episodes_per_agent=args.episodes, seed=args.seed,
                                        policies={k: p.export() for k, p in agents.items()})))
    saved = json.loads(path.read_text())
    agents = {k: Policy.restore(v) for k, v in saved.pop("policies").items()}
    results = {**saved, **benchmark(agents)}
    demo = replay(agents, Ticket("CWE-89", ("pass", "missing"), "hard"))
    for name, data in [("benchmark", results), ("replay", demo)]:
        (args.out / (name+".json")).write_text(json.dumps(data, indent=2)+"\n")
    print(json.dumps(results["team"]))
    for event in demo["orchestrator"]:
        print(event["observation"], event["action"], event["reward"])
        if event["action"] == "CWE-89":
            for sub in demo["specialist"]:
                print("  ", sub["action"], sub["next_observation"], sub["reward"])
