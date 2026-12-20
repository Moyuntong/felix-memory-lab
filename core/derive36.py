import json
from core.truth_live import current
import core.proof36 as proof


class WorkMixin:
    def start_work(self):
        proof.init(self.db)
        with self.db:
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS refs36("
                "owner, pid, rid, tracked TEXT, "
                "PRIMARY KEY(owner, pid, rid))"
            )

    def _gate(self, owner, pid, private):
        if private is not True:
            raise ValueError("private must be True")
        matches = [
            c for c in self.catalog
            if c.get("owner") == owner
            and c.get("id") == pid
            and c.get("enabled") is True
        ]
        if len(matches) != 1:
            raise ValueError("catalog entry must match exactly once")
        return matches[0]

    @staticmethod
    def _dedup_events(fields, mapping):
        out = []
        seen = set()
        for name in fields:
            eid = mapping[name]["event"]
            if eid not in seen:
                seen.add(eid)
                out.append(eid)
        return out

    def keep(self, owner, pid, rid, body, seen_fields, used_fields, private):
        self._gate(owner, pid, private)
        if type(seen_fields) is not dict or any(not isinstance(k,str) or not isinstance(v,str) for k,v in seen_fields.items()):
            raise ValueError('expected field names and event IDs')
        if used_fields is not None and (type(used_fields) is not list or any(type(k) is not str for k in used_fields)):
            raise ValueError('invalid dependencies')
        cur = current(self.db, owner, pid)
        for name, ev in seen_fields.items():
            if name not in cur or cur[name]["event"] != ev:
                raise ValueError("seen field event mismatch")
        if used_fields is not None:
            if len(set(used_fields)) != len(used_fields):
                raise ValueError("used_fields must be unique")
            for name in used_fields:
                if name not in seen_fields:
                    raise ValueError("used field not in seen")
        seen_names = list(seen_fields.keys())
        used_names = seen_names if used_fields is None else list(used_fields)
        with self.db:
            self.db.execute(
                "INSERT INTO refs36(owner,pid,rid,tracked) VALUES(?,?,?,?)",
                (owner, pid, rid, json.dumps([seen_fields, used_fields])),
            )
            proof.record(
                self.db,
                owner,
                pid,
                rid,
                body,
                self._dedup_events(seen_names, cur),
                None if used_fields is None else self._dedup_events(used_names, cur),
            )

    def read_work(self, owner, pid, rid, private):
        try:
            self._gate(owner, pid, private)
        except ValueError:
            return ("blocked", None)
        status, body = proof.inspect_result(self.db, owner, pid, rid)
        if status != "ok":
            return (status, body)
        row = self.db.execute(
            "SELECT tracked FROM refs36 WHERE owner=? AND pid=? AND rid=?",
            (owner, pid, rid),
        ).fetchone()
        if row is None:
            return ("hold", None)
        seen_fields, used_fields = json.loads(row[0])
        cur = current(self.db, owner, pid)
        names = list(seen_fields.keys()) if used_fields is None else list(used_fields)
        for name in names:
            stored = seen_fields.get(name)
            if name not in cur or stored is None or cur[name]["event"] != stored:
                if used_fields is None:
                    return ("hold", None)
                return ("invalid", None)
        return ("ok", body)
