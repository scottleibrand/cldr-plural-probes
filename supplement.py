"""Find the fewest common extra inputs to repair explicit sample coverage."""

import json
import sys
from pathlib import Path

from direct import outcome, variants
from omissions import scenarios, transpose
from verify_decimal import evaluate, require


def optimize(strings, needs):
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp

    rows, cols = transpose(strings, needs)
    matrix = np.array([[(c >> j) & 1 for c in cols] for j in range(len(rows))])

    def solve(c, a, lower_bound, u):
        r = milp(
            c,
            integrality=1,
            bounds=Bounds(0, 1),
            constraints=LinearConstraint(a, lower_bound, u),
        )
        require(r.success)
        return np.flatnonzero(r.x > 0.5)

    costs = np.ones(len(cols)) + np.arange(len(cols)) * 1e-6
    chosen = solve(costs, matrix, 1, np.inf)
    pack = solve(-np.ones(len(rows)), matrix.T, 0, 1)
    counts = [list(cols.values())[i] for i in chosen]
    proof = [next(k for k, m in needs.items() if m == rows[i]) for i in pack]
    return dict(counts=counts, proof=proof)


def run(root):
    prepared = evaluate(root)
    tables = prepared[0]
    strings, cases, _, _ = scenarios(root, prepared)
    by_name = {}
    for key, m in cases.items():
        by_name.setdefault(key[0], []).append(m)
    by_table = {tuple(tables[key].items()): v for key, v in by_name.items()}
    gaps = json.loads((root / "sample-audit.json").read_text())["gaps"]
    needs = {
        (r["name"], r["variant"]): by_table[tuple(tables[r["name"]].items())][
            r["variant"]
        ]
        for r in gaps
    }
    dest = root / "supplement.json"
    plan = (
        optimize(strings, needs)
        if "--generate" in sys.argv
        else json.loads(dest.read_text())
    )
    mask = 0
    for pair in plan["proof"]:
        x = needs[tuple(pair)]
        require(x and not mask & x)
        mask |= x
    require(len(plan["proof"]) == len(plan["counts"]))
    tests = {}
    for (name, index), m in needs.items():
        table = [
            (key, [term.split(" and ") for term in expr.split(" or ")])
            for key, expr in tables[name].items()
            if key != "other"
        ]
        variant = list(variants(table))[index]
        hit = False
        for s in plan["counts"]:
            actual = outcome(table, s)
            differs = outcome(variant, s) != actual
            require(differs == bool(m >> strings.index(s) & 1))
            if differs:
                tests.setdefault(name, {})[s] = actual
                hit = True
        require(hit)
    if "--generate" in sys.argv:
        plan["tests"] = tests
        dest.write_text(json.dumps(plan, indent=1) + "\n")
    require(plan["tests"] == tests)
    print(
        root, plan["counts"], len(tests), sum(map(len, tests.values())), plan["proof"]
    )


if __name__ == "__main__":
    for folder in (Path("."), Path("v49")):
        run(folder)
