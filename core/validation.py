import json


def blank(s):
    return not isinstance(s, str) or not s.strip()


def valid(owner, session, private):
    return private is True and not blank(owner) and not blank(session)


def field_choice(raw, facts):
    def no_duplicates(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate key")
            result[key] = value
        return result

    try:
        data = json.loads(raw, object_pairs_hook=no_duplicates)
        if not isinstance(data, dict) or len(data) != 1:
            return None
        if "field" not in data:
            return None
        field = data["field"]
        if not isinstance(field, str) or blank(field):
            return None
        if not isinstance(facts, dict) or field not in facts:
            return None
        return field
    except (ValueError, TypeError, RecursionError):
        return None
