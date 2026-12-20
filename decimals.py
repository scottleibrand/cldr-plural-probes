"""All finite ordinary decimals, preserving visible trailing zeros."""

import json
import re
from functools import lru_cache

import numpy as np
from derive import LABELS, parse, rules


def fractional_parts():
    # Visible length classes 0, 1, 2, >=3. Nonzero fraction is t*10**z.
    yield ""
    for digits in (1, 2):
        for n in range(10**digits):
            yield str(n).zfill(digits)
    yield "000"
    for t in list(range(1, 100)) + [101]:
        if t % 10:
            for z in range(3):
                yield (str(t) + "0" * z).zfill(3)


def parts(text):
    return {
        "v": len(text),
        "t": int(text.rstrip("0") or 0),
        "f": int(text or 0),
        "e": 0,
    }


def compute():
    tables = dict(rules())
    literals = sorted(
        {
            a
            for table in tables.values()
            for _, expr in table
            if expr
            for a in re.split(" or | and ", expr)
        }
    )
    parsed = {s: parse(s) for s in literals}
    for var, m, _, ranges in parsed.values():
        high = max(b for a, b in ranges)
        if var in "in":
            assert (m and 1000000 % m == 0) or (not m and high < 900)
        elif var in "tf":
            assert (m and 100 % m == 0) or (
                not m and high <= 1 and (var != "t" or high == 0)
            )
        elif var == "v":
            assert not m and high <= 2
        else:
            assert var == "e"

    def matches(atom, x):
        _, m, op, ranges = parsed[atom]
        if m:
            x = x % m
        hit = False
        for a, b in ranges:
            hit = hit | ((a <= x) & (x <= b))
        return hit if op == "=" else np.logical_not(hit)

    integer_range = np.arange(1000900, dtype=np.int32)
    groups = np.zeros(len(integer_range), dtype=np.int32)
    for s, (var, *_) in parsed.items():
        if var in "in":
            codes = 2 * groups + matches(s, integer_range)
            groups = np.cumsum(np.bincount(codes) > 0, dtype=np.int32)[codes] - 1
    integers = sorted(np.unique(groups, return_index=True)[1].tolist())
    fractions = {}
    for text in sorted(set(fractional_parts()), key=lambda t: (len(t), t)):
        p = parts(text)
        sig = (p["f"] == 0,) + tuple(
            matches(s, p[var]) for s, (var, *_) in parsed.items() if var in p
        )
        fractions.setdefault(sig, text)
    pairs = [(i, t) for t in fractions.values() for i in integers]
    pairs.sort(key=lambda a: (bool(a[1]), a[0], len(a[1]), a[1]))
    values = {k: np.array([parts(t)[k] for i, t in pairs]) for k in "ftve"}
    values["n"] = values["i"] = np.array([i for i, t in pairs])

    @lru_cache(None)
    def atom(s):
        var, _, op, _ = parsed[s]
        hit = matches(s, values[var])
        if var == "n":
            # CLDR '=' and '!=' use integer membership, even after remainder.
            hit = np.where(values["f"] != 0, op == "!=", hit)
        return hit

    unique = {}
    for name, table in tables.items():
        result = np.zeros(len(pairs), dtype=np.uint8)
        for label, expr in table:
            if label == "other":
                continue
            ok = np.logical_or.reduce(
                [
                    np.logical_and.reduce([atom(s) for s in term.split(" and ")])
                    for term in expr.split(" or ")
                ]
            )
            assert not result[ok].any()
            result[ok] = LABELS.index(label)
        unique.setdefault(result.tobytes(), []).append(name)
    matrix = np.array([np.frombuffer(raw, dtype=np.uint8) for raw in unique])
    reps = sorted(np.unique(matrix, axis=1, return_index=True)[1].tolist())
    print(
        "integer / fractional atom classes",
        len(integers),
        len(fractions),
        "inputs",
        len(reps),
        "rules",
        len(unique),
    )

    def show(pair):
        i, t = pair
        return str(i) + ("." + t if t else "")

    return dict(
        representatives=[show(pairs[j]) for j in reps],
        functions=[
            dict(names=names, values=[LABELS[k] for k in row[reps]])
            for names, row in zip(unique.values(), matrix)
        ],
    )


if __name__ == "__main__":
    with open("decimal-quotient.json", "w") as f:
        json.dump(compute(), f, separators=(",", ":"))
        f.write("\n")
