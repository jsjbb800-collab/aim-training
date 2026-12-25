"""Check one JSON label from stdin. Exit 2 if invalid."""
import json
import sys

def unique(pairs):
    if len(pairs) != 1:
        raise ValueError
    return dict(pairs)

def validate(raw):
    if len(raw) > 1024:
        return False
    try:
        data = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        return False
    return type(data) is dict and data.get("label") in ("UI","FUNC","PERF","UNKNOWN")

if __name__ == "__main__":
    ok = validate(sys.stdin.read(1025))
    print("OK" if ok else "Expected one label: UI, FUNC, PERF or UNKNOWN")
    sys.exit(0 if ok else 2)
