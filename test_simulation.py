import unittest
from simulation import DESKS, Orchestrator, Specialist, Ticket, suite, verdict
from train_sim import Policy, benchmark, train


class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.ticket = Ticket("CWE-89", ("pass", "missing"), "hard")

    def test_outcomes_and_proof(self):
        self.assertEqual(verdict(("pass", "pass")), "close")
        self.assertEqual(verdict(("missing", "fail")), "reopen")
        self.assertEqual(verdict(("missing", "pass")), "escalate")
        self.assertIsNone(verdict(("missing", "unread")))
        self.assertEqual(verdict(("unread", "fail")), "reopen")
        env = Specialist("CWE-89")
        self.assertEqual(env.reset(self.ticket), ("unread", "unread"))
        self.assertEqual(env.step("escalate")[1], -2)  # correct by luck
        with self.assertRaises(ValueError):
            env.step("close")
        env.reset(self.ticket)
        env.step(env.fields[1])
        with self.assertRaises(ValueError):
            env.step(env.fields[1])
        env.step(env.fields[0])
        self.assertEqual(env.step("escalate")[1], 3)

    def test_dispatch_and_reset(self):
        env = Orchestrator({"CWE-89": lambda s, a: "escalate"})
        for ticket in suite():
            if ticket.level == "hard":
                self.assertEqual(env.reset(ticket), ("shared",))
        env.reset(self.ticket)
        self.assertEqual(env.step("CWE-79")[1], -1)
        self.assertNotIn("CWE-79", env.actions())
        self.assertEqual(env.step("read brief")[0][0], "persistence")
        env.step("CWE-89")
        self.assertEqual(env.step("escalate")[1], -3)  # unsupported advice
        env.reset(self.ticket)
        self.assertFalse(env.subtrace)
        self.assertEqual(env.step("close")[1], -8)

    def test_training_and_reload(self):
        self.assertEqual(len(set(suite())), 81)
        agents = train()
        restored = {k: Policy.restore(v.export()) for k, v in agents.items()}
        stats = benchmark(restored)
        self.assertEqual(stats, benchmark(agents))
        for desk in DESKS:
            self.assertEqual(stats[desk]["supported"], 27)
        self.assertEqual(stats["team"]["supported"], 81)
        self.assertEqual(stats["team"]["false_closures"], 0)
        self.assertEqual(stats["always_close"]["false_closures"], 72)
        self.assertEqual(stats["always_reopen"]["supported"], 0)
