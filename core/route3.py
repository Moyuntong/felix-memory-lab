import re, unicodedata
def _n(s):
    s = unicodedata.normalize("NFKC", s).casefold()
    return re.sub(r"\s+", " ", s).strip()
def resolve(owner, text, catalog, active=None):
    if not isinstance(owner, str) or not isinstance(text, str) or not owner.strip() or not text.strip():
        return ("none", None)
    t = _n(text)
    spans = []
    for e in catalog:
        for name in [e.get("title", "")] + list(e.get("aliases", []) or []):
            if not isinstance(name, str):
                continue
            p = _n(name)
            if len(p) < 2:
                continue
            pat = re.escape(p)
            if p[0].isascii() and p[0].isalnum():
                pat = r"(?<![A-Za-z0-9])" + pat
            if p[-1].isascii() and p[-1].isalnum():
                pat = pat + r"(?![A-Za-z0-9])"
            for m in re.finditer(pat, t):
                spans.append((m.start(), m.end(), e.get("id")))
    kept = []
    for s in spans:
        if any(o[0] <= s[0] and s[1] <= o[1] and (o[0], o[1]) != (s[0], s[1]) for o in spans):
            continue
        kept.append(s)
    ids = {s[2] for s in kept}
    if active is not None:
        ids.add(active)
    if not ids:
        return ("none", None)
    if len(ids) != 1:
        return ("ask", None)
    i = next(iter(ids))
    matches = [e for e in catalog if e.get("id") == i]
    if len(matches) != 1:
        return ("ask", None)
    e = matches[0]
    if e.get("enabled") is True and e.get("owner") == owner and isinstance(i, str) and i.strip():
        return ("auto", i)
    return ("ask", None)
