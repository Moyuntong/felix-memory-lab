import json
from core.dialog_live import Dialog, resume
from core.stitch3 import sync
from core.persist import init
from core.truth_live import init as init_facts, confirm


from core.derive36 import WorkMixin

class Felix(WorkMixin):
    from core.infer38 import infer_work
    def __init__(self, db, catalog, call):
        self.db = db
        self.catalog = catalog
        init(db)
        init_facts(db)
        self.start_work()
        self.dialog = Dialog(db, call, resume)

    def receive(self, owner, channel, event, at, text, private, active=None):
        rows = [dict(
            owner=owner,
            channel=channel,
            event=event,
            at=at,
            question=text,
            private=private,
            status="answered",
            project=active or "",
        )]
        result = sync(self.db, self.catalog, owner, rows, {}).get((channel, event), "blocked")
        return result

    def approve(self, owner, pid, channel, event, field, value, approved):
        return confirm(self.db, owner, pid, json.dumps([channel, event]), field, value, approved)

    def withdraw(self, owner, channel, event, private):
        rows = [dict(
            owner=owner,
            channel=channel,
            event=event,
            private=private,
            status="withdrawn",
        )]
        result = sync(self.db, self.catalog, owner, rows, {}).get((channel, event), "blocked")
        return result

    def ask(self, owner, channel, session, q, private, active=None):
        return self.dialog.ask(owner, json.dumps([channel, session]), q, private, self.catalog, active)

    def finish(self, owner, channel, session, token, pid, private):
        return self.dialog.finish(owner, json.dumps([channel, session]), token, pid, private, self.catalog)
