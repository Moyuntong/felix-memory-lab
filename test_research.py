from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from curiosity import explore, step
from handoff import replay


class Research(unittest.TestCase):
    def test_restart_and_late_result(self):
        with TemporaryDirectory() as d:
            rows = list(replay(Path(d) / "test.db"))
        self.assertEqual(rows, [
            ("独立端", "已确认", "东厅", "14:00"),
            ("重启后", "路标", "ok", "请去东厅"),
            ("同名异项目", "absent", None),
            ("群聊", "拒绝读取私人项目"),
            ("改场地后", "路标", "invalid", None),
            ("改场地后", "闹钟", "ok", "14:00"),
            ("旧任务交稿", "依据已变，拒绝保存"),
        ])

    def run_days(self, names):
        state = {}
        with redirect_stdout(StringIO()):
            for day in range(1, 5):
                state = explore(day, state, names)
        return state

    def test_held_out(self):
        result = self.run_days(["翻转", "移一张", "上半先", "下半先"])
        self.assertEqual((result["shift"], result["checked"]), (-2, 37))

    def test_weaker_signal(self):
        self.assertEqual(self.run_days(["移一张", "翻转", "上半先"])["state"], "休眠")

    def test_no_pair(self):
        self.assertTrue(self.run_days(["翻转"])["state"].startswith("停止"))

    def test_invalid_input(self):
        for name, cards in [("未知", [1, 2]), ("上半先", [1, 2, 3])]:
            with self.assertRaises(ValueError):
                step(name, cards)
