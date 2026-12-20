from core.route3 import resolve
from core.expand2 import retrieve
from core.persist import save, read

def ingest(db, catalog, owner, event, at, channel, text, private, active=None):
    if private is not True:
        return 'blocked'
    status, pid = resolve(owner, text, catalog, active)
    if status != 'auto':
        return status
    ok = save(db, owner, pid, event, at, channel, dict(text=text))
    return 'saved' if ok else 'replay'

def search(db, catalog, owner, q, private, active=None, expand=None):
    if private is not True:
        return ('blocked', [])
    status, pid = resolve(owner, q, catalog, active)
    if status != 'auto':
        return (status, [])
    rows = []
    for idx, rec in enumerate(read(db, owner, pid) or [], start=1):
        if rec.get('gone', 0):
            continue
        body = rec.get('body') or {}
        text = body.get('text')
        if not isinstance(text, str):
            continue
        rows.append(dict(
            id=int(rec.get('id', idx)),
            owner=rec['owner'],
            project=rec['project'],
            channel=rec['channel'],
            event=rec['event'],
            at=rec['at'],
            text=text,
            private=True,
            role='owner',
            status='answered',
            state='ok',
        ))
    hits = retrieve(rows, owner, pid, q, [])
    if not hits and callable(expand) and rows:
        expanded = expand(q)
        if isinstance(expanded, list) and all(isinstance(x, str) for x in expanded):
            hits = retrieve(rows, owner, pid, q, expanded)
    if not hits:
        return ('none', [])
    by_id = {r['id']: r for r in rows}
    out = [by_id[i] for i in hits if i in by_id]
    return ('auto', out)
