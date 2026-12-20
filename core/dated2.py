from datetime import datetime
from zoneinfo import ZoneInfo

RULES = "提问的相对日期以asked为准，每条引文的相对日期以该条said为准。查某次怎么说按发言日期选原话，其他时间有不同说法不影响转述。查事实按事件日期，同一事件矛盾且没有明确更正时拒答。计划不代表完成。"

def packet(question, rows, now, zone):
    if type(now) is not int or now <= 0:
        raise ValueError("now must be a positive int")
    tz = ZoneInfo(zone)
    if type(question) is not str or not question.strip():
        raise ValueError("question must be a nonblank string")
    if type(rows) is not list:
        raise ValueError("rows must be a list")

    events = set()
    owners_projects = set()

    for r in rows:
        if type(r) is not dict:
            raise ValueError("row must be a dict")
        if r.get("private") is not True:
            raise ValueError("row private must be True")
        if r.get("role") != "owner":
            raise ValueError("row role must be owner")
        if r.get("status") != "answered":
            raise ValueError("row status must be answered")
        if r.get("state") != "ok":
            raise ValueError("row state must be ok")
        at = r.get("at")
        if type(at) is not int or not (0 < at <= now):
            raise ValueError("row at must be an int in (0, now]")
        for key in ("owner", "project", "event", "text"):
            v = r.get(key)
            if type(v) is not str or not v.strip():
                raise ValueError(f"row {key} must be a nonblank string")
        ev = r["event"]
        if ev in events:
            raise ValueError("duplicate event")
        events.add(ev)
        op = (r["owner"], r["project"])
        owners_projects.add(op)

    if len(owners_projects) != 1:
        raise ValueError("rows must have a single (owner, project)")

    return {
        "question": question,
        "asked": datetime.fromtimestamp(now, tz).isoformat(),
        "records": [
            {
                "event": r["event"],
                "text": r["text"],
                "said": datetime.fromtimestamp(r["at"], tz).isoformat(),
            }
            for r in rows
        ],
    }
