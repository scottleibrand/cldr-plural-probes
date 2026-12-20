"""Scalar mutation replay on the shipped fixtures, with exact decimal arithmetic."""

import json
from decimal import Decimal
from functools import lru_cache
from pathlib import Path


@lru_cache(None)
def test(literal, text):
    n = Decimal(text)
    digits = text.partition(".")[2]
    obj = dict(
        n=n,
        i=int(n),
        v=len(digits),
        e=0,
        f=int(digits or 0),
        t=int(digits.rstrip("0") or 0),
    )
    lhs, op, rhs = literal.rsplit(" ", 2)
    x = obj[lhs[0]]
    if "%" in lhs:
        x = x % int(lhs.split("%")[1])
    seen = False
    if x == int(x):
        for token in rhs.split(","):
            ends = token.split("..")
            if int(ends[0]) <= x <= int(ends[-1]):
                seen = True
    return seen if op == "=" else not seen


def outcome(table, text):
    for label, clauses in table:
        if any(all(test(q, text) for q in clause) for clause in clauses):
            return label
    return "other"


def variants(table):
    for i, (label, clauses) in enumerate(table):
        for j, clause in enumerate(clauses):

            def replace(alts, i=i, label=label):
                return table[:i] + [(label, alts)] + table[i + 1 :]

            yield replace(clauses[:j] + clauses[j + 1 :])
            if len(clause) > 1:
                for k in range(len(clause)):
                    new = clause[:k] + clause[k + 1 :]
                    yield replace(clauses[:j] + [new] + clauses[j + 1 :])


def audit(root):
    fixture = json.loads((root / "fixture.json").read_text())
    inputs = fixture["representatives"]
    compact = json.loads((root / "decimal-probes.json").read_text())["both-combined"][
        "counts"
    ]
    expected = {name: f["values"] for f in fixture["functions"] for name in f["names"]}
    seen = set()
    tested = hit = small = 0
    for kind, f in [("cardinal", "plurals"), ("ordinal", "ordinals")]:
        rows = json.loads((root / "data" / (f + ".json")).read_text())["supplemental"][
            "plurals-type-" + kind
        ]
        for locale, raw in rows.items():
            table = [
                (
                    label.split("-")[-1],
                    [
                        term.split(" and ")
                        for term in value.split("@")[0].strip().split(" or ")
                    ],
                )
                for label, value in raw.items()
                if not label.endswith("-other")
            ]
            results = [outcome(table, s) for s in inputs]
            assert results == expected.pop(kind + "/" + locale)
            signature = repr(table)
            if signature in seen:
                continue
            seen.add(signature)
            quick = [outcome(table, s) for s in compact]
            for variant in variants(table):
                tested += 1
                hit += any(outcome(variant, s) != v for s, v in zip(inputs, results))
                small += any(outcome(variant, s) != v for s, v in zip(compact, quick))
    assert not expected
    reference = json.loads((root / "omissions.json").read_text())
    assert (
        tested == reference["total"]
        and hit == reference["effective"]
        and hit - small == reference["missed"]
    )
    print(
        root,
        len(seen),
        "distinct tables,",
        tested,
        "edits,",
        small,
        "compact,",
        hit,
        "robust",
    )


if __name__ == "__main__":
    for directory in (Path("."), Path("v49")):
        audit(directory)
