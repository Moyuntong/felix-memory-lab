"""Exercise the Felix research snapshot with fabricated messages and model replies."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from core.sessioncore import Felix


def response(**fields):
    return json.dumps(fields, ensure_ascii=False)


def replay(path):
    catalog = [dict(id="atlas", title="星图展", enabled=True, owner="editor")]
    with closing(sqlite3.connect(path)) as db:
        f = Felix(db, catalog, None)
        for channel, field, value in [("desk", "展厅", "北馆"), ("mobile", "日期", "周六")]:
            # Same remote ID and timestamp, different channels.
            state = f.receive("editor", channel, "1", 100, field + "定为" + value, True, "atlas")
            if state != "saved" or not f.approve("editor", "atlas", channel, "1", field, value, True):
                raise RuntimeError("expected fresh database and confirmed quote")
            yield channel, field, value

        def quoted_link(prompt, packet):
            # Scripted model output. The core still checks ID, quote and value.
            fact = next(x for x in packet["facts"] if x["field"] == "展厅")
            return response(state="used", links=[dict(id=fact["id"], quote="去北馆")])

        def independent(prompt, packet):
            return response(state="independent", links=[])

        for rid, body, callback in [
            ("地图", "请去北馆集合", quoted_link),
            ("算术", "三加四等于七", independent),
            ("备忘", "如果改去北馆，需另议", independent),
        ]:
            used = f.infer_work("editor", "atlas", rid, body, True, callback)
            yield rid, "依据未知" if used is None else ("、".join(used) or "独立")

        if f.withdraw("editor", "desk", "1", True) != "erased":
            raise RuntimeError("withdrawal failed")

    with closing(sqlite3.connect(path)) as db:
        f = Felix(db, catalog, None)
        for rid in ("地图", "算术", "备忘"):
            status, text = f.read_work("editor", "atlas", rid, True)
            yield "撤回展厅并重开数据库", rid, status, text or "—"


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        for row in replay(Path(folder) / "demo.sqlite"):
            print(" · ".join(row))
