import json
from core.joiner import ingest
from core.persist import erase, read

def sync(db, catalog, owner, rows, active_by_event):
    out = {}
    for r in rows:
        if not isinstance(r, dict):
            continue
        if r.get("owner") != owner or r.get("private") is not True:
            continue
        ch, ev = r.get("channel"), r.get("event")
        if not (isinstance(ch, str) and ch.strip() and isinstance(ev, str) and ev.strip()):
            continue
        key = json.dumps([ch, ev])
        pair = (ch, ev)
        status = r.get("status")
        question = r.get("question", object())
        if status in ("redacted", "withdrawn") or (status == "answered" and question is None):
            row = db.execute(
                "SELECT project FROM events WHERE owner=? AND event=?", (owner, key)
            ).fetchone()
            if row is None:
                out[pair] = "absent"
            else:
                out[pair] = "erased" if erase(db, owner, row[0], key) else "absent"
            continue
        if status != "answered":
            continue
        src = r.get("project") or ""
        act = active_by_event.get(pair)
        if src and act and src != act:
            out[pair] = "ask"
            continue
        try:
            out[pair] = ingest(
                db, catalog, owner, key, r.get("at"), ch, question, True,
                active=src or act or None,
            )
        except ValueError:
            out[pair] = "conflict"
    return out
