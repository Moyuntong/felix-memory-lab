import secrets


class Choices:
    def __init__(self):
        self.pending = {}

    def begin(self, owner, session, question, catalog):
        if not self._nonblank(owner) or not self._nonblank(session) or not self._nonblank(question):
            return None
        if not isinstance(catalog, list):
            return None

        seen = set()
        options = []
        for item in catalog:
            if not isinstance(item, dict):
                continue
            item_owner = item.get("owner")
            if item_owner != owner or item.get("enabled") is not True:
                continue
            item_id = item.get("id")
            title = item.get("title")
            if not self._nonblank(item_id) or not self._nonblank(title):
                continue
            if item_id in seen:
                return None
            seen.add(item_id)
            options.append((item_id, title))

        if not options:
            return None

        options.sort(key=lambda pair: (pair[0], pair[1]))
        key = (owner, session)
        token = secrets.token_hex(16)
        self.pending[key] = {
            "question": question,
            "options": tuple(options),
            "token": token,
        }
        return {"token": token, "options": list(tuple(options))}

    def finish(self, owner, session, token, pid, catalog):
        if not self._nonblank(owner) or not self._nonblank(session) or not self._nonblank(token):
            return ("expired", None, None)

        key = (owner, session)
        record = self.pending.get(key)
        if record is None or record.get("token") != token:
            return ("expired", None, None)

        del self.pending[key]

        if pid is None:
            return ("cancelled", None, None)

        options = self._recompute(owner, catalog)
        if options is None or options != record["options"]:
            return ("changed", None, None)

        if not self._nonblank(pid) or pid not in {item_id for item_id, _ in options}:
            return ("changed", None, None)

        return ("selected", record["question"], pid)

    def _recompute(self, owner, catalog):
        if not isinstance(catalog, list):
            return None
        seen = set()
        options = []
        for item in catalog:
            if not isinstance(item, dict):
                continue
            if item.get("owner") != owner or item.get("enabled") is not True:
                continue
            item_id = item.get("id")
            title = item.get("title")
            if not self._nonblank(item_id) or not self._nonblank(title):
                continue
            if item_id in seen:
                return None
            seen.add(item_id)
            options.append((item_id, title))
        if not options:
            return None
        options.sort(key=lambda pair: (pair[0], pair[1]))
        return tuple(options)

    @staticmethod
    def _nonblank(value):
        return isinstance(value, str) and value.strip() != ""
