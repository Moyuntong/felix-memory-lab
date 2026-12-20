import json


def init(db):
    db.execute(
        "CREATE TABLE IF NOT EXISTS derived36 ("
        "owner TEXT NOT NULL, project TEXT NOT NULL, id TEXT NOT NULL, "
        "body TEXT NOT NULL, seen TEXT NOT NULL, used TEXT, "
        "PRIMARY KEY (owner, project, id))"
    )


def _nonblank(v):
    if not isinstance(v, str) or not v.strip():
        raise ValueError("nonblank string required")
    return v

def _uniq_list(v):
    if not isinstance(v,list):
        raise ValueError("list required")
    for event in v:
        _nonblank(event)
    if len(v)!=len(set(v)):
        raise ValueError("duplicate item")
    return v

def _confirm_seen(db, owner, project, seen):
    for ev in seen:
        row = db.execute(
            "SELECT gone FROM events WHERE owner=? AND project=? AND event=?",
            (owner, project, ev),
        ).fetchone()
        if row is None or row[0] != 0:
            raise ValueError("seen event missing or gone")

def record(db, owner, project, id, body, seen, used):
    owner = _nonblank(owner)
    project = _nonblank(project)
    id = _nonblank(id)
    body = _nonblank(body)
    if not isinstance(seen, list):
        raise ValueError("seen must be list")
    seen = _uniq_list(seen)
    if used is not None:
        if not isinstance(used, list):
            raise ValueError("used must be list or None")
        used = _uniq_list(used)
        if not set(used).issubset(set(seen)):
            raise ValueError("used must be subset of seen")
    _confirm_seen(db, owner, project, seen)
    db.execute(
        "INSERT INTO derived36 (owner, project, id, body, seen, used) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            owner,
            project,
            id,
            body,
            json.dumps(seen),
            None if used is None else json.dumps(used),
        ),
    )


def inspect_result(db, owner, project, id):
    row = db.execute(
        "SELECT body, seen, used FROM derived36 "
        "WHERE owner=? AND project=? AND id=?",
        (owner, project, id),
    ).fetchone()
    if row is None:
        return ("absent", None)
    body, seen_raw, used_raw = row
    seen = json.loads(seen_raw)
    used = None if used_raw is None else json.loads(used_raw)

    def any_bad(ids):
        for ev in ids:
            r = db.execute(
                "SELECT gone FROM events WHERE owner=? AND project=? AND event=?",
                (owner, project, ev),
            ).fetchone()
            if r is None or r[0] != 0:
                return True
        return False

    if used is None:
        if any_bad(seen):
            return ("hold", None)
    else:
        if any_bad(used):
            return ("invalid", None)
    return ("ok", body)
