import itertools
import json
import sys

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

prefix = "decimal-" if "--decimal" in sys.argv else ""
data = json.load(open(prefix + "quotient.json"))
reps = data["representatives"]
functions = data["functions"]


def obligations(indices, distinguish=True, labels=True):
    needs = {}
    if distinguish:
        for i, j in itertools.combinations(indices, 2):
            choices = frozenset(
                n
                for n, a, b in zip(reps, functions[i]["values"], functions[j]["values"])
                if a != b
            )
            needs.setdefault(choices, [i, j])
    if labels:
        for i in indices:
            for label in sorted(set(functions[i]["values"])):
                choices = frozenset(
                    n for n, x in zip(reps, functions[i]["values"]) if x == label
                )
                needs.setdefault(choices, [i, label])
    assert all(needs)
    reduced = {}
    for row in sorted(needs, key=lambda s: (len(s), sorted(s))):
        if not any(r <= row for r in reduced):
            reduced[row] = needs[row]
    return reduced


def solve(needs):
    m = np.array([[n in row for n in reps] for row in needs], dtype=float)

    def integer(c, a, lower_bound, u):
        res = milp(
            c,
            integrality=1,
            bounds=Bounds(0, 1),
            constraints=LinearConstraint(a, lower_bound, u),
            options={"mip_rel_gap": 0.0},
        )
        assert res.success
        return np.flatnonzero(res.x > 0.5)

    # Prefer a real leading-zero regression when it does not cost another probe.
    weights = np.ones(len(reps)) + np.arange(len(reps)) / 1000000
    if "0.011" in reps:
        weights[reps.index("0.011")] -= 0.01
    chosen = integer(weights, m, 1, np.inf)
    lower = integer(-np.ones(len(m)), m.T, 0, 1)
    answer = [reps[i] for i in chosen]
    proof = [list(needs.values())[i] for i in lower]
    assert all(set(answer) & r for r in needs)
    return dict(counts=answer, packing=proof)


if __name__ == "__main__":
    results = {}
    for kind in ["cardinal", "ordinal", "both"]:
        indices = [
            i
            for i, f in enumerate(functions)
            if kind == "both" or any(name.startswith(kind + "/") for name in f["names"])
        ]
        for mode in ["distinguish", "exercise", "combined"]:
            needs = obligations(indices, mode != "exercise", mode != "distinguish")
            ans = solve(needs)
            print(
                kind,
                mode,
                len(indices),
                len(needs),
                len(ans["counts"]),
                len(ans["packing"]),
                ans["counts"],
            )
            results[kind + "-" + mode] = ans
    with open(prefix + "probes.json", "w") as f:
        json.dump(results, f, indent=1)
        f.write("\n")
