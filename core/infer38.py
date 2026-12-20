from core.truth_live import current
from core.attribute38 import parse, PROMPT
def infer_work(self, owner, pid, rid, body, private, call):
    self._gate(owner, pid, private)
    before = current(self.db, owner, pid)
    facts = [
        {
            "id": i,
            "field": field,
            "value": data.get("text", ""),
        }
        for i, (field, data) in enumerate(before.items())
    ]
    if facts:
        used = parse(
            call(PROMPT, dict(body=body, facts=facts)),
            body,
            facts,
        )
        if used is not None:
            selected = set(used)
            for field, data in before.items():
                if field in selected:
                    continue
                value = data.get("text", "")
                if value and value in body:
                    used = None
                    break
    else:
        used = []
    after = current(self.db, owner, pid)
    if after != before:
        raise RuntimeError("current truth changed during inference")
    events = {
        field: data.get("event", "")
        for field, data in before.items()
    }
    self.keep(owner, pid, rid, body, events, used, private)
    return used
