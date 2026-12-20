from core.recall2 import Recall

def retrieve(rows, owner, project, q, expansions, limit=4):
    if not all(isinstance(x, str) and x.strip() for x in (owner, project, q)):
        return []
    limit = max(1, min(4, limit))
    auth = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        i = row.get("id")
        if type(i) is not int or i <= 0:
            continue
        if row.get("owner") != owner or row.get("project") != project:
            continue
        if row.get("private") is not True or row.get("role") != "owner" or row.get("status") != "answered" or row.get("state") != "ok":
            continue
        text = row.get("text")
        if not isinstance(text, str) or not text.strip():
            continue
        if i in auth:
            auth[i] = None
        else:
            auth[i] = text
    r = Recall()
    try:
        for i, text in auth.items():
            if text is not None:
                r.put(owner, project, i, text)
        queries = [q]
        seen = {q.strip()}
        if isinstance(expansions, list):
            for e in expansions:
                if len(queries) >= 6:
                    break
                if isinstance(e, str) and e.strip() and len(e) <= 80 and e.strip() not in seen:
                    seen.add(e.strip())
                    queries.append(e)
        rrf = {}
        weights = [2.0] + [1.0] * (len(queries) - 1)
        for query, w in zip(queries, weights):
            ranked = r.find(owner, project, query, 16)
            for rank, i in enumerate(ranked, start=1):
                if i in auth and auth[i] is not None:
                    rrf[i] = rrf.get(i, 0.0) + w / (60 + rank)
        return [i for i, _ in sorted(rrf.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]]
    finally:
        r.db.close()

PROMPT = (
    "请根据用户查询输出一个 JSON 数组，包含 5 个简洁的替代检索词。"
    "每个词应包含同义词、技术等价表达和相关组件关键词；"
    "不要编造事实，不要提供示例。"
)
