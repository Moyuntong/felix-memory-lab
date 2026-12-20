from core.validation import blank
from core.persist import read


def init(db):
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS accepted(owner TEXT,project TEXT,event TEXT,field TEXT,lo INTEGER,hi INTEGER,PRIMARY KEY(owner,event,field))")


def confirm(db, owner, project, event, field, value, approved):
    if approved is not True or not all(isinstance(x, str) and x.strip() for x in (owner, project, event, field)) or blank(value):
        return False
    rows = [r for r in read(db, owner, project) if r["event"] == event]
    if not rows or rows[0]["gone"] or rows[0]["body"] is None or not isinstance(rows[0]["body"].get("text"), str):
        return False
    lo = rows[0]["body"]["text"].find(value)
    if lo < 0:
        return False
    hi = lo + len(value)
    with db:
        db.execute("INSERT OR IGNORE INTO accepted(owner,project,event,field,lo,hi) VALUES(?,?,?,?,?,?)", (owner, project, event, field, lo, hi))
        got = db.execute("SELECT lo,hi FROM accepted WHERE owner=? AND event=? AND field=?", (owner, event, field)).fetchone()
    return tuple(got) == (lo, hi)


def current(db, owner, project):
    rows = db.execute("SELECT event,field,lo,hi FROM accepted WHERE owner=? AND project=? ORDER BY rowid", (owner, project)).fetchall()
    by_event = {}
    for event, field, lo, hi in rows:
        by_event.setdefault(event, []).append((field, lo, hi))
    out = {}
    for rec in read(db, owner, project):
        items = by_event.get(rec["event"])
        if not items:
            continue
        if rec["gone"]:
            for field, _, _ in items:
                out.pop(field, None)
        elif rec["body"] is not None:
            text = rec["body"]["text"]
            for field, lo, hi in items:
                out[field] = {"event": rec["event"], "text": text[lo:hi], "source": text, "at": rec["at"], "channel": rec["channel"]}
    return out
