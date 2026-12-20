from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from uuid import uuid4

from memory import Lab


class Experiment(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "lab.db"
        self.field = uuid4().hex
        self.open_lab()
        self.first = self.p.record("A", self.field, "x", confirmed=True)
        self.p.record("B", "other", "y", confirmed=True)
        self.seen = self.p.snapshot()
        for name, used in [("one", [self.field]), ("both", [self.field, "other"]),
                           ("two", ["other"]), ("none", []), ("legacy", None)]:
            self.p.save(name, name, self.seen, used)

    def open_lab(self):
        self.lab = Lab(self.path)
        self.addCleanup(self.lab.db.close)
        self.p = self.lab.scope("u", "p", private=True)

    def check_change(self):
        for name in ("one", "both"):
            self.assertEqual(self.p.read(name), ("invalid", None))
        for name in ("two", "none"):
            self.assertEqual(self.p.read(name), ("ok", name))
        self.assertEqual(self.p.read("legacy"), ("hold", None))

    def test_change_and_withdraw_after_restart(self):
        new = self.p.record("C", self.field, "z", confirmed=True)
        self.check_change()
        self.p.save("new", "z", self.p.snapshot(), [self.field])
        self.lab.db.close()
        self.open_lab()
        self.assertTrue(self.p.withdraw(new))
        self.lab.db.close()
        self.open_lab()
        self.assertNotIn(self.field, self.p.snapshot())
        self.assertEqual(self.p.read("new"), ("invalid", None))
        self.check_change()

    def test_retract_superseded(self):
        new = self.p.record("D", self.field, "z", confirmed=True)
        self.p.withdraw(self.first)
        self.assertEqual(self.p.snapshot()[self.field], (new, "z"))

    def test_reaffirm_same_text_is_new_evidence(self):
        self.p.record("D", self.field, "x", confirmed=True)
        self.check_change()

    def test_unconfirmed(self):
        for v in (False, 1, "yes", None):
            self.p.record("B", self.field, "z", confirmed=v)
        self.assertEqual(self.p.snapshot(), self.seen)
        self.assertEqual(self.p.read("legacy"), ("ok", "legacy"))

    def test_scope(self):
        with self.assertRaises(PermissionError):
            self.lab.scope("u", "p", private=False)
        for key in [("u", "q"), ("v", "p")]:
            other = self.lab.scope(*key, private=True)
            self.assertFalse(other.withdraw(self.first))
            self.assertEqual(other.snapshot(), {})
            self.assertEqual(other.read("one"), ("absent", None))

    def test_stale_and_bad_refs(self):
        for used in ([self.field] * 2, ["missing"], "other"):
            with self.assertRaises(ValueError):
                self.p.save("bad", "x", self.seen, used)
        self.p.withdraw(self.first)
        with self.assertRaises(ValueError):
            self.p.save("late", "x", self.seen, [self.field])

    def test_unseen_new_field(self):
        self.p.record("E", "new", "z", confirmed=True)
        self.assertEqual(self.p.read("legacy"), ("ok", "legacy"))
