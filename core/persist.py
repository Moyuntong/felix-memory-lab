import json, sqlite3

def init(db):
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS events(owner TEXT,project TEXT,event TEXT,at INTEGER,channel TEXT,body TEXT,gone INTEGER DEFAULT 0,PRIMARY KEY(owner,event))")

def _chk(v, name):
    if not isinstance(v, str) or not v.strip():
        raise ValueError(f"{name} must be a nonblank string")
    return v

def save(db, owner, project, event, at, channel, body):
    _chk(owner, "owner"); _chk(project, "project"); _chk(event, "event"); _chk(channel, "channel")
    if type(at) is not int or at <= 0:
        raise ValueError("at must be a positive int")
    if not isinstance(body, dict):
        raise ValueError("body must be a dict")
    try:
        bjson = json.dumps(body, sort_keys=True)
    except (TypeError, ValueError) as e:
        raise ValueError(f"body not JSON-serializable: {e}")
    try:
        with db:
            db.execute("INSERT INTO events(owner,project,event,at,channel,body) VALUES(?,?,?,?,?,?)",
                       (owner, project, event, at, channel, bjson))
        return True
    except sqlite3.IntegrityError:
        row = db.execute("SELECT project,event,at,channel,body,gone FROM events WHERE owner=? AND event=?",
                         (owner, event)).fetchone()
        if row is None:
            raise ValueError("conflict")
        p, ev, a, ch, b, gone = row
        if not gone and p == project and ev == event and a == at and ch == channel and b == bjson:
            return False
        raise ValueError("conflicting replay")

def erase(db, owner, project, event):
    _chk(owner, "owner"); _chk(project, "project"); _chk(event, "event")
    with db:
        cur = db.execute("UPDATE events SET body=NULL, gone=1 WHERE owner=? AND project=? AND event=? AND gone=0",
                         (owner, project, event))
    return cur.rowcount > 0

def read(db, owner, project):
    _chk(owner, "owner"); _chk(project, "project")
    rows = db.execute("SELECT owner,project,event,at,channel,body,gone FROM events WHERE owner=? AND project=? ORDER BY at, rowid",
                      (owner, project)).fetchall()
    out = []
    for o, p, e, a, ch, b, g in rows:
        if b is None:
            decoded = None
        else:
            decoded = json.loads(b)
        out.append({"owner": o, "project": p, "event": e, "at": a, "channel": ch, "body": decoded, "gone": g})
    return out
