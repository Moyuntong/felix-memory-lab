import unittest
from core.pick import Choices


class ChoicesTest(unittest.TestCase):
    CATALOG = [
        {"id": "p1", "title": "Alpha", "owner": "alice", "enabled": True},
        {"id": "p2", "title": "Beta", "owner": "alice", "enabled": True},
        {"id": "p3", "title": "Gamma", "owner": "alice", "enabled": False},
        {"id": "p4", "title": "Delta", "owner": "bob", "enabled": True},
    ]

    def test_both_choices_work_with_fresh_token_and_options_filtered(self):
        c = Choices()
        first = c.begin("alice", "s1", "Pick?", self.CATALOG)
        self.assertIsInstance(first["token"], str)
        self.assertEqual(first["options"], [("p1", "Alpha"), ("p2", "Beta")])
        self.assertEqual(c.finish("alice", "s1", first["token"], "p1", self.CATALOG), ("selected", "Pick?", "p1"))

        second = c.begin("alice", "s1", "Pick?", self.CATALOG)
        self.assertNotEqual(first["token"], second["token"])
        self.assertEqual(second["options"], [("p1", "Alpha"), ("p2", "Beta")])
        self.assertEqual(c.finish("alice", "s1", second["token"], "p2", self.CATALOG), ("selected", "Pick?", "p2"))

    def test_wrong_session_does_not_consume_and_success_expires_token(self):
        c = Choices()
        b = c.begin("alice", "s1", "Pick?", self.CATALOG)
        self.assertEqual(c.finish("alice", "s2", b["token"], "p1", self.CATALOG), ("expired", None, None))
        self.assertEqual(c.finish("alice", "s1", b["token"], "p1", self.CATALOG), ("selected", "Pick?", "p1"))
        self.assertEqual(c.finish("alice", "s1", b["token"], "p2", self.CATALOG), ("expired", None, None))

    def test_changed_enabled_projects_after_begin_and_cancel_with_none(self):
        c = Choices()
        b = c.begin("alice", "s1", "Pick?", self.CATALOG)
        updated = [
            {"id": "p1", "title": "Alpha", "owner": "alice", "enabled": False},
            {"id": "p2", "title": "Beta", "owner": "alice", "enabled": True},
            {"id": "p3", "title": "Gamma", "owner": "alice", "enabled": True},
        ]
        self.assertEqual(c.finish("alice", "s1", b["token"], "p2", updated), ("changed", None, None))
        self.assertEqual(c.finish("alice", "s1", b["token"], "p1", updated), ("expired", None, None))

        fresh = c.begin("alice", "s1", "Pick?", updated)
        self.assertEqual(c.finish("alice", "s1", fresh["token"], None, updated), ("cancelled", None, None))


if __name__ == "__main__":
    unittest.main()
