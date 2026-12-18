"""An allow-listed, data-only deployment interface for the local timing module."""
import ast
import hashlib
import json
import re
from pathlib import Path

SOURCE = (Path(__file__).parent / "timing.py").read_text(encoding="utf-8")
BASE_HASH = hashlib.sha256(SOURCE.encode()).hexdigest()


def divisor(source):
    # Accept only a literal divisor update to the known conversion expression.
    if not isinstance(source, str) or len(source) > 4096:
        raise ValueError("Invalid release")
    allowed = SOURCE.replace("return milliseconds / 10\n", "return milliseconds / 1000\n")
    if allowed == SOURCE:
        raise ValueError("Timing source has changed")
    candidate = ast.parse(source)
    if ast.dump(candidate) != ast.dump(ast.parse(allowed)):
        raise ValueError("Only the provider unit-conversion patch can be automatically deployed")
    return candidate.body[-1].body[-1].value.right.value


def package(issue, source):
    if not re.fullmatch("[0-9a-f]{32}", issue):
        raise ValueError("Invalid ID")
    scale = divisor(source)
    return json.dumps({"issue": issue, "base": BASE_HASH, "divisor": scale}, sort_keys=True)


def read_release(raw):
    if not raw:
        return None
    try:
        data = json.loads(raw)
        if (data["base"] == BASE_HASH and data["divisor"] == 1000
                and re.fullmatch("[0-9a-f]{32}", data["issue"])):
            return data
    except (TypeError, KeyError, ValueError):
        pass
    return None
