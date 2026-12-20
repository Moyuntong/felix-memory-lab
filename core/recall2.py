import sqlite3, re, unicodedata

class Recall:
    def __init__(self):
        self.db = sqlite3.connect(':memory:')
        self.db.execute('CREATE VIRTUAL TABLE fts USING fts5(owner UNINDEXED, project UNINDEXED, turn UNINDEXED, tokens)')

    def _tok(self, text):
        s = unicodedata.normalize('NFKC', text).casefold()
        out = []
        for run in re.findall(r'[a-z0-9]+|[\u4e00-\u9fff]+', s):
            if re.fullmatch(r'[a-z0-9]+', run):
                out.append(run)
            else:
                for i in range(len(run) - 1):
                    out.append(run[i:i + 2])
        return out

    def _check(self, owner, project):
        if not isinstance(owner, str) or not owner.strip() or not isinstance(project, str) or not project.strip():
            raise ValueError('owner and project must be non-blank strings')

    def put(self, owner, project, turn, text):
        self._check(owner, project)
        self.db.execute('DELETE FROM fts WHERE owner=? AND project=? AND turn=?', (owner, project, turn))
        self.db.execute('INSERT INTO fts(owner, project, turn, tokens) VALUES(?,?,?,?)', (owner, project, turn, ' '.join(self._tok(text))))
        self.db.commit()

    def drop(self, owner, project, turn):
        self._check(owner, project)
        self.db.execute('DELETE FROM fts WHERE owner=? AND project=? AND turn=?', (owner, project, turn))
        self.db.commit()

    def find(self, owner, project, q, limit=4):
        self._check(owner, project)
        if not isinstance(q, str):
            return []
        terms = self._tok(q)
        if not terms:
            return []
        terms = list(dict.fromkeys(terms))[:24]
        match = ' OR '.join('"' + t.replace('"', '""') + '"' for t in terms)
        rows = self.db.execute(
            'SELECT turn, bm25(fts) AS r FROM fts WHERE owner=? AND project=? AND fts MATCH ? ORDER BY r, turn DESC LIMIT ?',
            (owner, project, match, limit)
        ).fetchall()
        return [int(r[0]) for r in rows]
