"""Single-writer experiment. The caller supplies trusted scopes and confirmations."""
import json
import sqlite3


class Lab:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS decisions (
                version INTEGER PRIMARY KEY, owner TEXT, project TEXT,
                field TEXT, channel TEXT, value TEXT);
            CREATE TABLE IF NOT EXISTS outputs (
                owner TEXT, project TEXT, name TEXT, body TEXT, refs TEXT,
                precise INTEGER, PRIMARY KEY (owner, project, name));
        """)

    def scope(self, owner, project, *, private):
        if private is not True:
            raise PermissionError("private context required")
        check(owner, project)
        return Scope(self.db, (owner, project))


def check(*strings):
    if any(not isinstance(s, str) or not s.strip() for s in strings):
        raise ValueError("expected nonempty text")


class Scope:
    def __init__(self, db, key):
        self.db, self.key = db, key

    def record(self, channel, field, value, *, confirmed):
        check(channel, field, value)
        if confirmed is not True:
            return None
        with self.db:
            return self.db.execute(
                "INSERT INTO decisions VALUES(NULL,?,?,?,?,?)",
                (*self.key, field, channel, value)).lastrowid

    def withdraw(self, version):
        with self.db:
            return self.db.execute("""
                UPDATE decisions SET value=NULL
                WHERE owner=? AND project=? AND version=? AND value IS NOT NULL
            """, (*self.key, version)).rowcount == 1

    def snapshot(self):
        # Keep tombstones in the ordered scan so older decisions cannot resurface.
        current = {}
        for field, version, value in self.db.execute("""
            SELECT field,version,value FROM decisions
            WHERE owner=? AND project=? ORDER BY version
        """, self.key):
            if value is None:
                current.pop(field, None)
            else:
                current[field] = (version, value)
        return current

    def save(self, name, body, seen, used=None):
        """seen is the snapshot supplied to the producer. None means untracked."""
        check(name, body)
        if not isinstance(seen, dict) or seen != self.snapshot():
            raise ValueError("stale or incomplete snapshot")
        if used is not None and (not isinstance(used, list)
                                 or len(set(used)) != len(used)
                                 or not set(used).issubset(seen)):
            raise ValueError("invalid dependencies")
        refs = {k: seen[k][0] for k in (seen if used is None else used)}
        with self.db:
            self.db.execute("INSERT INTO outputs VALUES(?,?,?,?,?,?)",
                            (*self.key, name, body, json.dumps(refs), used is not None))

    def read(self, name):
        row = self.db.execute("""
            SELECT body,refs,precise FROM outputs
            WHERE owner=? AND project=? AND name=?
        """, (*self.key, name)).fetchone()
        if row is None:
            return "absent", None
        body, refs, precise = row
        now = self.snapshot()
        for field, version in json.loads(refs).items():
            if field not in now or now[field][0] != version:
                return ("invalid" if precise else "hold"), None
        return "ok", body
