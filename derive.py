"""Build an exhaustive finite quotient for ordinary nonnegative integer counts."""

import json
import re
from functools import lru_cache
from math import lcm

import numpy as np

LABELS = ["other", "zero", "one", "two", "few", "many"]


def rules():
    for kind, filename in [("cardinal", "plurals"), ("ordinal", "ordinals")]:
        doc = json.load(open("data/" + filename + ".json"))
        for locale, table in doc["supplemental"]["plurals-type-" + kind].items():
            yield (
                kind + "/" + locale,
                tuple(
                    (key.split("-")[-1], v.split("@")[0].strip())
                    for key, v in table.items()
                ),
            )


def parse(atom):
    match = re.fullmatch(r"([niftve])(?: % (\d+))? (!?=) ([0-9.,]+)", atom)
    if not match:
        raise ValueError(atom)
    operand, mod, op, values = match.groups()
    ranges = []
    for token in values.split(","):
        ends = token.split("..")
        assert 1 <= len(ends) <= 2
        ranges.append((int(ends[0]), int(ends[-1])))
    return operand, int(mod or 0), op, ranges


def derive():
    tables = dict(rules())
    atoms = {
        a
        for table in tables.values()
        for _, expr in table
        if expr
        for a in re.split(" or | and ", expr)
    }
    threshold, period = 0, 1
    for atom in atoms:
        var, mod, _, ranges = parse(atom)
        if var in "ni":
            if mod:
                period = lcm(period, mod)
            else:
                threshold = max(threshold, 1 + max(b for a, b in ranges))
    numbers = np.arange(threshold + period, dtype=np.int32)

    @lru_cache(None)
    def mask(atom):
        operand, mod, op, ranges = parse(atom)
        x = numbers if operand in "ni" else np.int32(0)
        if mod:
            x = x % mod
        ok = np.zeros(len(numbers), dtype=bool)
        for lo, hi in ranges:
            ok |= (lo <= x) & (x <= hi)
        return ok if op == "=" else ~ok

    def evaluate(table):
        result = np.zeros(len(numbers), dtype=np.uint8)
        assert dict(table)["other"] == ""
        for label, expr in table:
            if not expr:
                assert label == "other"
                continue
            matched = np.zeros(len(numbers), dtype=bool)
            for term in expr.split(" or "):
                matched |= np.logical_and.reduce([mask(a) for a in term.split(" and ")])
            assert not result[matched].any()
            result[matched] = LABELS.index(label)
        return result

    by_table = {}
    by_output = {}
    group = {}
    for name, table in tables.items():
        if table not in by_table:
            raw = evaluate(table).tobytes()
            by_table[table] = by_output.setdefault(raw, len(by_output))
        group[name] = by_table[table]
    # Intern each successive category vector. Group numbers with identical
    # responses to all functions processed so far, using no probabilistic hash.
    classes = np.zeros(len(numbers), dtype=np.int32)
    for raw in by_output:
        codes = classes * len(LABELS) + np.frombuffer(raw, dtype=np.uint8)
        present = np.bincount(codes) > 0
        classes = np.cumsum(present, dtype=np.int32)[codes] - 1
    _, reps = np.unique(classes, return_index=True)
    reps.sort()
    functions = []
    for raw, idx in by_output.items():
        functions.append(
            dict(
                names=[k for k, v in group.items() if v == idx],
                values=[LABELS[i] for i in np.frombuffer(raw, dtype=np.uint8)[reps]],
            )
        )
    return dict(
        threshold=threshold,
        period=period,
        representatives=reps.tolist(),
        functions=functions,
    )


if __name__ == "__main__":
    data = derive()
    print(
        data["threshold"],
        data["period"],
        len(data["representatives"]),
        len(data["functions"]),
    )
    with open("quotient.json", "w") as f:
        json.dump(data, f, indent=1)
        f.write("\n")
