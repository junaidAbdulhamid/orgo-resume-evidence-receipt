"""Compare recorded toy editor resume evidence; never open a desktop or file."""
import json
import sys
from pathlib import Path

FIELDS = ("desktop_id", "file_id", "unsaved_text")

def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result

def nonfinite(_):
    raise ValueError("unsupported JSON constant")

def check_keys(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("unexpected or missing fields")

def value_ok(field, value):
    return isinstance(value, str) and (field == "unsaved_text" or bool(value.strip()))

def report(data):
    check_keys(data, ("expected", "sessions"))
    expected = data["expected"]
    check_keys(expected, FIELDS)
    for field, value in expected.items():
        if not value_ok(field, value):
            raise ValueError("invalid expected evidence")
    sessions = data["sessions"]
    if not isinstance(sessions, list) or not sessions:
        raise ValueError("sessions must be a nonempty array")
    seen = set()
    rows = []
    for row in sessions:
        check_keys(row, ("id", "booted", "observed"))
        name, booted, obs = row["id"], row["booted"], row["observed"]
        if not value_ok("id", name) or name in seen or type(booted) is not bool:
            raise ValueError("invalid or duplicate session")
        seen.add(name)
        if not isinstance(obs, dict) or not set(obs) <= set(FIELDS):
            raise ValueError("invalid observed fields")
        if not booted and obs:
            raise ValueError("failed boot cannot provide editor evidence")
        if any(v is not None and not value_ok(k, v) for k, v in obs.items()):
            raise ValueError("invalid observed evidence")
        evidence = {}
        for field in FIELDS:
            if not booted:
                verdict = "NOT_CHECKED"
            elif obs.get(field) is None:
                verdict = "MISSING"
            elif field != "desktop_id" and (
                obs.get("desktop_id") != expected["desktop_id"]
                or (field == "unsaved_text" and obs.get("file_id") != expected["file_id"])
            ):
                verdict = "UNBOUND"
            else:
                verdict = "MATCH" if obs[field] == expected[field] else "DIFFERENT"
            evidence[field] = verdict
        ready = booted and all(v == "MATCH" for v in evidence.values())
        rows.append({"id": name, "booted": booted, "evidence": evidence,
                     "status": "READY" if ready else "HOLD"})
    count = sum(row["status"] == "READY" for row in rows)
    return {"status": "READY" if count == len(rows) else "HOLD", "ready": count,
            "held": len(rows) - count, "sessions": rows}

def main(argv):
    if len(argv) != 1:
        print("usage: python main.py evidence.json", file=sys.stderr)
        return 2
    try:
        with Path(argv[0]).open("rb") as stream:
            raw = stream.read(1_000_001)
        if len(raw) > 1_000_000:
            raise ValueError("input too large")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                          parse_constant=nonfinite)
        result = report(data)
    except (OSError, ValueError, RecursionError) as exc:
        print("Invalid evidence: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "READY" else 1

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
