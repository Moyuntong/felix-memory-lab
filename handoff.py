"""A scripted handoff. Channels are labels, not network adapters."""
from pathlib import Path
from tempfile import TemporaryDirectory

from memory import Lab


def replay(path):
    lab = Lab(path)
    try:
        p = lab.scope("editor", "festival", private=True)
        p.record("QQ", "场地", "东厅", confirmed=True)
        p.record("Studio", "开始", "14:00", confirmed=True)
        p.record("Coo", "场地", "西厅", confirmed=False)
        seen = p.snapshot()
        yield "独立端", "已确认", seen["场地"][1], seen["开始"][1]
        p.save("路标", "请去" + seen["场地"][1], seen, ["场地"])
        p.save("闹钟", seen["开始"][1], seen, ["开始"])
    finally:
        lab.db.close()

    lab = Lab(path)
    try:
        p = lab.scope("editor", "festival", private=True)
        yield "重启后", "路标", *p.read("路标")
        yield "同名异项目", *lab.scope("editor", "concert", private=True).read("路标")
        try:
            lab.scope("editor", "festival", private=False)
        except PermissionError:
            yield "群聊", "拒绝读取私人项目"
        p.record("Coo", "场地", "北厅", confirmed=True)
        yield "改场地后", "路标", *p.read("路标")
        yield "改场地后", "闹钟", *p.read("闹钟")
        try:
            p.save("迟到的海报", "东厅", seen, ["场地"])
        except ValueError:
            yield "旧任务交稿", "依据已变，拒绝保存"
    finally:
        lab.db.close()


if __name__ == "__main__":
    with TemporaryDirectory() as d:
        for row in replay(Path(d) / "lab.db"):
            print(" · ".join(str(x) if x is not None else "—" for x in row))
