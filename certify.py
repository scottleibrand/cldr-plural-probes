"""Independent standard-library verifier. No solver, NumPy or shared parser."""

import functools
import itertools
import json
import pathlib
import sys


def require(ok, *detail):
    if not ok:
        raise ValueError(detail)


def check(root):
    expected = json.loads((root / "quotient.json").read_text())
    plans = json.loads((root / "probes.json").read_text())
    threshold, period = expected["threshold"], expected["period"]
    length = threshold + period
    full = (1 << length) - 1

    @functools.cache
    def atom(text):
        left, op, right = text.rsplit(" ", 2)
        parts = left.split(" % ")
        require(parts[0] in ["n", "i", "v", "e", "t", "f"] and len(parts) <= 2)
        constant = parts[0] not in ("n", "i")
        mod = int(parts[1]) if len(parts) == 2 else None
        if mod is not None:
            require(mod > 0 and period % mod == 0)
        bits = 0
        for item in right.split(","):
            ends = item.split("..")
            require(len(ends) in (1, 2))
            first, last = int(ends[0]), int(ends[-1])
            require(0 <= first <= last)
            if not mod:
                require(last < threshold)
            else:
                require(last < mod)
            bits |= ((1 << (last - first + 1)) - 1) << first
        if constant:
            bits = full if bits & 1 else 0
        elif mod:
            # Repeat one period by concatenating doubled runs, then truncate.
            span = mod
            while span < length:
                bits |= bits << span
                span *= 2
            bits &= full
        require(op in ("=", "!="))
        return full ^ bits if op == "!=" else bits

    def interpret(table):
        remaining = full
        masks = {}
        for tag, text in table.items():
            category = tag.removeprefix("pluralRule-count-")
            expr = text.partition("@")[0].strip()
            if category == "other":
                require(not expr)
                continue
            bits = 0
            for disj in expr.split(" or "):
                term = full
                for literal in disj.split(" and "):
                    term &= atom(literal)
                bits |= term
            require(bits & remaining == bits)
            remaining ^= bits
            if bits:
                masks[category] = bits
        if remaining:
            masks["other"] = remaining
        return masks

    raw = {}
    for kind, name in [("cardinal", "plurals"), ("ordinal", "ordinals")]:
        docs = json.loads((root / "data" / (name + ".json")).read_text())
        raw.update(
            {
                kind + "/" + k: interpret(t)
                for k, t in docs["supplemental"]["plurals-type-" + kind].items()
            }
        )
    functions = expected["functions"]
    names = [key for f in functions for key in f["names"]]
    require(len(names) == len(raw) and set(names) == set(raw))
    parts = [full]
    for f in functions:
        masks = raw[f["names"][0]]
        require(all(raw[key] == masks for key in f["names"]))
        parts = [overlap for p in parts for v in masks.values() if (overlap := p & v)]
    reps = sorted((s & -s).bit_length() - 1 for s in parts)
    require(reps == expected["representatives"])
    require(len(set(tuple(f["values"]) for f in functions)) == len(functions))
    for f in functions:
        masks = raw[f["names"][0]]
        require(len(f["values"]) == len(reps))
        for n, cat in zip(reps, f["values"]):
            require(masks[cat] >> n & 1)
    print(root, len(raw), "rows", len(functions), "rules", len(parts), "input classes")

    check_plans(plans, reps, functions)


def check_plans(plans, reps, functions):
    for key, plan in plans.items():
        kind, mode = key.split("-")
        indices = [
            i
            for i, f in enumerate(functions)
            if kind == "both" or any(n.startswith(kind + "/") for n in f["names"])
        ]
        targets = []
        for i in indices:
            if mode != "distinguish":
                targets.extend(
                    (i, label) for label in sorted(set(functions[i]["values"]))
                )
        if mode != "exercise":
            targets.extend(itertools.combinations(indices, 2))

        def hits(i, j):
            x = functions[i]["values"]
            if type(j) is str:
                return frozenset(n for n, v in zip(reps, x) if v == j)
            return frozenset(
                n for n, v, w in zip(reps, x, functions[j]["values"]) if v != w
            )

        chosen = set(plan["counts"])
        require(chosen <= set(reps))
        rows = {t: hits(*t) for t in targets}
        require(all(s & chosen for s in rows.values()))
        used = set()
        for pair in plan["packing"]:
            s = rows[tuple(pair)]
            require(not used.intersection(s))
            used.update(s)
        lower = len(plan["packing"])
        if lower < len(chosen):
            # The small remaining instance admits a direct case split.
            def possible(todo, k):
                if not todo:
                    return True
                if k <= 0:
                    return False
                row = min(todo, key=len)
                return any(
                    possible([r for r in todo if n not in r], k - 1) for n in row
                )

            require(not possible(list(rows.values()), len(chosen) - 1))
        require(lower <= len(chosen))
        print(key, len(chosen), "minimum verified")


if __name__ == "__main__":
    for root in sys.argv[1:] or [".", "v49"]:
        check(pathlib.Path(root))
