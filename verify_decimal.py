"""Independent finite witness checker for decimal rule and probe certificates."""

import itertools
import json
import re
from pathlib import Path

from certify import check_plans, require


def read_atom(text):
    lhs, op, rhs = text.rsplit(" ", 2)
    var, _, mod = lhs.partition(" % ")
    require(op in ("=", "!=") and var in ("v", "i", "n", "e", "f", "t"))
    ranges = []
    for r in rhs.split(","):
        ends = list(map(int, r.split("..")))
        require(len(ends) in [1, 2] and 0 <= ends[0] <= ends[-1])
        ranges.append((ends[0], ends[-1]))
    m = int(mod or 0)
    high = max(b for a, b in ranges)
    if var in ("i", "n"):
        require((m > 0 and 1000000 % m == 0) or (m == 0 and high < 900))
    elif var in ("t", "f"):
        require((m > 0 and 100 % m == 0) or (m == 0 and high <= int(var == "f")))
    elif var == "v":
        require(m == 0 and high <= 2)
    return var, m, op, ranges


def include(atom, x):
    _, m, op, ranges = atom
    if m:
        x %= m
    match = any(a <= x <= b for a, b in ranges)
    return match if op == "=" else not match


def steps(atoms):
    # All integer parts below 900, then intervals in which tests with long
    # periods do not change. Other periods divide 1000. One run suffices.
    end = 1000900
    edges = {900, end}
    for var, m, _, ranges in atoms:
        if var not in ("n", "i") or not m or 1000 % m == 0:
            continue
        for a, b in ranges:
            require(b < m)
            for off in range(0, end, m):
                edges.update(t for t in (off + a, off + b + 1) if 900 < t < end)
    yield from range(900)
    for u, v in itertools.pairwise(sorted(edges)):
        yield from range(u, min(v, u + 1000))


def evaluate(root):
    source = {}
    for kind, name in [("cardinal", "plurals"), ("ordinal", "ordinals")]:
        d = json.loads((root / "data" / (name + ".json")).read_text())
        for key, rules in d["supplemental"]["plurals-type-" + kind].items():
            source[kind + "/" + key] = {
                k.split("-")[-1]: v.split("@")[0].strip() for k, v in rules.items()
            }
    atoms = {
        x: read_atom(x)
        for table in source.values()
        for expr in table.values()
        for x in re.split(" and | or ", expr)
        if x
    }
    integer = [a for a in atoms.values() if a[0] in ("n", "i")]
    fractional = [a for a in atoms.values() if a[0] not in ("n", "i")]
    integers = {}
    for i in steps(integer):
        integers.setdefault(tuple(include(a, i) for a in integer), i)
    # Enumerate every fraction through four digits. All longer fractions
    # reduce to this list by the last-two-digits argument in DECIMALS.md.
    fractions = {}
    for width in range(5):
        for f in range(10**width):
            text = str(f).zfill(width) if width else ""
            p = dict(f=f, v=width, t=int(text.rstrip("0") or "0"), e=0)
            sig = (f == 0,) + tuple(include(a, p[a[0]]) for a in fractional)
            fractions.setdefault(sig, text)
    candidates = [
        str(i) + ("." + t if t else "")
        for i in integers.values()
        for t in fractions.values()
    ]
    d = json.loads((root / "decimal-quotient.json").read_text())
    reps = d["representatives"]
    strings = list(dict.fromkeys(reps + candidates))
    full = (1 << len(strings)) - 1
    bits = dict.fromkeys(atoms, 0)
    for j, text in enumerate(strings):
        whole, _, fraction = text.partition(".")
        p = dict(
            n=int(whole),
            i=int(whole),
            v=len(fraction),
            e=0,
            f=int(fraction or 0),
            t=int(fraction.rstrip("0") or 0),
        )
        for key, a in atoms.items():
            yes = (a[2] == "!=") if a[0] == "n" and p["f"] else include(a, p[a[0]])
            if yes:
                bits[key] |= 1 << j

    def categories(table):
        other = full
        groups = {}
        for label, expr in table.items():
            if label == "other":
                require(not expr)
                continue
            group = 0
            for term in expr.split(" or "):
                term_bits = full
                for x in term.split(" and "):
                    term_bits &= bits[x]
                group |= term_bits
            require(group & other == group)
            other ^= group
            if group:
                groups[label] = group
        if other:
            groups["other"] = other
        return groups

    return source, strings, bits, full, categories, d


def check(root):
    source, strings, bits, full, categories, d = evaluate(root)
    reps = d["representatives"]
    functions = d["functions"]
    names = [n for f in functions for n in f["names"]]
    require(len(names) == len(source) and set(names) == set(source))
    parts = [full]
    for f in functions:
        groups = categories(source[f["names"][0]])
        require(all(categories(source[name]) == groups for name in f["names"]))
        require(len(f["values"]) == len(reps))
        require(all(groups[label] >> j & 1 for j, label in enumerate(f["values"])))
        parts = [p & g for p in parts for g in groups.values() if p & g]
    require(len(parts) == len(set(reps)) == len(reps))
    require(all((p & ((1 << len(reps)) - 1)).bit_count() == 1 for p in parts))
    require(len({tuple(f["values"]) for f in functions}) == len(functions))
    print(root, len(parts), len(functions))
    check_plans(json.loads((root / "decimal-probes.json").read_text()), reps, functions)


if __name__ == "__main__":
    for folder in (Path("."), Path("v49")):
        check(folder)
