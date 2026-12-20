"""Jointly optimize rule selection, category coverage, and single omissions."""

import json
import sys
from pathlib import Path

from omissions import scenarios, transpose
from verify_decimal import evaluate, require


def goals_for(root):
    source, strings, bits, full, categories, d = evaluate(root)
    original, cases, base, compact = scenarios(
        root, (source, strings, bits, full, categories, d)
    )
    assert strings == original
    goals = {k: v for k, v in cases.items() if v}
    patterns = [categories(source[group["names"][0]]) for group in d["functions"]]
    for i, mask in enumerate(patterns):
        for name, raw in mask.items():
            goals[i, name] = raw
        for j in range(i):
            equal = 0
            for name, raw in mask.items():
                equal |= raw & patterns[j].get(name, 0)
            goals[i, j] = full ^ equal
    return goals, strings, patterns, d


def solve(root, goals, strings, filename):
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp

    rows, cols = transpose(strings, goals)
    matrix = np.array([[int(c >> j & 1) for c in cols] for j in range(len(rows))])

    def run(c, A, low, high):
        r = milp(
            c,
            integrality=1,
            bounds=Bounds(0, 1),
            constraints=LinearConstraint(A, low, high),
            options={"mip_rel_gap": 0},
        )
        require(r.success)
        return np.flatnonzero(r.x > 0.5)

    chosen = run(np.ones(len(cols)) + np.arange(len(cols)) * 1e-7, matrix, 1, np.inf)
    lower = run(-np.ones(len(rows)), matrix.T, 0, 1)
    counts = [list(cols.values())[i] for i in chosen]
    print(root, len(rows), len(cols), len(counts), len(lower), counts)
    proof = [next(key for key, v in goals.items() if v == rows[i]) for i in lower]
    selected = sum(1 << strings.index(s) for s in counts)
    require(all(selected & v for v in goals.values()))
    with open(root / filename, "w") as f:
        json.dump(dict(counts=counts, proof=proof), f, indent=1)
        f.write("\n")


def verify(root, goals, strings, filename):
    obj = json.loads((root / filename).read_text())
    selected = obj["counts"]
    require(len(selected) == len(set(selected)))
    mask = sum(1 << strings.index(s) for s in selected)
    require(all(mask & v for v in goals.values()))
    used = 0
    for item in obj["proof"]:
        key = tuple(item) if isinstance(item, list) else item
        need = goals[key]
        require(need and not (used & need))
        used |= need
    require(len(selected) == len(obj["proof"]))
    print(root, filename, "optimal", len(selected))
    return selected


def execute(root):
    goals, strings, patterns, d = goals_for(root)
    for filename in ("pure.json", "joint.json"):
        if filename == "joint.json":
            goals["leading-zero"] = 1 << strings.index("0.011")
        if "--generate" in sys.argv:
            solve(root, goals, strings, filename)
        selected = verify(root, goals, strings, filename)
    # Standalone expected responses, grouped by rule to avoid repeated data.
    rows = []
    for f, pattern in zip(d["functions"], patterns):
        labels = []
        for text in selected:
            (label,) = [k for k, v in pattern.items() if v >> strings.index(text) & 1]
            labels.append(label)
        rows.append(dict(names=f["names"], values=labels))
    artifact = dict(representatives=selected, functions=rows)
    dest = root / "fixture.json"
    if "--generate" in sys.argv:
        dest.write_text(json.dumps(artifact, separators=(",", ":")) + "\n")
    require(json.loads(dest.read_text()) == artifact)


if __name__ == "__main__":
    for directory in (Path("."), Path("v49")):
        execute(directory)
