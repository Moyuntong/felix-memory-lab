from core.route3 import resolve
from core.persist import read
from core.expand2 import retrieve
from core.judge import choose

def recall(db, catalog, owner, question, query, private, active, expand, select):
    if private is not True:
        return ('blocked', None)
    status, pid = resolve(owner, question, catalog, active)
    if status != 'auto':
        return (status, None)
    records = read(db, owner, pid)
    rows = {
        i: dict(
            id=i,
            owner=owner,
            project=pid,
            at=r['at'],
            event=r['event'],
            channel=r['channel'],
            text=r['body']['text'],
            private=True,
            role='owner',
            state='ok',
            status='answered',
        )
        for i, r in enumerate(records, 1)
        if not r['gone']
    }
    if not rows or not isinstance(query, str) or not query.strip():
        return ('unknown', None)
    seen = set()
    for attempt in range(2):
        terms = [] if attempt == 0 else expand(query)
        ids = retrieve(list(rows.values()), owner, pid, query, terms)
        if not set(ids) - seen:
            continue
        seen.update(ids)
        hits = [rows[i] for i in ids]
        choice = choose(select(question, hits), hits)
        if read(db, owner, pid) != records or resolve(owner, question, catalog, active) != ('auto', pid):
            return ('changed', None)
        if choice is not None:
            return ('found', choice)
    return ('unknown', None)
