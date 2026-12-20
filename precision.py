"""Probe the boundary between decimal-text selection and binary floating point."""

import json
import subprocess
import sys
from pathlib import Path

from direct import outcome


def source_tables():
    tables = {}
    for kind, name in [("cardinal", "plurals"), ("ordinal", "ordinals")]:
        data = json.loads(Path("v49/data/" + name + ".json").read_text())
        for key, d in data["supplemental"]["plurals-type-" + kind].items():
            table = [
                (
                    label.split("-")[-1],
                    [
                        term.split(" and ")
                        for term in value.split("@")[0].strip().split(" or ")
                    ],
                )
                for label, value in d.items()
                if not label.endswith("-other")
            ]
            tables[kind + "/" + key] = table
    return tables


def check(adapt):
    tables = source_tables()
    trials = {
        "small": [
            f"0.{'0' * (i - 1)}{d}" for i in range(5, 11) for d in [1, 2, 3, 5, 9]
        ],
        "near_one": ["1." + "0" * i + "1" for i in range(12, 20)],
        "large": [
            str(10**k + a) + ".1"
            for k in range(12, 19)
            for a in [1, 2, 3, 4, 11, 21, 100]
        ],
    }
    result = {}
    for kind, texts in trials.items():
        for channel in ["string", "number"]:
            # String is the contract for visible decimal places. For numbers,
            # restrict to short, nonzero fractions with no trailing zeros.
            if channel == "number" and kind != "small":
                continue
            query = dict(inputs=texts, keys=list(tables), channel=channel, adapt=adapt)
            raw = subprocess.check_output(
                ["node", "precision.cjs", sys.argv[1]],
                input=json.dumps(query),
                text=True,
            )
            actual = json.loads(raw)
            failures = {}
            for key, t in tables.items():
                for s, v in zip(texts, actual[key], strict=True):
                    expected = outcome(t, s)
                    if v != expected:
                        failures.setdefault(key, []).append([s, expected, v])
            result[kind + "-" + channel] = dict(
                inputs=texts,
                calls=len(tables) * len(texts),
                rows=len(failures),
                errors=sum(map(len, failures.values())),
                first={key: values[0] for key, values in failures.items()},
            )
    return result


if __name__ == "__main__":
    print(json.dumps(check("--adapt" in sys.argv), indent=2))
