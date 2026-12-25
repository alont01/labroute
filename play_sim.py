"""Play both roles in a fictional remediation review. No training required."""
import argparse
from random import Random

from simulation import DESKS, Orchestrator, play, sample, verdict


def choose(role, state, actions):
    if role in DESKS:
        view = dict(zip(DESKS[role][1:], state))
    elif state[0] == "advice":
        view = {"specialist recommendation": state[1]}
    else:
        view = {"component": state[0], "wrong desks": state[1:]}
    print(f"\n{role} | {view}")
    print("   ".join(f"{i}. {a}" for i, a in enumerate(actions, 1)))
    while True:
        answer = input("Action number (q to quit) > ").strip()
        if answer == "q":
            raise SystemExit
        if answer in map(str, range(1, len(actions)+1)):
            return actions[int(answer)-1]


def show(role, trace):
    print(f"\n{role} total {sum(t['reward'] for t in trace):+.1f}")
    for event in trace:
        print(f"  {event['action']} {event['reward']:+.1f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    ticket = sample(Random(args.seed))
    print("Assign the review, then play the specialist and make the final decision.")
    print("A failed check means reopen. Two passes mean close. Otherwise escalate.")
    print("Read enough records to justify your choice. An unread record is not a missing result.")
    for name, fields in DESKS.items():
        print(name, "handles", fields[0])
    env = Orchestrator({d: lambda s, a, desk=d: choose(desk, s, a) for d in DESKS})
    trace = play(env, ticket, lambda s, a: choose("Dispatcher", s, a))
    print("\nAnswer key", ticket.desk, dict(zip(DESKS[ticket.desk][1:], ticket.records)),
          "=>", verdict(ticket.records))
    if env.subtrace:
        show(ticket.desk, env.subtrace)
    show("Dispatcher", trace)
