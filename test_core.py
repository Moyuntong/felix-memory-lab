from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from uuid import uuid4

from core.sessioncore import Felix
from run_core import replay, response


class Snapshot(unittest.TestCase):
    def setUp(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        self.catalog = [dict(owner="u", id=uuid4().hex, title=title, enabled=True)
                        for title in ("森林年鉴", "森林年鉴特刊")]
        self.fx = Felix(db, self.catalog, self.reply)
        self.pid, self.other = [p["id"] for p in self.catalog]
        self.value = uuid4().hex
        self.add("1", self.pid, self.value)
        self.add("2", self.other, "青色")

    def add(self, key, pid, value):
        self.assertEqual(self.fx.receive("u", "A", key, 100, "封面选" + value, True, pid), "saved")
        self.assertTrue(self.fx.approve("u", pid, "A", key, "封面", value, True))

    def reply(self, prompt, payload):
        # Tests inject the intent. Language understanding is outside this suite.
        if isinstance(payload, str):
            return response(mode=self.mode, query="封面", quote=payload)
        if "records" in payload:
            row = payload["records"][0]
            return response(event=row["event"], quote=row["text"], answer="封面")
        return response(field="封面")

    def test_both_followups_and_synonym(self):
        self.mode = "resume"
        for question in ("封面定了什么？", "书皮用哪种？"):
            for pid, value in [(self.pid, self.value), (self.other, "青色")]:
                state, card = self.fx.ask("u", "B", "s", question, True)
                self.assertEqual(state, "ask")
                self.assertEqual({x[0] for x in card["options"]}, {self.pid, self.other})
                status, row = self.fx.finish("u", "B", "s", card["token"], pid, True)
                self.assertEqual((status, row["text"]), ("current", value))

    def test_lookup_and_nested_title(self):
        self.mode = "lookup"
        state, row = self.fx.ask("u", "B", "s", "森林年鉴特刊的封面原话？", True)
        self.assertEqual((state, row["text"]), ("found", "封面选青色"))

    def test_replay_and_scope(self):
        f = self.fx
        self.assertEqual(f.receive("u", "A", "1", 100, "封面选" + self.value, True, self.pid), "replay")
        self.assertEqual(f.ask("u", "A", "s", "封面", False), ("blocked", None))
        self.assertEqual(f.withdraw("u", "A", "1", True), "erased")
        self.assertEqual(f.receive("u", "A", "1", 100, "封面选" + self.value, True, self.pid), "conflict")
        self.assertFalse(f.approve("u", self.pid, "A", "1", "封面", self.value, True))

    def test_bad_quote_and_replacement(self):
        def wrong(prompt, payload):
            return response(state="used", links=[dict(id=0, quote="伪造" + self.value)])
        f = self.fx
        self.assertIsNone(f.infer_work("u", self.pid, "draft", self.value, True, wrong))
        self.assertEqual(f.read_work("u", self.pid, "draft", True), ("ok", self.value))
        self.add("3", self.pid, "新版")
        self.assertEqual(f.read_work("u", self.pid, "draft", True), ("hold", None))

    def test_change_during_call(self):
        def change(prompt, payload):
            self.add("3", self.pid, "新版")
            return response(state="independent", links=[])
        with self.assertRaises(RuntimeError):
            self.fx.infer_work("u", self.pid, "draft", "文本", True, change)
        self.assertEqual(self.fx.read_work("u", self.pid, "draft", True), ("absent", None))

    def test_persisted_effects(self):
        with TemporaryDirectory() as folder:
            result = list(replay(Path(folder) / "example.db"))
        self.assertEqual([row[2:] for row in result[-3:]],
                         [("invalid", "—"), ("ok", "三加四等于七"), ("hold", "—")])
