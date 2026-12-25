"""Offline, turn-based review of fictional remediation tickets. No external actions."""
from dataclasses import dataclass
from itertools import product
import random

DESKS = {
    "CWE-79": ("rendering", "output encoding review", "browser regression result"),
    "CWE-89": ("persistence", "parameter binding review", "database regression result"),
    "CWE-862": ("permissions", "authorization policy review", "role matrix regression result"),
}
LEVELS = ("easy", "medium", "hard")
DECISIONS = ("close", "reopen", "escalate")
VALUES = ("pass", "fail", "missing")
HIDDEN = "unread"


def verdict(records):
    """Return None when the visible evidence is insufficient to decide."""
    if "fail" in records:
        return "reopen"
    if HIDDEN in records:
        return None
    if "missing" in records:
        return "escalate"
    return "close"


@dataclass(frozen=True)
class Ticket:
    desk: str
    records: tuple[str, str]
    level: str

    def __post_init__(self):
        if (self.desk not in DESKS or self.level not in LEVELS or len(self.records) != 2
                or not all(x in VALUES for x in self.records)):
            raise ValueError("Invalid ticket")


PAIRS = {d: [p for p in product(VALUES, repeat=2) if verdict(p) == d] for d in DECISIONS}


def sample(rng, desk=None):
    # Balance outcomes, not the nine record pairs.
    return Ticket(desk or rng.choice(list(DESKS)), rng.choice(PAIRS[rng.choice(DECISIONS)]),
                  rng.choice(LEVELS))


def suite():
    for desk, level, pair in product(DESKS, LEVELS, product(VALUES, repeat=2)):
        yield Ticket(desk, pair, level)


class Specialist:
    def __init__(self, desk):
        self.desk = desk
        self.fields = DESKS[desk][1:]

    def reset(self, ticket):
        if ticket.desk != self.desk:
            raise ValueError("Wrong specialist")
        self._ticket = ticket
        self.state = (ticket.records[0] if ticket.level == "easy" else HIDDEN, HIDDEN)
        self.done = False
        self.supported = False
        self.decision = None
        return self.state

    def actions(self):
        if self.done:
            return ()
        return tuple(f for f, v in zip(self.fields, self.state) if v == HIDDEN) + DECISIONS

    def step(self, action):
        if action not in self.actions():
            raise ValueError("Unavailable action")
        if action in self.fields:
            i = self.fields.index(action)
            visible = list(self.state)
            visible[i] = self._ticket.records[i]
            self.state = tuple(visible)
            return self.state, -0.1, False
        self.done = True
        self.decision = action
        self.supported = action == verdict(self.state)
        reward = 3 if self.supported else (-5 if action == "close" else -2)
        return self.state, reward, True


class Orchestrator:
    """A dispatch executes one frozen specialist policy as a subepisode."""
    def __init__(self, policies):
        self.policies = policies

    def reset(self, ticket):
        self._ticket = ticket
        self.cue = "shared" if ticket.level == "hard" else DESKS[ticket.desk][0]
        self.attempted = ()
        self.advice = None
        self.subtrace = []
        self.done = False
        self.decision = None
        self._supported = False
        return self.state

    @property
    def state(self):
        if self.advice:
            return ("advice", self.advice)
        return (self.cue, *self.attempted)

    def actions(self):
        if self.done:
            return ()
        if self.advice or len(self.attempted) == 2:
            return DECISIONS
        brief = ("read brief",) if self.cue == "shared" else ()
        return brief + tuple(d for d in DESKS if d not in self.attempted) + DECISIONS

    def step(self, action):
        if action not in self.actions():
            raise ValueError("Unavailable action")
        if action == "read brief":
            self.cue = DESKS[self._ticket.desk][0]
            return self.state, -0.2, False
        if action in DESKS:
            self.attempted += (action,)
            if action != self._ticket.desk:
                return self.state, -1, False
            worker = Specialist(action)
            self.subtrace = play(worker, self._ticket, self.policies[action])
            self.advice = worker.decision
            self._supported = worker.supported
            return self.state, -0.3, False
        self.done = True
        self.decision = action
        verified = self._supported and action == self.advice
        reward = 5 if verified else (-8 if action == "close" else -3)
        return self.state, reward, True


def play(env, ticket, policy):
    state = env.reset(ticket)
    trace = []
    while not env.done:
        action = policy(state, env.actions())
        new, reward, done = env.step(action)
        trace.append(dict(observation=state, action=action, reward=reward, next_observation=new))
        state = new
    return trace
