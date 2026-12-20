"""Search for extra probes covering dropped alternatives and dropped conditions."""

import json
import operator
from functools import reduce
from pathlib import Path

from verify_decimal import evaluate, require


def scenarios(root, prepared=None):
    source, strings, bits, full, categories, d = prepared or evaluate(root)
    compact = json.loads((root / "decimal-probes.json").read_text())["both-combined"][
        "counts"
    ]
    baseline = sum(1 << strings.index(s) for s in compact)
    seen = set()
    cases = {}
    for name, table in source.items():
        key = tuple(table.items())
        if key in seen:
            continue
        seen.add(key)
        assigned = 0
        for label, expr in table.items():
            if label == "other":
                continue
            terms = [s.split(" and ") for s in expr.split(" or ")]

            def conjunction(lits):
                return reduce(operator.and_, (bits[s] for s in lits), full)

            clauses = [conjunction(t) for t in terms]
            original = reduce(operator.or_, clauses)
            for j, term in enumerate(terms):
                others = reduce(operator.or_, clauses[:j] + clauses[j + 1 :], 0)
                # Discard a whole alternative, including the last one.
                cases[(name, label, j, "all")] = (original ^ others) & ~assigned
                if len(term) > 1:
                    for k in range(len(term)):
                        modified = others | conjunction(term[:k] + term[k + 1 :])
                        cases[(name, label, j, k)] = (modified ^ original) & ~assigned
            assigned |= original
    return strings, cases, baseline, compact


def transpose(strings, remaining):
    # Collapse equivalent faults and equivalent test inputs.
    need = sorted(set(remaining.values()), key=lambda x: (x.bit_count(), x))
    minimal = []
    for m in need:
        if not any(m & r == r for r in minimal):
            minimal.append(m)
    candidates = {}
    for i, s in sorted(enumerate(strings), key=lambda x: (len(x[1]), x[1])):
        sig = sum(1 << j for j, m in enumerate(minimal) if m >> i & 1)
        if sig:
            candidates.setdefault(sig, s)
    return minimal, candidates


def generate(root):
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp

    strings, cases, baseline, compact = scenarios(root)
    effective = {k: m for k, m in cases.items() if m}
    remaining = {k: m for k, m in effective.items() if not m & baseline}
    rows, cols = transpose(strings, remaining)
    matrix = np.array([[int((col >> j) & 1) for col in cols] for j in range(len(rows))])

    def solve(c, A, low, high):
        res = milp(
            c,
            integrality=1,
            bounds=Bounds(0, 1),
            constraints=LinearConstraint(A, low, high),
            options={"mip_rel_gap": 0},
        )
        require(res.success)
        return np.flatnonzero(res.x > 0.5)

    select = solve(np.ones(len(cols)) + np.arange(len(cols)) * 1e-7, matrix, 1, np.inf)
    pack = solve(-np.ones(len(rows)), matrix.T, 0, 1)
    extras = [list(cols.values())[i] for i in select]
    proof = [next(k for k, m in remaining.items() if m == rows[i]) for i in pack]
    record = dict(
        total=len(cases),
        effective=len(effective),
        missed=len(remaining),
        extra=extras,
        proof=proof,
    )
    print(
        root,
        len(cases),
        len(effective),
        len(remaining),
        len(rows),
        len(cols),
        len(extras),
        len(pack),
        extras,
    )
    with open(root / "omissions.json", "w") as f:
        json.dump(record, f, indent=1)
        f.write("\n")


def verify(root):
    strings, cases, baseline, compact = scenarios(root)
    report = json.loads((root / "omissions.json").read_text())
    extra = report["extra"]
    chosen = baseline | sum(1 << strings.index(s) for s in extra)
    require(all(not mask or mask & chosen for mask in cases.values()))
    require(len(cases) == report["total"])
    require(sum(bool(m) for m in cases.values()) == report["effective"])
    require(
        sum(bool(m) and not m & baseline for m in cases.values()) == report["missed"]
    )
    used = baseline
    for target in report["proof"]:
        mask = cases[tuple(target)]
        require(mask and not (mask & used))
        used |= mask
    require(len(extra) == len(report["proof"]))
    print(root, "verified additional probe minimum", len(extra))


if __name__ == "__main__":
    import sys

    for root in [Path("."), Path("v49")]:
        if "--generate" in sys.argv:
            generate(root)
        else:
            verify(root)
